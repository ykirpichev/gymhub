"use strict";
// Home, Gyms and Compute pages. Uses helpers from app.js (api, esc, ago, statusBadge, actionLabel,
// setRunnerPill, setCrumbs, view). Loaded before app.js; only called after it has run.

const DAY_MS = 86400000;

// progress.json timestamps are naive local times ("2026-11-20T10:31:02"); `new Date` reads them as local.
function localDate(text) {
  if (!text) return null;
  const date = new Date(text);
  return Number.isNaN(date.getTime()) ? null : date;
}

function dayKey(date) {
  return `${date.getFullYear()}-${date.getMonth() + 1}-${date.getDate()}`;
}

// The exercises that count toward "n of m solved": not warm-ups, not lessons (which are reading).
function practiceProblems(gym) {
  return pathProblems(gym).filter((problem) => problem.kind !== "lesson");
}

// Everything on a gym's path, lessons included: where "next" comes from.
function pathProblems(gym) {
  return (gym.problem_list || []).filter((problem) => !problem.warmup);
}

function isSolved(gym, slug) {
  const langs = gym.progress?.exercises?.[slug]?.langs || {};
  return Object.values(langs).some((entry) => entry.first_solved);
}

// Track badges (a track's boss solved), medals per benchmarked exercise, and a boss to try next.
function achievements(gyms, medalsByGym) {
  const result = { badges: 0, bossTracks: 0, counts: { gold: 0, silver: 0, bronze: 0 }, nextBoss: null };
  for (const gym of gyms) {
    const list = gym.problem_list || [];
    for (const track of gym.tracks || []) {
      const boss = track.boss && list.find((problem) => problem.slug === track.boss);
      if (!boss) continue;
      result.bossTracks++;
      if (isSolved(gym, boss.slug)) result.badges++;
      else if (!result.nextBoss && list.some((problem) => problem.track === track.name && problem.kind !== "lesson" && isSolved(gym, problem.slug)))
        result.nextBoss = { gym, problem: boss, track: track.name };
    }
    if (!gym.medals) continue;
    for (const problem of list) {
      if (problem.kind && problem.kind !== "code") continue;
      const medal = medalsByGym[gym.id]?.[problem.slug] || (isSolved(gym, problem.slug) ? "bronze" : "");
      if (medal) result.counts[medal]++;
    }
  }
  return result;
}

// One pass over every gym's progress: what was touched, solved and improved, and when.
function summarize(gyms) {
  const days = new Map();
  const bump = (date) => date && days.set(dayKey(date), (days.get(dayKey(date)) || 0) + 1);
  const recent = [];
  let solved = 0;
  let total = 0;
  let solvedThisWeek = 0;
  const bests = [];
  const weekAgo = Date.now() - 7 * DAY_MS;

  for (const gym of gyms) {
    let last = null;
    const titles = Object.fromEntries((gym.problem_list || []).map((problem) => [problem.slug, problem]));
    for (const problem of practiceProblems(gym)) {
      total++;
      if (isSolved(gym, problem.slug)) solved++;
    }
    for (const [slug, exercise] of Object.entries(gym.progress?.exercises || {})) {
      if (!titles[slug]) continue;
      let firstSolved = null;
      for (const [lang, entry] of Object.entries(exercise.langs || {})) {
        // Question and lesson grades use last_attempt, while runner jobs use last_run.
        const solvedAt = localDate(entry.first_solved);
        const lastRun = localDate(entry.last_run) || localDate(entry.last_attempt) || solvedAt;
        bump(lastRun);
        if (solvedAt && solvedAt.getTime() !== lastRun?.getTime()) bump(solvedAt);
        for (const sample of entry.history || []) {
          const at = localDate(sample.at);
          if (at && at.getTime() !== lastRun?.getTime()) bump(at);
        }
        if (solvedAt && (!firstSolved || solvedAt < firstSolved)) firstSolved = solvedAt;
        if (!titles[slug].warmup && lastRun && (!last || lastRun > last.at)) {
          last = { at: lastRun, gym, problem: titles[slug] };
        }
        const bestAt = localDate(entry.best_at);
        if (bestAt && entry.best_ms != null) {
          const before = (entry.history || []).filter((sample) => {
            const at = localDate(sample.at);
            return at && at < bestAt;
          });
          const previous = before.length ? Math.min(...before.map((sample) => sample.ms)) : null;
          bests.push({ at: bestAt, gym, problem: titles[slug], lang, ms: entry.best_ms, previous });
        }
      }
      if (firstSolved && firstSolved.getTime() >= weekAgo && !titles[slug].warmup && titles[slug].kind !== "lesson") solvedThisWeek++;
    }
    if (last) recent.push(last);
  }

  // Streak: consecutive days with activity, ending today (or yesterday, if nothing yet today).
  let streak = 0;
  const cursor = new Date();
  if (!days.has(dayKey(cursor))) cursor.setDate(cursor.getDate() - 1);
  while (days.has(dayKey(cursor))) {
    streak++;
    cursor.setDate(cursor.getDate() - 1);
  }
  bests.sort((a, b) => b.at - a.at);
  recent.sort((a, b) => b.at - a.at);
  return { days, recent, solved, total, solvedThisWeek, streak, bests: bests.slice(0, 4) };
}

// Members see how much of their running allowance they have used (admins have no limits).
function usageLine() {
  const me = state.me;
  if (!me?.usage || !me.can_run) return "";
  const minutes = Math.round(me.usage.seconds_today / 60);
  const parts = [];
  if (me.limits.minutes_per_day) parts.push(`${minutes} of ${me.limits.minutes_per_day} machine minutes today`);
  if (me.limits.jobs_per_hour) parts.push(`${me.usage.jobs_this_hour} of ${me.limits.jobs_per_hour} runs this hour`);
  return parts.length ? `<div class="usage-line">${esc(parts.join(" · "))}</div>` : "";
}

function upNext(gym) {
  return pathProblems(gym).find((problem) => !isSolved(gym, problem.slug)) || null;
}

function heatmap(days, weeks = 16) {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const start = new Date(today);
  start.setDate(start.getDate() - (weeks * 7 - 1));
  // Align columns to weeks starting on Monday.
  start.setDate(start.getDate() - ((start.getDay() + 6) % 7));
  let cells = "";
  for (let date = new Date(start); date <= today; date.setDate(date.getDate() + 1)) {
    const count = days.get(dayKey(date)) || 0;
    const level = count === 0 ? 0 : count < 2 ? 1 : count < 4 ? 2 : count < 7 ? 3 : 4;
    cells += `<span class="cell l${level}" title="${date.toDateString()}: ${count ? `${count} action${count > 1 ? "s" : ""}` : "no activity"}"></span>`;
  }
  return `<div class="heatmap">${cells}</div>`;
}

function levelChip(level) {
  return `<span class="level ${esc(level)}">${esc(level)}</span>`;
}

function runnerBanner(runners) {
  runners = (runners || []).filter((runner) => !isTaskHost(runner));
  if (runners.some((runner) => runner.online) || state.me?.can_run === false) return "";
  if (state.me?.cloud)
    return `<div class="notice info">${cloudGrades()} For other languages, <a href="#/compute">add a worker</a>.</div>`;
  if (!state.me?.pools && !(runners || []).length)
    return `<div class="notice">Add a worker to run your code: your runs are graded on your own computer. You can read and answer questions meanwhile.
      <a href="#/compute">Compute</a></div>`;
  return `<div class="notice">None of your ${state.me?.pools ? "machines" : "workers"} is online. You can still read and edit; runs wait until one connects.
    <a href="#/compute">Compute</a></div>`;
}

// The gyms as a learning path: steps in which every gym comes after the gyms it builds on (its
// "prerequisites", and any gym that names it as "next"). Gyms that no other gym links to are left out.
// A loop between gyms (two that each list the other) is broken, never followed forever.
function learningPath(gyms) {
  const byId = new Map(gyms.map((gym) => [gym.id, gym]));
  const before = new Map(gyms.map((gym) => [gym.id, new Set((gym.prerequisites || []).filter((id) => byId.has(id) && id !== gym.id))]));
  for (const gym of gyms) for (const id of gym.next || []) if (byId.has(id) && id !== gym.id) before.get(id).add(gym.id);
  const linked = new Set();
  for (const [id, ids] of before) if (ids.size) [id, ...ids].forEach((gymId) => linked.add(gymId));
  const step = new Map();
  const visiting = new Set();
  const depth = (id) => {
    if (step.has(id)) return step.get(id);
    if (visiting.has(id)) return 0;
    visiting.add(id);
    const value = Math.max(0, ...[...before.get(id)].map((other) => depth(other) + 1));
    visiting.delete(id);
    step.set(id, value);
    return value;
  };
  const steps = [];
  for (const gym of gyms) if (linked.has(gym.id)) (steps[depth(gym.id)] ||= []).push(gym);
  return steps.filter(Boolean);
}

function learningPathPanel(gyms) {
  const steps = learningPath(gyms);
  if (steps.length < 2) return "";
  const course = (gym) => {
    const practice = practiceProblems(gym);
    const solved = practice.filter((problem) => isSolved(gym, problem.slug)).length;
    const done = practice.length && solved === practice.length;
    return `<a class="path-gym${done ? " done" : ""}" href="#/gym/${esc(gym.id)}" title="${esc(gym.description || "")}">
      ${courseMark(gym)}<span><b>${esc(gym.title)}</b>
        <small>${done ? "✓ " : ""}${solved} / ${practice.length} solved${gym.requires?.gpu ? " · GPU" : ""}</small></span></a>`;
  };
  const open = state.pathOpen ?? window.matchMedia("(min-width: 900px)").matches;
  return `<details class="panel studio-fold learning-path" ${open ? "open" : ""}>
      <summary><h2>Learning path</h2><span>${steps.length} steps</span>${studioIcon("chevron")}</summary>
      <ol>${steps.map((gyms, index) => `<li><span class="path-step"><span class="visually-hidden">Step </span>${index + 1}</span>
        <div class="path-gyms">${gyms.map(course).join("")}</div></li>`).join("")}</ol>
    </details>`;
}

// One line per gym: name, progress, what is next. With `detail` (the Learn page) also the
// description and what it needs.
function gymRow(gym, detail = false, hook = "") {
  const practice = practiceProblems(gym);
  const solved = practice.filter((problem) => isSolved(gym, problem.slug)).length;
  const next = upNext(gym);
  const percent = practice.length ? Math.round((100 * solved) / practice.length) : 0;
  const meta = [
    `${practice.length} exercises`,
    ...(gym.langs || []).map((lang) => lang.label),
    gym.requires?.gpu ? "needs an NVIDIA GPU" : "",
    gym.forked_from ? `fork of ${gym.forked_from.gym}` : "",
  ].filter(Boolean);
  return `<a class="gym-row" href="#/gym/${esc(gym.id)}">
      ${courseMark(gym)}<div class="gym-row-main"><b>${esc(gym.title)}</b> ${visibilityBadge(gym)}
        ${detail ? `<p${hook ? ' class="course-hook"' : ""}>${esc(hook || gym.description)}</p><div class="muted small">${esc(meta.join(" · "))}</div>` : ""}</div>
      <div class="gym-row-progress" title="${solved} of ${practice.length} solved">
        <div class="bar"><span style="width:${percent}%"></span></div><span class="muted small">${solved} / ${practice.length}</span></div>
      <div class="gym-row-next small">${next ? `<span class="muted">Next:</span> ${esc(next.title)}` : `<span class="muted">All solved</span>`}</div>
    </a>`;
}

// ---------- Home ------------------------------------------------------------------------------

function homeCourses(recent) {
  const cards = [];
  for (const {gym, problem} of recent) {
    const resume = !isSolved(gym, problem.slug);
    const next = resume ? problem : upNext(gym);
    if (!next) continue;
    const steps = pathProblems(gym);
    const done = steps.filter(step => isSolved(gym, step.slug)).length;
    cards.push(`<a class="home-resume" href="${courseHref(gym.id, next.slug)}">
      <span class="course-name">${courseMark(gym)}<b>${esc(gym.title)}</b>${studioIcon("arrow")}</span>
      <span class="course-step"><span class="muted">${resume ? "Resume" : "Next"} ·</span> ${esc(next.title)}</span>
      <span class="studio-progress"><progress aria-label="Steps completed" value="${done}" max="${steps.length}"></progress>
        ${done} of ${steps.length} complete</span>
    </a>`);
  }
  if (!cards.length) return "";
  const grid = items => `<div class="home-course-grid">${items.join("")}</div>`;
  const more = cards.length - 4;
  return `<section class="home-courses" aria-labelledby="home-courses-title">
    <h2 class="section-title" id="home-courses-title">Courses in progress</h2>
    ${grid(cards.slice(0, 4))}
    ${more > 0 ? `<details><summary>${more} more ${more === 1 ? "course" : "courses"}</summary>${grid(cards.slice(4))}</details>` : ""}
  </section>`;
}

// Shown only when something is due; what comes up later is a line under the cards.
function reviewSection(reviews) {
  if (!reviews?.due?.length) return "";
  const days = (ts) => Math.max(0, Math.round((Date.now() / 1000 - ts) / 86400));
  const cards = reviews.due
    .map(
      (item) => `<a class="next-card review-card" href="#/review/${encodeURIComponent(item.gym)}/${encodeURIComponent(item.slug)}">
        <span class="muted small">${esc(item.gym_title)} · review ${item.stage + 1} of ${item.of}</span>
        <b>${esc(item.title)}</b>
        <span class="muted small">solved ${days(item.solved_at)} days ago · ${item.mastery_check ? "mastery check" : "independent check"}</span></a>`
    )
    .join("");
  const more = reviews.due_count > reviews.due.length ? ` and ${reviews.due_count - reviews.due.length} more` : "";
  const later = reviews.upcoming
    ? `<p class="muted small">${reviews.upcoming} more coming up${reviews.next_due_at ? `, the next ${new Date(reviews.next_due_at * 1000).toLocaleDateString()}` : ""}.</p>`
    : "";
  return `<h3 class="section-title">Review <span class="badge wait">${reviews.due_count} due</span></h3>
    <p class="muted small">Key problems return after 1, 7 and 30 days. Solving a new problem on the same concept when a review is due counts too.</p>
    <section class="next-grid">${cards}</section>${more ? `<p class="muted small">${more.trim()}.</p>` : ""}${later}`;
}

// The catalog is the authority for visibility and titles on this board. Don't offer a
// missing gym or expose workspace links to people without task access.
const PRACTICE_PATHS = [
  { title: "Stop a retry storm", skill: "Service reliability", goal: "Recover from a slowdown without flooding the service.",
    steps: ["slo/overload_lesson", "slo/retry_amplification", "slo/stop_retry_storm", "terminal/retry_storm", "teams/gateway_retry_storm"] },
  { title: "Find the slow requests", skill: "Tail latency", goal: "Measure the tail across a fleet and bring latency back under control.",
    steps: ["slo/tail_lesson", "slo/fanout_tail", "slo/latency_report", "terminal/fleet_latency_p99", "teams/inference_slo"] },
  { title: "Serve more LLM requests", skill: "LLM serving", goal: "Size the cache and keep long prompts from stalling other users.",
    steps: ["slo/serving_lesson", "slo/kv_cache_size", "slo/batch_scheduler", "terminal/kv_cache_planner", "terminal/batch_scheduler", "teams/prefix_cache_serving"] },
];

function practicePaths(gyms, tasks) {
  const slo = gyms.find(gym => gym.id === "slo");
  const available = new Map();
  // The retry exercise, repository and team task share a catalog title.
  const labels = {
    "slo/stop_retry_storm": "Write a client retry policy",
    "terminal/retry_storm": "Fix the inference client",
    "teams/gateway_retry_storm": "Recover the inference gateway",
  };
  for (const item of slo?.problem_list || []) {
    const kind = item.kind === "lesson" ? "Lesson" : item.kind === "code" ? "Code" : "Exercise";
    available.set("slo/" + item.slug, {title: item.title, kind, solved: isSolved(slo, item.slug)});
  }
  for (const item of tasks) {
    available.set(item.gym + "/" + item.slug, {title: item.title, kind: item.gym === "teams" ? "Team" : "Repository", solved: item.passed === true});
  }
  return PRACTICE_PATHS.map(path => ({...path, steps: path.steps.filter(key => available.has(key)).map(key => ({
    ...available.get(key), title: labels[key] || available.get(key).title, href: (key.startsWith("slo/") ? "#/gym/" : "#/task/") + key,
  }))})).filter(path => path.steps.length >= 2);
}

// Keep only a per-account position on this browser. Completion always comes from the board.
function practicePosition() {
  const uid = state.me?.user?.uid;
  if (!uid) return null;
  try {
    return JSON.parse(localStorage.getItem("gymhub:practice:" + uid));
  } catch { return null; }
}

function pathFor(paths, href) {
  return paths?.find(path => path.steps.some(step => step.href === href));
}

function practiceResume(paths, position) {
  const path = pathFor(paths, position?.href);
  if (!path) return null;
  const start = path.steps.findIndex(step => step.href === position.href);
  // Stay on unfinished work. After a pass, skip completed steps and return to any gaps.
  const step = [...path.steps.slice(start), ...path.steps.slice(0, start)].find(step => !step.solved);
  return step ? {path, step, number: path.steps.indexOf(step) + 1} : null;
}

function practiceMeter(path) {
  const done = path.steps.filter(step => step.solved).length;
  const total = path.steps.length;
  return `<div class="path-meter small">
    <progress aria-label="${esc(path.title)}" max="${total}" value="${done}"></progress>
    <span>${done === total ? "Complete" : `${done} of ${total} complete`}</span>
  </div>`;
}

function practicePanel(paths, resume) {
  if (!paths.length) return "";
  const cards = paths.map(path => `<article class="panel"><h3>${esc(path.title)}</h3>
    <p class="muted">${esc(path.goal)}</p>
    ${practiceMeter(path)}
    <ol>${path.steps.map(step => {
      const current = resume?.step === step;
      const status = step.solved ? (step.kind === "Lesson" ? "✓ Read" : "✓ Passed") : current ? "Continue here" : "";
      return `<li><a href="${step.href}"${current ? ' aria-current="step"' : ""}>
        <span class="step-meta small">${step.kind}${status ? `<b>${status}</b>` : ""}</span>
        ${esc(step.title.replace(/^Lesson: /, ""))}</a></li>`;
    }).join("")}</ol></article>`).join("");
  return `<section aria-label="Guided practice" class="practice-paths">${cards}</section>`;
}

// A reload on the bookmarked step needs fresh visibility checks before restoring the path.
async function restorePractice(hash) {
  if (pathFor(state.practicePaths, hash)) return;
  state.practicePaths = [];
  if (practicePosition()?.href !== hash) return;
  const [home, tasks] = await Promise.all([api("/api/home?view=practice"), practiceTasks(false)]).catch(() => []);
  if (home && location.hash === hash) state.practicePaths = practicePaths(home.gyms, tasks);
}

function practiceNext(hash) {
  const path = pathFor(state.practicePaths, hash);
  if (!path) return "";
  const index = path.steps.findIndex(step => step.href === hash);
  const next = path.steps[index + 1];
  const uid = state.me?.user?.uid;
  if (uid) {
    try { localStorage.setItem("gymhub:practice:" + uid, JSON.stringify({href: hash, at: Date.now()})); }
    catch {} // Private browsing may disable storage.
  }
  return `<div class="practice-next small"><a href="#/gyms/paths">${esc(path.title)}</a> · Step ${index + 1} of ${path.steps.length}
    ${next ? `<a href="${next.href}">Next in path · ${esc(next.title)} →</a>` : `<a href="#/gyms/paths">Choose another path →</a>`}</div>`;
}

async function practiceTasks(progress = true) {
  if (!state.me?.env_tasks) return [];
  const data = await api(progress ? "/api/env/tasks?progress=1" : "/api/env/tasks");
  return data.tasks || [];
}

function studioIcon(name) {
  const shapes = {
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2"/>',
    shield: '<path d="M12 2 4 5v6c0 5 4 9 8 11 4-2 8-6 8-11V5zM8 12l3 3 5-6"/>',
    logout: '<path d="M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h5m-1-9h12m-5-5 5 5-5 5"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M10 2h4l.6 2.4 2 .9 2.2-1.2 2.6 3.4-1.7 2 .3 2.5 2 1.4-1.2 4-2.6-.1-1.6 1.6.1 2.3-4.6 1-1-2.2-2.2-.7-2.1 1.3-3-3 1.2-2.2-.7-2.2L2 12V8l2.5-.6 1.4-1.8.1-2.2 3-.7Z"/>',
    bell: '<path d="M5 10a7 7 0 0 1 14 0c0 5 2 5 2 7H3c0-2 2-2 2-7m5 10a2.5 2.5 0 0 0 4 0"/>',
    lock: '<rect x="4" y="10" width="16" height="12" rx="3"/><path d="M7 10V7a5 5 0 0 1 10 0v3m-5 5v2"/>',
    download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>',
    trash: '<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/>',
    bot: '<rect x="3" y="6" width="18" height="14" rx="4"/><path d="M12 6V3H9m-1 9v2m8-2v2M1 12v3m22-3v3"/>',
    chat: '<path d="M5 17a3 3 0 0 1-2-3V6a3 3 0 0 1 3-3h12a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3h-7l-6 4zM8 8h8m-8 4h5"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18m-12 5 2 2 4-4"/>',
    arrow: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
    play: '<path d="M6 4v16l14-8z"/>',
    network: '<rect x="8" y="2" width="8" height="6" rx="1"/><path d="M12 8v4m-7 4v-4h14v4"/><rect x="2" y="16" width="6" height="5" rx="1"/><rect x="16" y="16" width="6" height="5" rx="1"/>',
    terminal: '<path d="m4 5 7 7-7 7m9 0h7"/>',
    search: '<circle cx="10.5" cy="10.5" r="7"/><path d="m16 16 5 5"/>',
    plus: '<path d="M5 12h14M12 5v14"/>',
    filter: '<path d="M3 7h4m4 0h10M3 17h10m4 0h4"/><circle cx="9" cy="7" r="2"/><circle cx="15" cy="17" r="2"/>',
    chevron: '<path d="m6 9 6 6 6-6"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    layers: '<path d="m2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5"/>',
    pulse: '<path d="M2 12h5l3-9 4 18 3-9h5"/>',
    trophy: '<path d="M7 3h10v6a5 5 0 0 1-10 0zM7 5H3v1q0 5 5 5m9-6h4v1q0 5-5 5M12 14v6m-5 1h10"/>',
    shuffle: '<path d="M3 6h2c6 0 8 12 14 12h2m-3-3 3 3-3 3M3 18h2c2 0 3-1 5-4m4-5q2-3 5-3h2m-3-3 3 3-3 3"/>',
    target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    code: '<path d="m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16"/>',
    chip: '<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3M9 9h6v6H9z"/>',
    nodes: '<circle cx="5" cy="6" r="3"/><circle cx="19" cy="12" r="3"/><circle cx="5" cy="18" r="3"/><path d="m8 7 8 4m-8 6 8-4M5 9v6"/>',
    file: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9zM14 3v6h6M8 13h8m-8 4h5"/>',
    external: '<path d="M13 4h7v7m0-7L10 14m0-9H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>',
    close: '<path d="m6 6 12 12M18 6 6 18"/>',
    pin: '<path d="M9 4h10m-9 0v7l-3 3v2h14v-2l-3-3V4m-4 12v6" transform="rotate(35 14 12) translate(-2)"/>',
    panelRight: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/><path d="m7 9 3 3-3 3"/>',
    list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.5M3 12h.5M3 18h.5"/>',
    book: '<path d="M12 6Q8 3 2 4v15q6-1 10 2 4-3 10-2V4Q16 3 12 6v15"/>',
  };
  return `<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${shapes[name]}</svg>`;
}

function courseMark(gym) {
  const [icon, tone] = gym.gpu || gym.requires?.gpu || ["gpu-interview","distributed-gpu","cuda","triton","flash-attention","chip-design","digital-design","computer-architecture","memory-systems"].includes(gym.id) ? ["chip","purple"]
    : gym.id === "slo" ? ["pulse","orange"] : /^(llm|ml-)/.test(gym.id) ? ["nodes","blue"]
    : gym.id === "pytorch-numpy" ? ["layers","orange"] : gym.langs?.length ? ["code","green"] : ["book","blue"];
  return `<span class="studio-mark ${tone}">${studioIcon(icon)}</span>`;
}

function planProgress(plan) {
  const total = plan.steps.length;
  return `<span class="studio-progress">
    <progress aria-label="Plan progress" value="${plan.done}" max="${total}"></progress>
    ${plan.done} of ${total} ${total === 1 ? "step" : "steps"} complete
  </span>`;
}

function planIntro({plan, step, day, resume}) {
  // Offer one optional check for the active step. Leave the saved plan intact.
  const topic = step?.key && studySkills.classify({catalogKey:step.key,slug:step.key.split("/")[1]});
  const last = topic && studySkills.read().findLast(x => x.topic === topic);
  const daily = studyPlans.reviewLink(plan,day);
  const reviewed = plan.recall?.closed && plan.recall.date === dayKey(new Date());
  const review = daily ? `<p class="plan-check-in">${daily}</p>` : !reviewed && last && (!last.ok || last.first === false)
    ? `<p class="plan-check-in">${last.ok ? "You corrected your last answer." : "You missed your last check."}
       <a href="#/plans/practice/${topic}">Try another ${esc(studySkills.topics[topic][0].toLowerCase())} example →</a></p>`
    : "";
  const session = plan.sessions[day];
  const complete = plan.done === plan.steps.length;
  const label = complete ? "Plan complete" : step ? `${plan.unit || "Day"} ${day + 1} of ${plan.sessions.length}` : "Plan paused";
  const message = complete ? "You finished every step. Revisit a session or choose a new goal."
    : !step ? "The remaining activities aren’t available. You can still review your notes."
    : session.goal || (session.title !== step.title ? session.title : "");
  const action = complete ? "Review plan" : !step ? "View plan" : resume ? "Resume step" : plan.done ? "Continue plan" : "Start plan";
  return `<section class="studio-feature studio-banner plan-focus">
    <div class="plan-context">
      ${step ? `<a href="${esc(plan.root)}">${esc(plan.title)}</a> · ` : ""}<span>${label}${step?.minutes ? " · " + esc(step.minutes) + " min" : ""}</span>
    </div>
    <h1>${esc(step?.title || plan.title)}</h1>
    ${message ? `<p>${esc(message)}</p>` : ""}
    <div class="studio-actions">
      <a class="button" href="${esc(step?.href || plan.root)}">${action} ${studioIcon("arrow")}</a>
      ${planProgress(plan)}
    </div>
    ${review}
  </section>`;
}

// Fixed examples so visitors can explore the tools without an account or model calls.
function learningPreview(visitor, heading = "h2") {
  const examples = [
    {
      name: "Personal study plans", icon: "calendar", title: "NumPy · 3-day plan",
      detail: "Tell an agent what you know, your goal and your time. It picks lessons and exercises for each day.",
      body: `<blockquote>“I know Python. Help me learn NumPy broadcasting in 15 minutes a day.”</blockquote>
        <ol>
          <li>Predict the shape of a sum</li>
          <li>Subtract the mean from each row</li>
          <li>Debug a broadcasting error</li>
        </ol>`,
    },
    {
      name: "Help in context", icon: "nodes", title: "NumPy · Broadcasting",
      detail: "Select a formula or a line of code and ask. The answer opens beside the page, and follow-ups remember the conversation.",
      body: `<blockquote>Two dimensions are compatible when they’re equal or <mark>one of them is 1</mark>.</blockquote>
        <strong>Why can I subtract a single column from a 3 × 4 array?</strong>
        <p><b>Tutor</b> With a <code>(3, 1)</code> column, NumPy reuses each row’s value across all four columns. You only need to store three values.</p>`,
    },
    {
      name: "AI Coach", icon: "chat", title: "center_rows.py",
      detail: "The coach sees the exercise, your current code and your last failed run, so you never paste them into a chat.",
      body: `<pre><span>def</span> <b>center_rows</b>(x):
    means = x.mean(axis=<em>1</em>)
    <span>return</span> x - means</pre>
        <div class="preview-error">Shape mismatch: (3, 4) and (3,)</div>
        <p><b>Coach</b> NumPy compares shapes from the right, so 4 and 3 clash. How could you keep the column dimension so the means have shape <code>(3, 1)</code>?</p>`,
    },
  ];
  return `<section class="learning-preview" aria-labelledby="preview-heading">
    <header><${heading} id="preview-heading">Learn faster with agents that know your context</${heading}>
      <a href="${visitor ? "/guest" : ""}#/plans/numpy">Try the NumPy lab ${studioIcon("arrow")}</a></header>
    <div class="preview-layout">
      <div class="preview-choices" role="group" aria-label="Choose an example">
        ${examples.map(({name, icon, detail}, i) => `
          <button type="button" aria-pressed="${i === 0}" aria-controls="example-${i}">
            ${studioIcon(icon)}<span><b>${name}</b><small>${detail}</small></span>${studioIcon("chevron")}
          </button>`).join("")}
      </div>
      <div class="preview-window" aria-live="polite">
        ${examples.map(({name, title, icon, detail, body}, i) => `
          <article id="example-${i}" aria-label="${name} example" ${i ? "hidden" : ""}>
            <div class="preview-summary">${detail}</div>
            <header>${studioIcon(icon)} ${title}<small>Example</small></header>
            ${body}
          </article>`).join("")}
      </div>
    </div>
    <small>${visitor ? '<button type="button" class="signin-inline" data-signin>Sign in</button> to use the AI features. Guest practice works without an account.' : state.me?.can_generate_plans && state.me.study_chat
      ? 'All three are included with your account. <a href="#/plans/new">Create a plan</a>, or open any lesson and select some text.'
      : "AI features depend on your account and course."} You can also <a href="${visitor ? "/guest" : ""}#/plans/export">give our planning prompt to your own agent</a>.</small>
  </section>`;
}

function computePreview(visitor) {
  return `<section class="compute-preview" aria-labelledby="compute-heading">
    <div class="studio-kicker">${studioIcon("chip")} GPU programming</div>
    <h2 id="compute-heading">Bring your own hardware</h2>
    <p>Connect your CPU or NVIDIA GPU with one Docker command. Measure memory bandwidth in a CUDA kernel or compare a Triton kernel with <code>torch.compile</code>.</p>
    <div class="compute-links">
      <a href="#/compute">${visitor ? "Sign in to connect a worker" : "Open Compute"} ${studioIcon("arrow")}</a>
      <a href="${visitor ? "/guest" : ""}#/papers/flash-attention/quick">Read FlashAttention, then write the kernel ${studioIcon("arrow")}</a>
    </div>
  </section>`;
}

// The public landing page and Home share the same local search.
function goalIntro(visitor = false, joining = false, focus = null, heading = "h1") {
  const prompt = joining ? "" : `<form class="goal-form">
        <label for="learning-goal">What do you want to learn?</label>
        <div class="goal-field">
          ${visitor ? "" : studioIcon("search")}
          <input type="search" id="learning-goal" required maxlength="3000" autocomplete="off" placeholder="Try “${visitor ? "FlashAttention" : "NumPy broadcasting"}”">
          <button class="button">Find practice ${studioIcon("arrow")}</button>
        </div>
      </form>
      <div class="goal-links">${visitor
        ? `<a href="/gyms">${studioIcon("layers")} Browse courses</a>
           <a class="guest-start" href="/guest">${studioIcon("code")} Fix a bug as a guest</a>`
        : `<a class="goal-plan" href="#/plans/new">${studioIcon("calendar")} ${state.me?.plan_agent || state.me?.can_generate_plans ? "Have an AI agent plan it" : "Plan it day by day"}</a>
           <a href="#/papers">${studioIcon("book")} Predict a paper’s result</a>
           <a href="#/gyms" aria-label="Browse courses">${studioIcon("layers")} Courses</a>`}</div>`;
  const intro = visitor
    ? `<section class="studio-feature welcome-intro">
       <div class="welcome-search">
         <${heading}>Understand a paper. <span>Then build its key idea.</span></${heading}>
         <p>${joining ? "Get a personal study plan" : 'Try the example or get a <a href="#/plans">personal study plan</a>'} for <span data-language="rust">Rust</span>, <span data-language="golang">Go</span> or <span data-language="rattle">Rattle</span>.</p>
         ${prompt}
       </div>
       ${joining ? "" : paperPaths.feature(true)}
     </section>`
    : focus
      ? `${planIntro(focus)}
         <details class="panel studio-fold other-goal"><summary><h2>Explore another goal</h2>${studioIcon("chevron")}</summary>${prompt}</details>`
      : `<section class="studio-feature studio-banner goal-banner">
          ${prompt}</section>`;
  return `<div class="goal-start">
    ${intro}
    <section class="goal-results" aria-live="polite" aria-label="Practice matches" hidden></section>
  </div>`;
}

// A course name can be the whole goal, or context for a more specific skill.
// Only the catalog available to this learner and built-in activities can appear.
function goalWords(text) {
  return text.toLowerCase().replace(/\bmachine learning\b/g, "ml").match(/[\p{L}\p{N}]+\+*/gu) || [];
}

function goalTerms(goal) {
  const filler = /^(a|an|and|at|be|better|can|do|for|from|get|help|how|i|im|in|is|it|learn|learning|like|me|my|of|on|or|practice|practicing|prepare|the|to|understand|want|what|with|work|would|write)$/;
  return [...new Set(goalWords(goal))].filter(word => !filler.test(word));
}

function goalHas(tokens, term) {
  return tokens.some(w => w === term || w + "s" === term || w === term + "s");
}

function goalMatches(goal, gyms, visitor, lab, discoveries = []) {
  const terms = goalTerms(goal).filter(word => !/^(about|complete|courses?|find|full|please|show|study|take|tutorials?)$/.test(word));
  const courses = [], drills = [];
  const reviewed = new Set(discoveries.filter(x => x.score >= 70).map(x => x.doc.id));
  const matches = [];
  if (!terms.length) return {courses, drills, matches};
  const covers = tokens => terms.every(term => goalHas(tokens, term));
  function add(title, detail, href, keywords = "", context = "", minutes, {offline = false, inCourse = false, requireDirect = false} = {}) {
    const primary = goalWords([title, keywords].join(" "));
    const secondary = goalWords(context);
    let hits = 0, direct = 0;
    for (const term of terms) {
      if (goalHas(primary, term)) direct++;
      else if (!goalHas(secondary, term)) continue;
      hits++;
    }
    // Only boost an approved course route if this learner can already open the step.
    if (reviewed.has(href.split("#/")[1])) hits = direct = terms.length + 1;
    if (hits && (!requireDirect || direct)) matches.push({title, detail, href, minutes, offline, hits, direct, inCourse});
  }
  const base = visitor ? "/guest" : "";
  add("FlashAttention paper", "Reading path · CPU and GPU exercises", base + "#/papers/flash-attention/quick",
      "flashattention flash attention paper papers arxiv read reading online softmax io aware", "gpu kernels transformers llm", paperPaths.quickMinutes);
  if (!visitor && gyms.some(g => g.id === "ml-coding")) {
    add("GymHub ML 100", "Guided curriculum · 10 modules", "#/ml100", "ml100 engineering engineer curriculum");
  }
  // Rank the guided lesson and its steps ahead of incidental mentions on ties.
  // A broad NumPy search already features the lab alongside the drills.
  if (lab && !covers(["numpy"])) {
    const root = base + "#/plans/numpy";
    const {guide, activities} = lab;
    add("NumPy lab · Broadcasting", `Guided lesson · ${guide.length} steps`, root,
      "broadcast guide guided lesson interactive", "plan tutorial vectorization", 15, {requireDirect:true});
    for (const [id, task] of Object.entries(activities)) {
      const index = guide.findIndex(([key]) => key === id);
      const step = index < 0 ? "" : `Step ${index+1}`;
      const keywords = [id, task.mode, task.mode === "Debug" && "debugging", task.keywords, step, guide[index]?.[1]]
        .filter(Boolean).join(" ");
      const detail = ["NumPy lab", step, task.mode].filter(Boolean).join(" · ");
      add(task.title, detail, root + "/" + id, keywords,
        "NumPy lab " + studySkills.topics[task.topic][0], task.minutes, {requireDirect:true});
    }
  }
  for (const gym of gyms) {
    const steps = gym.steps || pathProblems(gym);
    const name = goalTerms(gym.title || gym.id);
    const inCourse = covers([...name, ...goalWords(gym.id)]);
    if (steps.length && inCourse) {
      courses.push({gym, steps, exact: name.length === terms.length && covers(name)});
    }
    const context = [gym.id, gym.title, ...(gym.tags || [])].join(" ");
    const languages = (gym.langs || []).map(lang => lang.label).join(" ");
    for (const step of steps) {
      const code = (step.kind || "code") === "code";
      const offline = !visitor && code && (gym.gradable === false || state.me?.can_run === false);
      const kind = code ? "Coding exercise" : step.kind === "lesson" ? "Lesson" : "Exercise";
      const detail = [gym.title, inCourse && step.track, kind, step.locked && "Sign in"].filter(Boolean).join(" · ");
      const href = (visitor ? "/gyms/" : "#/gym/") + encodeURIComponent(gym.id) + "/" + encodeURIComponent(step.slug);
      add(step.title, detail, href,
        step.slug, [step.track, context, kind, code ? languages : ""].join(" "), step.minutes, {offline, inCourse});
    }
  }
  for (const [id, [title]] of Object.entries(studySkills.topics)) {
    const library = studySkills.library(id);
    const href = base + "#/plans/practice/" + id;
    if (covers(goalWords(library))) drills.push({title, href, library});
    else add(title, "Adaptive drill", href, id, library);
  }
  for (const item of practiceItems()) {
    if (item.format !== "Interactive lab") continue;
    if (item.href === "#/plans/numpy" && (lab || drills.length)) continue;
    add(item.title, item.format + " · " + item.topic, base + item.href, item.topic, item.format, item.minutes);
  }
  courses.sort((a,b) => Number(b.exact) - Number(a.exact));
  matches.sort((a,b) => b.hits - a.hits || Number(b.inCourse) - Number(a.inCourse) ||
    b.direct - a.direct || Number(a.offline) - Number(b.offline));
  // A broad course match alone shouldn't fill the list when we found the
  // requested skill, e.g. other NumPy drills for “NumPy broadcasting”.
  const results = matches.filter(item => item.hits === matches[0].hits &&
    (!courses.length || item.inCourse || item.direct));
  const papers = discoveries.filter(x => x.doc.format === "Paper");
  const paths = papers.map(({doc}) => ({title:doc.title, detail:"Paper · arXiv " + doc.arxiv,
    href:base + "#/" + doc.id, minutes:doc.minutes, paper:doc}));
  const preferPaper = papers.length && (papers[0].score >= 70 || !results.length ||
    /\b(papers?|arxiv|research)\b/i.test(goal));
  return {courses, drills, matches: preferPaper ? paths.concat(results) : results.concat(paths)};
}

function goalCourse({gym, steps}, visitor) {
  const root = (visitor ? "/gyms/" : "#/gym/") + encodeURIComponent(gym.id);
  const stepHref = step => root + "/" + encodeURIComponent(step.slug);
  const tracks = new Map();
  for (const step of steps) {
    if (!step.track) continue;
    if (!tracks.has(step.track)) tracks.set(step.track, []);
    tracks.get(step.track).push(step);
  }
  const count = (n, noun) => n + " " + noun + (n === 1 ? "" : "s");
  const lessons = steps.filter(step => step.kind === "lesson").length;
  const meta = [tracks.size && count(tracks.size, "topic"), lessons && count(lessons, "lesson"),
    steps.length > lessons && count(steps.length - lessons, "exercise")].filter(Boolean);
  const topics = [...tracks].map(([name, items], index) => `<a href="${esc(stepHref(items[0]))}">
    <span class="topic-number">${index + 1}</span><span><b>${esc(name)}</b><small>${count(items.length, "step")}</small></span></a>`);
  return `<article class="goal-course panel">
    <a class="goal-overview" href="${esc(root)}">
      ${courseMark(gym)}<span><b>${esc(gym.title)}</b><small>${meta.join(" · ")}</small></span>
      <span class="goal-open">${gym.preview ? "Preview course" : "View full course"} ${studioIcon("arrow")}</span>
    </a>
    ${topics.length ? `<div class="goal-topics">${topics.slice(0, 3).join("")}</div>` : ""}
    ${topics.length > 3 ? `<details><summary>${count(topics.length - 3, "more topic")}</summary>
      <div class="goal-topics">${topics.slice(3).join("")}</div></details>` : ""}
  </article>`;
}

function bindGoal(gyms) {
  const form = view.querySelector(".goal-form");
  if (!form) return; // An invitation or password reset takes priority.
  const visitor = !gyms;
  const choices = view.querySelectorAll(".preview-choices button");
  for (const choice of choices) {
    choice.onclick = () => {
      for (const button of choices) {
        button.setAttribute("aria-pressed", String(button === choice));
        document.getElementById(button.getAttribute("aria-controls")).hidden = button !== choice;
      }
    };
  }
  if (view.querySelector(".landing-hero")) {
    const dialog = view.querySelector(".signin-dialog");
    const heading = view.querySelector(".signin-card h2");
    if (dialog) {
      heading.id = "signin-title";
      const homeUrl = location.href;
      const homeTitle = heading.textContent;
      function dismiss() {
        if (location.hash === "#/plans" || location.hash === "#/compute") history.replaceState(null, "", homeUrl);
        heading.textContent = homeTitle;
        dialog.close();
      }
      dialog.querySelector(".signin-close").onclick = dismiss;
      dialog.oncancel = dismiss;
      dialog.onclick = event => { if (event.target === dialog) dismiss(); };
    }
    function openSignIn() {
      if (dialog) return dialog.showModal();
      heading.tabIndex = -1;
      heading.focus({preventScroll: true});
      heading.closest(".signin-card").scrollIntoView();
    }
    for (const button of document.querySelectorAll("[data-signin]")) {
      if (dialog) button.setAttribute("aria-haspopup", "dialog");
      else button.removeAttribute("aria-haspopup");
      button.onclick = openSignIn;
    }
    // Jump within the page without replacing a pending post-login route.
    for (const button of document.querySelectorAll(".landing-nav [data-section]")) {
      button.onclick = () => {
        const section = view.querySelector("." + button.dataset.section);
        const title = section.querySelector("h1, h2");
        title.tabIndex = -1;
        title.focus({preventScroll: true});
        section.scrollIntoView();
      };
    }
    // Keep the destination hash for the router, which starts after sign-in.
    for (const link of view.querySelectorAll('a[href="#/plans"], a[href="#/compute"]')) {
      const title = link.hash === "#/plans" ? "Sign in to open Plans" : "Sign in to open Compute";
      if (location.hash === link.hash) heading.textContent = title;
      link.onclick = event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        heading.textContent = title;
        openSignIn();
      };
    }
  }
  // Search all published activities, including those outside the scratchpad planner.
  let guestCatalog;
  async function guestCourses() {
    const response = await fetch("/api/guest/courses/search", {credentials: "omit"});
    if (response.ok) guestCatalog = (await response.json()).courses;
    return guestCatalog;
  }
  research.warm();
  const input = form.querySelector("input");
  const results = view.querySelector(".goal-results");
  input.oninput = () => {
    input.setCustomValidity("");
    results.hidden = true;
  };
  form.onsubmit = async event => {
    event.preventDefault();
    const goal = input.value.trim();
    if (!goal) {
      input.setCustomValidity("Enter a skill or topic.");
      input.reportValidity();
      return;
    }
    results.hidden = false;
    results.textContent = "Finding practice…";
    const [catalog, lab, engine] = await Promise.all([
      visitor ? guestCatalog || guestCourses().catch(() => null) : gyms,
      import("./numpy-tasks.js").then(module => module.guide ? module : null).catch(() => null),
      Promise.race([research.load(), new Promise(resolve => setTimeout(resolve, 750))]),
    ]);
    if (!form.isConnected || goal !== input.value.trim() || results.hidden) return;
    const {courses, drills, matches} = goalMatches(goal, catalog || [], visitor, lab, research.search(engine, goal));
    const prep = !visitor && /\binterviews?\b/i.test(goal) && /\b(ml|machine learning)\b/i.test(goal) ? interviewPrep.entry(gyms) : "";
    const featured = courses.length || drills.length;
    results.innerHTML = `${courses.length ? `<div class="studio-head"><h2>${visitor ? "Guest courses" : courses.length === 1 ? "Course" : "Courses"}</h2></div>
      ${courses.map(course => goalCourse(course, visitor)).join("")}` : ""}
      ${drills.length ? `<h2>${esc(drills[0].library)} drills</h2><div class="goal-drills">
        ${drills[0].library === "NumPy" ? `<a class="primary" href="${visitor ? "/guest" : ""}#/plans/numpy">NumPy lab · Broadcasting${lab ? " · "+lab.guide.length+" steps" : ""} →</a>` : ""}
        ${drills.map(drill => `<a href="${esc(drill.href)}">${esc(drill.title)}</a>`).join("")}</div>` : ""}
      ${catalog ? "" : "<p>Courses couldn’t load. Search again to retry.</p>"}`;
    if (featured && !matches.length && !prep) {
      results.scrollIntoView({block: "nearest"});
      return;
    }
    results.insertAdjacentHTML("beforeend", `
      <div class="studio-head"><h2>${featured ? "Related practice" : visitor ? "Guest practice" : "Practice for your goal"}</h2>
      ${matches.some(item => item.minutes) ? `<select aria-label="Maximum session length" id="session-length">
        <option value="0">Any duration</option><option value="10">Up to 10 min</option>
        <option value="20">Up to 20 min</option><option value="45">Up to 45 min</option></select>` : ""}</div>
      <div data-research></div>
      <div class="goal-list"></div>
      <p class="small muted">Missing a topic? <a href="https://github.com/ykirpichev/gymhub/issues/new?template=learning.yml" target="_blank" rel="noopener noreferrer">Request material on GitHub ↗</a> · Public form. Your search stays here.</p>`);
    const limit = results.querySelector("select");
    const list = results.querySelector(".goal-list");
    const links = items => items.map(item => `<a href="${esc(item.href)}">
      <span><b>${esc(item.title)}</b><small>${esc([item.detail, item.minutes && item.minutes + " min", item.offline && "Grading unavailable"].filter(Boolean).join(" · "))}</small></span>
      ${studioIcon("arrow")}</a>`).join("");
    function show() {
      const minutes = Number(limit?.value || 0);
      const choices = matches.filter(item => !minutes || (item.minutes > 0 && item.minutes <= minutes));
      const plan = !minutes ? prep : "";
      const round = results.querySelector("[data-research]");
      round.replaceChildren();
      if (choices[0]?.paper?.prediction) {
        research.mount(round, engine, choices.filter(c => c.paper).map(c => c.paper), visitor, {explicit:true});
      }
      list.innerHTML = plan + links(choices.slice(0, 5)) + (choices.length > 5
        ? `<details class="goal-list"><summary>Show ${choices.length - 5} more</summary></details>` : "");
      const more = list.querySelector("details.goal-list");
      if (more) more.addEventListener("toggle", () => more.insertAdjacentHTML("beforeend", links(choices.slice(5))), {once:true});
      if (!plan && !choices.length) list.innerHTML = minutes
        ? "<p>No matches in that time. Try a longer session.</p>"
        : "<p>No matches yet. Try a specific topic like “broadcasting” or “attention”.</p>";
    }
    if (limit) limit.onchange = show;
    show();
    results.scrollIntoView({block: "nearest"});
  };
  for (const plan of view.querySelectorAll(".goal-plan")) plan.onclick = event => {
    if (!event.ctrlKey && !event.metaKey && !event.shiftKey) state.planGoal = input.value.trim() || (state.guest ? undefined : "");
  };
}

// Calendar weeks follow the learner's local time. Only the chosen goal is saved,
// per account in this browser. Activity comes from the board's recorded progress.
function homeWeek(days) {
  const today = new Date();
  const monday = new Date(today);
  monday.setDate(today.getDate() - (today.getDay() + 6) % 7);
  let active = 0;
  const marks = ["M", "T", "W", "T", "F", "S", "S"].map((letter, i) => {
    const date = new Date(monday);
    date.setDate(monday.getDate() + i);
    const done = days.has(dayKey(date));
    if (done) active++;
    const label = date.toDateString() + (done ? ", practiced" : date > today ? "" : ", no activity");
    return `<span title="${label}" aria-label="${label}" ${i === (today.getDay() + 6) % 7 ? 'aria-current="date"' : ""}>
      ${letter}<b class="${done ? "done" : ""}" aria-hidden="true">${done ? "✓" : date.getDate()}</b></span>`;
  }).join("");
  view.querySelector(".week-marks").innerHTML = marks;
  const select = view.querySelector("#week-goal");
  const output = view.querySelector("#week-count");
  const key = state.me.user?.uid && "gymhub:weekly-goal:" + state.me.user.uid;
  try {
    const saved = key && localStorage.getItem(key);
    if (/^[1-7]$/.test(saved)) select.value = saved;
  } catch {}
  function describe() {
    const goal = Number(select.value);
    output.textContent = goal && active >= goal ? `${active} active day${active === 1 ? "" : "s"} · Goal met`
      : goal ? `${active} of ${goal} days active` : !days.size ? "Choose how many days to practice." : `${active} day${active === 1 ? "" : "s"} active`;
  }
  select.onchange = () => {
    describe();
    if (!key) return;
    try {
      if (select.value) localStorage.setItem(key, select.value);
      else localStorage.removeItem(key);
    } catch { output.textContent += " · Goal couldn’t be saved"; }
  };
  describe();
}

function homeStart(focus, heading = true) {
  // A chosen session or a due check comes first. The offer to choose one never pushes down the plan or the goal box.
  const today = '<section class="panel daily" data-today></section>';
  const top = dailyPractice.active() ? today : "";
  return `<header class="studio-head">
      ${focus ? '<span class="studio-title">Home</span><a class="my-plans" href="#/plans">My plans</a>' : heading ? '<h1>Home</h1>' : '<h2>Learn something specific</h2>'}
      <a class="button plan-create goal-plan" href="#/plans/new">${studioIcon("plus")}Create plan</a>
    </header>
    ${top}${goalIntro(false, false, focus)}${top ? "" : today}`;
}

async function renderHome() {
  const here = location.hash;
  setCrumbs([]);
  const [data, me] = await Promise.all([api("/api/home?view=home"), api("/api/me").catch(() => null)]);
  if (location.hash !== here) return;
  if (me) {
    state.me = me;
    renderUserMenu(me); // fresh usage numbers in the menu
  }
  setRunnerPill(data.runners);
  const gyms = flashCourse.catalog(data.gyms);
  const summary = summarize(gyms);
  const focus = studyPlans.homePlan(data.gyms);

  const bests = summary.bests.length
    ? `<h4>Recent personal bests</h4><ul class="bests">${summary.bests
        .map(
          (best) => `<li><a href="#/gym/${esc(best.gym.id)}/${esc(best.problem.slug)}">${esc(best.problem.title)}</a>
          <span class="muted small">${esc(best.lang)}</span>
          <span class="mono">${best.previous != null ? `${formatMs(best.previous)} → ` : ""}<b>${formatMs(best.ms)}</b></span>
          <span class="muted small">${ago(best.at.getTime() / 1000)}</span></li>`
        )
        .join("")}</ul>`
    : "";

  // Track badges and medals (gymhub/medals.py), and the next boss worth trying: one in a track already started.
  const wins = achievements(data.gyms, data.medals || {});
  const medalLine = ["gold", "silver", "bronze"].filter((medal) => wins.counts[medal])
    .map((medal) => `${MEDAL_ICON[medal]} ${wins.counts[medal]}`).join(" ");
  const winsLine = wins.bossTracks
    ? `<div class="wins small"><div>🏆 <strong>${wins.badges}</strong> of ${wins.bossTracks} track badges${medalLine ? ` <span class="muted">·</span> ${medalLine}` : ""}</div>${wins.nextBoss
        ? `<div>Ready for a boss? <a href="#/gym/${esc(wins.nextBoss.gym.id)}/${esc(wins.nextBoss.problem.slug)}">${esc(wins.nextBoss.problem.title)}</a> <span class="muted">· ${esc(wins.nextBoss.track)}</span></div>` : ""}</div>`
    : "";

  const firstVisit = !focus && !summary.days.size;
  const hasAgents = state.me.plan_agent || state.me.can_generate_plans || gyms.some(g => g.tutor || studyPlans.canAsk(g.id));
  const goals = Array.from({length: 7}, (_, i) => `<option value="${i + 1}">${i + 1} day${i ? "s" : ""} / week</option>`).join("");
  view.innerHTML = `<div class="studio goal-home">
    ${homeStart(focus)}
    ${flashJourney.home(data.reviews?.flash_week)}
    ${guestTransfer.summary()}
    ${homeCourses(summary.recent)}
    <div data-up-next></div>
    ${firstVisit && hasAgents ? learningPreview(false) : ""}
    ${firstVisit && state.me.can_run ? computePreview(false) : ""}
    ${!focus ? paperPaths.feature(false, data.reviews?.flash_week) : ""}
    ${!focus ? ml100.entry(gyms) : ""}
    ${reviewSection(data.reviews)}
    ${focus ? studyPlans.tools() : ""}
    <details class="panel studio-fold home-activity" ${state.homeActivityOpen ? "open" : ""}>
      <summary><h2>Activity and weekly goal</h2><span id="week-count" role="status"></span>${studioIcon("chevron")}</summary>
      <section class="stats-card">
        <div class="week-overview">
          <div class="studio-head"><h3>This week</h3><select id="week-goal" aria-label="Weekly practice goal"><option value="">Set goal</option>${goals}</select></div>
          <div class="week-marks"></div>
          ${summary.days.size ? `<div class="stat-row">
            <div><b>${summary.streak}</b><span>Day streak</span></div>
            <div><b>${summary.solvedThisWeek}</b><span>Solved in 7 days</span></div>
            <div><b>${summary.solved}</b><span>Total solved</span></div>
          </div>` : `<div class="week-start"><b>Start your streak</b><p>Finish a lesson, submit an answer or test your code to mark your first day.</p></div>`}
        </div>
        <div class="activity-history">
          <h3>Practice history</h3>
          ${heatmap(summary.days)}
          <div class="muted small">Last 16 weeks · ${summary.solved} of ${summary.total} exercises solved overall</div>
          <div class="muted small">Days reflect recorded course activity. Your goal is saved in this browser.</div>
          <a class="small" href="https://doi.org/10.1007/s10648-020-09572-8" target="_blank" rel="noopener noreferrer">Research on active recall and spaced repetition</a>
          ${winsLine}${bests}
        </div>
      </section>
    </details>
    ${!gyms.length ? '<p class="muted">No courses are published yet. You can still practice with drills and labs. <a href="#/compute">Set up a worker</a></p>' : ""}
  </div>`;
  dailyPractice.mount(view.querySelector("[data-today]"),focus,state.me.can_run ? data.reviews?.due : []);
  paperQueue.mount(view.querySelector("[data-up-next]"));
  bindGoal(gyms);
  homeWeek(summary.days);
  view.querySelector(".home-activity").addEventListener("toggle", event => (state.homeActivityOpen = event.target.open));
}

// Bench times: three significant figures (four on leaderboards, where close times are compared),
// in the unit that keeps them readable.
function formatMs(ms, digits = 3) {
  if (ms == null) return "";
  if (ms >= 1000) return `${(ms / 1000).toPrecision(digits)} s`;
  if (ms < 0.1) return `${(ms * 1000).toPrecision(digits)} µs`;
  return `${ms.toPrecision(digits)} ms`;
}

// ---------- Gyms ------------------------------------------------------------------------------

// ---------- Compute ---------------------------------------------------------------------------

// Two ways to add compute, side by side (docs/self-hosting.md, "Adding a worker" and "Grading on the
// compute pool"):
//   a worker   one computer that grades its owner's runs: "Add a worker", one `docker run` on it
//   the pool   machines that grade anyone's runs in sandboxed containers: a pool server, a bridge
//              (the dispatcher) that connects the board to it, and pool machines; set up in steps
// Both run as Docker containers, never from a checkout's Python. A gymhub runner that executes jobs
// itself from a checkout (the old installer or `python -m gymhub.runner`) is marked "old install".
const IMAGES = "ghcr.io/ykirpichev/gymhub";
const OLD_RUNNER_HINT = "Old install: this runner runs from a Python checkout on its machine, not in Docker. Remove it, then add the machine again as a worker (one docker run command).";

function isDispatcher(runner) {
  return Boolean(runner.capabilities?.pool?.dispatch_only || runner.capabilities?.dispatch_only);
}

function isBridge(runner) {
  return Boolean(isDispatcher(runner) || runner.capabilities?.pool);
}

// The Modal task host (deploy/modal/taskhost.py): browser workspaces and task grading in Modal sandboxes.
// It runs only when the board wakes it (no schedule), so its heartbeat is old most of the time: with a
// wake link it is "on demand", not offline.
function isTaskHost(runner) {
  return Boolean(runner.capabilities?.task_host || runner.capabilities?.remote_sessions);
}

function onDemand(runner) {
  return isTaskHost(runner) && Boolean(runner.capabilities?.on_demand || runner.capabilities?.wake_url);
}

const TASK_HOST_HINT = "Runs browser workspaces and grades tasks in Modal sandboxes. It sleeps until the board wakes it for a job (seconds), so it is never \"online\" in between.";

// A worker started from the worker image reports which one (deploy/worker/Dockerfile).
function inDocker(runner) {
  return Boolean(runner.capabilities?.image);
}

// `token`: the runner uses a worker token (a worker someone added), not the board's own store.
function runnerKind(runner, token = Boolean(runner.worker_id)) {
  if (isDispatcher(runner)) return ` <span class="badge" title="Connects the board to the pool: it sends every job to the pool and runs nothing itself">pool bridge</span>`;
  if (isBridge(runner)) return ` <span class="badge" title="A runner that also grades through the pool">pool bridge</span>`;
  if (isTaskHost(runner)) return ` <span class="badge" title="${esc(TASK_HOST_HINT)}">Modal task host</span>`;
  if (!token || !runner.capabilities || inDocker(runner)) return "";
  return ` <span class="badge wait" title="${esc(OLD_RUNNER_HINT)}">old install</span>`;
}

async function renderCompute() {
  setCrumbs([]);
  // Workers only unless the board turns the compute pool on (GYMHUB_POOLS=1, /api/me `pools`).
  const pools = Boolean(state.me?.pools);
  const [data, pool, mine] = await Promise.all([
    api("/api/overview"),
    pools ? api("/api/pool/machines").catch(() => ({ configured: false, machines: [] })) : { configured: false, disabled: true, machines: [] },
    api("/api/my/workers").catch(() => ({ workers: [] })),
  ]);
  setRunnerPill(data.runners);
  state.computeRunners = data.runners;
  state.computePool = pool;
  const jobs = data.jobs.length ? data.jobs.map(jobRow).join("") : `<tr><td colspan="6" class="muted">No submissions yet.</td></tr>`;
  view.innerHTML = `
    <h2 class="page-title">Compute</h2>
    ${computeSummary(data.runners, pool, mine.workers, pools, mine)}
    <section id="workers"></section>
    ${pools ? `<section id="pool"></section>` : ""}
    <section class="panel"><h3>Recent jobs</h3>
      <table class="table"><thead><tr><th>when</th><th>exercise</th><th>action</th><th>result</th><th>ran on</th><th>summary</th></tr></thead>
      <tbody>${jobs}</tbody></table></section>
    ${notificationsPanel()}
    <section id="worker-tokens"></section>`;
  setupNotificationsPanel();
  view.querySelectorAll("[data-goto]").forEach((button) =>
    button.addEventListener("click", () => {
      const target = document.getElementById(button.dataset.goto);
      const fold = target?.querySelector("details");
      if (fold) fold.open = true;
      target?.scrollIntoView({ behavior: "smooth", block: "start" });
    })
  );
  renderWorkers(null, mine);
  if (pools) renderPool(pool);
  if (state.me?.user.is_admin) renderWorkerTokens();
  // Keep the workers' state fresh while the page is open (not while a new worker's command is shown).
  const refresh = setInterval(async () => {
    if (document.hidden || document.querySelector("#workers .token-reveal")) return;
    const fresh = await api("/api/my/workers").catch(() => null);
    if (fresh && document.getElementById("workers")) {
      renderWorkers(null, fresh);
      const summary = document.querySelector(".compute-intro");
      if (summary && !pools) summary.outerHTML = computeSummary(state.computeRunners || [], pool, fresh.workers, pools, fresh);
    }
  }, 30000);
  state.disposers.push(() => clearInterval(refresh));
}

// What grades runs on this board now, and the two ways to add more: one card each.
function computeSummary(runners, pool, myWorkers, pools = true, mine = {}) {
  const graders = runners.filter((runner) => runner.online && !isBridge(runner) && !isTaskHost(runner));
  const gpus = graders.filter((runner) => runner.capabilities?.gpus?.length);
  const local = state.me?.auth === "dev" && graders.length === 1 && !myWorkers.length;
  const workerState = !graders.length
    ? `<span class="badge">none online</span>`
    : `<span class="badge good">${graders.length} online</span>${gpus.length ? "" : ` <span class="badge wait" title="Exercises that need a GPU wait until a worker with one is online">no GPU</span>`}`;
  const up = (pool.machines || []).filter((machine) => machine.online && !pool.stale);
  const bridgeUp = pool.bridge?.online && pool.bridge?.reaches_pool;
  const poolState = pool.hidden
    ? `<span class="badge" title="The pool grades only its owner's runs until they share it with you">${pool.configured ? "private" : "not set up"}</span>`
    : !pool.configured && !pool.bridge
    ? `<span class="badge">not set up</span>`
    : !pool.configured || (pool.source !== "board" && !bridgeUp)
    ? `<span class="badge bad">not connected</span>`
    : `<span class="badge ${up.length ? "good" : "wait"}">${up.length} machine${up.length === 1 ? "" : "s"} up</span>`;
  if (!pools) {
    // Workers only: one line on what grades this user's runs (their own workers, counted from
    // /api/my/workers, never someone else's), no choice to make.
    const own = myWorkers.filter((worker) => isWorkerRow(worker) && !isTaskHost(worker));  // the task host grades no exercise runs
    const up = own.filter((worker) => worker.online);
    const gpu = up.some((worker) => worker.capabilities?.gpus?.length);
    const count = `<span class="badge ${up.length ? "good" : ""}">${up.length} of ${own.length} online</span>${up.length && !gpu
      ? ` <span class="badge wait" title="Exercises that need a GPU wait until a worker with one is online">no GPU</span>` : ""}`;
    const line = mine.can_run === false
      ? `<b>You cannot run code on this board yet.</b> Its admin has not turned on running code for members. You can still read the lessons and answer questions.`
      : local
      ? `<b>This machine grades your runs</b> (${esc(graders[0].name)}, ${esc(gpuLabel(graders[0]) || "no GPU")}).`
      : !own.length && state.me?.cloud
      ? `<b>You can run code now.</b> ${cloudGrades()} Add a worker below to use your own computer or other languages.`
      : !own.length
      ? `<b>Add a worker to run your code.</b> Your runs are graded on your own computer: add it below and run one Docker command on it.`
      : !up.length
      ? `<b>None of your workers is online.</b> Your runs wait in the queue until one connects. ${count}`
      : `Your runs are graded on your own workers. ${count}`;
    return `<section class="panel compute-intro"><p class="small">${line}</p></section>`;
  }
  const lead = local
    ? `<b>This machine grades your runs</b> (${esc(graders[0].name)}, ${esc(gpuLabel(graders[0]) || "no GPU")}).`
    : !graders.length && !up.length
    ? `<b>No machine is grading right now.</b> Runs wait in the queue until a worker or a pool machine is online.`
    : "";
  return `<section class="panel compute-intro">
      ${lead ? `<p class="small">${lead}</p>` : ""}
      <div class="compute-choices">
        <div class="compute-choice"><h3>Workers ${workerState}</h3>
          <p class="muted small">One computer grades <b>your own</b> runs. Add it here and run one Docker command on it. Nothing else to set up.</p>
          <button class="small-button" data-goto="workers">Add a worker</button></div>
        <div class="compute-choice"><h3>Compute pool ${poolState}</h3>
          <p class="muted small">Several machines grade runs <b>for everyone</b> you share them with, in sandboxed containers with no network.
            Set up once, in four steps.</p>
          <button class="small-button" data-goto="pool">${pool.configured ? "Pool machines" : "Set up a pool"}</button></div>
      </div></section>`;
}

function poolGpus(machine) {
  return machine.gpus.length
    ? machine.gpus.map((gpu) => `${gpu.model}${gpu.memory_gb ? ` (${Math.round(gpu.memory_gb)} GB)` : ""}`).join(", ")
    : "CPU only";
}

function poolState(machine, stale, partial) {
  if (partial) return "up";
  if (stale) return `unknown (was ${machine.online ? (machine.running ? "running" : "idle") : "offline"})`;
  if (!machine.online) return machine.last_seen ? `offline since ${ago(machine.last_seen)}` : "never connected";
  if (machine.drain) return "draining (takes no new job)";
  if (machine.running) return `running ${machine.running} job${machine.running > 1 ? "s" : ""}`;
  return "idle";
}

// One line on how the board reaches the pool: the board itself, or the bridge runner (dispatcher).
function poolBridgeLine(pool) {
  const bridge = pool.bridge;
  const via = bridge
    ? ` through <b>${esc(bridge.name || "a runner")}</b>${bridge.dispatcher ? ", which sends every job to the pool and runs none itself" : ""}`
    : "";
  if (!bridge) return pool.source === "board" ? "" : "Board connected to pool: <b>no</b>. No runner connects this board to the pool.";
  if (!bridge.online) return `Board connected to pool: <b>no</b>. The runner that connects them, <b>${esc(bridge.name || "the pool bridge")}</b>, was last heard from ${ago(bridge.heartbeat_at)}. Jobs wait until it is back.`;
  if (!bridge.reaches_pool) return `Board connected to pool: <b>no</b>. ${esc(bridge.name || "The bridge runner")} is up but cannot reach the pool server.`;
  return `Board connected to pool: <b>yes</b>${via}. Last heartbeat ${ago(bridge.heartbeat_at)}.`;
}

// "Where would my next exercise run?", answered from the machines that are up.
function poolWhereLine(machines, stale) {
  if (stale) return "Where a job would run is not known until the pool bridge is back: the states below are from its last report.";
  const up = machines.filter((machine) => machine.online && !machine.drain);
  if (!up.length) return "No pool machine is up: new jobs wait until one connects.";
  const gpu = up.filter((machine) => machine.gpus.length).map((machine) => `${machine.name} (${machine.gpus[0].model})`);
  const cpu = up.map((machine) => machine.name);
  return `A GPU exercise can run on ${gpu.length ? `<b>${esc(gpu.join(", "))}</b>` : "<b>no machine</b> (none that is up has a GPU)"}.
    A CPU exercise can run on <b>${esc(cpu.join(", "))}</b>.`;
}

function poolIslandsLine(pool) {
  const groups = (pool.islands || []).map((island) => island.machines).filter((names) => names.length > 1);
  if (!groups.length) return "";
  return `Fast links (one LAN): ${groups.map((names) => esc(names.join(" ↔ "))).join("; ")}. Multi-machine jobs stay within one of these.`;
}

// Whose jobs the pool grades: the bridge's owner's only, until they share it (gymhub/board/workers.py
// may_run_for). Its owner gets a "Share the pool" form; everyone else sees whether their jobs go there.
function poolSharingLine(pool) {
  const grades = pool.bridge?.grades_for;
  if (!grades) return "";
  if (!grades.mine)
    return grades.yours
      ? `<p class="small">The pool grades your jobs: its owner shared it with ${grades.who === "everyone" ? "everyone on this board" : "you"}.</p>`
      : `<p class="small">The pool grades only its owner's jobs. Ask them to share it with you to run code here.</p>`;
  const who = grades.who === "everyone" ? "everyone on this board" : grades.emails?.length ? `you and ${grades.emails.join(", ")}` : "only you";
  return `<p class="small">Grades jobs for: <b>${esc(who)}</b>. <button class="small-button" id="share-pool-toggle">Share the pool…</button></p>
    <form class="admin-form share-form hidden" id="share-pool" data-worker="${esc(grades.worker)}">
      <label class="wide">Also grade the jobs of these people (emails of board members, comma separated)
        <input name="emails" value="${esc((grades.emails || []).join(", "))}" placeholder="friend@example.com"></label>
      <label class="check"><input type="checkbox" name="everyone" ${grades.who === "everyone" ? "checked" : ""}> Everyone on this board</label>
      <button class="primary">Save sharing</button> <span class="share-error signin-error"></span>
      <p class="muted small">Private by default: your pool machines grade only your own jobs. Shared jobs run in the pool's containers, with no network.</p>
    </form>`;
}

function bindPoolSharing(host) {
  const toggle = host.querySelector("#share-pool-toggle");
  const form = host.querySelector("#share-pool");
  if (!toggle || !form) return;
  toggle.addEventListener("click", () => form.classList.toggle("hidden"));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = new FormData(form);
    try {
      await api(`/api/my/workers/${encodeURIComponent(form.dataset.worker)}/sharing`, {
        method: "POST",
        body: JSON.stringify({ emails: String(values.get("emails") || "").split(/[\s,]+/).filter(Boolean), everyone: values.get("everyone") === "on" }),
      });
      renderCompute();
    } catch (error) {
      form.querySelector(".share-error").textContent = error.message;
    }
  });
}

// ---------- Workers: one computer, one command --------------------------------------------------

// The worker image per kind of machine (deploy/worker/Dockerfile, built by worker-images.yml). `needs` per
// host OS (docs/self-hosting.md, "Adding a worker"); a kind with no entry for an OS is not offered there.
const WORKER_KINDS = {
  gpu: {
    label: "NVIDIA GPU (RTX 20 series or newer, driver 580+)", tag: "cuda", flags: "--gpus all ",
    needs: {
      linux: "Docker, an NVIDIA driver 580 or newer (CUDA 13) and the NVIDIA Container Toolkit. x86 or ARM (DGX Spark)",
      windows: "Windows 10 or 11, an NVIDIA driver 580 or newer for Windows (CUDA 13), and Docker Desktop with the WSL 2 backend. Install no driver inside WSL",
    },
  },
  gpu12: {
    label: "Older NVIDIA GPU or driver (GTX 10 series, Titan V, driver 525–579)", tag: "cuda12", flags: "--gpus all ",
    needs: {
      linux: "Docker, an NVIDIA driver 525 or newer (CUDA 12) and the NVIDIA Container Toolkit. x86 only",
      windows: "Windows 10 or 11, an NVIDIA driver 528 or newer for Windows (CUDA 12), and Docker Desktop with the WSL 2 backend",
    },
  },
  jetson: { label: "Jetson (JetPack 6)", tag: "l4t-r36", flags: "--runtime nvidia ", needs: { linux: "Docker with the NVIDIA runtime (JetPack ships it)" } },
  cpu: { label: "No GPU", tag: "cpu", flags: "", needs: { linux: "Docker", windows: "Docker Desktop" } },
};
const WORKER_OSES = { linux: "Linux or macOS (terminal)", windows: "Windows (PowerShell)" };

function workerKinds(os) {
  return Object.entries(WORKER_KINDS).filter(([, spec]) => spec.needs[os]);
}

function workerCommand(api, code, kind, os = "linux") {
  const spec = WORKER_KINDS[kind] || WORKER_KINDS.gpu;
  const next = os === "windows" ? "`" : "\\"; // PowerShell continues a line with a backtick
  return `docker run -d --name gymhub-worker --restart unless-stopped ${spec.flags}${next}
  --cap-drop ALL --security-opt no-new-privileges --pids-limit 4096 ${next}
  -e GYMHUB_API=${api} -e GYMHUB_CODE=${code} ${next}
  -v gymhub-worker:/state ${IMAGES}/worker:${spec.tag}`;
}

function workerNeeds(kind, os) {
  const which = kind === "gpu" || kind === "gpu12"
    ? ` Not sure which GPU image? Run <code>nvidia-smi</code>: a driver of 580 or newer and an RTX 20 series card or newer take the first; anything older, the second.`
    : "";
  return `Needs ${esc(WORKER_KINDS[kind].needs[os])}. Nothing else: no checkout, no Python on the machine.${which}`;
}

// A worker row is one of the user's own tokens that is not a pool bridge.
function isWorkerRow(worker) {
  return !worker.dispatcher && !worker.pool && worker.kind !== "bridge";
}

// The board's cloud GPU (gymhub/gpufallback.py): grades GPU runs when none of your workers is online.
function cloudGpuNote(cloud) {
  if (!cloud?.available) return "";
  const admin = cloud.allowance_usd == null;
  const left = admin ? 0 : Math.max(0, cloud.allowance_usd - cloud.spent_usd);
  return `<div class="notice info"><span><b>Cloud GPU (Modal ${esc(cloud.gpu)})</b>: when none of your workers is online, GPU runs are
    graded on a ${esc(cloud.gpu)} in the cloud, about 15 s each.
    ${cloud.python ? "Published Python exercises can also run on a cloud CPU. Both use the same daily allowance." : ""}
    Choose a cloud grader from the <b>Run on</b> menu.
    ${admin ? `Today: $${Number(cloud.spent_usd).toFixed(2)} used; admins have no daily allowance (the board's daily Modal limit still applies).`
      : `Today: $${left.toFixed(2)} of your $${Number(cloud.allowance_usd).toFixed(2)} daily allowance left (about ${Math.floor(left / 0.003)} GPU tests).`}
    ${cloud.blocked ? `<br>${esc(cloud.blocked)}` : ""}</span></div>`;
}

async function renderWorkers(registration = null, data = null) {
  const host = document.getElementById("workers");
  if (!host) return;
  data = data || (await api("/api/my/workers"));
  const workers = data.workers.filter(isWorkerRow);
  // With the pool on, machines this user did not add but may use (shared with them, or the board's own runner).
  const mineIds = new Set(data.workers.map((worker) => worker.id));
  const others = state.me?.pools ? (state.computeRunners || []).filter((runner) => !mineIds.has(runner.worker_id) && !isBridge(runner)) : [];
  const rows = workers.map((worker) => machineCard(worker, { remove: true })).join("");
  const otherRows = others.map((runner) => machineCard({ ...runner, last_seen: runner.heartbeat_at, connected: true })).join("");
  const api_url = registration?.install_url || location.origin;
  const os = state.workerOs || (/Windows/.test(navigator.userAgent) ? "windows" : "linux");
  const kind = WORKER_KINDS[state.workerKind]?.needs[os] ? state.workerKind : "gpu";
  const kindChoice = (os, kind) => workerKinds(os)
    .map(([key, spec]) => `<label class="check"><input type="radio" name="worker-kind" value="${key}" ${key === kind ? "checked" : ""}> ${esc(spec.label)}</label>`)
    .join("");
  const reveal = registration
    ? `<div class="token-reveal">
        <p><b>Run this on ${esc(registration.name)}</b>, in a terminal. What does it run?</p>
        <div class="kind-choice" role="radiogroup" id="worker-os">${Object.entries(WORKER_OSES)
          .map(([key, label]) => `<label class="check"><input type="radio" name="worker-os" value="${key}" ${key === os ? "checked" : ""}> ${esc(label)}</label>`)
          .join("")}</div>
        <p>What kind of machine is it?</p>
        <div class="kind-choice" role="radiogroup" id="worker-kinds">${kindChoice(os, kind)}</div>
        <pre id="worker-command">${esc(workerCommand(api_url, registration.code, kind, os))}</pre>
        <p class="muted small" id="worker-needs">${workerNeeds(kind, os)}</p>
        <p class="muted small">The code works once and expires in <span id="reg-left">10:00</span>. The worker appears below when it connects.
          Its log: <code>docker logs -f gymhub-worker</code>.</p>
        <p class="muted small"><b>Replacing a worker on this machine?</b> First run <code>docker rm -f gymhub-worker; docker volume rm gymhub-worker</code>:
          the old volume keeps the old worker's token, which would be used instead of this code. Then remove the old worker below.</p>
        <button class="small-button" id="copy-install">Copy command</button> <button class="small-button ghost" id="cancel-install">Done</button></div>`
    : "";
  const add = data.can_add === false
    ? `<div class="notice"><span>Adding a worker is not available yet: this board is behind Google IAP, which only lets
        signed-in browsers through, and its worker-only service is not set up.
        ${state.me?.user.is_admin ? "Run <code>deploy/gcp.sh deploy</code> to create it, or switch the board to in-app sign-in (<code>AUTH_MODE=app</code>, see “Sign-in and inviting people” in docs/self-hosting.md)." : "Ask the board's admin to enable it."}</span></div>`
    : reveal ||
      `<form id="add-worker" class="admin-form"><label>Worker name <input name="name" required maxlength="40"
        pattern="[A-Za-z0-9._-]+" placeholder="e.g. home-4090"></label><button class="primary">Add a worker</button></form>`;
  host.innerHTML = `<section class="panel"><h3>Workers</h3>
      <p class="muted small">A worker is one of your computers that grades <b>${esc(data.runs || "only your jobs")}</b>. Give it a name, run the
        command on it, and it is ready. It runs in a Docker container: the runs it grades stay inside the container, not on the machine itself.
        Other people's code never runs on a worker${state.me?.pools ? "; to grade it, use a compute pool (below)" : ": each person adds their own"}.</p>
      ${add}
      ${cloudGpuNote(data.cloud_gpu)}
      <h4 class="subhead">Your workers</h4>
      <div class="machine-list" id="my-workers">${rows || `<p class="muted small">You have not added a worker.</p>`}</div>
      ${otherRows ? `<h4 class="subhead">Shared with you</h4><div class="machine-list">${otherRows}</div>` : ""}
      <details class="fold"><summary>Manage a worker</summary>
        <p class="muted small">On the worker's machine: <code>docker logs -f gymhub-worker</code> (its log), <code>docker stop gymhub-worker</code> /
          <code>docker start gymhub-worker</code> (pause it), and to update it, <code>docker pull ${IMAGES}/worker:&lt;tag&gt;</code>, then
          <code>docker rm -f gymhub-worker</code> and <code>docker run</code> again with the same volume (it keeps its registration; the code is not needed again).
          <b>Remove</b> here ends its token at once; then <code>docker rm -f gymhub-worker; docker volume rm gymhub-worker</code> on the machine.</p>
        <p class="muted small"><b>Replace or re-register it</b> (for example to point it at a new board address): on the machine,
          <code>docker rm -f gymhub-worker; docker volume rm gymhub-worker</code>, then <i>Add a worker</i> here and run the new command.
          Removing the volume matters: while it holds a token, a new code is ignored. Then <b>Remove</b> the old worker here.</p>
      </details>
    </section>`;
  const form = host.querySelector("#add-worker");
  if (form)
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const name = new FormData(form).get("name");
      try {
        const reply = await api("/api/my/workers/registration", { method: "POST", body: JSON.stringify({ name }) });
        renderWorkers({ ...reply, name, until: Date.now() + reply.expires_in * 1000 });
      } catch (error) {
        alert(error.message);
      }
    });
  // Picking an OS or a kind redraws the command; a kind the OS does not offer (Jetson on Windows) falls back to GPU.
  const redraw = () => {
    const os = host.querySelector('input[name="worker-os"]:checked')?.value || "linux";
    let kind = host.querySelector('input[name="worker-kind"]:checked')?.value || "gpu";
    if (!WORKER_KINDS[kind].needs[os]) kind = "gpu";
    state.workerOs = os;
    state.workerKind = kind;
    host.querySelector("#worker-kinds").innerHTML = kindChoice(os, kind);
    bindKinds();
    host.querySelector("#worker-command").textContent = workerCommand(api_url, registration.code, kind, os);
    host.querySelector("#worker-needs").innerHTML = workerNeeds(kind, os);
  };
  const bindKinds = () => host.querySelectorAll('input[name="worker-kind"]').forEach((radio) => radio.addEventListener("change", redraw));
  host.querySelectorAll('input[name="worker-os"]').forEach((radio) => radio.addEventListener("change", redraw));
  bindKinds();
  const copy = host.querySelector("#copy-install");
  if (copy)
    copy.addEventListener("click", async () => {
      await navigator.clipboard?.writeText(host.querySelector("#worker-command").textContent).catch(() => {});
      copy.textContent = "Copied";
    });
  host.querySelector("#cancel-install")?.addEventListener("click", () => {
    clearInterval(state.registrationTimer);
    renderWorkers();
  });
  if (registration) {
    clearInterval(state.registrationTimer);
    state.registrationTimer = setInterval(async () => {
      const left = Math.max(0, Math.round((registration.until - Date.now()) / 1000));
      const label = document.getElementById("reg-left");
      if (!label) return clearInterval(state.registrationTimer);
      label.textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
      const fresh = await api("/api/my/workers").catch(() => null);
      if (left === 0 || (fresh && fresh.workers.length > data.workers.length)) {
        clearInterval(state.registrationTimer);
        renderWorkers(null, fresh);
      }
    }, 3000);
  }
  host.querySelectorAll("[data-remove]").forEach((button) =>
    button.addEventListener("click", async () => {
      if (!confirm("Remove this worker? It stops grading at its next request.")) return;
      await api(`/api/my/workers/${encodeURIComponent(button.closest("[data-id]").dataset.id)}`, { method: "DELETE" });
      renderCompute();
    })
  );
}

// What a worker reports of its machine: "NVIDIA GB10 · sm 12.1 · CUDA 13.0 · 20 CPUs · 119 GB · g++, nvcc".
function machineSpec(machine) {
  const caps = machine.capabilities;
  if (!caps) return "";
  const parts = [gpuLabel(machine)];
  const gpu = (caps.gpus || [])[0];
  if (gpu?.compute_capability) parts.push(`sm ${gpu.compute_capability}`);
  if (caps.cuda) parts.push(`CUDA ${caps.cuda}`);
  if (caps.cpus) parts.push(`${caps.cpus} CPUs`);
  if (caps.memory_gb) parts.push(`${caps.memory_gb} GB`);
  if (caps.tools?.length) parts.push(caps.tools.filter((tool) => tool !== "docker" && tool !== "nvidia-ctk").join(", "));
  return parts.filter(Boolean).join(" · ");
}

function machineState(machine) {
  if (onDemand(machine)) return `<span class="badge good" title="${esc(TASK_HOST_HINT)}">on demand</span>`;
  if (machine.online) return machine.busy ? `<span class="badge good">grading</span>` : `<span class="badge good">online</span>`;
  if (!machine.connected) return `<span class="badge wait" title="Its code was made, but it has not connected yet. On its machine: docker logs gymhub-worker. Or remove it and add it again.">not connected yet</span>`;
  return `<span class="badge">offline</span>`;
}

// One machine as a card (a table squeezed six columns onto a phone): name and state, what it has,
// where it runs and when it was last heard from. `owner` (admins): whose it is. `remove`/`revoke`: a button.
function machineCard(machine, { remove = false, revoke = false, owner = false } = {}) {
  const spec = isTaskHost(machine) ? "Browser workspaces and task grading, each in its own Modal sandbox" : machineSpec(machine);
  const seen = onDemand(machine) && !machine.online ? (machine.last_seen ? `last woken ${ago(machine.last_seen)}` : "")
    : machine.online ? "seen just now" : machine.last_seen ? `last seen ${ago(machine.last_seen)}` : machine.created_at ? `added ${ago(machine.created_at)}` : "";
  const where = [machine.platform, owner && machine.owner_email, seen].filter(Boolean).map(esc).join(" · ");
  const button = remove
    ? `<button class="small-button ghost" data-remove>Remove</button>`
    : revoke
    ? `<button class="small-button ghost" data-revoke>Remove</button>`
    : "";
  return `<div class="machine" data-id="${esc(machine.id || machine.worker_id || "")}">
      <div class="machine-head"><span class="dot ${machine.online || onDemand(machine) ? "on" : "off"}"></span><b class="machine-name">${esc(machine.name || "unnamed")}</b>${runnerKind(machine, true)}
        ${machineState(machine)}<span class="machine-actions">${button}</span></div>
      ${spec ? `<div class="machine-spec small">${esc(spec)}</div>` : ""}
      ${machine.capabilities?.gpu_problem ? `<div class="small gpu-problem"><b>No GPU jobs here:</b> ${esc(machine.capabilities.gpu_problem)}</div>` : ""}
      <div class="muted small">${where}</div></div>`;
}

// ---------- Compute pool: set up in steps -----------------------------------------------------

// The pool bridge (dispatcher) runs as a container (deploy/pool/Dockerfile.dispatcher), never from a checkout's venv.
const DISPATCHER_IMAGE = `${IMAGES}/dispatcher:latest`;
const POOL_IMAGE = `${IMAGES}/pool:latest`;
// The pool CLI in a container, its login kept in the pool-cli volume (deploy/pool/entrypoint.sh).
const POOL_ALIAS = `alias pool='docker run --rm -it --network host -v pool-cli:/var/lib/pool ${POOL_IMAGE} pool'`;

function dispatcherCommand(api, token) {
  return `docker run -d --name gymhub-dispatcher --restart unless-stopped --network host \\
  -e GYMHUB_API=${api} -e GYMHUB_WORKER_TOKEN='${token}' \\
  -v gymhub-dispatcher:/state ${DISPATCHER_IMAGE}`;
}

function poolStep(number, title, status, body) {
  const mark = { done: ["good", "done"], down: ["bad", "needs attention"], todo: ["", "to do"], optional: ["", "optional"] }[status];
  return `<li class="pool-step ${status}"><div class="pool-step-head"><span class="step-number ${status}">${status === "done" ? "✓" : number}</span>
      <b>${title}</b> <span class="badge ${mark[0]}">${mark[1]}</span></div>
      <div class="pool-step-body">${body}</div></li>`;
}

function renderPool(pool, opts = {}) {
  const host = document.getElementById("pool");
  if (!host) return;
  // Private by default (gymhub/board/poolmachines.py): someone the pool does not grade for sees only that.
  if (pool.hidden) {
    host.innerHTML = `<section class="panel"><h3>Compute pool</h3>
        <p class="muted small">${pool.configured
          ? "This board has a compute pool, but it is private: it grades only its owner's runs. Ask its owner to share it with you (they pick who on this page)."
          : "This board has no compute pool. An admin of the board can set one up. For your own runs, add a worker above."}</p></section>`;
    return;
  }
  const admin = state.me?.user.is_admin;
  const bridge = pool.bridge;
  const up = pool.configured && !pool.stale ? pool.machines.filter((machine) => machine.online) : [];
  const serverDone = pool.configured;
  const bridgeStatus = bridge?.online && bridge?.reaches_pool ? "done" : bridge ? "down" : pool.source === "board" ? "todo" : "todo";
  const machinesStatus = up.length ? "done" : pool.configured && pool.machines.length ? "down" : "todo";
  const grades = bridge?.grades_for;
  const sharedStatus = grades && grades.who !== "owner" ? "done" : "optional";
  const lan = "&lt;LAN address&gt;";
  const adminOnly = `<p class="muted small">An admin of this board does this step.</p>`;

  const step1 = poolStep(1, "Start the pool server", serverDone ? "done" : bridge ? "down" : "todo", `
      <p class="muted small">The pool server keeps the list of machines and hands out jobs. Run it once, on an always-on Linux machine with
        Docker that your GPU machines can reach (a DGX Spark, a home server). Then sign in to it with the <code>pool</code> command, which also runs in Docker.</p>
      ${admin ? `<pre>docker run -d --name pool-server --restart unless-stopped -p 8765:8765 -v pool-data:/data \\
  ${POOL_IMAGE} server --public-url http://${lan}:8765
docker logs pool-server          # prints the first admin's one-time code
${POOL_ALIAS}
pool login http://${lan}:8765 --code &lt;code&gt; --name admin</pre>
      <p class="muted small">Keep the server on your LAN (or behind a VPN such as Tailscale). Details: docs/pool.md, "Docker".</p>` : adminOnly}`);

  const tokenReveal = opts.bridgeToken
    ? `<div class="token-reveal"><p><b>Bridge token for ${esc(opts.bridgeToken.name)}.</b> It is shown only now: run these on the pool server's machine before you leave this page.</p>
        <pre id="bridge-command">pool invite --role member       # prints a code for the bridge
docker run --rm -it --network host -v gymhub-dispatcher:/state ${DISPATCHER_IMAGE} \\
  pool login http://${lan}:8765 --code &lt;code&gt; --name dispatcher
${esc(dispatcherCommand(opts.bridgeToken.api_url || location.origin, opts.bridgeToken.token))}</pre>
        <p class="muted small">Check it with <code>docker logs gymhub-dispatcher</code>: it says what it still lacks until it is connected.</p>
        <button class="small-button" id="copy-bridge">Copy commands</button></div>`
    : "";
  const bridgeBody = bridge
    ? `<p class="small">${poolBridgeLine(pool) || "The board reaches the pool server itself."}</p>
       ${bridgeStatus === "down" ? `<p class="muted small">On its machine: <code>docker logs gymhub-dispatcher</code> says why
         (or <code>journalctl --user -u gymhub-runner -n 30</code> for an old install from a checkout).</p>` : ""}`
    : `<p class="muted small">The bridge connects this board to the pool server. It takes the board's runs and sends each one to the pool, and runs
        nothing itself, so it needs no GPU. Run it on the pool server's machine. It needs a pool member (a code from <code>pool invite</code>) and a
        bridge token from this board.</p>`;
  const step2 = poolStep(2, "Connect this board to the pool", bridgeStatus, `${bridgeBody}
      ${admin ? tokenReveal || `<form id="bridge-form" class="admin-form"><label>Bridge name <input name="name" required maxlength="60" value="${bridge ? "" : "pool-bridge"}" placeholder="e.g. pool-bridge"></label>
        <button class="${bridge ? "small-button" : "primary"}">${bridge ? "New bridge token" : "Create bridge token"}</button></form>` : bridge ? "" : adminOnly}`);

  const machineReveal = opts.code
    ? `<div class="token-reveal"><p><b>Run this on the machine</b> (Linux, in a terminal):</p>
        <pre>${esc(opts.code.install)}</pre>
        ${opts.code.sha256 ? `<p class="muted small">SHA-256 of the agent package the installer fetches: <span class="mono">${esc(opts.code.sha256)}</span></p>` : ""}
        <p class="muted small">The code works once${opts.code.expires_at ? `, until ${esc(new Date(opts.code.expires_at * 1000).toLocaleString())}` : ""}.
          The machine appears below when its agent connects.</p>
        <button class="small-button" id="copy-pool-install">Copy command</button></div>`
    : "";
  const addMachine = pool.can_add
    ? machineReveal || `<form id="add-pool-machine" class="admin-form"><label>Machine name <input name="name" maxlength="40"
        pattern="[A-Za-z0-9._-]*" placeholder="e.g. home-4090 (optional)"></label><button class="primary">Add a pool machine</button></form>`
    : admin
    ? `<pre>pool machine add --name &lt;name&gt;      # prints the install command to run on that machine</pre>`
    : adminOnly;
  const step3 = poolStep(3, "Add the machines that grade", machinesStatus, `
      <p class="muted small">Each GPU machine (the pool server's own too) runs the pool agent, in a container. The install command sets up Docker
        and the NVIDIA Container Toolkit when they are missing, then starts the agent. Runs are graded in throwaway containers with no network and a
        read-only file system.</p>
      ${addMachine}`);

  const step4 = poolStep(4, "Share the pool", sharedStatus, `
      <p class="muted small">Private by default: the pool grades only its owner's runs. Share it to grade other people's runs too; their code runs only
        in the pool's sandboxed containers.</p>
      ${poolSharingLine(pool) || (admin ? `<p class="muted small">Once the bridge is connected, its owner shares it here.</p>` : "")}`);

  const machineRows = (pool.machines || [])
    .map(
      (machine) => `<tr title="${esc(Object.entries(machine.labels || {}).map(([key, value]) => `${key}=${value}`).join(" "))}">
        <td><span class="dot ${machine.online && !pool.stale ? "on" : "off"}"></span>${esc(machine.name)}${machine.owner ? ` <span class="muted small">${esc(machine.owner)}</span>` : ""}</td>
        <td>${esc(poolGpus(machine))}</td><td class="muted small">${esc(machine.platform || machine.arch || "")}</td>
        <td>${esc(poolState(machine, pool.stale, pool.partial))}</td><td class="small">${esc((machine.gyms || []).join(", "))}</td>
        <td class="muted">${machine.last_seen ? ago(machine.last_seen) : pool.partial ? "" : "never"}</td></tr>`
    )
    .join("");
  const reported = pool.source === "bridge" && pool.reported_at ? `<p class="muted small">As reported by the pool bridge ${ago(pool.reported_at)}.</p>` : "";
  const partial = pool.partial
    ? `<div class="notice"><span>${esc(pool.bridge?.name || "The pool bridge")} runs an older version, so only the machines that are up are listed,
        without their state. Update it to list every machine: <code>docker pull ${DISPATCHER_IMAGE}</code>, then recreate the container.</span></div>`
    : "";
  const machines = pool.configured
    ? `<h4 class="subhead">Pool machines${pool.pool ? ` <span class="muted small">pool ${esc(pool.pool)}</span>` : ""}</h4>
      ${[poolWhereLine(pool.machines, pool.stale), poolIslandsLine(pool)].filter(Boolean).map((line) => `<p class="small">${line}</p>`).join("")}
      ${pool.error ? `<div class="notice">${esc(pool.error)}</div>` : ""}${partial}
      <table class="table"><thead><tr><th>name</th><th>GPU</th><th>platform</th><th>state</th><th>gyms</th><th>last seen</th></tr></thead>
        <tbody>${machineRows || `<tr><td colspan="6" class="muted">No pool machine yet.</td></tr>`}</tbody></table>${reported}`
    : "";
  const steps = `<ol class="pool-steps">${step1}${step2}${step3}${step4}</ol>`;
  const allDone = serverDone && bridgeStatus === "done" && machinesStatus === "done";
  // Set up: the machines first, the steps folded (open to fix one). Not set up: the steps are the section.
  const open = !allDone || opts.bridgeToken || opts.code;
  host.innerHTML = `<section class="panel"><h3>Compute pool</h3>
      <p class="muted small">A compute pool is for more than one machine, or for grading other people's code: a pool server, a bridge that connects
        this board to it, and the machines that grade. Every part runs in Docker. You need it only to share compute; for your own runs a worker is enough.</p>
      ${machines}
      ${pool.configured || bridge
        ? `<details class="fold pool-setup" ${open ? "open" : ""}><summary>Setup steps</summary>${steps}</details>`
        : `<details class="fold pool-setup" ${opts.bridgeToken || opts.code ? "open" : ""}><summary>Set up a compute pool (4 steps)</summary>${steps}</details>`}
    </section>`;
  bindPoolSharing(host);
  const bridgeForm = host.querySelector("#bridge-form");
  if (bridgeForm)
    bridgeForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const created = await api("/api/workers", { method: "POST", body: JSON.stringify({ name: new FormData(bridgeForm).get("name"), kind: "bridge" }) });
        renderPool(pool, { bridgeToken: created });
        if (state.me?.user.is_admin) renderWorkerTokens();
      } catch (error) {
        alert(error.message);
      }
    });
  const copyBridge = host.querySelector("#copy-bridge");
  if (copyBridge)
    copyBridge.addEventListener("click", async () => {
      await navigator.clipboard?.writeText(host.querySelector("#bridge-command").textContent).catch(() => {});
      copyBridge.textContent = "Copied";
    });
  const form = host.querySelector("#add-pool-machine");
  if (form)
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const reply = await api("/api/pool/machine-codes", { method: "POST", body: JSON.stringify({ name: new FormData(form).get("name") || "" }) });
        renderPool(pool, { code: reply });
      } catch (error) {
        alert(error.message);
      }
    });
  const copy = host.querySelector("#copy-pool-install");
  if (copy) copy.addEventListener("click", async () => { await navigator.clipboard?.writeText(opts.code.install).catch(() => {}); copy.textContent = "Copied"; });
}

// Every worker on the board (admins), to see what is connected and remove one. With workers only, old
// pool bridge tokens get no jobs: listed apart so an admin can remove them.
async function renderWorkerTokens() {
  const host = document.getElementById("worker-tokens");
  if (!host) return;
  const { workers, legacy = [] } = await api("/api/workers");
  const online = workers.filter((worker) => worker.online).length;
  const cards = workers.map((worker) => machineCard(worker, { revoke: true, owner: true })).join("");
  const old = legacy.length
    ? `<h4 class="subhead">Old pool bridges</h4>
       <p class="muted small">This board grades with workers only, so these tokens get no jobs. Remove them, then stop their containers.</p>
       <div class="machine-list">${legacy.map((worker) => machineCard(worker, { revoke: true, owner: true })).join("")}</div>`
    : "";
  host.innerHTML = `<details class="panel fold"><summary><h3>All workers on this board</h3> <span class="muted small">${online} of ${workers.length} online</span></summary>
      <p class="muted small">Every person's workers (you see them as an admin). Each grades only its owner's runs and holds a token for the
        board's worker API, no cloud credentials. Removing one stops it at its next request.</p>
      <div class="machine-list">${cards || `<p class="muted small">No workers yet.</p>`}</div>${old}
      <p class="small"><button class="small-button ghost" id="cleanup-runners">Clean up old machine records</button>
        <span class="muted small" id="cleanup-result">Deletes what removed workers, old pool bridges and old runners left behind. The board also does this once after each update.</span></p>
    </details>`;
  host.querySelector("#cleanup-runners")?.addEventListener("click", async () => {
    const reply = await api("/api/workers/cleanup", { method: "POST" }).catch((error) => ({ error: error.message }));
    host.querySelector("#cleanup-result").textContent = reply.error || `Deleted ${reply.deleted.length} old record${reply.deleted.length === 1 ? "" : "s"}.`;
  });
  host.querySelectorAll("[data-revoke]").forEach((button) =>
    button.addEventListener("click", async () => {
      if (!confirm("Remove this worker? It stops grading at its next request.")) return;
      await api(`/api/workers/${encodeURIComponent(button.closest("[data-id]").dataset.id)}`, { method: "DELETE" });
      renderCompute();
    })
  );
}

function jobRow(job) {
  // Validating an uploaded version is a job about the whole gym, with no exercise.
  const what = job.slug
    ? `<a href="#/gym/${esc(job.gym)}/${esc(job.slug)}">${esc(job.gym)}/${esc(job.slug)}</a> <span class="muted">${esc(job.lang)}</span>`
    : `${esc(job.gym)} <span class="muted">uploaded version</span>`;
  return `<tr><td class="muted">${ago(job.created_at)}</td>
    <td>${what}</td>
    <td>${esc(actionLabel(job.action))}</td><td>${statusBadge(job)}</td><td class="muted small">${esc(job.host ? `${job.host}${job.via ? ` via ${job.via}` : ""}` : "")}</td>
    <td class="mono muted">${esc(job.headline)}</td></tr>`;
}
