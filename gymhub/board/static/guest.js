"use strict";

// /guest is a browser-only workspace. It has no user object, session, job
// submission or account storage. The optional course catalog is read-only.
const guestPractice = (() => {
  const prefix = () => state.guest ? "gymhub:guest:v1:" : guestTransfer.browserKey(state.me.user.uid);
  const courseRoot = () => state.guest ? "#/gym/" : "#/browser/";
  const keyFor = (course, step) => encodeURIComponent(course.id) + "/" + encodeURIComponent(step.slug);
  const kind = {code: "Python", lesson: "Lesson", checklist: "Checklist"};
  const read = key => {
    try { return localStorage.getItem(prefix() + key); } catch { return null; }
  };
  function save(key, value) {
    try {
      if (value == null) localStorage.removeItem(prefix() + key);
      else localStorage.setItem(prefix() + key, value);
      return true;
    } catch { return false; }
  }
  function wipe() {
    if (!confirm("Clear all guest plans, code drafts, reviews, scores and progress in this browser?")) return;
    try {
      for (const key of Object.keys(localStorage)) if (key.startsWith(prefix())) localStorage.removeItem(key);
      location.reload();
    } catch { this.textContent = "Browser storage unavailable"; }
  }
  const done = (course, step) => read("done:" + keyFor(course, step)) === "1";
  function draft(editor, key, status) {
    editor.onDidChangeModelContent(() => {
      status.textContent = save(key, editor.getValue()) ? "Draft saved in this browser" : "Draft couldn’t be saved. Copy your code before leaving.";
    });
  }
  async function get(path) {
    const response = await fetch("/api/guest/courses" + path, {credentials: "omit"});
    if (!response.ok) throw new Error("Course unavailable");
    return response.json();
  }
  // Reuse the lightweight index while moving between steps. Step content
  // always goes through a fresh visibility check.
  let index, expires = 0;
  async function catalog() {
    if (!index || Date.now() >= expires) {
      index = await get("");
      expires = Date.now() + 60000;
    }
    return index;
  }
  async function problem(key) {
    if (!/^[\w-]+\/[\w-]+$/.test(key)) throw new Error("Invalid activity");
    return get("/" + key);
  }
  function nav() {
    return state.guest ? '<a class="guest-back" href="#/">← Guest practice</a>' : '<a class="guest-back" href="#/">← Home</a>';
  }
  function memberLinks() {
    if (!state.me?.user?.uid) return "";
    const last = read("last");
    const scratch = read("scratch") !== null;
    if (!last && !scratch) return "";
    const resume = last && /^[\w-]+\/[\w-]+$/.test(last) && !read("done:" + last);
    return `<section class="panel browser-practice"><b>Practice saved in this browser</b>
      ${resume ? `<a href="#/browser/${last}">Resume exercise →</a>` : ""}
      ${last ? '<a href="#/browser">Course progress and drafts</a>' : ""}
      ${scratch ? '<a href="#/browser/scratch">Python scratchpad</a>' : ""}</section>`;
  }
  function footer() {
    if (!state.guest) return '<p class="muted small">Practice in this browser is separate from graded submissions.</p>';
    return `<footer class="guest-footer"><p>Guest plans, progress and drafts stay in this browser profile. Anyone using it can see them. <button id="guest-clear">Clear guest data</button></p>
        <p><a href="/?signin=1">Sign in</a> to keep your plans and practice on this device and unlock full grading.</p></footer>`;
  }
  const planGyms = courses => courses.map(c => ({id:c.id, visibility:"public", problem_list:c.steps}));

  async function home(here) {
    const last = read("last");
    const {courses} = last || read("plans") ? await catalog().catch(() => ({courses: []})) : {courses: []};
    if (location.hash !== here) return;
    const focus = studyPlans.homePlan(planGyms(courses));
    const course = last && !focus?.step && courses.find(c => encodeURIComponent(c.id) === last.split("/")[0]);
    const step = course && course.steps.find(s => keyFor(course,s) === last && !done(course,s));
    const drills = practiceItems([], []);
    const completed = drills.filter(item => item.best != null || item.solved).length + Number(read("retry") === "1");
    const total = drills.length + 1;
    view.innerHTML = `<div class="studio goal-home guest-library">
      ${!focus ? '<p class="guest-slogan">Learn faster with practice that adapts to you.</p>' : ""}
      ${homeStart(focus)}
      ${step ? `<a class="home-resume" href="${courseRoot()}${keyFor(course,step)}">
        ${courseMark(course)}<span><small>Resume · ${esc(course.title)}</small><b>${esc(step.title)}</b></span>${studioIcon("arrow")}</a>` : ""}
      <div class="studio-head guest-practice">
        <h2>Practice</h2>
        <nav class="studio-links" aria-label="Practice tools">
          <a href="#/plans/numpy">${studioIcon("layers")}NumPy lab</a>
          ${focus ? "" : mistakeBook.link(studioIcon("target"))}
        </nav>
      </div>
      <div class="guest-choices">
        <a class="studio-feature pair-feature" href="#/tasks">
          <span class="studio-kicker">${studioIcon("bot")} Simulations</span>
          <h2>Explore the simulations</h2>
          <p>Restore a service, debug a display or simulate a reef.</p>
          <span class="button">${completed ? completed + " of " + total + " completed" : "Explore scenarios"} →</span></a>
        <a class="panel" href="#/plans/map"><span class="studio-mark purple">${studioIcon("layers")}</span>
          <h2>Adaptive drills</h2><p>Predict shapes, strides and gradients. Revisit missed predictions in your mistake notebook.</p><b>Pick a skill →</b></a>
        <a class="panel" href="#/plans/scratch"><span class="studio-mark blue">${studioIcon("terminal")}</span>
          <h2>Python scratchpad</h2><p>Run Python, step through a function and visualize arrays directly in this tab.</p><b>Open scratchpad →</b></a>
      </div>
      ${focus ? studyPlans.tools() : paperPaths.feature(false)}
      ${footer()}
    </div>`;
    dailyPractice.mount(view.querySelector("[data-today]"), focus);
    bindGoal();
    view.querySelector("#guest-clear").onclick = wipe;
  }

  function library() {
    view.innerHTML = `<div class="studio guest-library">
      <section class="guest-catalog"><div class="studio-head"><h1>Learn</h1>
        <div class="task-tools"><label>${studioIcon("search")}<input type="search" aria-label="Search courses and activities" placeholder="Find a course or activity"></label></div></div>
        <div id="guest-list"><p class="muted" role="status">Loading courses…</p></div></section>
      ${footer()}
    </div>`;
    if (state.guest) view.querySelector("#guest-clear").onclick = wipe;
    const list = view.querySelector("#guest-list");
    const search = view.querySelector(".task-tools input");
    async function load() {
      try {
        const {courses} = await catalog();
        if (!list.isConnected) return;
        if (!courses.length) {
          list.innerHTML = '<p>No browser courses yet. <a href="#/plans/map">Try adaptive drills</a> or <a href="#/tasks">explore simulations</a>.</p>';
          return;
        }
        const show = () => {
          const words = search.value.trim().toLowerCase();
          const last = read("last");
          const rows = courses.flatMap(course => {
            const steps = course.steps;
            const match = !words || course.title.toLowerCase().includes(words);
            const matches = match ? steps : steps.filter(s => [s.title, s.track, kind[s.kind]].join(" ").toLowerCase().includes(words));
            if (!matches.length) return [];
            const completed = steps.filter(s => done(course,s)).length;
            const resume = matches.find(s => last === keyFor(course,s) && !done(course,s));
            const next = resume || matches.find(s => !done(course,s)) || matches[0];
            const counts = Object.entries(kind).map(([k,label]) => {
              const n = steps.filter(s => s.kind === k).length;
              return n && n + " " + (k === "code" ? "Python exercise" : label.toLowerCase()) + (n > 1 ? "s" : "");
            }).filter(Boolean).join(" · ");
            return [`<details class="guest-course panel" ${!match ? "open" : ""}>
              <summary>${courseMark(course)}<span><b>${esc(course.title)}</b><small>${esc(counts)}</small></span>
                <span class="guest-count">${completed}/${steps.length}</span></summary>
              <a class="guest-continue" href="${courseRoot()}${keyFor(course,next)}">${resume ? "Resume" : completed === steps.length ? "Review" : "Start"} · ${esc(next.title)} →</a>
              ${matches.map(step => `<a class="guest-step" href="${courseRoot()}${keyFor(course,step)}">
                <span>${done(course,step) ? "✓ " : ""}${esc(step.title)}</span><small>${kind[step.kind]}</small></a>`).join("")}
            </details>`];
          });
          list.innerHTML = rows.join("") || '<p class="muted">No matches. <button>Clear search</button></p>';
          list.querySelector("button")?.addEventListener("click", () => {search.value = ""; show(); search.focus();});
          if (!words && last) {
            const resume = [...list.querySelectorAll(".guest-continue")].find(link => link.hash === courseRoot() + last);
            if (resume && resume.textContent.startsWith("Resume")) {
              const card = resume.closest("details");
              list.prepend(card);
              card.querySelector("summary small").textContent = resume.textContent;
            }
          }
        };
        search.oninput = show;
        show();
      } catch {
        list.innerHTML = '<p>Courses couldn’t load. The simulations, drills and scratchpad are still available. <button>Retry</button></p>';
        list.querySelector("button").onclick = load;
      }
    }
    load();
  }

  function simulations() {
    const items = practiceItems([], []);
    view.innerHTML = `<div class="studio guest-library">
      ${nav()}<h1>Simulations</h1>
      <p><a href="#/tasks/engineering">AI Engineering Gym →</a> Lead two simulated agents through a release.</p>
      <p><a href="#/tasks/benchmarks">Agent benchmarks →</a> Read papers, run experiments and replay model decisions.</p>
      <div id="task-results">
        <a class="task-card" href="/static/try.html?guest=1">
          <div class="task-type"><span class="studio-mark orange">${studioIcon("pulse")}</span>Reliability
          <span class="spacer"></span>${read("retry") ? "<strong>✓ Recovered</strong>" : ""}${studioIcon("arrow")}</div>
          <h3>Stop the retry storm</h3><p>Adjust retries and watch the latency curve change in real time.</p>
          <div class="task-meta"><span>Incident simulation</span><span>${studioIcon("clock")}2 min</span></div></a>
        ${items.map(practiceCard).join("")}
      </div></div>`;
  }

  async function scratch(here) {
    const {mountScratchpad} = await import("./scratchpad.js");
    if (location.hash !== here) return;
    view.innerHTML = `<div class="plans study guest-pad">${nav()}<section class="panel study-scratch"></section></div>`;
    const pad = mountScratchpad(view.querySelector(".study-scratch"), read("scratch") ?? "a = np.arange(12).reshape(3, 4)\na.T\na.T.strides", "Python scratchpad");
    draft(pad.editor, "scratch", view.querySelector("#scratch-status"));
  }

  async function activity(gym, slug, here) {
    const key = encodeURIComponent(gym) + "/" + encodeURIComponent(slug);
    const [step, {courses}] = await Promise.all([problem(key), catalog()]);
    if (location.hash !== here) return;
    const course = courses.find(c => c.id === gym);
    const pos = course?.steps.findIndex(s => s.slug === slug) ?? -1;
    if (pos < 0) throw new Error("Unavailable");
    const next = course.steps[pos + 1];
    const code = step.kind === "code";
    save("last", key);
    view.innerHTML = `<article class="studio guest-activity">
      <header class="studio-head"><a class="guest-back" href="${state.guest ? "#/gyms" : "#/browser"}">← All courses</a><span class="muted">${esc(course.title)} · ${pos + 1} of ${course.steps.length}</span></header>
      <div class="guest-work ${code ? "coding" : ""}">
        <section class="panel"><span class="eyebrow">${kind[step.kind]}</span><h1>${esc(step.title)}</h1>
          ${code ? '<button class="guest-jump">Jump to Python editor ↓</button>' : ""}
          <div class="markdown">${md(step.statement)}</div>
          ${(step.hints || []).map((h,i) => `<details><summary>Hint ${i+1}</summary><div class="markdown">${md(h)}</div></details>`).join("")}
          <div id="guest-check"></div>
        </section>
        ${code ? `<section class="panel guest-code"><div class="studio-head"><h2>Python</h2><button id="guest-reset">Restore starter</button></div>
          <div id="guest-editor"></div><div class="studio-head"><button class="primary" id="guest-run">Run examples</button><small id="guest-save">Drafts stay in this browser</small></div>
          <pre role="status" id="guest-output">Only the published examples run here. Open the full course for grading.</pre></section>` : ""}
      </div>
      <footer class="studio-head"><span id="guest-status" role="status"></span>
        <a href="/#/gym/${key}">${state.guest ? "Sign in for the full course" : "Open full course"}</a>
        <a class="button" href="${next ? courseRoot()+keyFor(course,next) : "#/"}">${next ? "Next · "+esc(next.title)+" →" : "Back to Home"}</a></footer>
    </article>`;
    const heading = view.querySelector(".guest-work .markdown > h1:first-child");
    if (heading?.textContent.trim() === step.title.trim()) heading.remove();
    const status = view.querySelector("#guest-status");
    function mark(value) {
      const saved = save("done:" + key, value ? "1" : null);
      status.textContent = (value ? (code ? "✓ Examples passed" : "✓ Completed") : "") + (saved ? "" : " · Progress couldn’t be saved.");
    }
    if (done(course,step)) mark(true);
    const box = view.querySelector("#guest-check");
    if (code) return coding(step,key,mark);
    if (step.kind === "checklist") {
      let checked;
      try {checked = JSON.parse(read("checks:" + key));} catch {}
      box.innerHTML = questionWidget(step,null,{langs:{checklist:{checked:Array.isArray(checked) ? checked : []}}});
      box.onchange = () => {
        const list = readResponse("checklist");
        save("checks:" + key,JSON.stringify(list));
        mark(list.length === step.items.length);
      };
    } else {
      box.innerHTML = '<button class="primary">Mark as read</button>';
      const button = box.querySelector("button");
      button.disabled = done(course,step);
      button.onclick = () => {mark(true); button.disabled = true; button.textContent = "Read ✓";};
      if (button.disabled) button.textContent = "Read ✓";
    }
  }

  async function coding(step,key,mark) {
    const box = view.querySelector(".guest-code");
    const button = box.querySelector("#guest-run");
    const output = box.querySelector("#guest-output");
    const saved = read("draft:" + key);
    const editor = createPlainEditor(box.querySelector("#guest-editor"), {
      value: saved ?? step.starter, label: "Python solution", language:() => "python", commands: {run, test:run},
    });
    draft(editor, "draft:" + key, box.querySelector("#guest-save"));
    view.querySelector(".guest-jump").onclick = () => {
      editor.textarea.focus({preventScroll:true});
      box.scrollIntoView({block:"start"});
    };
    let worker, busy = false, timer, attempt = 0;
    function finish(message, reset = false) {
      clearTimeout(timer);
      if (reset) {worker?.close(); worker = null;}
      busy = false;
      button.textContent = "Run examples";
      output.textContent = message;
    }
    function limit(seconds) {
      clearTimeout(timer);
      timer = setTimeout(() => finish("Timed out. Your draft is still here. Run again to retry.",true), seconds*1000);
    }
    function receive(data) {
      if (!busy || !box.isConnected) return;
      if (data.error) return finish(data.error,true);
      if (data.stage) {output.textContent = data.stage; limit(20); return;}
      if (!data.report) return finish("Python could not run these examples.",true);
      const {passed,total,text} = data.report;
      finish(passed + "/" + total + " examples passed in your browser.\n" + String(text).split("\n").slice(1).join("\n"));
      if (total && passed === total) mark(true);
    }
    async function run() {
      if (busy) return finish("Stopped.",true);
      const id = ++attempt;
      const request = {source:editor.getValue(),examples:step.examples};
      busy = true;
      limit(90);
      button.textContent = "Stop";
      output.textContent = worker ? "Running…" : "Loading Python and NumPy in this browser…";
      try {
        if (worker) return worker.send(request);
        const {session} = await import("./scratchpad.js");
        if (!box.isConnected || !busy || id !== attempt) return;
        worker = session(box,receive);
        await worker.start(request);
      } catch (err) {if (id === attempt && busy) finish(err.message,true);}
    }
    button.onclick = run;
    box.querySelector("#guest-reset").onclick = () => {
      if (confirm("Replace your guest draft with the starter code?")) {
        finish("Starter restored.",true);
        editor.setValue(step.starter);
      }
    };
    state.disposers.push(() => {clearTimeout(timer); worker?.close(); editor.dispose();});
  }

  async function render() {
    const here = location.hash;
    clearTimers();
    window.scrollTo(0,0);
    view.innerHTML = '<p class="muted" role="status">Loading practice…</p>';
    try {
      const raw = here.slice(2).split("/");
      const parts = raw[0] === "plans" ? raw : raw.map(decodeURIComponent);
      const [area,section,id] = parts;
      highlightNav(["gym","gyms"].includes(area) ? "gyms" : ["plans","papers","tasks"].includes(area) ? area : "home");
      if (area === "gyms") return library();
      if (["tasks","arena"].includes(area) && section === "review") return await collaborationGym.render(parts);
      if (["tasks","arena"].includes(area) && section === "boxoffice") return await boxOffice.render(parts);
      if (area === "arena" || area === "challenge") return await agentBench.arena(section,id);
      if (area === "papers") return await paperPaths.render(parts);
      if (area === "tasks" && section === "engineering") return await engineeringGym.render(id, parts[3]);
      if (area === "tasks" && section === "benchmarks") return await agentBench.render(id);
      if (area === "tasks" && section === "lab") return visualLabs.render(id);
      if (area === "tasks") return section === "drill" ? renderDrill(id) : simulations();
      if (area === "gym" && section && id) return await activity(section,id,here);
      if (area === "plans") {
        if (section === "scratch") return await scratch(here);
        if (section === "debug" || section === "numpy" || section === "retention") return await studyPlans.render(parts);
        if (section === "mistakes") return mistakeBook.render();
        if (section === "practice" || section === "map") {
          const {renderPractice} = await import("./study-practice.js");
          if (location.hash === here) renderPractice(parts, [], studySkills, mistakeBook);
          return;
        }
        // Keep imported plan text encoded until the planner validates it.
        const {courses} = await catalog().catch(() => ({courses: []}));
        if (location.hash !== here) return;
        return await studyPlans.render(parts, planGyms(courses));
      }
      return await home(here);
    } catch (error) {
      if (location.hash !== here) return;
      view.innerHTML = `<section class="studio panel">${nav()}<h2>Activity unavailable</h2>
        <p>This activity may have changed or failed to load.</p><button>Try again</button></section>`;
      view.querySelector("button").onclick = render;
    }
  }
  // Use the same example runner for a member’s local practice. No submission
  // or completion is recorded in the graded course.
  async function browser([, gym, slug]) {
    window.scrollTo(0,0);
    if (gym === "scratch" && !slug) return scratch(location.hash);
    if (gym && slug) return activity(gym, slug, location.hash);
    library();
  }
  function start() {
    document.body.classList.add("signed-out","guest-mode");
    document.title = "Guest practice · GymHub";
    document.querySelector("#user").innerHTML = '<a href="#/" title="Guest progress stays in this browser"><span class="avatar letter" aria-hidden="true">G</span>Guest</a><a class="button" href="/?signin=1">Sign in</a>';
    window.addEventListener("hashchange",render);
    render();
  }
  return {start, problem, catalog, browser, memberLinks};
})();
