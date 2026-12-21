"use strict";
// Gyms page (with search and tags), creating gyms, a gym's Manage panel (sharing, stats, versions), forks and join links.
// Uses helpers from app.js and home.js (api, esc, ago, view, state, setCrumbs, setRunnerPill, gymRow,
// runnerBanner, setupGymUploads). Loaded before app.js; only called after it has run.

const VISIBILITY_LABEL = {
  private: "Private: only you and your editors",
  shared: "Shared: people you name, or who use the join link",
  unlisted: "Unlisted: anyone on this board who has the join link",
  public: "Public: everyone on this board, listed in Explore",
};

function visibilityBadge(gym) {
  if (gym.preview) return '<span class="badge">Preview</span>';
  if (!gym.visibility || gym.visibility === "public") return "";
  return `<span class="badge vis-${esc(gym.visibility)}">${esc(gym.visibility)}</span>`;
}

function joinLink(gymId, code) {
  return `${location.origin}${location.pathname}#/join/${encodeURIComponent(gymId)}/${encodeURIComponent(code)}`;
}

// ---------- Gyms page ---------------------------------------------------------------------------

function uploadPanel() {
  return `<details class="panel fold" id="create-gym" ${state.createOpen ? "open" : ""}><summary><h3>Create or upload a gym</h3></summary>
      <p><a class="button-link primary-link" href="#/new-gym">Write a gym in the browser</a>
        <span class="muted small">Python exercises with your own tests: no files, no repo.</span></p>
      <h4>Or upload a file</h4>
      <p class="muted small">A whole gym fits in one <a href="/docs/gym-markdown" target="_blank" rel="noopener">Gym Markdown</a> file
        (<code>.gym.md</code>): lessons, every kind of question, and Python exercises with their tests, written in plain Markdown,
        by you or by an agent. Start one with <code>python -m gymhub.cli gym new my-gym.gym.md</code>.
        For C++, custom graders or data files, a gym is a folder with <code>gym.json</code> and <code>problems/</code>; pack it with
        <code>python -m gymhub.packages pack path/to/gym</code> and upload the .tar.gz. A machine checks every version first: every
        grader loads, every starter fails its tests and every reference solution passes them. New gyms start private; share them
        from the gym's Manage panel.</p>
      <form id="upload-form" class="admin-form">
        <label class="wide">Gym Markdown (.gym.md) or bundle (.tar.gz) <input name="bundle" type="file" accept=".md,.tar.gz,.tgz,application/gzip,text/markdown" required></label>
        <button class="primary">Upload and validate</button>
      </form>
      <div id="upload-result"></div>
      <div id="versions"><p class="muted small">Loading uploads…</p></div>
      <div id="tokens"></div>
    </details>`;
}

// Gyms written in the browser that are not live yet (never published, or every version failed its checks).
// Published ones are reached from their gym's Manage panel.
async function renderDrafts(host) {
  const { drafts } = await api("/api/my/drafts");
  const pending = drafts.filter((draft) => !draft.published);
  if (!pending.length || !host.isConnected) return;
  host.innerHTML = `<h3 class="section-title">Your drafts</h3><section class="panel gym-list">${pending
    .map((draft) => {
      const latest = draft.latest;
      const badge = latest
        ? `<span class="badge ${VERSION_BADGE[latest.status] || ""}">v${latest.version} ${esc(latest.status)}</span>`
        : `<span class="badge">not published</span>`;
      return `<p><a href="#/edit-gym/${encodeURIComponent(draft.id)}">${esc(draft.title || draft.id)}</a> ${badge}
        <span class="muted small">${esc(draft.id)} · saved ${ago(draft.updated_at)}</span></p>`;
    })
    .join("")}</section>`;
}

// The bundled courses predate editor-supplied tags. Keep those tags alongside
// the shared activity topics so a topic can surface both kinds of results.
function learnTopics(gym) {
  const bundled = {
    algo: ["Algorithms"], consensus: ["Distributed systems"],
    cuda: ["GPU systems"], triton: ["GPU systems"], gpu: ["GPU systems"],
    "distributed-gpu": ["GPU systems", "Distributed systems"],
    "gpu-interview": ["GPU systems", "Distributed systems"],
    "flash-attention": ["GPU systems", "Paper reading"], "flash-kernels": ["GPU systems"],
    llm: ["LLM serving"], "llm-fundamentals": ["LLM serving"],
    "pytorch-numpy": ["ML & data"], "ml-fundamentals": ["ML & data"],
    "ml-coding": ["ML & data"], "ml-system-design": ["ML & data"],
    slo: ["Reliability", "LLM serving"],
  };
  const topics = Object.hasOwn(bundled, gym.id) ? bundled[gym.id] : [];
  return [...topics, ...(gym.tags || [])];
}

function activityFormatMatches(item, type) {
  if (type === "papers") return Boolean(item.paper);
  if (type === "workspaces") return item.workspace;
  if (type === "simulations") return item.format.endsWith("simulation");
  return !type || type === item.format;
}

// Learn combines published courses, browser activities and authorized workspaces.
async function renderGyms() {
  const here = location.hash;
  const me = state.me;
  setCrumbs([]);
  const [data, repos] = state.guest ? [publicLibrary.data, {tasks:[]}] : await Promise.all([
    api("/api/home?view=learn").catch(() => null),
    practiceTasks().then(tasks => ({tasks})).catch(() => null),
  ]);
  if (here !== location.hash || me !== state.me) return;
  if (data && !state.guest) setRunnerPill(data.runners);
  const gyms = distributedCatalog(flashCourse.catalog(data?.gyms || []));
  const rows = repos?.tasks || [];
  if (me?.env_tasks) me.practiceRepos = rows;
  state.practicePaths = [];
  const paths = practicePaths(gyms, rows);
  const resume = practiceResume(paths, practicePosition());
  const readings = Object.values(paperPaths.papers).map(p => ({
    title: p.title, summary: p.blurb, paper: p.authors, topic: "Paper reading",
    format: "Paper path", href: "#/papers/" + encodeURIComponent(p.id),
  }));
  const items = [...practiceItems(rows), ...readings, ...flashCourse.paperReadings(gyms)];
  items.unshift({title:"Stop the retry storm", topic:"Reliability", format:"Incident simulation",
    href:"/static/try.html", minutes:2, summary:"Adjust the retry budget and watch response times recover after a slowdown."});
  const tags = new Map(gyms.map(gym => [gym, learnTopics(gym)]));
  const hooks = new Map(gyms.map(gym => [gym, courseStory(gym)?.hook]));
  const names = [...gyms.flatMap(g => tags.get(g)), ...items.map(i => i.topic)];
  const topics = [...new Map(names.map(t => [t.toLowerCase(), t])).values()].sort((a,b) => a.localeCompare(b));
  const formats = [...new Set(items.map(i => i.format))].sort();
  const filters = state.learnFilters ||= {};
  const options = values => values.map(value => `<option>${esc(value)}</option>`).join("");
  const ml = ml100.entry(gyms, {featured: true});
  const prep = interviewPrep.entry(gyms);
  view.innerHTML = `<div class="studio catalog">
    ${gyms.some(g => g.id === "chip-design") ? '<a href="#/gyms/gpu-design" class="gpu-path-link">From Transistors to Your Own GPU · Explore the program →</a>' : ""}
    <header class="studio-head"><h1>Learn</h1><a class="button plan-create" href="#/plans/new">${studioIcon("plus")}Create plan</a></header>
    <div class="catalog-search">
      <label>${studioIcon("search")}
        <input id="gym-search" type="search" placeholder="Search courses and activities" aria-label="Search courses, exercises, papers and activities"></label>
      <label>${studioIcon("filter")}
        <select aria-label="Format" id="task-format"><option value="">All formats</option>
          <option value="courses">Courses</option><option value="exercises">Exercises</option>
          <option value="papers">Papers</option>
          <option value="simulations">Simulations</option>
          ${rows.length ? '<option value="workspaces">All workspaces</option>' : ""}
          <optgroup label="Activity formats">${options(formats)}</optgroup></select>
        ${studioIcon("chevron")}</label>
      <label><select id="learn-topic" aria-label="Topic"><option value="">All topics</option>${options(topics)}</select>${studioIcon("chevron")}</label>
      <label><select id="gym-progress" aria-label="Course progress"><option value="">Course progress</option>
          <option value="started">In progress</option><option value="new">Not started</option><option value="done">Completed</option></select>
        ${studioIcon("chevron")}</label>
    </div>
    <nav class="practice-links learn-tracks" aria-label="Learning tracks">
      <a href="#/tasks/engineering">${studioIcon("code")} AI Engineering Gym</a>
      <a href="#/tasks/benchmarks">${studioIcon("bot")} Agent benchmarks</a>
      <a href="#/skills">Engineering skills</a>
      ${me?.env_tasks ? '<a href="#/scenarios" aria-label="Scenarios · Lead and review agent work">Scenarios</a>' : ""}
      ${paths.length ? '<button id="learn-paths">Guided practice ↓</button>' : ""}
      ${me?.env_tasks ? '<a href="#/teams">Teams and agents</a><a href="#/challenge">Weekly leaderboard</a>' : ""}
    </nav>
    ${!data || !repos ? `<p class="notice" role="status">${!data && !repos ? "Courses and workspaces" : !data ? "Courses" : "Workspaces"} couldn’t load. <button id="learn-retry">Retry</button></p>` : ""}
    ${resume ? `<section class="panel practice-intro"><h2>Continue where you left off</h2><p>${esc(resume.path.title)} · Step ${resume.number} of ${resume.path.steps.length}</p><a class="button primary practice-resume" href="${resume.step.href}">Continue · ${esc(resume.step.title.replace(/^Lesson: /, ""))} →</a></section>` : ""}
    <div id="learn-ml">${ml}</div>
    <div id="course-guide">${learningPathPanel(gyms)}</div>
    <div class="studio-head catalog-count"><h2 id="learn-heading">Library</h2><span id="gym-count" role="status"></span><button id="clear-search" hidden>Clear filters</button></div>
    <div id="gym-lists"></div>
    <div id="learn-prep">${prep}</div>
    <section id="task-library" aria-label="Activities">
      <h2 class="section-title">Activities</h2>
      <div id="task-results"></div><button id="show-tasks" hidden></button>
    </section>
    ${paths.length ? `<div id="guided-practice"><h2 class="section-title" tabindex="-1">Guided practice</h2>${practicePanel(paths, resume)}</div>` : ""}
    ${data && !state.guest ? runnerBanner(data.runners) : ""}
    <div id="my-drafts"></div>
    ${me?.can_run ? uploadPanel() : ""}
  </div>`;
  if (!state.guest) renderDrafts(document.getElementById("my-drafts")).catch(() => {});
  view.querySelector("#learn-retry")?.addEventListener("click", route);
  view.querySelector(".learning-path")?.addEventListener("toggle", event => (state.pathOpen = event.target.open));
  const search = view.querySelector("#gym-search");
  const topic = view.querySelector("#learn-topic");
  const format = view.querySelector("#task-format");
  const progress = view.querySelector("#gym-progress");
  const reset = view.querySelector("#clear-search");
  const results = view.querySelector("#task-results");
  const more = view.querySelector("#show-tasks");
  const guided = view.querySelector("#guided-practice");
  search.value = filters.query || "";
  for (const [select, value] of [[topic, filters.topic], [format, filters.format], [progress, filters.progress]]) {
    select.value = value || "";
    if (select.selectedIndex < 0) select.value = "";
  }

  const mine = gym => gym.source === "bundle" && (gym.role === "owner" || gym.role === "editor") && gym.owner_uid;
  function courseStatus(gym) {
    const started = pathProblems(gym).some(p => Object.keys(gym.progress?.exercises?.[p.slug]?.langs || {}).length);
    return !started ? "new" : upNext(gym) ? "started" : "done";
  }
  function showLists() {
    const query = search.value.trim().toLowerCase();
    const tag = topic.value.toLowerCase();
    const type = format.value;
    const courses = !type || type === "courses";
    progress.parentElement.hidden = !courses;
    if (!courses) progress.value = "";
    Object.assign(filters, {query:search.value, topic:topic.value, format:type, progress:progress.value});
    const filtered = Boolean(query || tag || type || progress.value);
    const words = query.split(/\s+/);
    const matches = (...values) => {
      const text = values.join(" ").toLowerCase();
      return words.every(word => text.includes(word));
    };
    const steps = [];
    const exercises = type === "exercises";
    const shown = !courses && !exercises ? [] : gyms.filter(gym => {
      const subjects = tags.get(gym);
      if (tag && !subjects.some(t => t.toLowerCase() === tag)) return false;
      if (progress.value && courseStatus(gym) !== progress.value) return false;
      if (exercises || (query && !type)) {
        for (const problem of exercises ? practiceProblems(gym) : gym.problem_list || []) {
          if (problem.sharedLab) continue;
          if (matches(problem.title, problem.slug, problem.track, problem.difficulty, exercises ? gym.title : "")) {
            steps.push({gym, problem});
          }
        }
      }
      return courses && matches(gym.id, gym.title, gym.description, hooks.get(gym), ...subjects);
    });
    const activities = progress.value ? [] : items.filter(item => {
      if (!activityFormatMatches(item, type) || (tag && tag !== item.topic.toLowerCase())) return false;
      const track = item.format === "Team simulation" ? "AI Engineering Gym" : item.format === "Agent benchmark" ? "Agent benchmarks" : "";
      return matches(item.title, item.topic, item.format, item.difficulty, item.summary, item.track, item.gym_title, item.slug, item.paper, track);
    });
    const list = group => group.length ? `<section class="catalog-grid">${group.map(gym => gymRow(gym, true, hooks.get(gym))).join("")}</section>` : "";
    const named = query ? shown.filter(gym => matches(gym.title, gym.id)) : [];
    const other = shown.filter(gym => !named.includes(gym));
    const started = !filtered ? other.filter(gym => courseStatus(gym) === "started") : [];
    const remaining = other.filter(gym => !started.includes(gym));
    const own = remaining.filter(mine);
    const rest = remaining.filter(gym => !mine(gym));
    const links = entries => entries.map(({gym, problem}) => `<a href="#/gym/${encodeURIComponent(gym.id)}/${encodeURIComponent(problem.slug)}">
      <span><b>${esc(problem.title)}</b><small>${esc(gym.title)}${problem.minutes ? " · " + esc(problem.minutes) + " min" : ""}${problem.locked ? " · Sign in" : ""}</small></span>
      <span>${isSolved(gym, problem.slug) ? "✓ " : ""}→</span></a>`).join("");
    const includePlan = courses && (!tag || tag === "ml & data") && !progress.value;
    const showML = ml && includePlan && matches("GymHub ML 100");
    const showPrep = prep && includePlan && matches("ML interview prep");
    view.querySelector("#learn-ml").hidden = !showML;
    view.querySelector("#learn-prep").hidden = !showPrep;
    view.querySelector("#course-guide").hidden = filtered;
    if (guided) guided.hidden = filtered;
    if (resume) view.querySelector(".practice-intro").hidden = filtered;
    reset.hidden = !filtered;
    const counts = [[shown.length, "course"], [steps.length, exercises ? "exercise" : "matching step"], [activities.length, "activity", "activities"]];
    view.querySelector("#gym-count").textContent = counts.filter(([n]) => n).map(([n, label, plural]) =>
      n + " " + (n === 1 ? label : plural || label + "s")).join(" · ");
    view.querySelector("#learn-heading").textContent = filtered ? "Results" : "Library";
    view.querySelector("#gym-lists").innerHTML = !shown.length && !steps.length && !activities.length && !showML && !showPrep
      ? '<p class="panel">No matches. Try another keyword or clear the filters.</p>'
      : list(named) +
        (steps.length ? `<section class="panel step-results" aria-label="Matching steps">${links(steps.slice(0, 5))}
        ${steps.length > 5 ? `<details><summary>Show ${steps.length - 5} more</summary>${links(steps.slice(5))}</details>` : ""}</section>` : "") +
        (started.length ? '<h3 class="section-title">Continue learning</h3>' + list(started) : "") +
        (own.length ? '<h3 class="section-title">Your courses</h3>' + list(own) : "") +
        (rest.length && (started.length || own.length) ? '<h3 class="section-title">More courses</h3>' : "") + list(rest);
    view.querySelector("#task-library").hidden = !activities.length;
    view.querySelector("#task-library h2").hidden = !shown.length && !steps.length && !showPrep;
    const limit = filters.limit || 9;
    results.innerHTML = activities.slice(0, limit).map(practiceCard).join("");
    more.hidden = activities.length <= limit;
    more.textContent = more.hidden ? "" : `Show more activities (${activities.length - limit})`;
  }
  function filter() {
    filters.limit = 9;
    showLists();
  }
  search.oninput = topic.onchange = format.onchange = progress.onchange = filter;
  more.onclick = () => {
    const first = results.children.length;
    filters.limit = first + 9;
    showLists();
    results.children[first]?.focus();
  };
  function clearFilters() {
    search.value = topic.value = progress.value = format.value = "";
    filter();
  }
  reset.onclick = () => { clearFilters(); search.focus(); };
  showLists();
  if (guided) {
    function showPaths() {
      clearFilters();
      guided.querySelector("h2").focus();
      guided.scrollIntoView();
    }
    view.querySelector("#learn-paths").onclick = showPaths;
    if (here === "#/gyms/paths") showPaths();
    if (resume) view.querySelector(".practice-resume").onclick = () => { state.practicePaths = [resume.path]; };
    guided.onclick = event => {
      const link = event.target.closest("a");
      if (link) state.practicePaths = paths.filter(path => path.steps.some(step => step.href === link.hash));
    };
  }
  if (state.me?.can_run) {
    const create = document.getElementById("create-gym");
    create.addEventListener("toggle", () => (state.createOpen = create.open));
    setupGymUploads();
    renderTokens(document.getElementById("tokens")).catch(() => {});
  }
}

// ---------- fork and join ---------------------------------------------------------------------

async function forkGym(gymId, title) {
  const id = prompt(`Fork "${title}" into a new private gym. Its id (lowercase letters, digits and -):`, `my-${gymId}`.slice(0, 40));
  if (!id) return;
  try {
    const reply = await api(`/api/gyms/${encodeURIComponent(gymId)}/fork`, { method: "POST", body: JSON.stringify({ id }) });
    alert(`Forked into ${reply.version.gym}. A machine is checking it; it appears under Your gyms once it passes.` + (reply.warning ? `\n\n${reply.warning}` : ""));
    location.hash = "#/gyms";
  } catch (error) {
    alert(error.message);
  }
}

async function renderJoin(gymId, code) {
  setCrumbs([]);
  try {
    await api(`/api/gyms/${encodeURIComponent(gymId)}/join`, { method: "POST", body: JSON.stringify({ code }) });
    location.hash = `#/gym/${encodeURIComponent(gymId)}`;
  } catch (error) {
    view.innerHTML = `<section class="panel"><h3>Cannot join</h3><p>${esc(error.message)}</p></section>`;
  }
}

// ---------- a gym's Manage panel (owner and editors) ------------------------------------------

function statsTable(stats) {
  if (!stats.learners) return `<p class="muted small">Nobody has practiced here yet.</p>`;
  const cell = (value, suffix = "") => (value == null ? `<span class="muted">-</span>` : `${value}${suffix}`);
  const rows = stats.problems
    .map(
      (row) => `<tr><td>${esc(row.title)}</td><td>${row.started}</td><td>${row.solved}</td>
        <td>${row.solve_rate == null ? cell(null) : `${Math.round(row.solve_rate * 100)}%`}</td>
        <td class="${row.stuck ? "stuck" : ""}">${row.stuck}</td><td>${cell(row.attempts_to_solve)}</td>
        <td>${cell(row.attempts_while_stuck)}</td><td>${cell(row.hints_per_learner)}</td><td>${row.answer_shown ?? 0}</td></tr>`
    )
    .join("");
  return `<p class="muted small">${stats.learners} ${stats.learners === 1 ? "person has" : "people have"} practiced here. Counts only, never names.</p>
    <table class="table"><thead><tr><th>exercise</th><th>started</th><th>solved</th><th>solve rate</th><th>stuck</th>
      <th title="Average submissions by those who solved it">tries to solve</th><th title="Average submissions by those still stuck">tries while stuck</th><th>hints</th><th title="Learners who asked to see the answer after a wrong try">answer shown</th></tr></thead>
      <tbody>${rows}</tbody></table>`;
}

function pendingNote(emails) {
  if (!emails?.length) return "";
  return `<p class="muted small">Not signed in yet: ${esc(emails.join(", "))}. They get access when they first sign in
    (they still need a board invite, or an email domain this board allows).</p>`;
}

async function renderManage(gym, host) {
  const settings = await api(`/api/gyms/${encodeURIComponent(gym.id)}/settings`);
  const owner = settings.role === "owner";
  const disabled = owner ? "" : "disabled";
  host.innerHTML = `<details class="panel manage" ${state.manageOpen === gym.id ? "open" : ""}><summary><h3>Manage this gym</h3>
      <span class="muted small">${esc(VISIBILITY_LABEL[settings.visibility].split(":")[0])} · you are its ${esc(settings.role)}</span></summary>
    <form id="gym-settings" class="admin-form">
      <fieldset class="visibility" ${disabled}><legend>Who can see it</legend>
        ${Object.entries(VISIBILITY_LABEL)
          .map(([value, label]) => `<label class="check"><input type="radio" name="visibility" value="${value}" ${settings.visibility === value ? "checked" : ""}> ${esc(label)}</label>`)
          .join("")}
      </fieldset>
      ${settings.hidden ? `<div class="notice">An admin of this board hid this gym after reports${settings.hidden.note ? `: ${esc(settings.hidden.note)}` : ""}.
        It stays private until an admin makes it public again; choose Public and save to ask for that.</div>` : ""}
      ${settings.visibility_requested === "public" ? `<p class="muted small">You asked to make it public: waiting for an admin of this board to approve.</p>`
        : settings.public_needs_review && settings.visibility !== "public" && !state.me?.user.is_admin ? `<p class="muted small">On this board an admin approves gyms before they become public.</p>` : ""}
      <label class="wide">Shared with (emails)
        <input name="learners" ${disabled} value="${esc([...settings.learners, ...(settings.pending_learners || [])].join(", "))}" placeholder="friend@example.com"></label>
      ${pendingNote(settings.pending_learners)}
      ${settings.uploaded ? `<label class="wide">Editors: may upload new versions and see stats
        <input name="editors" ${disabled} value="${esc([...settings.editors, ...(settings.pending_editors || [])].join(", "))}" placeholder="co-author@example.com"></label>
      ${pendingNote(settings.pending_editors)}
      <label class="check"><input type="checkbox" name="allow_fork" ${settings.allow_fork ? "checked" : ""} ${disabled}>
        Allow forks. Whoever forks gets a full copy, graders and hidden tests included.</label>` : ""}
      <label class="check"><input type="checkbox" name="tutor" ${settings.tutor ? "checked" : ""} ${disabled}>
        AI tutor for learners: explains failures, reviews code, gives extra hints${settings.tutor_available ? "" : " (not set up on this board yet)"}</label>
      <label class="check"><input type="checkbox" name="leaderboard" ${settings.leaderboard ? "checked" : ""} ${disabled}>
        Leaderboards: fastest bench per exercise and GPU. Only benchmarks run on trusted machines count (yours and the board's).</label>
      <label class="wide">Tags (comma separated, shown in Explore)
        <input name="tags" ${disabled} value="${esc(settings.tags.join(", "))}" placeholder="graphs, interview prep"></label>
      ${owner ? `<button class="primary">Save</button> <span id="settings-note" class="muted small"></span>` : `<p class="muted small">Only the owner changes these.</p>`}
    </form>
    ${owner && settings.share_code && settings.visibility !== "private" ? `<div class="share-link"><label class="wide">Join link
        <input readonly id="join-link" value="${esc(joinLink(gym.id, settings.share_code))}"></label>
      <button class="small-button" id="copy-join">Copy</button> <button class="small-button ghost" id="new-join">New link</button></div>` : ""}
    <h4>Progress</h4><div class="gym-progress"></div>
    ${settings.uploaded ? `<h4>Versions</h4>${settings.has_draft ? `<p><a class="button-link" href="#/edit-gym/${encodeURIComponent(gym.id)}">Edit in the browser</a></p>` : ""}<div id="gym-versions"></div>` : ""}
    ${gym.can_fork && state.me?.can_run ? `<p><button class="small-button" id="manage-fork">Fork into a new gym</button></p>` : ""}
    ${owner && settings.uploaded ? `<div id="github-host"></div>
      <h4>Ownership</h4>
      <p><button class="small-button" id="transfer-gym">Transfer to someone else</button>
        <button class="small-button danger" id="delete-gym">Delete this gym</button></p>` : ""}
  </details>`;
  const details = host.querySelector("details");
  const progress = details.querySelector(".gym-progress");
  async function loadStats() {
    if (!details.open || progress.dataset.loaded) return;
    progress.dataset.loaded = "1";
    progress.textContent = "Loading progress…";
    try {
      progress.innerHTML = statsTable(await api(`/api/gyms/${encodeURIComponent(gym.id)}/stats`));
    } catch (error) {
      delete progress.dataset.loaded;
      progress.textContent = "Could not load progress. Reopen this panel to retry.";
    }
  }
  details.addEventListener("toggle", () => {
    state.manageOpen = details.open ? gym.id : null;
    loadStats();
  });
  loadStats();
  document.getElementById("manage-fork")?.addEventListener("click", () => forkGym(gym.id, gym.title));
  if (settings.uploaded) {
    const { versions } = await api(`/api/gym-versions?gym=${encodeURIComponent(gym.id)}`);
    document.getElementById("gym-versions").innerHTML = versions
      .map((v) => `<p class="small">v${v.version} <span class="badge ${VERSION_BADGE[v.status] || ""}">${esc(v.status)}</span>${v.live ? ` <span class="badge good">live</span>` : ""}
        <span class="muted">${esc(v.created_by || "")} · ${ago(v.created_at)}</span>${(v.errors || []).length ? `<br><span class="error-text">${esc(v.errors[0])}</span>` : ""}</p>`)
      .join("");
  }
  if (owner && settings.uploaded) renderGitHub(gym.id, document.getElementById("github-host")).catch(() => {});
  if (!owner) return;
  const split = (value) => String(value || "").split(/[\s,]+/).filter(Boolean);
  document.getElementById("gym-settings").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.target);
    try {
      const saved = await api(`/api/gyms/${encodeURIComponent(gym.id)}/settings`, {
        method: "PUT",
        body: JSON.stringify({
          visibility: form.get("visibility"),
          learner_emails: split(form.get("learners")),
          editor_emails: split(form.get("editors")),
          allow_fork: form.get("allow_fork") === "on",
          tutor: form.get("tutor") === "on",
          leaderboard: form.get("leaderboard") === "on",
          tags: String(form.get("tags") || "").split(",").map((tag) => tag.trim()).filter(Boolean),
        }),
      });
      state.manageOpen = gym.id;
      await renderGym(gym.id); // the header shows the new visibility too
      if (saved.kept_learners) alert(`${saved.kept_learners} ${saved.kept_learners === 1 ? "person who was" : "people who were"} practicing here keep access.`);
    } catch (error) {
      document.getElementById("settings-note").textContent = error.message;
    }
  });
  document.getElementById("transfer-gym")?.addEventListener("click", async () => {
    const email = prompt("Email of the new owner (a member of this board). You stay on as an editor.");
    if (!email) return;
    try {
      await api(`/api/gyms/${encodeURIComponent(gym.id)}/transfer`, { method: "POST", body: JSON.stringify({ email }) });
      await renderGym(gym.id);
    } catch (error) {
      alert(error.message);
    }
  });
  document.getElementById("delete-gym")?.addEventListener("click", async () => {
    const typed = prompt(`Delete "${gym.title}" for everyone? Learners keep their progress, but nobody can open it again.\nType its id (${gym.id}) to confirm.`);
    if (typed === null) return;
    try {
      await api(`/api/gyms/${encodeURIComponent(gym.id)}`, { method: "DELETE", body: JSON.stringify({ confirm: typed }) });
      location.hash = "#/gyms";
    } catch (error) {
      alert(error.message);
    }
  });
  document.getElementById("copy-join")?.addEventListener("click", async () => {
    const input = document.getElementById("join-link");
    input.select();
    await navigator.clipboard?.writeText(input.value).catch(() => document.execCommand("copy"));
    document.getElementById("copy-join").textContent = "Copied";
  });
  document.getElementById("new-join")?.addEventListener("click", async () => {
    if (!confirm("Make a new join link? The current one stops working; people who already joined keep access.")) return;
    await api(`/api/gyms/${encodeURIComponent(gym.id)}/share-code`, { method: "POST" });
    state.manageOpen = gym.id;
    renderManage(gym, host);
  });
}
