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
  let last = null;
  let solved = 0;
  let total = 0;
  let solvedThisWeek = 0;
  const bests = [];
  const weekAgo = Date.now() - 7 * DAY_MS;

  for (const gym of gyms) {
    const titles = Object.fromEntries((gym.problem_list || []).map((problem) => [problem.slug, problem]));
    for (const problem of practiceProblems(gym)) {
      total++;
      if (isSolved(gym, problem.slug)) solved++;
    }
    for (const [slug, exercise] of Object.entries(gym.progress?.exercises || {})) {
      if (!titles[slug]) continue;
      let firstSolved = null;
      for (const [lang, entry] of Object.entries(exercise.langs || {})) {
        const lastRun = localDate(entry.last_run);
        const solvedAt = localDate(entry.first_solved);
        bump(lastRun);
        if (solvedAt && solvedAt.getTime() !== lastRun?.getTime()) bump(solvedAt);
        for (const sample of entry.history || []) {
          const at = localDate(sample.at);
          if (at && at.getTime() !== lastRun?.getTime()) bump(at);
        }
        if (solvedAt && (!firstSolved || solvedAt < firstSolved)) firstSolved = solvedAt;
        if (lastRun && (!last || lastRun > last.at)) {
          last = { at: lastRun, gym, problem: titles[slug], lang, status: entry.last_status, solved: Boolean(entry.first_solved) };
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
  return { days, last, solved, total, solvedThisWeek, streak, bests: bests.slice(0, 4) };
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
  const chip = (gym) => {
    const practice = practiceProblems(gym);
    const solved = practice.filter((problem) => isSolved(gym, problem.slug)).length;
    const done = practice.length && solved === practice.length;
    return `<a class="path-gym${done ? " done" : ""}" href="#/gym/${esc(gym.id)}" title="${esc(gym.description || "")}">
      <b>${esc(gym.title)}</b><span class="muted small">${solved} / ${practice.length}${gym.requires?.gpu ? " · GPU" : ""}</span></a>`;
  };
  return `<details class="panel learning-path" ${state.pathOpen === false ? "" : "open"}>
      <summary><h3>Learning path</h3><span class="muted small">Each step builds on the one before it. Take any gym in a step, in any order.</span></summary>
      <ol>${steps.map((gyms, index) => `<li><span class="path-step muted small">Step ${index + 1}</span><div class="path-gyms">${gyms.map(chip).join("")}</div></li>`).join("")}</ol>
    </details>`;
}

// One line per gym: name, progress, what is next. With `detail` (the Learn page) also the
// description and what it needs.
function gymRow(gym, detail = false) {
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
      <div class="gym-row-main"><b>${esc(gym.title)}</b> ${visibilityBadge(gym)}
        ${detail ? `<p>${esc(gym.description)}</p><div class="muted small">${esc(meta.join(" · "))}</div>` : ""}</div>
      <div class="gym-row-progress" title="${solved} of ${practice.length} solved">
        <div class="bar"><span style="width:${percent}%"></span></div><span class="muted small">${solved} / ${practice.length}</span></div>
      <div class="gym-row-next small">${next ? `<span class="muted">Next:</span> ${esc(next.title)}` : `<span class="muted">All solved</span>`}</div>
    </a>`;
}

// ---------- Home ------------------------------------------------------------------------------

// Shown only when something is due; what comes up later is a line under the cards.
function reviewSection(reviews) {
  if (!reviews?.due?.length) return "";
  const days = (ts) => Math.max(0, Math.round((Date.now() / 1000 - ts) / 86400));
  const cards = reviews.due
    .map(
      (item) => `<a class="next-card review-card" href="#/review/${encodeURIComponent(item.gym)}/${encodeURIComponent(item.slug)}">
        <span class="muted small">${esc(item.gym_title)} · review ${item.stage + 1} of ${item.of}</span>
        <b>${esc(item.title)}</b>
        <span class="muted small">solved ${days(item.solved_at)} days ago · re-solve from scratch</span></a>`
    )
    .join("");
  const more = reviews.due_count > reviews.due.length ? ` and ${reviews.due_count - reviews.due.length} more` : "";
  const later = reviews.upcoming
    ? `<p class="muted small">${reviews.upcoming} more coming up${reviews.next_due_at ? `, the next ${new Date(reviews.next_due_at * 1000).toLocaleDateString()}` : ""}.</p>`
    : "";
  return `<h3 class="section-title">Review <span class="badge wait">${reviews.due_count} due</span></h3>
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
  return `<div class="practice-next small"><a href="#/tasks">${esc(path.title)}</a> · Step ${index + 1} of ${path.steps.length}
    ${next ? `<a href="${next.href}">Next in path · ${esc(next.title)} →</a>` : `<a href="#/tasks">Choose another path →</a>`}</div>`;
}

async function practiceTasks(progress = true) {
  if (!state.me?.env_tasks) return [];
  const data = await api(progress ? "/api/env/tasks?progress=1" : "/api/env/tasks");
  return data.tasks || [];
}

async function renderHome() {
  setCrumbs([]);
  const position = practicePosition();
  const here = location.hash;
  const [data, me, tasks] = await Promise.all([
    api("/api/home?view=home"), api("/api/me").catch(() => null),
    position ? practiceTasks().catch(() => []) : [],
  ]);
  if (location.hash !== here) return;
  if (me) {
    state.me = me;
    renderUserMenu(me); // fresh usage numbers in the menu
  }
  setRunnerPill(data.runners);
  const gyms = data.gyms;
  if (!gyms.length) {
    view.innerHTML = `<section class="panel empty"><h2>Welcome</h2>
      ${tryChallengeLink()}
      <p>No gyms are published yet. Start the runner on your GPU machine; it publishes every local gym here.</p>
      <pre>source .venv/bin/activate\npython -m gymhub.runner</pre></section>`;
    return;
  }
  const summary = summarize(gyms);
  state.practicePaths = position ? practicePaths(gyms, tasks) : [];
  const resume = practiceResume(state.practicePaths, position);
  const newerCourse = summary.last && summary.last.at.getTime() > position?.at &&
    !pathFor(state.practicePaths, `#/gym/${summary.last.gym.id}/${summary.last.problem.slug}`);
  const guided = resume && !newerCourse;

  let continueCard;
  // Gyms a machine that is up can grade come first (the board says so per gym, "gradable"): a
  // learner without a GPU starts with an exercise that runs, not a CUDA kernel. When none can, the
  // usual order.
  const byGradable = (list) => [...list.filter((gym) => gym.gradable !== false), ...list.filter((gym) => gym.gradable === false)];
  // The last exercise touched is solved: continue with the next unsolved one, in that gym first.
  const after = summary.last?.solved
    ? [summary.last.gym, ...byGradable(gyms.filter((gym) => gym !== summary.last.gym))].map((gym) => ({ gym, problem: upNext(gym) })).find((item) => item.problem)
    : null;
  if (guided) {
    const {path, step, number} = resume;
    continueCard = `<a class="continue practice-resume" href="${step.href}">
      <div class="eyebrow">Continue where you left off</div>
      <h2>${esc(step.title.replace(/^Lesson: /, ""))}</h2>
      <div class="continue-meta">${esc(path.title)} · Step ${number} of ${path.steps.length} · ${step.kind}</div>
      ${practiceMeter(path)}
      <span class="button primary">Continue →</span></a>`;
  } else if (after) {
    const { gym, problem } = after;
    continueCard = `<a class="continue" href="#/gym/${esc(gym.id)}/${esc(problem.slug)}">
        <div class="eyebrow">Up next</div>
        <h2>${esc(problem.title)}</h2>
        <div class="continue-meta"><span>${esc(gym.title)}</span>${levelChip(problem.difficulty)}</div>
        <p class="muted">${esc(problem.summary)}</p>
        <p class="muted small">You solved ${esc(summary.last.problem.title)} ${ago(summary.last.at.getTime() / 1000)}.</p>
        <span class="button primary">Start →</span></a>`;
  } else if (summary.last) {
    const { gym, problem, lang, solved, status, at } = summary.last;
    const result = solved ? `<span class="badge good">solved</span>` : status === "fail" ? `<span class="badge bad">not passing yet</span>` : "";
    continueCard = `<a class="continue" href="#/gym/${esc(gym.id)}/${esc(problem.slug)}">
        <div class="eyebrow">Continue where you left off</div>
        <h2>${esc(problem.title)}</h2>
        <div class="continue-meta"><span>${esc(gym.title)}</span>${levelChip(problem.difficulty)}<span class="muted">${esc(lang)}</span>${result}<span class="muted">${ago(at.getTime() / 1000)}</span></div>
        <p class="muted">${esc(problem.summary)}</p>
        <span class="button primary">Resume →</span></a>`;
  } else {
    const first = byGradable(gyms).map((gym) => ({ gym, problem: upNext(gym) })).find((item) => item.problem);
    continueCard = first
      ? `<a class="continue" href="#/gym/${esc(first.gym.id)}/${esc(first.problem.slug)}">
          <div class="eyebrow">Start here</div><h2>${esc(first.problem.title)}</h2>
          <div class="continue-meta"><span>${esc(first.gym.title)}</span>${levelChip(first.problem.difficulty)}</div>
          <p class="muted">${esc(first.problem.summary)}</p><span class="button primary">Start →</span></a>`
      : `<div class="continue"><h2>Everything is solved</h2><p class="muted">Beat your best times with Bench.</p></div>`;
  }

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

  // The numbers stay in view; the heatmap and personal bests fold under them.
  const stats = `<section class="panel stats-card">
      <div class="stat-row">
        <div><b>${summary.solved}</b><span>of ${summary.total} solved</span></div>
        <div><b>${summary.solvedThisWeek}</b><span>solved this week</span></div>
        <div><b>${summary.streak}</b><span>day streak</span></div>
      </div>
      ${winsLine}
      <details class="fold" ${state.homeActivityOpen ? "open" : ""}><summary>Activity${summary.bests.length ? " and personal bests" : ""}</summary>
        ${heatmap(summary.days)}
        <div class="muted small">Activity over the last 16 weeks</div>
        ${bests}
      </details>
    </section>`;

  const first = String(state.me?.user?.name || "").split(" ")[0];
  view.innerHTML = `
    ${runnerBanner(data.runners)}
    <section class="home-intro"><h1>${first ? `Welcome back, ${esc(first)}` : "Welcome to GymHub"}</h1>
      <p>${guided || summary.last ? "Pick up where you left off, or open any gym below." : "Start with the exercise below, or open any gym."}</p></section>
    ${guided || summary.last ? "" : `<p><a class="button primary try-link" href="/static/try.html">Try the retry storm simulation · 2 min</a></p>`}
    <section class="home-top">${continueCard}${stats}</section>
    ${state.me?.env_tasks ? `<section class="panel home-challenge"><h3>This week in the Arena</h3>
      <p class="small">Play a real task alone or with your own agents (Claude Code, Codex, Cursor, any MCP client), and see how people,
        agents and people with agents compare on one leaderboard.</p>
      <p><a class="primary-link" href="#/challenge">Play with your agents and see the leaderboard →</a></p></section>` : ""}
    ${reviewSection(data.reviews)}
    <h3 class="section-title">Your gyms</h3>
    <section class="panel gym-list">${gyms.map((gym) => gymRow(gym)).join("")}</section>`;
  view.querySelector(".stats-card details").addEventListener("toggle", (event) => (state.homeActivityOpen = event.target.open));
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
  return `<div class="notice"><span><b>Cloud GPU (Modal ${esc(cloud.gpu)})</b>: when none of your workers is online, GPU runs are
    graded on a ${esc(cloud.gpu)} in the cloud, about 15 s each. You can also pick it in an exercise's <b>Run on</b> menu.
    ${admin ? `Today: $${Number(cloud.spent_usd).toFixed(2)} used; admins have no daily allowance (the board's daily Modal limit still applies).`
      : `Today: $${left.toFixed(2)} of your $${Number(cloud.allowance_usd).toFixed(2)} daily allowance left (about ${Math.floor(left / 0.003)} tests).`}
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
