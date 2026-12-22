"use strict";

// /guest is a browser-only workspace. It has no user object, session, job
// submission or account storage. The optional course catalog is read-only.
const guestPractice = (() => {
  const prefix = "gymhub:guest:v1:";
  const keyFor = (course, step) => encodeURIComponent(course.id) + "/" + encodeURIComponent(step.slug);
  const read = key => {
    try { return localStorage.getItem(prefix + key); } catch { return null; }
  };
  function save(key, value) {
    try {
      if (value == null) localStorage.removeItem(prefix + key);
      else localStorage.setItem(prefix + key, value);
      return true;
    } catch { return false; }
  }
  function wipe() {
    if (!confirm("Clear all guest plans, code drafts, reviews, scores and progress in this browser?")) return;
    try {
      for (const key of Object.keys(localStorage)) if (key.startsWith(prefix)) localStorage.removeItem(key);
      location.reload();
    } catch { this.textContent = "Browser storage unavailable"; }
  }
  const done = (course, step) => read("done:" + keyFor(course, step)) === "1";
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
  function footer() {
    return `<footer class="guest-footer"><p>Guest plans, progress and drafts stay in this browser profile. Anyone using it can see them. <button id="guest-clear">Clear guest data</button></p>
        <p><a href="/?signin=1">Sign in</a> to keep your work in this browser and use full grading. Guest practice stays ungraded.</p></footer>`;
  }
  const planGyms = courses => courses.map(c => ({id:c.id, visibility:"public", problem_list:c.steps}));

  async function home(here) {
    const last = read("last");
    let resume;
    try { resume = JSON.parse(read("resume")); } catch {}
    const saved = resume?.key === last && /^[\w-]+\/[\w-]+$/.test(last);
    const {courses} = (last && !saved) || read("plans") ? await catalog().catch(() => ({courses: []})) : {courses: []};
    if (location.hash !== here) return;
    const focus = studyPlans.homePlan(planGyms(courses));
    const course = last && !focus?.step && (saved
      ? {id:last.split("/")[0], title:resume.course, steps:[{slug:last.split("/")[1], title:resume.title}]}
      : courses.find(c => encodeURIComponent(c.id) === last.split("/")[0]));
    const step = course && course.steps.find(s => keyFor(course,s) === last && !done(course,s));
    // Someone with a plan, a goal or a course in progress picks up there. A new visitor gets something to try.
    const returning = Boolean(focus || step || read("today"));
    const tools = `<nav class="studio-links guest-tools" aria-label="Practice tools">
        <a href="#/plans/numpy">${studioIcon("layers")}NumPy lab</a>
        <a href="#/plans/map">${studioIcon("target")}Skill drills</a>
        <a href="#/plans/scratch">${studioIcon("terminal")}Python scratchpad</a>
        ${focus ? "" : mistakeBook.link(studioIcon("book"))}
      </nav>`;
    const start = `${homeStart(focus, returning)}
      ${step ? `<a class="home-resume" href="#/gym/${keyFor(course,step)}">
        ${courseMark(course)}<span><small>Resume · ${esc(course.title)}</small><b>${esc(step.title)}</b></span>${studioIcon("arrow")}</a>` : ""}
      ${tools}`;
    view.innerHTML = `<div class="studio goal-home guest-library">
      ${returning ? start : ""}
      ${bugHunt.section(!returning)}
      <div class="studio-head guest-heading"><h2>Read a paper, then build its key idea</h2>
        <a class="studio-link" href="#/papers">All paper guides ${studioIcon("arrow")}</a></div>
      ${paperPaths.feature(false)}
      ${labCards()}
      ${returning ? "" : start}
      ${footer()}
    </div>`;
    bugHunt.mount(view.querySelector(".bug-hunt")).catch(error => console.warn("Bug hunt unavailable", error));
    checkLabs(view.querySelector(".guest-labs"));
    dailyPractice.mount(view.querySelector("[data-today]"), focus);
    bindGoal();
    view.querySelector("#guest-clear").onclick = wipe;
  }

  // Hard labs worth showing off. The library decides which exist on this board and which open without an account.
  const labs = [
    ["ml-coding", "gpt_train_step", "Every gradient of a small GPT", 90, "ML coding · Python", "nodes", "blue",
      "Compute the loss and every parameter’s gradient by hand, with no autograd."],
    ["flash-kernels", "fa1", "FA1 · Normalize every tile", 20, "FlashAttention · CUDA or Triton", "chip", "purple",
      "Write the first FlashAttention kernel, then time it on an NVIDIA GPU."],
    ["distributed-gpu", "dist_ring_attention", "Stream causal attention around a ring", 60, "Distributed GPU · PyTorch", "network", "purple",
      "Attend over a sequence split across workers, one block of keys at a time."],
    ["rust", "run_tasks", "Write a single-threaded executor", 45, "Rust", "code", "orange",
      "Poll futures only when they wake, and sleep when none is ready."],
    ["cpp", "order_book", "Match orders with price-time priority", 60, "C++", "pulse", "orange",
      "Build the matching engine of an exchange, with limit, market and cancel orders."],
    ["python", "micro_batcher", "Batch requests to a model server", 40, "Python · asyncio", "layers", "green",
      "Group single prompts into GPU batches without keeping anyone waiting."],
  ];
  function labCards() {
    return `<section class="guest-labs" aria-labelledby="labs-title">
      <div class="studio-head guest-heading"><h2 id="labs-title">Build something hard</h2>
        <a class="studio-link" href="/gyms">All courses ${studioIcon("arrow")}</a></div>
      <div class="lab-grid">${labs.map(([gym, slug, title, minutes, topic, icon, tone, detail]) => `
        <a class="panel" data-lab="${gym}/${slug}" href="/gyms/${gym}/${slug}">
          <span class="lab-top"><span class="studio-mark ${tone}">${studioIcon(icon)}</span><small>${topic}</small></span>
          <h3>${title}</h3><p>${detail}</p>
          <small class="lab-meta">${studioIcon("clock")}${minutes} min<span data-access></span></small></a>`).join("")}</div>
    </section>`;
  }
  async function checkLabs(root) {
    try {
      const response = await fetch("/api/guest/courses/search", {credentials: "omit"});
      if (!response.ok) return;
      const steps = new Map((await response.json()).courses.flatMap(c => c.steps.map(s => [c.id + "/" + s.slug, s])));
      for (const card of root.querySelectorAll("[data-lab]")) {
        const found = steps.get(card.dataset.lab);
        if (!found) card.remove();
        else card.querySelector("[data-access]").textContent = found.locked ? "Free account" : "Open to guests";
      }
      root.hidden = !root.querySelector("[data-lab]");
    } catch {} // The links still work without the labels.
  }

  function simulations() {
    const items = practiceItems();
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
    const key = state.guest ? prefix + "scratch" : guestTransfer.browserKey(state.me.user.uid) + "scratch";
    let saved;
    try { saved = localStorage.getItem(key); } catch {}
    const pad = mountScratchpad(view.querySelector(".study-scratch"), saved ?? "a = np.arange(12).reshape(3, 4)\na.T\na.T.strides", "Python scratchpad");
    const status = view.querySelector("#scratch-status");
    pad.editor.onDidChangeModelContent(() => {
      try {
        localStorage.setItem(key, pad.editor.getValue());
        status.textContent = "Draft saved in this browser";
      } catch { status.textContent = "Draft couldn’t be saved. Copy your code before leaving."; }
    });
  }

  // Guest code always runs in the isolated scratchpad worker, even in the full editor.
  function examples(step, editor, button, output, mark) {
    const box = button.parentElement;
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
      mark(Boolean(total && passed === total), data.report);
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
    const stop = () => finish("", true);
    window.addEventListener("pagehide", stop);
    return {run, stop};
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
      // Only carry known study routes. An imported plan URL may contain private text.
      const resume = /^#\/(?:papers|plans|tasks\/drill)(?:\/[\w-]+)*$/.test(here) && section !== "import";
      document.querySelector("#user .button").href = "/?signin=1" + (resume ? here : "");
      highlightNav(["gym","gyms","tasks"].includes(area) ? "gyms" : ["plans","papers"].includes(area) ? area : "home");
      if (area === "gyms" || area === "gym") return location.replace(publicLibrary.href(here));
      if (["tasks","arena"].includes(area) && section === "review") return await collaborationGym.render(parts);
      if (["tasks","arena"].includes(area) && section === "boxoffice") return await boxOffice.render(parts);
      if (area === "arena" || area === "challenge") return await agentBench.arena(section,id);
      if (area === "papers") return await paperPaths.render(parts);
      if (area === "tasks" && section === "engineering") return await engineeringGym.render(id, parts[3]);
      if (area === "tasks" && section === "benchmarks") return await agentBench.render(id);
      if (area === "tasks" && section === "lab") return visualLabs.render(id);
      if (area === "tasks") return section === "drill" ? renderDrill(id) : simulations();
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
  function start() {
    document.body.classList.add("signed-out","guest-mode");
    document.title = "Guest practice · GymHub";
    document.querySelector("#user").innerHTML = '<a href="#/" title="Guest progress stays in this browser"><span class="avatar letter" aria-hidden="true">G</span>Guest</a><a class="button" href="/?signin=1">Sign in</a>';
    window.addEventListener("hashchange",render);
    render();
  }
  return {start, problem, catalog, read, save, wipe, examples, scratch};
})();
