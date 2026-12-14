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
  if ((runners || []).some((runner) => runner.online)) return "";
  return `<div class="notice">Your GPU machine is offline. You can still read and edit; runs wait until it reconnects.
    <a href="#/compute">Compute</a></div>`;
}

// One line per gym: name, progress, what is next. With `detail` (the Gyms page) also the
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

async function renderHome() {
  setCrumbs([]);
  const [data, me] = await Promise.all([api("/api/home"), api("/api/me").catch(() => null)]);
  if (me) {
    state.me = me;
    renderUserMenu(me); // fresh usage numbers in the menu
  }
  setRunnerPill(data.runners);
  const gyms = data.gyms;
  if (!gyms.length) {
    view.innerHTML = `<section class="panel empty"><h2>Welcome</h2>
      <p>No gyms are published yet. Start the runner on your GPU machine; it publishes every local gym here.</p>
      <pre>source .venv/bin/activate\npython -m gymhub.runner</pre></section>`;
    return;
  }
  const summary = summarize(gyms);

  let continueCard;
  // Gyms a machine that is up can grade come first (the board says so per gym, "gradable"): a
  // learner without a GPU starts with an exercise that runs, not a CUDA kernel. When none can, the
  // usual order.
  const byGradable = (list) => [...list.filter((gym) => gym.gradable !== false), ...list.filter((gym) => gym.gradable === false)];
  // The last exercise touched is solved: continue with the next unsolved one, in that gym first.
  const after = summary.last?.solved
    ? [summary.last.gym, ...byGradable(gyms.filter((gym) => gym !== summary.last.gym))].map((gym) => ({ gym, problem: upNext(gym) })).find((item) => item.problem)
    : null;
  if (after) {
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

  // The numbers stay in view; the heatmap and personal bests fold under them.
  const stats = `<section class="panel stats-card">
      <div class="stat-row">
        <div><b>${summary.solved}</b><span>of ${summary.total} solved</span></div>
        <div><b>${summary.solvedThisWeek}</b><span>solved this week</span></div>
        <div><b>${summary.streak}</b><span>day streak</span></div>
      </div>
      <details class="fold" ${state.homeActivityOpen ? "open" : ""}><summary>Activity${summary.bests.length ? " and personal bests" : ""}</summary>
        ${heatmap(summary.days)}
        <div class="muted small">Activity over the last 16 weeks</div>
        ${bests}
      </details>
    </section>`;

  view.innerHTML = `
    ${runnerBanner(data.runners)}
    <section class="home-top">${continueCard}${stats}</section>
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

// The machines a bridge grades on that belong to its own pool member (the board operator's hardware):
// from its pool report (every machine, online or not), else from its routing report (online ones).
// Workers only shows them as the operator's machines, since the pool section is hidden then.
function bridgeMachines(runner) {
  const report = Array.isArray(runner.pool_report?.machines) ? runner.pool_report.machines : null;
  if (report)
    return report
      .filter((machine) => machine?.name && machine.own !== false)
      .map((machine) => ({
        name: machine.name,
        gpu: (machine.gpus || []).map((gpu) => gpu?.model || gpu?.name).filter(Boolean).join(", ") || "CPU only",
        platform: machine.platform || machine.arch || "",
        online: runner.online && Boolean(machine.online),
        running: machine.running || 0,
        seen: machine.last_seen || runner.heartbeat_at,
        via: runner.name,
      }));
  const listed = Array.isArray(runner.capabilities?.pool?.list) ? runner.capabilities.pool.list : [];
  return listed
    .filter((machine) => machine?.name && machine.own !== false)
    .map((machine) => ({
      name: machine.name,
      gpu: (machine.gpus || []).map((gpu) => gpu?.name).filter(Boolean).join(", ") || "CPU only",
      platform: "",
      online: runner.online,
      running: 0,
      seen: runner.heartbeat_at,
      via: runner.name,
    }));
}

// A worker started from the worker image reports which one (deploy/worker/Dockerfile).
function inDocker(runner) {
  return Boolean(runner.capabilities?.image);
}

// `token`: the runner uses a worker token (a worker someone added), not the board's own store.
function runnerKind(runner, token = Boolean(runner.worker_id)) {
  if (isDispatcher(runner)) return ` <span class="badge" title="Connects the board to the pool: it sends every job to the pool and runs nothing itself">pool bridge</span>`;
  if (isBridge(runner)) return ` <span class="badge" title="A runner that also grades through the pool">pool bridge</span>`;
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
    ${computeSummary(data.runners, pool, mine.workers, pools)}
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
}

// What grades runs on this board now, and the two ways to add more: one card each.
function computeSummary(runners, pool, myWorkers, pools = true) {
  const graders = runners.filter((runner) => runner.online && !isBridge(runner));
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
    // Workers only: one line on what grades runs, no choice to make. An admin's runs may also be graded
    // by the board's own dispatcher (direct mode) on the operator's pool machines.
    const bridged = state.me?.user.is_admin
      ? runners.filter((runner) => runner.online && isBridge(runner) && !runner.worker_id).flatMap(bridgeMachines).filter((m) => m.online)
      : [];
    const line = local
      ? `<b>This machine grades your runs</b> (${esc(graders[0].name)}, ${esc(gpuLabel(graders[0]) || "no GPU")}).`
      : bridged.length
      ? `<b>Admins' runs are graded on your machines</b>: ${bridged.map((m) => `${esc(m.name)} (${esc(m.gpu)})`).join(", ")},
          through ${esc(bridged[0].via)}. Members' runs never go there; each member adds their own worker.`
      : !myWorkers.filter(isWorkerRow).length
      ? `<b>Add a worker to run your code.</b> Your runs are graded on your own computer: add it below and run one Docker command on it.`
      : `Your runs are graded on your own workers. ${workerState}`;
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

// The worker image per kind of machine (deploy/worker/Dockerfile, built by worker-images.yml).
const WORKER_KINDS = {
  gpu: { label: "NVIDIA GPU (x86 or DGX Spark)", tag: "cuda", flags: "--gpus all ", needs: "Docker and the NVIDIA Container Toolkit" },
  jetson: { label: "Jetson (JetPack 6)", tag: "l4t-r36", flags: "--runtime nvidia ", needs: "Docker with the NVIDIA runtime (JetPack ships it)" },
  cpu: { label: "No GPU", tag: "cpu", flags: "", needs: "Docker" },
};

function workerCommand(api, code, kind) {
  const spec = WORKER_KINDS[kind] || WORKER_KINDS.gpu;
  return `docker run -d --name gymhub-worker --restart unless-stopped ${spec.flags}\\
  --cap-drop ALL --security-opt no-new-privileges --pids-limit 4096 \\
  -e GYMHUB_API=${api} -e GYMHUB_CODE=${code} \\
  -v gymhub-worker:/state ${IMAGES}/worker:${spec.tag}`;
}

// A worker row is one of the user's own tokens that is not a pool bridge.
function isWorkerRow(worker) {
  return !worker.dispatcher && !worker.pool && worker.kind !== "bridge";
}

async function renderWorkers(registration = null, data = null) {
  const host = document.getElementById("workers");
  if (!host) return;
  data = data || (await api("/api/my/workers"));
  const workers = data.workers.filter(isWorkerRow);
  const mineIds = new Set(data.workers.map((worker) => worker.id));
  // Machines this user did not add (an admin sees everyone's; the board's own runner with `gymhub-board`).
  const others = (state.computeRunners || []).filter((runner) => !mineIds.has(runner.worker_id) && !isBridge(runner));
  // Workers only: the pool section is hidden, so the board's own dispatcher and the machines it grades
  // on are listed here (admins only see it; it takes only admins' runs).
  const bridges = state.me?.pools ? [] : (state.computeRunners || []).filter((runner) => isBridge(runner) && !runner.worker_id);
  const rows = workers
    .map(
      (worker) => `<tr data-id="${esc(worker.id)}"><td><span class="dot ${worker.online ? "on" : "off"}"></span>${esc(worker.name)}${runnerKind(worker, true)}</td>
        <td>${esc(gpuLabel(worker))}${capabilityNote(worker.capabilities)}</td><td class="muted small">${esc(worker.platform || "")}</td>
        <td>${worker.online ? (worker.busy ? "running a job" : "idle") : worker.last_seen ? "offline" : `<span title="The code was used, but the worker has not connected since. Check it on its machine: docker logs gymhub-worker. Or remove it.">never connected</span>`}</td>
        <td class="muted">${worker.last_seen ? ago(worker.last_seen) : "never"}</td>
        <td class="row-actions"><button class="small-button ghost" data-remove>Remove</button></td></tr>`
    )
    .join("");
  const otherRows = others
    .map(
      (runner) => `<tr><td><span class="dot ${runner.online ? "on" : "off"}"></span>${esc(runner.name)}${runnerKind(runner)}</td>
        <td>${esc(gpuLabel(runner))}${capabilityNote(runner.capabilities)}</td><td class="muted small">${esc(runner.platform)}</td>
        <td>${runner.online ? (runner.busy ? "running a job" : "idle") : "offline"}</td><td class="muted">${ago(runner.heartbeat_at)}</td><td></td></tr>`
    )
    .join("");
  const bridgeRows = bridges
    .map((runner) => {
      const machines = bridgeMachines(runner);
      const head = `<tr><td><span class="dot ${runner.online ? "on" : "off"}"></span>${esc(runner.name)}${runnerKind(runner)}</td>
        <td class="muted small">${machines.length ? `${machines.length} machine${machines.length === 1 ? "" : "s"}` : "no machines"}</td>
        <td class="muted small">${esc(runner.platform || "")}</td>
        <td>${runner.online ? "sends admins' runs to the machines below" : "offline"}</td><td class="muted">${ago(runner.heartbeat_at)}</td><td></td></tr>`;
      return head + machines
        .map((m) => `<tr><td>&nbsp;&nbsp;↳ <span class="dot ${m.online ? "on" : "off"}"></span>${esc(m.name)}</td>
          <td>${esc(m.gpu)}</td><td class="muted small">${esc(m.platform)}</td>
          <td>${m.online ? (m.running ? `running ${m.running} job${m.running > 1 ? "s" : ""}` : "idle") : "offline"}</td>
          <td class="muted">${m.seen ? ago(m.seen) : ""}</td><td></td></tr>`)
        .join("");
    })
    .join("");
  const api_url = registration?.install_url || location.origin;
  const kind = state.workerKind || "gpu";
  const reveal = registration
    ? `<div class="token-reveal">
        <p><b>Run this on ${esc(registration.name)}</b>, in a terminal. What kind of machine is it?</p>
        <div class="kind-choice" role="radiogroup">${Object.entries(WORKER_KINDS)
          .map(([key, spec]) => `<label class="check"><input type="radio" name="worker-kind" value="${key}" ${key === kind ? "checked" : ""}> ${esc(spec.label)}</label>`)
          .join("")}</div>
        <pre id="worker-command">${esc(workerCommand(api_url, registration.code, kind))}</pre>
        <p class="muted small" id="worker-needs">Needs ${esc(WORKER_KINDS[kind].needs)}. Nothing else: no checkout, no Python on the machine.</p>
        <p class="muted small">The code works once and expires in <span id="reg-left">10:00</span>. The worker appears below when it connects.
          Its log: <code>docker logs -f gymhub-worker</code>.</p>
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
      <table class="table"><thead><tr><th>name</th><th>GPU</th><th>platform</th><th>state</th><th>last seen</th><th></th></tr></thead>
        <tbody>${rows || `<tr><td colspan="6" class="muted">You have not added a worker.</td></tr>`}</tbody></table>
      ${otherRows ? `<h4 class="subhead">${state.me?.user.is_admin ? "Other machines on this board" : "Other machines"}</h4>
        <table class="table"><thead><tr><th>name</th><th>GPU</th><th>platform</th><th>state</th><th>heartbeat</th><th></th></tr></thead><tbody>${otherRows}</tbody></table>` : ""}
      ${bridgeRows ? `<h4 class="subhead">The board's own machines (through its pool dispatcher; admins' runs only)</h4>
        <table class="table"><thead><tr><th>name</th><th>GPU</th><th>platform</th><th>state</th><th>last seen</th><th></th></tr></thead><tbody>${bridgeRows}</tbody></table>` : ""}
      <details class="fold"><summary>Manage a worker</summary>
        <p class="muted small">On the worker's machine: <code>docker logs -f gymhub-worker</code> (its log), <code>docker stop gymhub-worker</code> /
          <code>docker start gymhub-worker</code> (pause it), and to update it, <code>docker pull ${IMAGES}/worker:&lt;tag&gt;</code>, then
          <code>docker rm -f gymhub-worker</code> and <code>docker run</code> again with the same volume (it keeps its registration; the code is not needed again).
          <b>Remove</b> here ends its token at once; then <code>docker rm -f gymhub-worker &amp;&amp; docker volume rm gymhub-worker</code> on the machine.</p>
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
  host.querySelectorAll('input[name="worker-kind"]').forEach((radio) =>
    radio.addEventListener("change", () => {
      state.workerKind = radio.value;
      host.querySelector("#worker-command").textContent = workerCommand(api_url, registration.code, radio.value);
      host.querySelector("#worker-needs").textContent = `Needs ${WORKER_KINDS[radio.value].needs}. Nothing else: no checkout, no Python on the machine.`;
    })
  );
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
      await api(`/api/my/workers/${encodeURIComponent(button.closest("tr").dataset.id)}`, { method: "DELETE" });
      renderWorkers();
    })
  );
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

// Every token on the board (admins): workers and pool bridges, to revoke one. Creating them is in
// Workers and in the pool's step 2.
async function renderWorkerTokens() {
  const host = document.getElementById("worker-tokens");
  if (!host) return;
  const { workers } = await api("/api/workers");
  const rows = workers
    .map(
      (worker) => `<tr data-id="${esc(worker.id)}"><td>${esc(worker.name)}</td><td class="small">${worker.kind === "bridge" ? "pool bridge" : "worker"}</td>
        <td class="mono muted small">gw_${esc(worker.id)}_…</td>
        <td class="muted small">${esc(worker.owner_email)}</td><td class="muted">${worker.last_seen ? ago(worker.last_seen) : "never"}</td>
        <td class="row-actions"><button class="small-button ghost" data-revoke>Revoke</button></td></tr>`
    )
    .join("");
  host.innerHTML = `<details class="panel fold"><summary><h3>All tokens</h3> <span class="muted small">${workers.length}</span></summary>
      <p class="muted small">Every ${state.me?.pools ? "worker and pool bridge" : "worker"} on this board holds a token for the board's worker API, and no cloud credentials.
        Revoking a token stops that machine at its next request.</p>
      <table class="table"><thead><tr><th>name</th><th>for</th><th>token</th><th>owner</th><th>last seen</th><th></th></tr></thead>
        <tbody>${rows || `<tr><td colspan="6" class="muted">No tokens yet.</td></tr>`}</tbody></table>
    </details>`;
  host.querySelectorAll("[data-revoke]").forEach((button) =>
    button.addEventListener("click", async () => {
      if (!confirm("Revoke this token? The machine using it stops running jobs.")) return;
      await api(`/api/workers/${encodeURIComponent(button.closest("tr").dataset.id)}`, { method: "DELETE" });
      renderCompute();
    })
  );
}

function capabilityNote(caps) {
  if (!caps) return "";
  const parts = [];
  const gpu = (caps.gpus || [])[0];
  if (gpu?.compute_capability) parts.push(`sm ${gpu.compute_capability}`);
  if (caps.cuda) parts.push(`CUDA ${caps.cuda}`);
  if (caps.cpus) parts.push(`${caps.cpus} CPUs`);
  if (caps.memory_gb) parts.push(`${caps.memory_gb} GB`);
  if (caps.tools?.length) parts.push(caps.tools.join(", "));
  return parts.length ? `<div class="muted small">${esc(parts.join(" · "))}</div>` : "";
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
