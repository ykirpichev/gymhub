"use strict";

// The public document supplies only published content. Reuse the board renderers
// without booting an account, fetching a learner's work, or polling a runner.
const publicLibrary = (() => {
  const {read, save} = guestPractice;
  const data = JSON.parse(document.getElementById("library-data")?.textContent || "{}");
  const [, area, id, slug] = location.pathname.split("/");
  const key = id + "/" + slug;
  const draftKey = lang => "draft:" + key + (lang === "python" ? "" : ":" + lang);
  const signin = () => document.querySelector("#user .button").href;
  function stored(name) {
    try { return JSON.parse(read(name)); } catch { return null; }
  }
  function write(name, value) {
    if (save(name, value)) return true;
    const note = document.querySelector("#q-storage") || document.querySelector("#guest-storage");
    if (note) {
      note.textContent = "Couldn’t save in this browser. Copy your work before leaving.";
      note.classList.add("error");
    }
    return false;
  }

  function hydrate(gym) {
    const exercises = {};
    for (const step of gym.problem_list) {
      const path = gym.id + "/" + step.slug;
      let progress = stored("progress:" + path);
      // Older guest lessons, browser runs and partial checklists use these keys.
      if (!progress?.langs && read("done:" + path)) {
        const lang = step.kind === "code" ? "python" : step.kind;
        progress = {langs:{[lang]:{first_solved:true, attempts:1}}};
      }
      if (step.kind === "checklist") {
        const checked = stored("checks:" + path);
        if (Array.isArray(checked)) {
          progress ||= {langs:{}};
          (progress.langs.checklist ||= {}).checked = checked;
        }
      }
      if (progress?.langs) exercises[step.slug] = progress;
    }
    gym.progress = {exercises};
  }

  async function course(gymId) {
    const gym = data.gyms.find(g => g.id === gymId);
    if (!gym) throw Object.assign(new Error("Course unavailable"), {status:404});
    return {gym, problems:gym.problem_list, progress:gym.progress, path:gym.path,
      tests_changed:{}, mastery:{}, medals:{}};
  }
  function detail() {
    const gym = data.gyms.find(g => g.id === id);
    const progress = gym.progress.exercises[slug] ||= {langs:{}};
    const problem = {...data.problem, last_answer:stored("answer:" + key)};
    return {gym, problem, progress, jobs:[], tests_changed:{}, mastery:{}, medals:{}, bests:{}};
  }
  function persist(progress) {
    write("progress:" + key, JSON.stringify(progress));
    forgetOutline(id);
  }
  function record(progress, lang, ok) {
    const entry = progress.langs[lang] ||= {};
    entry.last_attempt = new Date().toISOString();
    entry.attempts = (entry.attempts || 0) + 1;
    if (ok) entry.first_solved ||= entry.last_attempt;
    else if (lang === "checklist") delete entry.first_solved;
    write("done:" + key, entry.first_solved ? "1" : null);
    persist(progress);
  }
  function draftAnswer(problem, progress, response) {
    if (problem.kind === "checklist") {
      write("checks:" + key, JSON.stringify(response));
      (progress.langs.checklist ||= {}).checked = response;
      record(progress, "checklist", response.length === problem.items.length);
    } else write("answer:" + key, JSON.stringify(response));
  }
  async function check(problem, progress, response) {
    const kind = problem.kind;
    if (kind === "checklist") {
      if (!progress.langs.checklist) draftAnswer(problem, progress, response);
      const ok = response.length === problem.items.length;
      return {ok, feedback:ok ? "All done." : response.length + " of " + problem.items.length + " done."};
    }
    let result = {ok:true};
    if (kind !== "lesson") {
      const reply = await fetch("/api/guest/courses/" + key + "/check", {method:"POST", credentials:"omit",
        headers:{"Content-Type":"application/json", "X-Gymhub":"1"}, body:JSON.stringify({response})});
      result = await reply.json();
      if (!reply.ok) throw new Error(result.detail || "Couldn’t check this answer.");
    }
    record(progress, kind, result.ok);
    return result;
  }
  function hint(progress, count) {
    progress.hints_seen = count;
    persist(progress);
  }
  function gate(feature) {
    return `<span><a class="button" href="${esc(signin())}">Sign in</a> to ${esc(feature)}. Your guest work stays in this browser.</span>`;
  }
  // The next open activity in course order. Without one, the rest of the course needs an account.
  function passed(week) {
    const steps = data.gyms.find(g => g.id === id).problem_list;
    const next = steps.slice(steps.findIndex(s => s.slug === slug) + 1).find(s => !s.locked);
    return `<span><b>Every example passes.</b> <a href="${esc(signin())}">Sign in</a> to run the hidden tests${week ? " and unlock a new problem in seven days" : ""}.</span>
      ${next ? `<a class="button primary" href="/gyms/${esc(id)}/${esc(next.slug)}" title="${esc(next.title)}">Next: ${esc(next.title)} →</a>`
        : `<a class="button primary" href="${esc(signin())}">Sign in to continue the course →</a>`}`;
  }
  function href(hash) {
    const [, section, gym, step, part] = hash.split("/");
    if (!section) return "/guest";
    if (section === "gyms") return gym === "gpu-design" ? "/gyms?view=gpu-design" : "/gyms";
    if (section === "skills") return "/gyms?view=skills";
    if (section === "prep" && step && step !== "day" && part) return href(`#/gym/${step}/${part}`);
    if (section === "ml100" && gym === "lesson") return href(`#/gym/${step}/${part}`);
    if (section === "ml100" && step && gym !== "module" && data.gyms?.some(g => g.id === gym))
      return href(`#/gym/${gym}/${step}`);
    if (section === "prep" || (section === "ml100" && (!gym || ["check","review","module","results"].includes(gym))))
      return "/gyms?view=" + hash.slice(2);
    if (section === "gym" && /^[\w-]+$/.test(gym || "")) {
      if (step === "study") return "/study/" + gym + (part ? "#" + part : "");
      return "/gyms/" + flashCourse.runtime(gym, step) + (step ? "/" + step : "");
    }
    if (section === "papers" && !step && (!gym || gym === data.paper?.id || data.papers?.some(p => p.id === gym)))
      return "/papers" + (gym ? "/" + gym : "");
    if (["plans","tasks","arena","papers","challenge"].includes(section)) return "/guest" + hash;
    return "/?signin=1" + hash;
  }
  function links(root) {
    for (const a of root.querySelectorAll("a[href]")) {
      const raw = a.getAttribute("href");
      if (raw.startsWith("#/") || raw.startsWith("/#/") || raw.startsWith("/guest#/papers/"))
        a.href = href(a.hash);
    }
  }
  async function start() {
    if (!data.gyms && !data.paper && !data.papers) return;
    if (!window.marked || !window.DOMPurify) return;
    state.selectionScope = {};
    state.practicePaths = [];
    const fallback = [...view.childNodes];
    const title = document.title;
    document.body.classList.remove("public-library", "signed-out");
    document.querySelector("#user").insertAdjacentHTML("afterbegin",
      '<a href="/guest" title="Guest progress stays in this browser"><span class="avatar letter" aria-hidden="true">G</span>Guest</a>');
    document.querySelector(".footer-note").insertAdjacentHTML("beforebegin",
      '<p><span id="guest-storage" role="status">Guest progress and drafts stay in this browser.</span> <button id="guest-clear">Clear guest data</button></p>');
    document.querySelector("#guest-clear").onclick = guestPractice.wipe;
    highlightNav(area);
    try {
      if (area === "papers") {
        await paperPaths.render(["papers", id]);
        if (id && !view.querySelector(".paper-step")) {
          const details = document.createElement("details");
          details.className = "studio panel";
          details.innerHTML = "<summary>Read all steps</summary>";
          details.append(...fallback);
          view.append(details);
        }
      } else {
        data.gyms.forEach(hydrate);
        if (!id) {
          const parts = (new URLSearchParams(location.search).get("view") || "").split("/");
          if (parts[0] === "gpu-design") await (await import("./gpu-design.js")).render();
          else if (parts[0] === "skills") await renderSkills();
          else if (parts[0] === "prep") await interviewPrep.render(parts);
          else if (parts[0] === "ml100" && (!parts[1] || ["check","review","module","results"].includes(parts[1])))
            await ml100.render(parts.slice(0, 3));
          else await renderGyms();
        } else if (!slug) await renderGym(id);
        else {
          write("last", key);
          write("resume", JSON.stringify({key, course:data.gyms.find(g => g.id === id).title, title:data.problem.title}));
          await renderProblem(id, slug);
          const statement = view.querySelector(".q-statement, #tab-statement");
          if (statement && !statement.querySelector("h1")) {
            const heading = document.createElement("h1");
            heading.textContent = data.problem.title;
            statement.prepend(heading);
          }
          await mountCourseNav(flashCourse.canonical(id), slug);
        }
      }
      links(document);
      new MutationObserver(changes => {
        for (const node of new Set(changes.map(c => c.target))) links(node);
      }).observe(view, {childList:true, subtree:true});
      window.addEventListener("hashchange", () => {
        if (location.hash.startsWith("#/")) location.replace(href(location.hash));
      });
      window.addEventListener("pageshow", event => { if (event.persisted) location.reload(); });
    } catch (error) {
      console.error("Interactive course unavailable", error);
      document.body.classList.add("public-library");
      view.replaceChildren(...fallback);
    } finally { document.title = title; }
  }
  return {start, href, data, course, detail, hint, draftAnswer, check, gate, passed, record,
    code:lang => read(draftKey(lang)), saveCode:(lang, text) => write(draftKey(lang), text)};
})();
