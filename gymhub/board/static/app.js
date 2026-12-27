"use strict";

const MONACO_BASE = "https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min";
const LEVEL_ORDER = { easy: 0, medium: 1, hard: 2 };
const view = document.getElementById("view");
const state = { editor: null, pollTimer: null, teamTimer: null, refreshTimer: null, monaco: null, disposers: [] };

// ---------- helpers ------------------------------------------------------------------------------

function esc(text) {
  return String(text ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

// A gym's sources and further reading (gym.json "sources"), folded under its description.
function sourcesList(sources) {
  const items = (Array.isArray(sources) ? sources : []).filter((item) => /^https?:\/\//.test(item?.url || ""));
  if (!items.length) return "";
  const rows = items.map((item) => `<li><a href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">${esc(item.title)}</a>${item.note ? ` <span class="muted">${esc(item.note)}</span>` : ""}</li>`);
  return `<details class="gym-sources"><summary>Sources and further reading (${items.length})</summary><ul>${rows.join("")}</ul></details>`;
}

// Markdown for statements, hints, choices and lessons, with two additions:
// math ($…$ inline, $$…$$ on its own) rendered by KaTeX, and > [!NOTE] / [!TIP] / [!WARNING] callouts.
const MATH = /(```[\s\S]*?```|`[^`\n]*`)|\$\$([\s\S]+?)\$\$|\$(?![\s\d])([^$\n]+?)(?<!\s)\$/g;
const CALLOUT = /<blockquote>\s*<p>\[!(NOTE|TIP|WARNING)\]\s*(?:<br>)?/g;

function md(text) {
  const formulas = [];
  // Math is cut out before Markdown sees it (so _ and * stay math) and put back after sanitizing,
  // as KaTeX's own escaped output. Code spans and blocks keep their dollars.
  const source = String(text || "").replace(MATH, (whole, code, block, inline) => {
    if (code) return code;
    formulas.push({ tex: block ?? inline, display: block != null });
    return `@@MATH${formulas.length - 1}@@`;
  });
  let html = DOMPurify.sanitize(marked.parse(source));
  html = html.replace(CALLOUT, (_, type) => `<blockquote class="callout ${type.toLowerCase()}"><p><b class="callout-title">${{ NOTE: "Note", TIP: "Tip", WARNING: "Warning" }[type]}</b> `);
  return html.replace(/@@MATH(\d+)@@/g, (_, index) => {
    const { tex, display } = formulas[Number(index)];
    if (!window.katex) return `<code>${esc(tex)}</code>`; // KaTeX did not load: show the source
    return katex.renderToString(tex, { displayMode: display, throwOnError: false, output: "htmlAndMathml" });
  });
}

// Diagrams. ```mermaid blocks are drawn by Mermaid, loaded the first time a page has one (strict mode:
// no scripts or links from the diagram). Inline <svg> passes through md() as it is; style.css themes the
// d-* classes. A MutationObserver catches every place md() output lands, so callers need do nothing.
const MERMAID_URL = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js";
let mermaidReady = null;
let diagramCount = 0;

function loadMermaid() {
  if (window.mermaid) return Promise.resolve(window.mermaid);
  mermaidReady ||= new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = MERMAID_URL;
    script.onload = () => (window.mermaid ? resolve(window.mermaid) : reject(new Error("no mermaid")));
    script.onerror = () => { mermaidReady = null; reject(new Error("Mermaid did not load")); };
    document.head.appendChild(script);
  });
  return mermaidReady;
}

function darkTheme() {
  const set = document.documentElement.dataset.theme;
  return set ? set === "dark" : window.matchMedia?.("(prefers-color-scheme: dark)").matches;
}

async function drawDiagrams() {
  const blocks = [...document.querySelectorAll("pre > code.language-mermaid:not([data-drawn])")];
  if (!blocks.length) return;
  blocks.forEach((code) => (code.dataset.drawn = "pending"));
  let mermaid;
  try {
    mermaid = await loadMermaid();
  } catch {
    blocks.forEach((code) => (code.dataset.drawn = "failed")); // offline: the source stays readable
    return;
  }
  mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: darkTheme() ? "dark" : "neutral",
                       fontFamily: "inherit", themeVariables: { fontSize: "14px" }, flowchart: { htmlLabels: false } });
  for (const code of blocks) {
    const pre = code.parentElement;
    if (!pre?.isConnected) continue;
    try {
      const { svg } = await mermaid.render(`diagram-${++diagramCount}`, code.textContent);
      const figure = document.createElement("div");
      figure.className = "diagram mermaid";
      figure.innerHTML = svg;
      pre.replaceWith(figure);
    } catch (error) {
      code.dataset.drawn = "failed";
      document.querySelectorAll(`#ddiagram-${diagramCount}, #diagram-${diagramCount}`).forEach((node) => node.remove());
      pre.insertAdjacentHTML("beforebegin", `<p class="muted small">This diagram could not be drawn: ${esc(error.message || error)}</p>`);
    }
  }
}

let diagramsQueued = false;
new MutationObserver(() => {
  if (diagramsQueued) return;
  diagramsQueued = true;
  requestAnimationFrame(() => {
    diagramsQueued = false;
    if (document.querySelector("pre > code.language-mermaid:not([data-drawn])")) drawDiagrams();
  });
}).observe(document.body, { childList: true, subtree: true });

// Editorial: the worked solution of a code exercise. The board sends it once the learner has submitted
// (or chose to open it); before that the problem says only that there is one.
function renderEditorial(host, gymId, slug, problem) {
  if (!host) return;
  if (problem.editorial) {
    host.innerHTML = `<div class="markdown editorial">${md(problem.editorial)}</div>`;
    studyPlans.chat(host, problem, "editorial", () => problem.title + "\n\n" + problem.editorial, gymId);
    return;
  }
  host.innerHTML = `<div class="editorial-locked">
      <p><b>The editorial opens after your first submission.</b></p>
      <p class="muted">It walks through a solution: the idea, what it costs, and the mistakes people make. Read after a real attempt,
        even a failed one, it sticks far better.</p>
      <button class="ed-open">Show it now</button></div>`;
  host.querySelector(".ed-open").addEventListener("click", async (event) => {
    event.target.disabled = true;
    try {
      const reply = await api(`/api/gyms/${encodeURIComponent(gymId)}/problems/${encodeURIComponent(slug)}/editorial`, { method: "POST", body: "{}" });
      studySkills.noteHelp("answer/#/gym/"+gymId+"/"+slug,location.hash,"hint");
      problem.editorial = reply.editorial;
      problem.editorial_locked = false;
      renderEditorial(host, gymId, slug, problem);
    } catch (error) {
      event.target.disabled = false;
      host.insertAdjacentHTML("beforeend", `<p class="bad small">${esc(error.message)}</p>`);
    }
  });
}

// A locked editorial may have opened since the page loaded (a submission): ask again before showing it.
async function refreshEditorial(host, gymId, slug, problem) {
  if (problem.editorial_locked) {
    try {
      const fresh = await api(`/api/gyms/${encodeURIComponent(gymId)}/problems/${encodeURIComponent(slug)}`);
      if (fresh.problem.editorial) Object.assign(problem, { editorial: fresh.problem.editorial, editorial_locked: false });
    } catch {}
  }
  renderEditorial(host, gymId, slug, problem);
}

async function api(path, options = {}, raw = false) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", "X-Gymhub": "1", ...(options.headers || {}) },
    credentials: "same-origin",
  });
  if (response.status === 401 && state.me && !path.startsWith("/api/auth/")) {
    // The session ended while the page was open: back to the sign-in page.
    state.me = null;
    boot();
    throw Object.assign(new Error("Your session ended. Sign in again."), { status: response.status });
  }
  if (response.status === 401 || response.status === 403) {
    const body = await response.json().catch(() => ({}));
    const detail = body.detail;
    if (detail && typeof detail === "object") {
      const error = new Error(detail.message || "Access denied");
      Object.assign(error, detail, { status: response.status });
      throw error;
    }
    throw Object.assign(new Error(detail || "Not signed in"), { status: response.status });
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = body.detail && typeof body.detail === "object" ? body.detail : { message: body.detail, errors: body.errors };
    const error = new Error(detail.message || `${response.status} ${response.statusText}`);
    error.status = response.status;
    if (response.status === 503 && body.resting && body.study) error.study = true;
    error.errors = detail.errors || [];
    if (detail.saved) error.saved = true;
    if (response.status === 429) error.retryAfter = Number(detail.retry_after || response.headers.get("Retry-After")) || 0;
    throw error;
  }
  return raw ? response : response.json();
}

// Send again after a short cooldown (HTTP 429 with Retry-After) instead of failing: count the seconds down
// with onWait(left), then onWait(0) right before the new attempt. Longer waits and other errors still throw.
async function afterCooldown(send, onWait, signal) {
  for (let attempt = 0; ; attempt++) {
    try {
      return await send();
    } catch (error) {
      if (error.status !== 429 || !error.retryAfter || error.retryAfter > 30 || attempt >= 2) throw error;
      for (let left = Math.ceil(error.retryAfter); left > 0; left--) {
        if (signal?.aborted) throw error;
        onWait?.(left);
        await new Promise(done => setTimeout(done, 1000));
      }
      if (signal?.aborted) throw error;
      onWait?.(0);
    }
  }
}

function ago(seconds) {
  if (!seconds) return "never";
  const delta = Date.now() / 1000 - seconds;
  if (delta < 60) return "just now";
  if (delta < 3600) return `${Math.floor(delta / 60)} min ago`;
  if (delta < 86400) return `${Math.floor(delta / 3600)} h ago`;
  return `${Math.floor(delta / 86400)} d ago`;
}

function actionLabel(action) {
  return action === "test" ? "submit" : action === "answer" ? "answer" : action;
}

function statusBadge(job) {
  if (job.status === "queued") return `<span class="badge wait">queued</span>`;
  if (job.status === "running") return `<span class="badge run">running</span>`;
  if (job.status === "finishing") return '<span class="badge run">finishing</span>';
  if (job.status === "cancelled") return `<span class="badge">cancelled</span>`;
  if (job.status === "error") return `<span class="badge bad">error</span>`;
  return job.ok ? `<span class="badge good">pass</span>` : `<span class="badge bad">fail</span>`;
}

function langState(progress, slug, lang) {
  const entry = progress?.exercises?.[slug]?.langs?.[lang];
  if (!entry) return { mark: "·", cls: "none", title: "not started" };
  if (entry.first_solved) {
    const best = entry.best_ms != null ? ` · best ${formatMs(entry.best_ms)}` : "";
    return { mark: "✓", cls: "good", title: `solved${best}`, best: entry.best_ms };
  }
  return { mark: "✗", cls: "bad", title: `${entry.attempts || 0} ${entry.attempts === 1 ? "try" : "tries"} so far` };
}

function setCrumbs(parts) {
  const crumbs = document.getElementById("crumbs");
  crumbs.classList.toggle("hidden", !parts.length);
  crumbs.innerHTML = parts
    .map(([label, href]) => (href ? `<a href="${href}">${esc(label)}</a>` : `<span>${esc(label)}</span>`))
    .join(`<span class="sep">/</span>`);
}

// A machine's GPU for display. Runners report "unknown" when nvidia-smi is missing; their
// capabilities say whether there is a GPU at all.
function gpuLabel(machine) {
  const gpu = machine?.gpu;
  if (gpu && gpu !== "unknown") return gpu;
  const gpus = machine?.capabilities?.gpus;
  if (gpus?.length) return gpus[0].name;
  return machine?.capabilities ? "no GPU" : "";
}

function setRunnerPill(runners) {
  state.runners = runners || [];
  noteRunners(runners);
  renderRunnerPill();
}

// What this board grades in the cloud for someone with no worker online (/api/me `cloud`).
function cloudGrades() {
  const {python, gpu} = state.me.cloud;
  return `${python ? gpu ? "Python and GPU" : "Python" : "GPU"} exercises are graded in the cloud, with a daily allowance.`;
}

function renderRunnerPill() {
  const pill = document.getElementById("runner-pill");
  if (!pill) return;
  if (state.scratchRuntime) {
    pill.className = "pill on";
    pill.textContent = state.scratchRuntime;
    pill.title = "Python scratchpad · No personal worker needed. Open Compute to see your machines.";
    return;
  }
  const online = (state.runners || []).filter((runner) => runner.online);
  if (online.length) {
    const runner = online[0];
    // A dispatcher has no GPU of its own: it connects the board to the pool (#162).
    const gpu = runner.capabilities?.dispatch_only || runner.capabilities?.pool?.dispatch_only ? "pool bridge" : gpuLabel(runner);
    pill.className = "pill on";
    pill.textContent = `${runner.name}${gpu ? ` · ${gpu}` : ""}${runner.busy ? " · busy" : ""}`;
    pill.title = `${online.length} of your machines online, last heartbeat ${ago(runner.heartbeat_at)}`;
  } else if (state.me?.cloud) {
    pill.className = "pill on";
    pill.textContent = "Cloud grading";
    pill.title = cloudGrades() + " Add a worker on the Compute page to use your own machine or other languages.";
  } else {
    pill.className = "pill off";
    pill.textContent = state.me?.pools ? "runner offline" : "no worker online";
    pill.title = state.me?.pools ? "No machine is grading right now: see Compute" : "Your runs are graded on your own workers: add or start one on the Compute page";
  }
}

function clearTimers() {
  state.selectionScope = null;
  for (const dispose of state.disposers.splice(0)) {
    try {
      dispose();
    } catch {}
  }
  if (state.cleanup) {
    state.cleanup();
    state.cleanup = null;
  }
  state.eventSource?.close();
  state.eventSource = null;
  clearInterval(state.refreshTimer);
  clearInterval(state.registrationTimer);
  clearTimeout(state.pollTimer);
  clearTimeout(state.teamTimer);
  state.teamTimer = null;
  state.refreshTimer = null;
  state.pollTimer = null;
  if (state.editor) {
    state.editor.dispose();
    state.editor = null;
  }
}

function fail(error) {
  const chapter = location.hash.match(/^#\/gym\/flash-attention\/study(?:\/(\w+))?$/);
  if (error.study && chapter) {
    location.replace("/study/flash-attention#" + (chapter[1] || "attention_basics"));
    return;
  }
  view.innerHTML = `<section class="panel error"><h2>Something went wrong</h2><p>${esc(error.message || error)}</p></section>`;
}

// ---------- gym -----------------------------------------------------------------------------------

// "~5 min" and the concepts an exercise practices, when its author said so (problem.json).
function activityIcon(kind) {
  return studioIcon(kind === "lesson" ? "book" : !kind || kind === "code" ? "code" : "target");
}

function activityLabel(gym, problem) {
  const level = problem.difficulty;
  const showLevel = level && !problem.statement?.includes(`**Level:** ${level}`);
  return `<span class="activity-type">${activityIcon(problem.kind)} ${esc(courseKind(problem) || "Code")}</span>
    ${showLevel ? `<span class="level ${esc(level)}">${esc(levelLabel(gym, level))}</span>` : ""}`;
}

// Markdown courses supply their own title. Older exercises sometimes omit it.
function activityStatement(problem) {
  const body = md(problem.statement);
  const time = problem.minutes ? `<span class="ex-duration">${studioIcon("clock")}${Number(problem.minutes)} min</span>` : "";
  if (/^\s*<h1[ >]/i.test(body)) return body.replace(/<\/h1>/i, closing => closing + time);
  return `<h1>${esc(problem.title)}</h1>${time}${body}`;
}

function exerciseMeta(problem) {
  const parts = (problem.concepts || []).map(concept => `<span class="concept">${esc(concept)}</span>`);
  return parts.length ? `<span class="ex-meta">${parts.join("")}</span>` : "";
}

// One status per exercise: solved in any language (or its question kind), tried, or not started.
function exerciseState(progress, testsChanged, problem) {
  const keys = problem.kind && problem.kind !== "code" ? [problem.kind] : problem.langs || [];
  const entries = keys.map((key) => [key, progress?.exercises?.[problem.slug]?.langs?.[key]]).filter(([, entry]) => entry);
  const solvedIn = entries.filter(([, entry]) => entry.first_solved).map(([key]) => key);
  if (solvedIn.length) {
    const changed = solvedIn.some((key) => (testsChanged?.[problem.slug] || []).includes(key));
    return { mark: "✓", cls: "good", solved: true, title: changed ? "solved; the tests changed since, submit again to confirm" : `solved in ${solvedIn.join(", ")}`, changed };
  }
  if (entries.length) return { mark: "✗", cls: "bad", solved: false, title: "tried, not passing yet" };
  return { mark: "·", cls: "none", solved: false, title: "not started" };
}

// Exercises that suit a phone: answering, choosing, ordering, matching, filling blanks, reading, and
// code exercises short enough to type on one (minutes from problem.json). Essays and long code do not.
const PHONE_KINDS = new Set(["answer", "choice", "order", "match", "fill", "checklist", "lesson"]);
const PHONE_CODE_MINUTES = 10;

function goodOnPhone(problem) {
  if (problem.kind && problem.kind !== "code") return PHONE_KINDS.has(problem.kind);
  return Number(problem.minutes) > 0 && Number(problem.minutes) <= PHONE_CODE_MINUTES;
}

// The "Good on a phone" filter is one choice per viewer, for every gym.
function readPhoneFilter() {
  try {
    return localStorage.getItem("gymhub:phone-filter") === "1";
  } catch {
    return false;
  }
}

function writePhoneFilter(on) {
  try {
    localStorage.setItem("gymhub:phone-filter", on ? "1" : "0");
  } catch {}
}

function levelLabel(gym, difficulty) {
  return gym?.levels?.[LEVEL_ORDER[difficulty]] || difficulty;
}

function matchesActivity(problem, activity) {
  if (activity === "questions") return ["answer", "choice"].includes(problem.kind);
  if (activity === "coding") return !problem.kind || problem.kind === "code" || isGoLab(problem);
  return true;
}

function readGymFilters(gymId) {
  try {
    return JSON.parse(localStorage.getItem(`gymhub:filters:${gymId}`) || "{}");
  } catch {
    return {};
  }
}

// The learning path around a gym (GET /api/gyms/{gym} "path"): what to take before it and after it.
function gymPathLine(path) {
  const links = (items) => items.map((gym) => `<a href="#/gym/${encodeURIComponent(gym.id)}">${esc(gym.title)}</a>`).join(", ");
  const parts = [
    path?.before?.length ? `<span><span class="muted">Take first:</span> ${links(path.before)}</span>` : "",
    path?.after?.length ? `<span><span class="muted">Then:</span> ${links(path.after)}</span>` : "",
  ].filter(Boolean);
  return parts.length ? `<div class="gym-path small" aria-label="Learning path">${parts.join("")}</div>` : "";
}

// Rough time for the whole gym, from each item's "minutes", when nearly every item has one.
function gymTime(problems) {
  const timed = problems.filter((problem) => Number(problem.minutes) > 0);
  if (!problems.length || timed.length < 0.8 * problems.length) return "";
  const minutes = (timed.reduce((sum, problem) => sum + Number(problem.minutes), 0) * problems.length) / timed.length;
  return minutes < 90 ? `about ${Math.max(5, Math.round(minutes / 5) * 5)} min` : `about ${Math.round(minutes / 60)} h`;
}

// Medals on benchmarked exercises (gymhub/medals.py): bronze solved, silver and gold by speed against the baseline.
const MEDAL_ICON = { bronze: "🥉", silver: "🥈", gold: "🥇" };
function medalTag(medal) {
  return medal ? ` <span class="medal ${medal}" title="${medal} medal">${MEDAL_ICON[medal]}</span>` : "";
}
function medalCounts(list) {
  const count = (medal) => list.filter((item) => item === medal).length;
  const parts = ["gold", "silver", "bronze"].filter((medal) => count(medal)).map((medal) => `${MEDAL_ICON[medal]} ${count(medal)}`);
  return parts.length ? ` <span class="muted">· ${parts.join(" ")}</span>` : "";
}

// The exercise page's medal line: yours, and what the next one takes. Ratio = baseline time / your time.
function medalLine(medals, solved) {
  if (!medals?.thresholds) return "";
  const { silver, gold } = medals.thresholds;
  const mine = medals.mine;
  const medal = mine?.medal || (solved ? "bronze" : "");
  const base = esc(mine?.baseline || "the baseline");
  const speed = (ratio) => `${Number(ratio).toFixed(2)}x`;
  const goal = medal === "gold" ? "" : medal === "silver" ? `gold at ${speed(gold)}` : `silver at ${speed(silver)}, gold at ${speed(gold)}`;
  const yours = mine ? `${speed(mine.ratio)} the speed of ${base}${mine.hardware ? ` on ${esc(mine.hardware)}` : ""}` : solved ? "Bench it to measure your speed" : "Solve it for bronze; Bench measures your speed";
  const last = mine?.runs?.[mine.runs.length - 1];
  const bet = last?.bet ? ` <span class="bet-result" title="Your bet before the last bench, beside what it measured">· last bench: you bet ${last.bet}x, measured ${speed(last.ratio)}</span>` : "";
  return `<span class="medal-line">${medalTag(medal) || "🏁"} ${medal ? `<b>${medal}</b> · ` : ""}${yours}${goal ? ` <span class="muted">· ${goal}</span>` : ""}${bet}</span>`;
}

// Ladders (problem.json "ladder", gymhub/medals.py): the exercise's lesson in rungs, each with a speed target.
// A rung's text shows once the learner reaches it: after the first bench (or "Show me the first idea"), then
// each time a target is hit. Later rungs show only their title and target.
const ladderPeek = new Set(); // exercises whose first rung was opened before any bench (this page load)
function ladderHtml(ladder, medals, key) {
  if (!Array.isArray(ladder) || !ladder.length) return "";
  const mine = medals?.mine;
  const best = Number(mine?.ratio || 0);
  const started = Boolean(mine?.runs?.length) || ladderPeek.has(key);
  const reached = ladder.filter((rung) => best >= rung.target).length; // rungs whose target is hit
  const open = started ? Math.min(ladder.length, reached + 1) : 0;    // rungs whose text is shown
  const speed = (ratio) => `${Number(ratio).toFixed(2)}x`;
  const rungs = ladder.map((rung, index) => {
    const done = index < reached;
    const head = `<span class="rung-mark">${done ? "✓" : index + 1}</span><b>${esc(rung.title)}</b> <span class="muted small">target ${speed(rung.target)}</span>`;
    if (index < open) return `<details class="rung${done ? " done" : " current"}" ${done ? "" : "open"}><summary>${head}</summary><div class="rung-text">${md(rung.text)}</div></details>`;
    return `<div class="rung locked">${head}${index === open && started ? ` <span class="muted small">opens at ${speed(ladder[index - 1]?.target ?? 0)}</span>` : ""}</div>`;
  }).join("");
  const intro = started
    ? reached === ladder.length
      ? `<p class="small"><b>Top of the ladder.</b> Now the medals: ${medals?.thresholds ? `gold at ${speed(medals.thresholds.gold)}.` : ""}</p>`
      : `<p class="small">Your best: <b>${best ? speed(best) : "not benched yet"}</b>. Next target: <b>${speed(ladder[reached].target)}</b>. Bench to climb.</p>`
    : `<p class="small">Each step has an idea and a speed target. Bench a solution that passes its tests, and the next step opens. <button class="small-button ghost" data-ladder-peek>Show me the first step</button></p>`;
  return `<section class="ladder" aria-label="Ladder"><div class="ladder-head"><b>Ladder</b> <span class="muted small">${reached} of ${ladder.length} rungs</span></div>
    ${intro}${runChart(mine?.runs, ladder.map((rung) => rung.target), ladder[reached]?.target)}<div class="rungs">${rungs}</div></section>`;
}

// Each bench of this exercise as a dot (ratio to the baseline), with the targets as lines and bets as rings.
function runChart(runs, targets, next) {
  if (!runs?.length) return "";
  const width = 320, height = 100, pad = 8;
  const top = Math.max(1.1, ...runs.map((run) => run.ratio), ...runs.map((run) => run.bet || 0), ...targets) * 1.1;
  const x = (index) => pad + (runs.length === 1 ? (width - 2 * pad) / 2 : (index * (width - 2 * pad)) / (runs.length - 1));
  const y = (ratio) => height - pad - (Math.min(ratio, top) / top) * (height - 2 * pad);
  // Every target is a line; only the next one is labelled (close targets would overlap).
  const lines = targets.map((target) => `<line x1="0" x2="${width}" y1="${y(target)}" y2="${y(target)}" class="chart-target${target === next ? " next" : ""}"/>${target === next ? `<text x="2" y="${y(target) - 3}" class="chart-label">next ${Number(target).toFixed(2)}x</text>` : ""}`).join("");
  const path = runs.map((run, index) => `${index ? "L" : "M"}${x(index).toFixed(1)},${y(run.ratio).toFixed(1)}`).join(" ");
  const dots = runs.map((run, index) => `<circle cx="${x(index)}" cy="${y(run.ratio)}" r="3" class="chart-dot"><title>${Number(run.ratio).toFixed(2)}x${run.bet ? `, you bet ${run.bet}x` : ""}</title></circle>${run.bet ? `<circle cx="${x(index)}" cy="${y(run.bet)}" r="4" class="chart-bet"><title>your bet: ${run.bet}x</title></circle>` : ""}`).join("");
  return `<svg class="run-chart" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}" role="img" aria-label="Your benches against the targets">${lines}<path d="${path}" class="chart-line"/>${dots}</svg>`;
}

// A gym is a path: a header with progress and Continue, filters, then one row per exercise.
// The quantum course starts with a guided introduction before five core units and optional review.
function quantumSyllabus(problems, guest = false) {
  const units = [
    ["quantum_intro", "bell_counts", "reduced_qubit", "Entanglement"],
    ["symplectic_checks", "syndrome_collision", "optimal_recovery", "Error correction"],
    ["phase_kickback", "sine_probe", "qpe_distribution", "Phase estimation"],
    ["two_level_model", "coupling_gap", "price_experiment", "Spectroscopy"],
    ["block_encoding", "identity_shift", "spectral_filter", "Qubitization"],
  ];
  const entries = new Map(problems.map(p => [p.slug, p]));
  const link = (slug, label) => `<a href="#/gym/quantum-computing/${encodeURIComponent(slug)}" title="${esc(entries.get(slug).title)}">${label}</a>`;
  const start = entries.get("quantum_start");
  const foundations = start ? problems.filter(p => p.track === start.track) : [];
  const minutes = group => group.reduce((total, p) => total + (Number(p.minutes) || 0), 0);
  const introduction = foundations.length > 1 ? `<details class="qc-foundations">
    <summary>Unit 0 · Why quantum computing? <small>${foundations.length} lessons · ${minutes(foundations)} min</small></summary>
    <ol>${foundations.map(p => `<li>${link(p.slug, esc(p.title))}</li>`).join("")}</ol>
  </details>` : start ? link(start.slug, "Course introduction") : "";
  if (guest) {
    if (!units.every(([slug]) => entries.has(slug))) return "";
    return `<details class="qc-guest-map"><summary>Course syllabus</summary>
      ${introduction}
      <ol>${units.map(([slug, , lab, title]) => `<li>${link(slug, title)}${entries.has(lab) ? " · " + link(lab, "Python lab") : ""}</li>`).join("")}</ol>
      <p>Use the worked examples and self-checks here. Sign in for graded problem sets and the final report.</p>
    </details>`;
  }
  if (!["first_shot", "referee_report", ...units.flatMap(row => row.slice(0, 3))].every(id => entries.has(id))) return "";
  return `<nav class="qc-syllabus" aria-label="Quantum computing syllabus">
    <div class="qc-heading"><h3>Course syllabus</h3>${link("first_shot", "Review the fundamentals →")}</div>
    ${introduction}
    <div class="qc-units">${units.map(([lecture, practice, lab, title], i) => {
      const group = problems.filter(p => p.track === entries.get(lecture).track);
      const duration = minutes(group);
      return `<div class="qc-unit">
        <span class="qc-tag">Unit 0${i + 1}</span>
        <strong>${link(lecture, title)}</strong><small>${duration} min</small>
        <div>${link(practice, "Practice")} · ${link(lab, "Lab")}</div>
      </div>`;
    }).join("")}</div>
    <div class="qc-final"><b>Final assignment</b> ${link("referee_report", "Review a quantum speedup claim →")}</div>
  </nav>`;
}


async function renderGym(gymId) {
  const data = await loadCoursePath(gymId);
  if (data.packages && gymId !== data.gym.id) {
    gymId = data.gym.id;
    if (!state.guest) history.replaceState(null, "", `#/gym/${gymId}`);
  }
  const gym = data.gym;
  const {story} = rememberOutline(gymId, data);
  setCrumbs([["Learn", "#/gyms"], [gym.title, null]]);
  const problems = data.problems.map(problem => {
    const status = exerciseState(data.progress, data.tests_changed, problem);
    // A scratch check never writes the owner's local progress file.
    if (!status.solved && data.mastery?.[problem.slug]?.independent_at) {
      Object.assign(status, {mark:"✓", cls:"good", solved:true, title:"Passed an independent check"});
    }
    return {...problem, status};
  });
  // Lessons are on the path (Continue may open one) but are reading, not exercises to count.
  if (data.packages) return flashCourse.render(data, problems, story);
  const path = problems.filter((problem) => !problem.warmup);
  const practice = path.filter((problem) => problem.kind !== "lesson");
  const solved = practice.filter((problem) => problem.status.solved).length;
  const next = path.find((problem) => !problem.status.solved);
  const summaries = Object.fromEntries((gym.tracks || []).map(track =>
    [track.name, story?.chapters.get(track.name) || track.summary]));
  // Track finales (gymhub/medals.py): beating a track's boss earns its badge and counts the whole track as done.
  const bosses = Object.fromEntries((gym.tracks || []).filter((track) => track.boss).map((track) => [track.name, problems.find((problem) => problem.slug === track.boss)]).filter(([, boss]) => boss));
  const badges = Object.entries(bosses).filter(([, boss]) => boss.status.solved).map(([track]) => track);
  const medalOf = (problem) => (gym.medals && (!problem.kind || problem.kind === "code") ? (data.medals?.[problem.slug]?.medal || (problem.status.solved ? "bronze" : "")) : "");
  const tracks = [...new Set(problems.map((problem) => problem.track || ""))];
  const levels = ["easy", "medium", "hard"].filter((level) => problems.some((problem) => problem.difficulty === level));
  const filters = { track: "", level: "", unsolved: false, ...readGymFilters(gym.id) };
  if (!gym.levels || !["questions", "coding"].includes(filters.activity)) filters.activity = "";
  if (!tracks.includes(filters.track)) filters.track = "";
  if (!levels.includes(filters.level)) filters.level = "";
  // Offered on small screens, when it would leave some exercises out but not all of them.
  const phoneCount = problems.filter(goodOnPhone).length;
  const offerPhone = smallScreen() && phoneCount > 0 && phoneCount < problems.length;
  filters.phone = offerPhone && readPhoneFilter();
  const href = problem => outlineHref(gym.id, problem);

  // Owners and editors fork from the Manage panel; the header offers it to learners only.
  const manages = gym.role === "owner" || gym.role === "editor";
  const forkButton = gym.can_fork && state.me?.can_run && !manages ? `<button class="small-button" id="fork-gym">Fork</button>` : "";
  // Shared and unlisted gyms stay on your Gyms page until you leave; public ones are listed for everyone.
  const leaveButton = gym.role !== "owner" && gym.visibility !== "public" ? `<button class="small-button ghost" id="leave-gym">Leave</button>` : "";
  const reportButton = !state.guest && !manages ? `<button class="small-button ghost" id="report-gym" title="Tell this board's admins something is wrong with this gym">Report</button>` : "";
  const description = (gym.description || "").trim();
  const hook = story?.hook || description.split(/(?<=[.!?])\s+|\n/)[0];
  const intro = hook.length > 110 ? hook.slice(0, 109).replace(/\s+\S*$/, "") + "…" : hook;
  const details = [
    story ? `<p>${esc(story.journey)}</p>` : "",
    description && description !== intro ? `<p>${esc(description)}</p>` : "",
    gymPathLine(data.path), sourcesList(gym.sources),
    gym.forked_from ? `<p class="muted small">Forked from ${esc(gym.forked_from.gym)} v${esc(gym.forked_from.version)}</p>` : "",
  ].join("");
  const time = gymTime(path);
  const hardwareCourse = {
    "chip-design": {number: 1, cover: "gd-wafer"},
    "digital-design": {number: 2, cover: "gd-die"},
    "computer-architecture": {number: 3, cover: "gd-cpu"},
    "memory-systems": {number: 4, cover: "gd-memory"},
  }[gymId];
  const stats = [
    tracks.length > 1 ? tracks.length + " tracks" : "",
    path.length > practice.length ? (path.length - practice.length) + (path.length - practice.length === 1 ? " lesson" : " lessons") : "",
    gymId === "pytorch-numpy" ? practice.length + " graded exercises" : "",
    time, gym.requires?.gpu ? "GPU required" : "",
  ].filter(Boolean);
  view.innerHTML = `
    <div class="studio course-page${gymId === "quantum-computing" ? " qc-course" : ""}">
    ${hardwareCourse?.number ? `<a class="gpu-path-link" href="#/gyms/gpu-design">From Transistors to Your Own GPU · Course ${hardwareCourse.number} of 8 ${studioIcon("arrow")}</a>` : ""}
    <section class="gym-intro">
      <div class="studio-head">
        <a href="#/gyms" class="course-back">${studioIcon("arrow")} All courses</a>
        <div class="gym-intro-actions">${visibilityBadge(gym)}${reportButton}${leaveButton}${forkButton}</div>
      </div>
      <div class="studio-feature studio-banner${gymId === distributedLab ? " gpu-cover" : hardwareCourse?.cover ? " " + hardwareCourse.cover : ""}">
        <div class="course-stats">${studioIcon("book")} <span>${stats.map(part => part.replaceAll(" ", "&nbsp;")).join(" · ") || "Course"}</span></div>
        ${state.guest && gym.public_heading ? `<h1>${esc(gym.public_heading)}</h1>` : `<h2>${esc(gym.title)}</h2>`}
        ${intro ? `<p>${esc(intro)}</p>` : ""}
        ${gym.preview ? `<p>Try the sample activities below. <a href="/?signin=1#/gym/${esc(gymId)}">Create a free account</a> to unlock the full course.</p>` : ""}
        <div class="studio-actions">
          <span id="gym-next"></span>
          ${gymId === "memory-systems" ? '<a class="button" href="/study/memory-systems#simulator">Open simulator</a>' : ""}
          ${practice.length ? `<span class="studio-progress">
            <progress aria-label="Course progress" value="${solved}" max="${practice.length}"></progress>
            ${solved} of ${practice.length} solved</span>` : ""}
        </div>
      </div>
      ${gymId === "pytorch-numpy" && path.some(p => p.slug === "idioms_lesson" && !p.locked) ? `
        <nav class="tensor-links" aria-label="Course shortcuts">
          <a href="#/gym/pytorch-numpy/idioms_lesson">Idioms index</a>
          <a href="/static/numpy-pytorch-idioms.ipynb" download>Download the idioms notebook</a>
          ${path.some(p => p.slug === "token_project" && !p.locked) ? '<a href="#/gym/pytorch-numpy/token_project">Token classifier project</a>' : ""}
        </nav>` : ""}
      <div class="course-info">
        ${details ? `<details class="course-details"><summary>Course details and requirements ${studioIcon("chevron")}</summary>${details}</details>` : ""}
        ${Object.keys(bosses).length ? `<div class="gym-badges" title="Beat a track's boss to earn its badge">${studioIcon("trophy")} ${badges.length} of ${Object.keys(bosses).length} track badges${gym.medals ? medalCounts(problems.map(medalOf)) : ""}</div>` : ""}
        ${exerciseCoach.overview(gymId, practice.filter(p => !p.sharedLab), data.mastery)}
        ${data.calibration ? `<div class="gym-badges" title="The median miss of your bets before a bench, over ${data.calibration.bets} bets">${studioIcon("target")} Your bets land within ${data.calibration.within}% (${data.calibration.bets} bets)</div>` : ""}
      </div>
      ${gym.machine_note ? `<div class="notice" id="machine-note">${esc(gym.machine_note)}</div>` : ""}
      ${data.diagnostic ? courseDiagnostic.entry(gymId, data.diagnostic) : ""}
    </section>
    ${gymId === "pytorch-numpy" ? '<section class="panel tensor-entry" aria-label="Adaptive practice"><a href="#/plans/map">Explore interactive drills →</a></section>' : ""}
    ${gymId === "quantum-computing" ? quantumSyllabus(path) : ""}
    ${relatedActivities(gymId)}
    <div class="studio-head catalog-count"><h2>Course outline</h2><span id="f-count" role="status"></span>
      <button id="toggle-filters" aria-expanded="false" aria-controls="course-filters">Filter</button></div>
    <div id="course-filters" class="gym-filters" hidden role="group" aria-label="Filter exercises">
      ${tracks.length > 1 ? `<select id="f-track" aria-label="Track"><option value="">All tracks</option>${tracks.map((track) => `<option value="${esc(track)}">${esc(track)}</option>`).join("")}</select>` : ""}
      <div class="chips">${["", ...levels].map((level) => `<button class="tag" data-level="${level}">${esc(levelLabel(gym, level) || "All levels")}</button>`).join("")}</div>
      ${gym.levels ? `<select id="f-activity" aria-label="Activity type">
        <option value="">All activities</option><option value="questions">Questions</option><option value="coding">Coding</option>
      </select><button class="small-button" id="random-challenge" title="Try a random unsolved exercise in this selection">${studioIcon("shuffle")} Surprise me</button>` : ""}
      <label class="check"><input type="checkbox" id="f-unsolved"> Unsolved only</label>
      ${offerPhone ? `<label class="check" title="Questions to answer, choose, order, match or fill in, and short code exercises: little typing"><input type="checkbox" id="f-phone"> Good on a phone</label>` : ""}
      <button class="small-button ghost" id="clear-course" hidden>Clear filters</button>
    </div>
    ${gym.levels ? '<p id="level-progress" class="muted small" aria-live="polite"></p>' : ""}
    <div class="ex-list" id="ex-list"></div>
    </div>
    <div id="manage-host"></div>`;

  const tensorEntry = view.querySelector(".tensor-entry");
  if (tensorEntry) {
    import("./study-practice.js").then(({mountCoursePractice}) => {
      if (tensorEntry.isConnected) mountCoursePractice(tensorEntry,
        {...gym, problem_list:problems, progress:data.progress}, studySkills, mistakeBook);
    });
  }

  const $ = (id) => document.getElementById(id);
  function showList() {
    try {
      const { phone, ...perGym } = filters;
      localStorage.setItem(`gymhub:filters:${gym.id}`, JSON.stringify(perGym));
    } catch {}
    if ($("f-phone")) $("f-phone").checked = filters.phone;
    if ($("f-track")) $("f-track").value = filters.track;
    if ($("f-activity")) $("f-activity").value = filters.activity;
    $("f-unsolved").checked = filters.unsolved;
    const filtered = Boolean(filters.track || filters.level || filters.activity || filters.unsolved || filters.phone);
    $("clear-course").hidden = !filtered;
    $("toggle-filters").classList.toggle("on", filtered);
    $("toggle-filters").textContent = filtered ? "Filter · On" : "Filter";
    view.querySelectorAll("[data-level]").forEach((chip) => {
      const selected = chip.dataset.level === filters.level;
      chip.classList.toggle("on", selected);
      chip.setAttribute("aria-pressed", String(selected));
    });
    const shown = problems.filter(
      (problem) =>
        (!filters.track || (problem.track || "") === filters.track) &&
        (!filters.level || problem.difficulty === filters.level) &&
        matchesActivity(problem, filters.activity) &&
        (!filters.unsolved || !problem.status.solved) &&
        (!filters.phone || goodOnPhone(problem))
    );
    const levelPractice = gym.levels && filters.level ? practice.filter(p => p.difficulty === filters.level) : practice;
    const target = shown.find(p => !p.warmup && !p.status.solved);
    const label = gym.levels && filters.level ? levelLabel(gym, filters.level) : "";
    const started = path.some(p => p.status.solved);
    const samples = Object.entries(gym.sample_sections || {});
    $("gym-next").innerHTML = samples.length
      ? `<span class="sample-sections">${samples.map(([name, slug]) =>
        `<a class="button" href="${courseHref(gymId, slug)}">Preview ${esc(name)} ${studioIcon("arrow")}</a>`).join("")}</span>`
      : target
      ? `<a class="button" href="${href(target)}" title="${esc(target.title)}">${started ? "Continue" : "Start"}${label ? " " + esc(label) : ""} ${studioIcon("arrow")}</a>`
      : !next || shown.length ? `<span class="badge good">${next ? "Selection complete" : "all solved"}</span>` : "";
    if (gym.levels) {
      const pool = shown.filter(p => !p.warmup && p.kind !== "lesson" && !p.status.solved && !p.slug.startsWith("transfer_"));
      $("random-challenge").disabled = !pool.length;
      $("random-challenge").onclick = () => {
        if (pool.length) location.hash = href(pool[Math.floor(Math.random() * pool.length)]);
      };
      $("level-progress").hidden = !label;
      $("level-progress").textContent = label
        ? `${label} · ${levelPractice.filter(p => p.status.solved).length} of ${levelPractice.length} solved across all topics`
        : "";
    }
    const row = (problem) => `<a class="ex-row${problem === target ? " next" : ""}" href="${href(problem)}">
        <span class="mark ${problem.status.cls}${problem.status.changed ? " tests-changed" : ""}" title="${esc(problem.status.title)}" aria-label="${esc(problem.status.title)}">${problem.status.cls === "none" ? activityIcon(problem.kind) : problem.status.mark}${problem.status.changed ? "*" : ""}</span>
        <span class="ex-title">${esc(problem.title)}${medalTag(medalOf(problem))}${exerciseCoach.level(data.mastery?.[problem.slug]) ? ` <span class="badge good">${exerciseCoach.level(data.mastery[problem.slug])}</span>` : ""}${problem.warmup ? ` <span class="badge">example</span>` : ""}${bosses[problem.track || ""] === problem ? ` <span class="badge boss" title="The track's finale: solve it to earn the track's badge">boss</span>` : ""}${problem === target ? ` <span class="badge run">Up next</span>` : ""}</span>
        <span class="ex-kind">${problem.locked ? "Sign in" : esc(courseKind(problem) || "Code")}</span>
        <span class="ex-duration">${problem.minutes ? studioIcon("clock") + Number(problem.minutes) + " min" : ""}</span>
        <span class="level ${esc(problem.difficulty)}">${esc(levelLabel(gym, problem.difficulty))}</span>
        ${studioIcon("arrow")}</a>`;
    const groups = filters.track ? [[filters.track, shown]] : tracks.map((track) => [track, shown.filter((problem) => (problem.track || "") === track)]);
    const trackHead = (track) => {
      const counted = levelPractice.filter((problem) => (problem.track || "") === track);
      const beaten = badges.includes(track);
      const done = beaten ? counted.length : counted.filter((problem) => problem.status.solved).length;
      const boss = bosses[track];
      const bossLine = boss ? (beaten
        ? `<span class="track-badge" title="You beat this track's boss">🏆 badge earned</span>`
        : `<a class="muted small" href="${href(boss)}" title="Already know this? Solve the boss and the whole track counts as done">Know it already? Try the boss →</a>`) : "";
      return `<summary class="track-head">
        <h3>${esc(track || "Activities")}</h3>
        ${counted.length ? `<span class="studio-progress"><progress aria-label="Track progress" value="${done}" max="${counted.length}"></progress>
          ${done} / ${counted.length} solved</span>` : ""}
        ${studioIcon("chevron")}</summary>
        <div class="track-info">${summaries[track] ? `<p class="track-summary">${esc(summaries[track])}</p>` : ""}${bossLine}${labLinksHtml(data.labLinks, track)}</div>`;
    };
    $("ex-list").innerHTML = groups.filter(([, items]) => items.length)
      .map(([track, items]) => {
        const rows = courseRows(items, row, story);
        if (!track && tracks.length === 1) return `<section class="panel course-track">${rows}</section>`;
        return `<details class="course-track" ${filtered || items.includes(target) ? "open" : ""}>
          ${trackHead(track)}${rows}</details>`;
      })
      .join("") || `<p class="panel muted">${problems.length ? "No activities match these filters." : "No exercises."}</p>`;
    const minutes = shown.reduce((sum, p) => sum + (Number(p.minutes) || 0), 0);
    const count = shown.length === problems.length ? shown.length : `${shown.length} of ${problems.length}`;
    $("f-count").textContent = `${count} ${problems.length === 1 ? "activity" : "activities"}${gym.levels && minutes ? " · ~" + minutes + " min" : ""}`;
  }
  showList();
  $("toggle-filters").onclick = () => {
    const panel = $("course-filters");
    panel.hidden = !panel.hidden;
    $("toggle-filters").setAttribute("aria-expanded", String(!panel.hidden));
  };
  $("clear-course").onclick = () => {
    if (filters.phone) writePhoneFilter(false);
    Object.assign(filters, {track:"", level:"", activity:"", unsolved:false, phone:false});
    showList();
    view.querySelector("#f-track, [data-level]")?.focus();
  };
  $("f-track")?.addEventListener("change", (event) => {
    filters.track = event.target.value;
    showList();
  });
  $("f-activity")?.addEventListener("change", (event) => {
    filters.activity = event.target.value;
    showList();
  });
  $("f-unsolved").addEventListener("change", (event) => {
    filters.unsolved = event.target.checked;
    showList();
  });
  $("f-phone")?.addEventListener("change", (event) => {
    filters.phone = event.target.checked;
    writePhoneFilter(filters.phone);
    showList();
  });
  view.querySelectorAll("[data-level]").forEach((chip) =>
    chip.addEventListener("click", () => {
      filters.level = chip.dataset.level;
      filters.activity = "";
      showList();
    })
  );
  $("fork-gym")?.addEventListener("click", () => forkGym(gym.id, gym.title));
  $("report-gym")?.addEventListener("click", () => reportGym(gym, $("report-gym")));
  if (manages) renderManage(gym, $("manage-host")).catch(() => {});
  $("leave-gym")?.addEventListener("click", async () => {
    if (!confirm(`Leave "${gym.title}"? It disappears from your gyms. Your progress is kept if you join again.`)) return;
    await api(`/api/gyms/${encodeURIComponent(gym.id)}/leave`, { method: "POST" });
    location.hash = "#/gyms";
  });
}

// ---------- exercise ------------------------------------------------------------------------------

function loadMonaco() {
  if (state.monaco) return Promise.resolve(state.monaco);
  return new Promise((resolve, reject) => {
    window.MonacoEnvironment = {
      getWorkerUrl() {
        const source = `self.MonacoEnvironment={baseUrl:'${MONACO_BASE}/'};importScripts('${MONACO_BASE}/vs/base/worker/workerMain.js');`;
        return `data:text/javascript;charset=utf-8,${encodeURIComponent(source)}`;
      },
    };
    require.config({ paths: { vs: `${MONACO_BASE}/vs` } });
    require(["vs/editor/editor.main"], () => {
      state.monaco = window.monaco;
      resolve(window.monaco);
    }, reject);
  });
}

// ---------- phones and touch screens (issue #112) ------------------------------------------------

// A phone-sized or touch-first screen: Monaco types badly there, and the IDE view does not fit.
function smallScreen() {
  return window.matchMedia("(max-width: 640px), (pointer: coarse)").matches;
}

// "plain" (a textarea) or "full" (Monaco). The viewer's own choice wins; otherwise plain on small screens.
function editorKind() {
  try {
    const chosen = localStorage.getItem("gymhub:editor");
    if (chosen === "plain" || chosen === "full") return chosen;
  } catch {}
  return smallScreen() ? "plain" : "full";
}

function setEditorKind(kind) {
  try {
    localStorage.setItem("gymhub:editor", kind);
  } catch {}
}

// A plain code editor: a monospace textarea with no autocorrect, Tab and Shift+Tab indenting, and
// Enter keeping the indent. It offers the part of Monaco's editor API that the exercise page and the
// custom cases use, so either can sit behind the same code.
//   commands: {run, test, save} for Ctrl/Cmd+Enter, Ctrl/Cmd+Shift+Enter and Ctrl/Cmd+S.
function createPlainEditor(host, { value = "", label = "Code", minHeight = 200, commands = {}, language, runtime } = {}) {
  host.classList.add("plain-host");
  host.innerHTML = `<textarea class="plain-editor" aria-label="${esc(label)}" spellcheck="false" autocomplete="off"
    autocorrect="off" autocapitalize="off" wrap="off" enterkeyhint="enter"></textarea>`;
  const area = host.querySelector("textarea");
  const listeners = [];
  let escaped = false; // Escape, then Tab: leave the editor instead of indenting (no keyboard trap)
  let before = null; // the text before the last executeEdits, for trigger("…", "undo")
  const INDENT = "    ";

  const fit = () => {
    area.style.height = "auto";
    area.style.height = `${Math.max(area.scrollHeight + 2, minHeight)}px`;
  };
  const changed = () => {
    fit();
    listeners.forEach((listener) => listener());
  };
  // Through the browser's own editing, so its undo (Ctrl+Z, shake to undo) keeps working.
  const insert = (text) => {
    if (area.readOnly) return;
    if (!document.execCommand?.("insertText", false, text)) {
      area.setRangeText(text, area.selectionStart, area.selectionEnd, "end");
      changed();
    }
  };
  let suggestions;
  if (language) {
    import("./plain-suggestions.js").then(({mountSuggestions}) => {
      if (host.contains(area)) suggestions = mountSuggestions(area, language, insert, runtime);
    }).catch(error => console.warn("Code suggestions unavailable", error));
  }
  const lineStart = (position) => position === 0 ? 0 : area.value.lastIndexOf("\n", position - 1) + 1;

  function toggleComments(marker) {
    const {value, selectionStart: start, selectionEnd: end, selectionDirection} = area;
    const first = lineStart(start);
    // A selection ending at column zero leaves that last line untouched.
    const newline = value.indexOf("\n", Math.max(start, end - 1));
    const last = newline < 0 ? value.length : newline;
    const lines = value.slice(first, last).split("\n");
    const nonblank = lines.filter(line => line.trim());
    if (!nonblank.length && lines.length > 1) return;
    const remove = nonblank.length && nonblank.every(line => line.trimStart().startsWith(marker));
    let offset = first, from = start, to = end;
    const updated = lines.map(line => {
      const body = line.trimStart();
      const indent = line.length - body.length;
      const at = offset + indent;
      offset += line.length + 1;
      if (!body && lines.length > 1) return line;
      const cut = remove ? marker.length + Number(body[marker.length] === " ") : 0;
      const prefix = remove ? "" : marker + " ";
      // Map both ends through the edit, including a caret inside a removed prefix.
      const shift = pos => pos < at ? 0 : prefix.length - Math.min(cut, pos - at);
      from += shift(start);
      to += shift(end);
      return line.slice(0, indent) + prefix + body.slice(cut);
    });
    area.setSelectionRange(first, last);
    insert(updated.join("\n"));
    area.setSelectionRange(from, to, selectionDirection);
  }

  area.addEventListener("input", changed);
  area.addEventListener("keydown", (event) => {
    const mod = event.ctrlKey || event.metaKey;
    if (event.key === "Escape") {
      escaped = true;
      return;
    }
    if (mod && language && !event.altKey && !event.isComposing &&
        (event.key === "/" || (event.code === "Slash" && !event.shiftKey))) {
      event.preventDefault();
      toggleComments(["cpp", "cuda", "rust", "rattle"].includes(language()) ? "//" : "#");
    } else if (mod && event.key === "Enter") {
      event.preventDefault();
      (event.shiftKey ? commands.test : commands.run)?.();
    } else if (mod && event.key.toLowerCase() === "s" && commands.save) {
      event.preventDefault();
      commands.save();
    } else if (event.key === "Tab" && !mod && !event.altKey && !escaped) {
      event.preventDefault();
      const start = lineStart(area.selectionStart);
      if (event.shiftKey) {
        const remove = area.value.slice(start, start + INDENT.length).match(/^ {0,4}/)[0].length;
        if (!remove) return;
        const caret = area.selectionStart;
        area.setSelectionRange(start, start + remove);
        insert("");
        area.setSelectionRange(Math.max(start, caret - remove), Math.max(start, caret - remove));
      } else insert(INDENT);
    } else if (event.key === "Enter" && !mod && !event.shiftKey && !event.altKey && !event.isComposing && event.keyCode !== 229) {
      // Keep the indent, one level more after a line that opens a block (Python ":" or a "{").
      const start = lineStart(area.selectionStart);
      const line = area.value.slice(start, area.selectionStart);
      const indent = line.match(/^[ \t]*/)[0] + (/[:{\[(]\s*$/.test(line) ? INDENT : "");
      event.preventDefault();
      insert(`\n${indent}`);
    }
    if (event.key !== "Tab") escaped = false;
  });

  const api = {
    textarea: area,
    getValue: () => area.value,
    setValue(text) {
      area.value = text ?? "";
      changed();
    },
    onDidChangeModelContent(listener) {
      listeners.push(listener);
      return { dispose: () => listeners.splice(listeners.indexOf(listener), 1) };
    },
    focus: () => area.focus(),
    getModel: () => ({ getFullModelRange: () => null }),
    executeEdits(_source, edits) {
      before = area.value;
      api.setValue(edits.map((edit) => edit.text).join(""));
    },
    pushUndoStop() {},
    trigger(_source, command) {
      if (command === "undo" && before !== null) {
        api.setValue(before);
        before = null;
      }
    },
    layout: fit,
    dispose() { suggestions?.(); host.innerHTML = ""; },
  };
  area.value = value;
  requestAnimationFrame(fit);
  return api;
}

function mountTransformerProject(host, gym, problem, model, output) {
  if (gym !== "distributed-gpu" || !problem.slug.startsWith("dist_transformer_") || !model) return;
  const slot = document.createElement("div");
  host.prepend(slot);
  import("/static/transformer-project.js").then(project => project.mount(slot, problem, model, output))
    .catch(() => { slot.textContent = "Project tools unavailable. Your editor is still usable."; });
}

// Older unscoped drafts have no reliable owner. Keep them out of every member editor.
function draftKey(gym, slug, lang, uid = state.me.user.uid) {
  return `gymhub:draft:${uid}:${gym}:${slug}:${lang}`;
}

function languageKey(gym) {
  return state.guest ? "gymhub:guest:v1:lang:" + gym : "gymhub:lang:" + state.me.user.uid + ":" + gym;
}

function readDraft(gym, slug, lang) {
  try {
    return JSON.parse(localStorage.getItem(draftKey(gym, slug, lang)) || "null");
  } catch {
    return null;
  }
}

function writeDraft(gym, slug, lang, draft) {
  try {
    if (draft) localStorage.setItem(draftKey(gym, slug, lang), JSON.stringify(draft));
    else localStorage.removeItem(draftKey(gym, slug, lang));
  } catch {
    /* storage unavailable: drafts just are not kept */
  }
}

const flashHardware = {fp16_tiles:"FP16", hopper:"TMA", blackwell:"Warp split"};

// Each group shares one grader and workload. Use the signed-in
// learner's existing best medians, never a time from a different language or GPU.
function flashComparison(root, gym, slug, lang, data) {
  // Seven timed iterations of each bundled reference on Modal T4, 2026-12-13.
  const example = {triton: [14.6847, 4.5222, 5.5632, 5.5150], cuda: [82.7703, 7.7669, 7.7763, 7.8247]};
  const native = Object.hasOwn(flashHardware, slug);
  if (state.guest && native) return;
  const stages = native ? Object.keys(flashHardware) : ["fa1", "fa2", "fa3", "fa4"];
  const label = key => native ? flashHardware[key] : key.toUpperCase();
  if (gym !== "flash-kernels" || !stages.includes(slug) || !root || !data) return;
  const previous = root.querySelector(".fa-compare");
  if (previous?.records === data.bests && previous?.dataset.lang === lang) return;
  const panel = document.createElement("section");
  panel.className = "fa-compare";
  panel.dataset.lang = lang;
  panel.records = data.bests;
  panel.setAttribute("aria-label", "FlashAttention benchmark comparison");
  panel.innerHTML = `<strong>Benchmarks · ${lang === "cuda" ? "CUDA" : "Triton"}</strong>
    <div class="small muted">${native ? "Full FP16 · 8 × 4096 × 64 · FP32 accumulation" : "Full FP32 · 8 × 1024 × 64"}</div>
    ${native ? '<div class="small">Pick a card in Run on, then Bench. Warp split requires B200.</div>' :
      '<details class="small"><summary>Why can FA2 win?</summary>The T4 examples use FP32 teaching kernels. FA3 keeps an extra score tile live and FA4 adds a branch. On T4 that work can cost more than it saves. The CUDA medians for FA2–FA4 differ by less than 1%. <a href="#/gym/flash-attention/fp16_tiles">Try Hopper and Blackwell →</a></details>'}
    <div class="fa-options">
      <label>Results <select class="fa-device"></select></label>
      <label>Compare to <select class="fa-reference">${stages.map(s => `<option value="${s}">${label(s)}</option>`).join("")}</select></label>
    </div>
    <div class="fa-results" aria-live="polite">Loading results…</div>`;
  const device = panel.querySelector(".fa-device");
  const reference = panel.querySelector(".fa-reference");
  const results = panel.querySelector(".fa-results");
  const oldSelection = previous?.querySelector(".fa-device")?.selectedOptions[0];
  const lastDevice = oldSelection?.dataset.example ? null : oldSelection?.value;
  reference.value = previous?.querySelector(".fa-reference")?.value || stages[0];
  if (previous) previous.replaceWith(panel);
  else {
    // A guest has no results to compare yet. Say what the task is before showing example timings.
    const steps = state.guest && root.querySelector("ol");
    if (steps) steps.before(panel);
    else root.prepend(panel);
  }

  async function load() {
    try {
      const records = await Promise.all(stages.map(s => state.guest || s === slug ? data :
        api(`/api/gyms/flash-kernels/problems/${s}`)));
      if (!panel.isConnected) return;
      if (!state.guest && records.some(r => !r.problem.tests_hash || r.problem.tests_hash !== data.problem.tests_hash)) {
        results.textContent = "The workloads differ. Refresh to check for a course update.";
        return;
      }
      const rows = records.map(r => r.bests?.[lang] || {});
      const devices = [...new Set(rows.flatMap(row => Object.keys(row)))];
      const latest = gpu => Math.max(...rows.map(row => row[gpu]?.at || 0));
      devices.sort((a, b) => latest(b) - latest(a));
      device.replaceChildren(...devices.map(gpu => new Option(gpu, gpu)));
      if (!devices.length && !state.guest) device.add(new Option("Your runs", ""));
      const sample = new Option("Example · T4", "");
      sample.dataset.example = "true";
      if (!native) device.add(sample);
      if (devices.includes(lastDevice)) device.value = lastDevice;
      function draw() {
        const demo = !native && sample.selected;
        const times = demo ? example[lang] : rows.map(row => row[device.value]?.ms);
        const valid = t => Number.isFinite(t) && t > 0;
        const base = times[stages.indexOf(reference.value)];
        const slowest = Math.max(0, ...times.filter(valid));
        const fastest = Math.min(...times.filter(valid));
        const count = times.filter(valid).length;
        const lines = stages.map((s, i) => {
          const ms = times[i];
          const unavailable = native && s === "blackwell" && device.value.includes("H100");
          const ratio = valid(ms) && valid(base) ? (base / ms).toFixed(2) + "×" : "—";
          return `<a class="fa-result${count > 1 && ms === fastest ? " fa-fast" : ""}" href="#/gym/flash-attention/${s}"
            ${slug === s ? 'aria-current="step"' : ""}>
            <b>${label(s)}</b>
            <span>${valid(ms) ? ms.toFixed(4) + " ms" : unavailable ? "B200 only" : "Awaiting bench"}</span><b>${ratio}</b>
            <span class="fa-track"><span style="width:${valid(ms) ? 100 * ms / slowest : 0}%"></span></span>
          </a>`;
        });
        const hint = !valid(base) ? `Bench ${label(reference.value)} on this GPU to unlock speedups.` :
          `Shorter is faster. Above 1× beats ${label(reference.value)}.`;
        const source = demo ? "Example · reference kernels on Modal T4 · median of 7 runs" : "Your best median per stage";
        results.innerHTML = `<div class="small muted">${source}</div>` + lines.join("") + `<div class="small muted">${count}/${stages.length} measured · ${hint}</div>`;
      }
      device.onchange = reference.onchange = draw;
      draw();
    } catch {
      results.innerHTML = 'Could not load benchmarks. <button type="button">Retry</button>';
      results.querySelector("button").onclick = load;
    }
  }
  load();
}

function preferredLang(gym, problem) {
  try {
    const saved = localStorage.getItem(languageKey(gym));
    if (saved && problem.langs.includes(saved)) return saved;
  } catch {}
  return problem.langs[0];
}

async function renderProblem(gymId, slug, review = false, prep = false) {
  const scope = state.selectionScope;
  const origin = slug;
  const url = `/api/gyms/${encodeURIComponent(gymId)}/problems/${encodeURIComponent(slug)}`;
  const week = review && location.hash === flashJourney.check;
  const scratchKey = "gymhub:check:" + JSON.stringify([state.me?.user.uid, gymId, origin]) + (week ? ":week" : "");
  let saved;
  if (review) {
    try { saved = JSON.parse(sessionStorage.getItem(scratchKey)); } catch {}
  }
  let data;
  try {
    data = state.guest ? publicLibrary.detail() : review ? await api(url + "/independent-check?resume=" +
      encodeURIComponent(saved?.id || "") + (week ? "&flash_week=true" : ""), {method:"POST", body:"{}"}) : await api(url);
  } catch (error) {
    if (flashJourney.matches(gymId, slug) && [403,404].includes(error.status)) {
      if (state.selectionScope === scope) view.innerHTML = `<section class="studio panel"><h2>FlashAttention</h2>
        <p>CPU grading is unavailable for this account. You can still explore the two-block merge in the paper.</p>
        <a href="#/papers/flash-attention/quick/equation">Open the interactive example →</a></section>`;
      return;
    }
    if (!week || error.status !== 409) throw error;
    if (state.selectionScope === scope) view.innerHTML = `<section class="studio panel"><h2>FlashAttention · Seven-day check</h2>
      <p>${esc(error.message)}</p><a href="${flashJourney.link(false)}">Open the CPU exercise →</a></section>`;
    return;
  }
  if (state.selectionScope !== scope) return;
  const { problem, gym } = data;
  if (review) slug = problem.slug;
  else Object.assign(scope, {gym:gymId, reading:problem, coding:!problem.kind || problem.kind === "code"});
  if (problem.kind && problem.kind !== "code") return renderQuestion(gymId, slug, data);
  // The IDE view needs a wide screen; phones get the simple page whatever was chosen on a desktop.
  if (!state.guest && viewMode() === "ide" && !review && !prep && !smallScreen()) return renderIde(gymId, slug);
  setCrumbs([["Learn", "#/gyms"], [flashCourse.canonical(gymId) === flashCourse.id ? flashCourse.title : gym.title || gymId, `#/gym/${flashCourse.canonical(gymId)}`], [problem.title, null]]);
  const langMeta = Object.fromEntries((gym.langs || []).map((lang) => [lang.id, lang]));
  let lang = preferredLang(gymId, problem);
  let current = problem.current || {};
  let plain = editorKind() === "plain";
  // Gyms with medals race the baseline: Bench sits beside Submit, with an optional bet.
  const raced = Boolean(data.medals?.thresholds && problem.benchable);
  // Review: solve again from the starter. Drafts are kept apart and the saved solution is never touched.
  if (review) current = { ...(problem.starters || {}) };
  let checkPassed = false, refreshCoach;
  // Preserve a scratch attempt across reloads and editor changes in this tab.
  // Leaving the check or passing it retires the scratch copy, never the practice draft.
  let scratch = new Map();
  function clearScratch() {
    try { sessionStorage.removeItem(scratchKey); } catch {}
  }
  if (review) {
    if (saved?.id === data.check_id && Array.isArray(saved.drafts)) scratch = new Map(saved.drafts);
    state.disposers.push(() => { if (location.hash !== (week ? flashJourney.check : exerciseCoach.path(gymId, origin))) clearScratch(); });
  }
  let hintsShown = Math.max(0, data.progress?.hints_seen || 0);

  view.innerHTML = `
    <div class="workspace${plain ? " plain" : ""}">
      <section class="left panel" id="problem-pane">
        <div class="tabs" id="tabs">
          <button data-tab="statement" class="active" aria-pressed="true">Problem</button>
          ${review ? "" : '<button data-tab="hints" aria-pressed="false" aria-controls="tab-hints">Help</button>'}
        </div>
        <div id="tab-statement" class="tab markdown">${activityStatement(problem)}
          <div id="ladder-host"></div>
          <div class="q-head">${activityLabel(gym, problem)}${exerciseMeta(problem)}</div></div>
        <div id="tab-hints" class="tab hidden">
          <div id="hint-list"></div>
          ${review ? "" : `<div class="help-actions">
            <button data-tab="tutor">Coach</button>
            ${problem.editorial || problem.editorial_locked ? '<button data-tab="editorial">Editorial</button>' : ""}
          </div>`}
        </div>
        <div id="tab-editorial" class="tab hidden"></div>
        <div id="tab-history" class="tab hidden"></div>
        <div id="tab-tutor" class="tab hidden"></div>
        <div id="tab-leaderboard" class="tab hidden"></div>
      </section>
      <div class="pane-grip" id="problem-grip"></div>
      <section class="right">
        <div class="toolbar">
          <select id="lang" aria-label="Programming language" ${problem.langs.length > 1 ? "" : "hidden"}>${problem.langs.map((id) => `<option value="${esc(id)}">${esc(langMeta[id]?.label || id)}</option>`).join("")}</select>
          <span id="lang-status" class="muted small"></span>
          <div class="spacer"></div>
          <select id="run-on" class="run-on hidden" aria-label="Run on"></select>
          <button id="btn-run" title="Ctrl/Cmd+Enter: run every case on the code in the editor and show each output. Nothing is saved or recorded.">${studioIcon("play")}Run</button>
          ${raced ? `<label class="bet" title="Optional: before you bench, guess your speed as a multiple of the baseline's (1 = as fast). The result shows your guess beside the measurement."><span>bet</span><input id="bet" type="number" inputmode="decimal" min="0.01" max="100" step="0.05" placeholder="0.8"><span>x</span></label>
          <button id="btn-bench" title="Time your kernel against ${esc(data.medals.mine?.baseline || "the baseline")} on the same machine: silver and gold medals">Bench</button>` : ""}
          <button id="btn-test" class="primary" title="Ctrl/Cmd+Shift+Enter: save the file, run the full tests, record progress">Submit ${studioIcon("arrow")}</button>
          <details class="menu" id="more-menu"><summary title="More actions" aria-label="More actions">⋯</summary><div>
            ${!review && !state.guest ? '<button data-tab="history">Runs</button>' : ""}
            ${!review && gym.leaderboard && problem.benchable ? '<button data-tab="leaderboard">Leaderboard</button>' : ""}
            ${review ? "" : quickRefresher.button(gymId + "/" + slug, lang)}
            <button id="btn-try" class="hidden">Try examples in browser</button>
            ${raced ? "" : `<button id="btn-bench" ${problem.benchable ? "" : 'class="hidden" disabled'} title="Time the solution against the reference">Bench</button>`}
            ${gym.runtime === "gpu_gym" && problem.benchable ? `<label class="profile-toggle menu-check" title="After the benchmark, profile one call with Nsight Compute: occupancy, memory and SM load, the main warp stall. Slow."><input type="checkbox" id="bench-profile"> Profile the bench with Nsight Compute</label>` : ""}
            <button id="btn-save" title="Ctrl/Cmd+S: write the file on your machine without running it">Save <span class="muted small">Ctrl/Cmd+S</span></button>
            <button id="btn-cases" title="Your own test cases for Run">Custom cases <span id="cases-count" class="muted"></span></button>
            ${plain ? "" : vimMenuButton}
            <button id="btn-editor-kind" title="Remembered in this browser">${plain ? "Use the full editor" : "Use the plain editor"}</button>
            ${smallScreen() || prep || review ? "" : `<button id="btn-ide" title="Switch to the VS Code-style workspace (remembered in this browser)">Open in IDE view</button>`}
            <hr>
            <button id="btn-machine">Load the file from my machine</button>
            <button id="btn-starter">Reset to starter</button>
          </div></details>
          <div id="banner" class="pass-banner" role="status"></div>
        </div>
        <div id="draft-notice" class="banner hidden"></div>
        <div id="editor" class="editor" aria-label="Your solution"></div>
        <div class="pane-grip" id="output-grip"></div>
        <div id="cases-host" class="cases hidden"></div>
        <div class="output-head">${studioIcon("terminal")}<span id="job-status" class="muted">Output</span><div class="spacer"></div>
          <button id="btn-cancel" class="ghost hidden">Cancel</button></div>
        <pre id="output" class="output"></pre>
      </section>
    </div>`;

  const $ = (id) => document.getElementById(id);
  bindPaneGrip($("problem-grip"), $("problem-pane"), "Problem", 240, 440);
  if (!plain) bindPaneGrip($("output-grip"), $("output"), "Output", 80, 160, $("editor"));
  function setOutputVisible(show) {
    $("output").classList.toggle("hidden", !show);
    $("output-grip").classList.toggle("hidden", !show);
  }
  if (review) {
    const title = week ? "Seven-day check" : data.mastery_check ? "Mastery check" : "Independent check";
    setCrumbs([["Home", "#/"], [title, null]]);
    $("btn-test").title = "Check in a scratch copy without changing your saved solution";
    $("editor").insertAdjacentHTML("beforebegin", `<div class="review-note"><span id="check-instructions"><b>${title} · ${esc(data.origin_title)}</b>
      ${origin !== slug ? `Apply what you learned to ${esc(problem.title)}. ` : ""}
      Work from the starter without hints or AI. Coach is available after you pass. Submit keeps your saved solution intact.</span>
      <a href="#/gym/${encodeURIComponent(gymId)}/${encodeURIComponent(slug)}">Return to practice</a>
      <button class="ghost small-button" id="copy-check">Copy attempt</button></div>`);
    $("copy-check").onclick = async event => {
      const button = event.currentTarget;
      try {
        await navigator.clipboard.writeText(editor.getValue());
        button.textContent = "Copied";
        setTimeout(() => button.textContent = "Copy attempt", 2000);
      } catch { button.textContent = "Select and copy manually"; }
    };
    for (const id of ["btn-save", "btn-bench", "btn-machine", "btn-starter", "bench-profile"]) $(id)?.closest("label, button")?.classList.add("hidden");
  }
  $("lang").value = lang;
  if (!data.owner) $("btn-machine").textContent = "Reload my saved code";
  if (state.guest) {
    for (const id of ["btn-cases", "btn-machine", "btn-ide", "bench-profile"])
      $(id)?.closest("button, label")?.classList.add("hidden");
    $("btn-save").title = "Save this draft in this browser";
    $("btn-test").title = "Sign in to submit for full testing";
    $("tab-tutor").innerHTML = publicLibrary.gate("use Coach");
  } else if (!state.me?.can_run) {
    for (const id of ["btn-run", "btn-test", "btn-bench"]) {
      $(id).disabled = true;
      $(id).title = "Running code is not enabled for members yet.";
    }
    $("output").textContent =
      "You can read, edit and save your code. Running it is not enabled for members on this board yet; ask an admin.";
  }

  const merge = !review && flashJourney.matches(gymId, slug);
  if (merge) flashJourney.exercise($("tab-statement"), data.flash_week);
  if (week) $("btn-cases").hidden = true;

  // Tabs
  if (!review && gym.levels) studyPlans.problemChat($("tab-statement"), problem, gymId);
  for (const host of [$("tabs"), $("tab-hints").querySelector(".help-actions"), $("more-menu")]) {
    host?.addEventListener("click", event => {
      const button = event.target.closest("button[data-tab]");
      if (button) showTab(button.dataset.tab);
    });
  }

  function renderHints() {
    const hints = problem.hints || [];
    if (!hints.length) {
      $("hint-list").innerHTML = `<p class="muted">This exercise has no hints.</p>`;
      return;
    }
    const shown = hints
      .slice(0, hintsShown)
      .map((hint, index) => `<div class="hint"><h4>Hint ${index + 1} of ${hints.length}</h4>${md(hint)}</div>`)
      .join("");
    const more =
      hintsShown < hints.length
        ? `<button id="btn-hint">Reveal hint ${hintsShown + 1}</button>`
        : `<p class="muted">That was the last hint.</p>`;
    $("hint-list").innerHTML = shown + more;
    const button = $("btn-hint");
    if (button)
      button.addEventListener("click", () => {
        studySkills.noteHelp("answer/#/gym/"+gymId+"/"+slug,location.hash,"hint");
        hintsShown++;
        renderHints();
        if (state.guest) return publicLibrary.hint(data.progress, hintsShown);
        api("/api/jobs", { method: "POST", body: JSON.stringify({ gym: gymId, slug, action: "hint", options: { count: hintsShown } }) }).catch(() => {});
      });
  }
  if (!review) renderHints();

  let submissions = data.jobs;

  // Leaderboard (gymhub/leaderboard.py): best bench per person, for one language and GPU.
  async function renderLeaderboard(choice = {}) {
    const host = $("tab-leaderboard");
    if (!host) return;
    const params = new URLSearchParams({ lang: choice.lang ?? lang, ...(choice.hardware ? { hardware: choice.hardware } : {}) });
    host.dataset.query = params.toString();
    try {
      const board = await api(`/api/gyms/${encodeURIComponent(gymId)}/problems/${encodeURIComponent(slug)}/leaderboard?${params}`);
      if (host.dataset.query !== params.toString()) return;
      const select = (name, values, current, label) =>
        `<label>${label}<select data-board="${name}">${values.map(v => `<option ${v === current ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label>`;
      const filters = board.langs.length && board.hardwares.length
        ? `<div class="board-filters">${select("lang", board.langs, board.lang, "Language")}${select("hardware", board.hardwares, board.hardware, "Hardware")}</div>` : "";
      const rows = board.entries.map(e => `<tr class="${e.me ? "me" : ""}"><td>${envRank(e.rank)}</td>
        <td><strong>${esc(e.name)}</strong>${e.me ? ' <span class="contest-you">You</span>' : ""}<small>${ago(e.at)}</small></td>
        <td class="mono">${formatMs(e.ms, 4)}</td></tr>`).join("");
      host.innerHTML = filters + (board.total
        ? `<div class="contest-stats">${board.total} ${board.total === 1 ? "person" : "people"}${board.me ? `<b class="contest-you">Your rank #${board.me.rank}</b>` : ""}</div>
          <table class="table leaderboard"><thead><tr><th>Rank</th><th>Entrant</th><th>Median time</th></tr></thead><tbody>${rows}</tbody></table>
          <p class="muted small">Fastest median per person on the same GPU. Only trusted machines count.</p>`
        : envEmpty("No benchmark results yet", filters ? "Try another language or hardware combination." : "Benchmark a passing solution on a trusted machine to enter the leaderboard."));
      host.querySelectorAll("[data-board]").forEach(s =>
        s.addEventListener("change", () => renderLeaderboard({ focus: s.dataset.board, lang: host.querySelector('[data-board="lang"]').value, hardware: host.querySelector('[data-board="hardware"]').value }))
      );
      if (choice.focus) host.querySelector(`[data-board="${choice.focus}"]`)?.focus();
    } catch (error) {
      if (host.dataset.query === params.toString()) host.innerHTML = `<p class="error-text">${esc(error.message)}</p>`;
    }
  }
  function showTab(tab) {
    if ($("problem-pane").classList.contains("hidden")) {
      document.querySelector('.workspace.editor-focus [data-layout="focus"]')?.click();
      if ($("problem-pane").classList.contains("hidden")) document.querySelector('[data-layout="problem"]')?.click();
    }
    for (const button of $("tabs").querySelectorAll("[data-tab]")) {
      const active = button.dataset.tab === tab;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    }
    const panel = $(`tab-${tab}`);
    $("problem-pane").querySelectorAll(":scope > .tab").forEach(node => node.classList.toggle("hidden", node !== panel));
    $("problem-pane").scrollTop = 0;
    if (tab === "tutor") refreshCoach?.();
    if (tab === "leaderboard") renderLeaderboard();
    if (tab === "editorial") refreshEditorial(panel, gymId, slug, problem);
    panel.tabIndex = -1;
    panel.focus({preventScroll:true});
  }

  function renderHistory(jobs) {
    submissions = jobs;
    $("tab-history").innerHTML = jobs.length
      ? `<p class="muted small">Your submissions. Click a row for its output; <b>Code</b> shows what was submitted, compares it, and can restore it.</p>
        <table class="table"><tbody>${historyRows(jobs)}</tbody></table>`
      : `<p class="muted">No submissions yet. Runs are not listed: they are never recorded.</p>`;
  }
  $("tab-history").addEventListener("click", (event) => {
    const code = event.target.closest("[data-code]");
    if (code) {
      loadMonaco().then((monaco) => openSubmission(monaco, code.dataset.code, submissions, {
        language: (id) => langMeta[id]?.editor || "python",
        current: (id) => (id === lang ? editor.getValue() : current[id] ?? null),
        restore: (text, id) => {
          if (id !== lang) {
            lang = id;
            $("lang").value = id;
            loadLang();
          }
          editor.executeEdits("restore", [{ range: editor.getModel().getFullModelRange(), text }]);
          editor.pushUndoStop();
          editor.focus();
          showBanner("Restored a past submission into the editor. It is an unsaved draft until you Save or Submit.", [
            { label: "Undo", run: () => { editor.trigger("restore", "undo"); showBanner(null); } },
          ]);
        },
      })).catch((error) => alert(error.message));
      return;
    }
    const row = event.target.closest("tr[data-job]");
    if (row) {
      setOutputVisible(true);
      showJob(row.dataset.job);
    }
  });
  if (!review) renderHistory(data.jobs);

  function updateLangStatus() {
    if (review) {
      $("lang-status").textContent = checkPassed ? "Check finished" : "Scratch attempt";
      return;
    }
    const s = langState({ exercises: { [slug]: data.progress } }, slug, lang);
    if (!review) flashComparison($("tab-statement"), gymId, slug, lang, data);
    const bests = Object.entries(data.bests?.[lang] || {})
      .sort((a, b) => a[1].ms - b[1].ms)
      .map(([hardware, best]) => `${formatMs(best.ms)} on ${hardware}`);
    const title = exerciseCoach.level(data.mastery) || (bests.length && s.cls === "good" ? "solved" : s.title);
    const changed = s.cls === "good" ? data.tests_changed?.[lang] : null;
    $("lang-status").innerHTML = (data.mastery?.independent_at ? `<span class="mark good">✓</span> ${esc(title)}`
      : `<span class="mark ${s.cls}">${s.mark}</span> ${esc(title)}`) +
      (changed ? ` <span class="tests-changed" title="Your passing submission ran against older tests">· tests changed since you solved${changed.version ? ` (on v${changed.version})` : ""}</span>` : "") +
      (bests.length ? ` <span class="muted" title="Best bench median per hardware">· ${esc(bests.join(" · "))}</span>` : "") +
      medalLine(data.medals, s.cls === "good");
  }
  updateLangStatus();
  function renderLadder() {
    const host = $("ladder-host");
    if (host) host.innerHTML = ladderHtml(problem.ladder, data.medals, `${gymId}/${slug}`);
  }
  renderLadder();
  $("ladder-host")?.addEventListener("click", (event) => {
    if (!event.target.closest("[data-ladder-peek]")) return;
    ladderPeek.add(`${gymId}/${slug}`);
    renderLadder();
  });

  // Editor: Monaco, or on phones a plain textarea (Monaco is not loaded at all then).
  const monaco = plain ? null : await loadMonaco().catch(error => {
    if (!state.guest) throw error;
    plain = true;
    $("editor").closest(".workspace").classList.add("plain");
    $("btn-editor-kind").textContent = "Use the full editor";
    return null;
  });
  if (state.selectionScope !== scope) return;
  if (monaco) registerCompletions(monaco);
  const dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const editor = plain
    ? createPlainEditor($("editor"), {
        label: `Your solution: ${problem.title}`,
        language: () => lang,
        commands: { run: () => submit("run"), test: () => submit("test"), save: () => submit("save") },
      })
    : monaco.editor.create($("editor"), {
    value: "",
    // Proofs in Rattle labs use these letters. Don't flag them as lookalikes of plain ones.
    unicodeHighlight: {allowedCharacters: {"ℕ": true, "ℤ": true, "𝓁": true, "×": true, "∷": true}},
    language: "python",
    theme: dark ? "vs-dark" : "vs",
    automaticLayout: true,
    minimap: { enabled: false },
    // Monaco 0.52 rejects pending word highlights on rapid navigation between exercises.
    occurrencesHighlight: "off",
    // Explicit metrics: Monaco sizes suggestion rows from what it measures, and a mismatch with the
    // font actually rendered (browser zoom, fallback fonts) clips the row text.
    fontFamily: 'Menlo, "SF Mono", "JetBrains Mono", "DejaVu Sans Mono", Consolas, monospace',
    fontSize: 14,
    lineHeight: 21,
    padding: { top: 12, bottom: 12 },
    suggestFontSize: 13,
    suggestLineHeight: 24,
    scrollBeyondLastLine: false,
    tabSize: 4,
    // Suggestion and hover popups render above the page, so the panel edges cannot clip them.
    fixedOverflowWidgets: true,
    quickSuggestions: { other: true, comments: false, strings: false },
    wordBasedSuggestions: "off",
    acceptSuggestionOnEnter: "smart",
    suggest: { showWords: false, preview: true, showSnippets: !review },
  });
  state.editor = editor;
  // Fonts can finish loading after the editor measured them; measure again so popups line up.
  if (monaco) document.fonts?.ready.then(() => monaco.editor.remeasureFonts());
  let suppress = false;

  const examples = state.guest && problem.examples
    ? guestPractice.examples(problem, editor, $("btn-run"), $("output"), ok => {
        publicLibrary.record(data.progress, "python", ok);
        updateLangStatus();
        $("banner").innerHTML = ok ? publicLibrary.passed(merge) : "";
      }) : null;
  const canTry = () => examples && lang === "python";
  const tryButton = state.guest ? {refresh() {
    examples?.stop();
    $("btn-run").textContent = canTry() ? "Run examples" : "Run";
    $("btn-run").title = canTry() ? "Run examples in this browser" : "Sign in for compute";
    $("output").textContent = canTry() ? "Run Python examples here. Drafts stay in this browser."
      : "Drafts stay in this browser. Sign in for compute and full tests.";
  }} : browserRun.attach($("btn-try"), $("output"), () => ({ problem, lang, code: editor.getValue() }),
    (text) => ($("job-status").textContent = text));
  if (state.guest) tryButton.refresh();
  else if (!state.me?.can_run && browserRun.available(problem, lang)) {
    $("output").textContent += "\nTry in browser runs the exercise's examples on your code right here.";
  }

  const cases = state.guest || week ? null : mountCases($("cases-host"), monaco, gymId, slug, problem.case_template, (count) => {
    $("cases-count").textContent = count ? `(${count})` : "";
  });
  state.disposers.push(() => cases?.dispose());
  try {
    if (cases && localStorage.getItem("gymhub:cases-open") === "1") $("cases-host").classList.remove("hidden");
  } catch {}
  $("btn-cases").addEventListener("click", () => {
    const hidden = $("cases-host").classList.toggle("hidden");
    try {
      localStorage.setItem("gymhub:cases-open", hidden ? "0" : "1");
    } catch {}
    cases?.layout();
  });

  function showBanner(html, actions = []) {
    const banner = $("draft-notice");
    if (!html) {
      banner.classList.add("hidden");
      return;
    }
    banner.innerHTML = `<span>${html}</span>` + actions.map((a, i) => `<button data-i="${i}" class="ghost">${esc(a.label)}</button>`).join("");
    banner.classList.remove("hidden");
    banner.querySelectorAll("button").forEach((b) => b.addEventListener("click", actions[Number(b.dataset.i)].run));
  }

  function setCode(text) {
    suppress = true;
    editor.setValue(text);
    suppress = false;
  }

  function loadLang() {
    quickRefresher.language(lang);
    if (!checkPassed) $("banner").replaceChildren();
    const machine = current[lang] ?? "";
    const draft = review || state.guest ? null : readDraft(gymId, slug, lang);
    // Nothing from a machine yet: begin from the starter (usually one solve(...) function).
    const start = machine || problem.starters?.[lang] || "";
    if (monaco) {
      completionModes.set(editor.getModel(), lang);
      monaco.editor.setModelLanguage(editor.getModel(), langMeta[lang]?.editor || "python");
    }
    if (state.guest) {
      setCode(publicLibrary.code(lang) ?? start);
    } else if (draft && draft.code !== machine) {
      setCode(draft.code);
      if (draft.base !== machine) {
        showBanner(draft.guest ? "Your guest draft differs from the file on your machine." :
          "The file on your machine changed since you started this draft.", [
          { label: "Use the machine's version", run: () => { writeDraft(gymId, slug, lang, null); loadLang(); } },
          { label: "Keep my draft", run: () => { writeDraft(gymId, slug, lang, { code: editor.getValue(), base: machine }); showBanner(null); } },
        ]);
      } else {
        showBanner(draft.guest ? "Guest draft restored in this browser. Still unsubmitted." : "Unsaved draft from this browser.", [
          { label: "Discard draft", run: () => { writeDraft(gymId, slug, lang, null); loadLang(); } },
        ]);
      }
    } else {
      if (!review) writeDraft(gymId, slug, lang, null);
      setCode(scratch.get(lang) ?? start);
      showBanner(null);
    }
    updateLangStatus();
  }
  loadLang();
  function mountCoach() {
    refreshCoach = exerciseCoach.mount($("tab-tutor"), gym, () => ({data, lang, code:editor.getValue(), shown:hintsShown}),
      () => { showTab("hints"); if (!hintsShown) $("btn-hint")?.click(); });
  }

  if (!state.guest && !review) mountCoach();

  function unlockReviewChat(banner) {
    // Stay on the scratch problem, which can differ from the scheduled exercise.
    gym.tutor = data.tutor_after_pass;
    $("tabs").insertAdjacentHTML("beforeend", '<button data-tab="tutor">Coach</button>');
    mountCoach();
    Object.assign(scope, {gym:gymId, reading:problem, coding:true});
    studyPlans.problemChat($("tab-statement"), problem, gymId);
    studyPlans.selectionTools(scope);
    if (exerciseCoach.canChat(gym, problem)) {
      const chat = document.createElement("button");
      chat.className = "review-chat";
      chat.textContent = "Chat with Coach";
      chat.onclick = () => {
        showTab("tutor");
        const input = $("tab-tutor").querySelector("textarea");
        input.focus({preventScroll:true});
        input.scrollIntoView({block:"center"});
      };
      banner.append(chat);
    }
  }

  function saveGuestDraft() {
    try { localStorage.setItem(languageKey(gymId), lang); } catch {}
    $("job-status").textContent = publicLibrary.saveCode(lang, editor.getValue())
      ? "Draft saved in this browser" : "Draft couldn’t be saved";
  }
  editor.onDidChangeModelContent(() => {
    if (suppress) return;
    if (!checkPassed) $("banner").replaceChildren();
    const machine = current[lang] ?? "";
    const code = editor.getValue();
    if (state.guest) return saveGuestDraft();
    if (review) {
      scratch.set(lang, code);
      if (!checkPassed) {
        try { sessionStorage.setItem(scratchKey, JSON.stringify({id:data.check_id, drafts:[...scratch]})); } catch {}
      }
      return;
    }
    const existing = readDraft(gymId, slug, lang);
    writeDraft(gymId, slug, lang, code === machine ? null : { code, base: existing?.base ?? machine });
  });

  if (!review && !prep) mountTransformerProject($("tab-statement"), gymId, problem, editor, $("output"));

  $("lang").addEventListener("change", () => {
    lang = $("lang").value;
    try { localStorage.setItem(languageKey(gymId), lang); } catch {}
    loadLang();
    refreshCoach?.();
    tryButton.refresh();
    if (state.me?.can_run) fillRunOn($("run-on"), gymId, slug, lang);
  });
  if (state.me?.can_run) fillRunOn($("run-on"), gymId, slug, lang);
  $("run-on").addEventListener("change", () => writeRunOn(gymId, runOnTarget($("run-on"))));

  // The optional lab shares the causal_attention grader and its benchmark history.
  if (!review && slug === "causal_attention" && (gymId === "gpu" || gymId === "triton")) {
    const file = gymId === "gpu" ? "flash_attention.cu" : "flash_attention.py";
    const panel = document.createElement("div");
    panel.className = "callout";
    panel.innerHTML = `<a href="#/gym/flash-attention/kernel_lab">FlashAttention lab</a>
      <p>Repair the running softmax, then compare your kernel with the baseline.
      Choose a GPU in <b>Run on</b> and use <b>Bench</b> after the tests pass.</p>
      <button type="button">Load lab starter</button> <span role="status"></span>`;
    $("tab-statement").prepend(panel);
    const load = panel.querySelector("button");
    load.onclick = async () => {
      const status = panel.querySelector("span");
      load.disabled = true;
      status.textContent = "Loading…";
      try {
        const response = await fetch("/static/" + file);
        if (!response.ok) throw new Error();
        const source = await response.text();
        if (!panel.isConnected) return;
        if (!source.includes("solve(")) throw new Error();
        const currentText = editor.getValue().trim();
        if (currentText && currentText !== problem.starters?.[lang]?.trim() && currentText !== source.trim()
            && !confirm("Replace the current editor draft with the lab starter? Copy any work you want to keep first.")) {
          status.textContent = "Draft kept.";
          return;
        }
        editor.pushUndoStop();
        editor.executeEdits("flash-attention", [{range: editor.getModel().getFullModelRange(), text: source}]);
        editor.pushUndoStop();
        status.textContent = "Starter loaded. Find the TODO.";
      } catch {
        status.textContent = "Could not load the starter. Try again.";
      } finally {
        load.disabled = false;
      }
    };
  }

  // Jobs
  let activeJob = null;
  let latestAttempt;

  async function showNext(job, attempt) {
    const banner = $("banner");
    const unchanged = () => lang === attempt.lang && editor.getValue() === attempt.code;
    if (job.action === "run") {
      if (checkPassed || !unchanged() || attempt.options?.only_custom) return;
      banner.innerHTML = `<span><b>Run passed.</b> Submit for credit.</span>
        <button class="primary">Submit &amp; next →</button>`;
      banner.querySelector("button").onclick = () => submit("test", true);
      return;
    }

    if (review) {
      checkPassed = true;
      clearScratch();
      $("btn-test").disabled = true;
      if (week) $("btn-run").disabled = true;
      $("check-instructions").textContent = "Your saved solution is unchanged.";
      updateLangStatus();
      const level = week && job.mastery?.week_passed_at
        ? (job.mastery.week_first_ok ? "Seven-day check passed on the first submission" : "Seven-day check passed after a retry")
        : exerciseCoach.level(job.mastery);
      if (!level) {
        banner.innerHTML = `<span>Tests passed, but this check expired.</span><button>Start a new check</button>`;
        banner.querySelector("button").onclick = () => route();
        return;
      }
      if (week) {
        banner.innerHTML = `<span><b>${level}.</b> Your CPU solution is unchanged.</span><a href="#/">Home →</a>`;
        unlockReviewChat(banner);
        return;
      }
      const due = job.mastery.due_at;
      banner.innerHTML = `<span><b>${level} · ${esc(data.origin_title)}</b> Check passed.${due ? ` Review again on ${new Date(due * 1000).toLocaleDateString()}.` : ""}</span>`;
      unlockReviewChat(banner);
    } else {
      if (!unchanged()) return;
      banner.innerHTML = `<span><b>Problem solved.</b> ${merge ? flashJourney.status(data.flash_week) : ""}</span>`;
      const offer = exerciseCoach.reviewOffer(gym, problem, attempt, () => {
        showTab("tutor");
        return $("tab-tutor");
      });
      if (offer) {
        const button = document.createElement("button");
        button.textContent = offer.label;
        button.onclick = offer.run;
        banner.append(button);
      }
      if (!problem.warmup && !data.mastery?.independent_at) {
        banner.insertAdjacentHTML("beforeend", `<a href="${exerciseCoach.path(gymId, slug)}">Start independent check</a>`);
      }
    }

    const next = await nextAfterPass(gymId, slug, review ? origin : null)
      .catch(() => ({label: "Back to gym", href: `#/gym/${encodeURIComponent(gymId)}`}));
    if (!banner.isConnected || !banner.hasChildNodes() || (!review && latestAttempt !== attempt)) return;
    if (attempt.advance && latestAttempt === attempt && unchanged() && next.slug) {
      location.hash = next.href;
      return;
    }
    banner.insertAdjacentHTML("beforeend", `<a class="button primary" href="${esc(next.href)}" title="${esc(next.title || next.label)}">${next.label} →</a>`);
  }

  async function refreshProblem() {
    const fresh = await api(`/api/gyms/${encodeURIComponent(gymId)}/problems/${encodeURIComponent(slug)}`);
    if (state.selectionScope !== scope) return;
    if (!review) current = fresh.problem.current || {};
    data.progress = fresh.progress;
    if (merge) {
      data.flash_week = fresh.flash_week;
      flashJourney.exercise($("tab-statement"), data.flash_week);
    }
    data.jobs = fresh.jobs;
    data.mastery = fresh.mastery;
    refreshCoach?.();
    data.bests = fresh.bests;
    data.medals = fresh.medals;
    renderLadder();
    renderHistory(fresh.jobs);
    updateLangStatus();
  }

  let queueWarning = "";
  function renderJob(job, source) {
    $("output").textContent = outputWithHost(job, job.status === "queued" ? queueWarning || "Waiting for a machine…" : "");
    $("output").scrollTop = $("output").scrollHeight;
    $("tab-statement")?.querySelector(".transformer-project")?.onJob(job, source);
    const elapsed = job.started_at ? ` · ${(((job.finished_at || Date.now() / 1000) - job.started_at)).toFixed(1)} s` : "";
    const mode = job.action === "run" ? " · not recorded" : "";
    $("job-status").innerHTML = `${statusBadge(job)} ${esc(actionLabel(job.action))} · ${esc(job.lang)}${elapsed}${mode}`;
    const cancellable = job.status === "queued" || job.status === "running";
    const live = cancellable || job.status === "finishing";
    $("btn-cancel").classList.toggle("hidden", !cancellable);
    ["btn-run", "btn-test", "btn-bench", "btn-save"].forEach(
      (id) => ($(id).disabled = live || (id === "btn-test" && checkPassed) || (id !== "btn-save" && !state.me?.can_run) || (id === "btn-bench" && !problem.benchable))
    );
  }

  async function poll(jobId, attempt) {
    try {
      const job = await followJob(jobId, update => { if (state.selectionScope === scope) renderJob(update, attempt.code); });
      activeJob = null;
      if (state.selectionScope !== scope) return;
      if (!review) studySkills.graded(gymId,slug,job);
      const passed = job.status === "done" && job.ok;
      if (review) {
        if (passed) await showNext(job, attempt);
        return;
      }
      const savedCode = current[job.lang];
      await refreshProblem();
      if (state.selectionScope !== scope || latestAttempt !== attempt) return;
      if (prep && job.action === "test" && job.ok) interviewPrep.passed(gymId, slug);
      if (job.lang === lang && current[lang] !== savedCode) {
        // The runner wrote our code (or restored the starter): it is no longer a draft.
        if (job.action === "reset") setCode(current[lang]);
      }
      if (current[lang] === editor.getValue()) {
        writeDraft(gymId, slug, lang, null);
        showBanner(null);
      }
      if (passed && !prep && ["run", "test"].includes(job.action)) await showNext(job, attempt);
    } catch (error) {
      if (state.selectionScope !== scope || latestAttempt !== attempt) return;
      $("job-status").textContent = `Lost track of the job: ${error.message}`;
      state.pollTimer = setTimeout(() => poll(jobId, attempt), 3000);
    }
  }

  async function submit(action, advance = false) {
    if (state.guest) {
      if (action === "save") return saveGuestDraft();
      setOutputVisible(true);
      if (action === "run" && canTry()) return examples.run();
      $("banner").innerHTML = publicLibrary.gate(action === "test" ? "submit for full testing" : "use compute");
      return;
    }
    if (activeJob || (review && !["run","test"].includes(action))) return;
    if (checkPassed && (week || action === "test")) return;
    if (action !== "save") setOutputVisible(true);
    const body = { gym: gymId, slug, lang, action };
    if (["run", "test", "bench", "save"].includes(action)) body.code = editor.getValue();
    if (action === "bench" && $("bench-profile")?.checked) body.options = { ...(body.options || {}), profile: true };
    const bet = action === "bench" ? Number($("bet")?.value) : NaN;
    if (bet > 0) body.options = { ...(body.options || {}), bet };
    if (week && action === "run") body.options = {check_id:data.check_id};
    if (review && action === "test") body.options = { ...(body.options || {}), review: true, check_id: data.check_id };
    const target = ["run", "test", "bench"].includes(action) && runOnTarget($("run-on"), action);
    if (target) body.target = target;
    if (action === "run" && cases) {
      const custom = cases.read();
      if (custom.error) {
        $("cases-host").classList.remove("hidden");
        $("output").textContent = `Fix the custom cases first: ${custom.error}`;
        return;
      }
      if (custom.cases.length) body.options = { cases: custom.cases, only_custom: custom.only };
      else if (custom.only) {
        $("output").textContent = "Only my cases is ticked, but there are no custom cases. Add one or untick it.";
        return;
      }
    }
    if (!checkPassed) $("banner").replaceChildren();
    latestAttempt = { ...body, advance };
    activeJob = "pending";
    try {
      const { id, warning } = await api("/api/jobs", { method: "POST", body: JSON.stringify(body) });
      if (state.selectionScope !== scope) return;
      activeJob = id;
      queueWarning = warning || "";
      renderJob({ status: "queued", action, lang, slug, output: "" });
      poll(id, latestAttempt);
    } catch (error) {
      activeJob = null;
      if (state.selectionScope !== scope) return;
      setOutputVisible(true);
      $("output").textContent = error.message;
    }
  }

  async function showJob(jobId) {
    const job = await api(`/api/jobs/${jobId}`);
    renderJob(job);
  }

  // Keep the menu dismissible even when the list needs to scroll.
  const more = $("more-menu");
  function dismissMenu(event) {
    if (!more.contains(event.target)) more.open = false;
  }
  document.addEventListener("pointerdown", dismissMenu);
  state.disposers.push(() => document.removeEventListener("pointerdown", dismissMenu));
  more.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      more.open = false;
      more.querySelector("summary").focus();
    }
  });
  more.addEventListener("click", (event) => {
    if (event.target.closest("button")) event.currentTarget.removeAttribute("open");
  });
  $("btn-editor-kind").addEventListener("click", () => {
    setEditorKind(plain ? "full" : "plain");
    if (state.guest) return location.reload();
    route(); // the draft is kept in this browser, so nothing typed is lost
  });
  $("btn-ide")?.addEventListener("click", () => {
    setViewMode("ide");
    route();
  });
  $("btn-run").addEventListener("click", () => submit("run"));
  $("btn-test").addEventListener("click", () => submit("test"));
  $("btn-bench").addEventListener("click", () => submit("bench"));
  $("btn-save").addEventListener("click", () => submit("save"));
  $("btn-cancel").addEventListener("click", () => activeJob && api(`/api/jobs/${activeJob}/cancel`, { method: "POST" }));
  if (!state.guest) $("btn-machine").addEventListener("click", async () => {
    await refreshProblem();
    writeDraft(gymId, slug, lang, null);
    loadLang();
  });
  $("btn-starter").addEventListener("click", () => {
    if (state.guest) {
      if (confirm("Replace your guest draft with the starter code?")) editor.setValue(problem.starters?.[lang] || "");
      return;
    }
    if (confirm("Replace your file with the blank starter? The old file is backed up on your machine.")) {
      writeDraft(gymId, slug, lang, null);
      submit("reset");
    }
  });
  if (monaco) {
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => submit("run"));
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.Enter, () => submit("test"));
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => submit("save"));
    mountVim(editor, () => submit("save"));
    $("btn-try").addEventListener("click", () => setOutputVisible(true));
    mountEditorLayout(editor, monaco, $("more-menu"), {
      problem: {node: $("problem-pane"), set(show) {
        $("problem-pane").classList.toggle("hidden", !show);
        $("problem-grip").classList.toggle("hidden", !show);
      }},
      output: {node: $("output"), set: setOutputVisible},
      extras: [{node: $("cases-host"), set(show) {
        $("cases-host").classList.toggle("hidden", !show);
        if (show) cases?.layout();
      }}],
    });
  }

  // Pick up edits made in a local editor (the board owner's own machine). A member's code lives only on
  // the board, so there is nothing to pick up; the runner pill has its own, cheaper refresh.
  if (!state.guest && !review) state.refreshTimer = setInterval(async () => {
    if (activeJob || document.hidden || !data.owner) return;
    try {
      const before = current[lang];
      await refreshProblem();
      if (current[lang] !== before) {
        const draft = readDraft(gymId, slug, lang);
        if (!draft) setCode(current[lang]);
        else if (draft.base !== current[lang]) loadLang();
      }
    } catch {}
  }, 30000);  // every refresh reads the exercise, the code and its jobs from the store: keep it rare

  const last = data.jobs.find((job) => job.lang === lang);
  if (last) showJob(last.id).catch(() => {});
}

// ---------- Run on: where a job runs, and where it ran ---------------------------------------------

const TWO_GPUS = "T4:2"; // an optional Run with NCCL (gymhub/flashgpu.py); Submit records a pass on the CPU

// The "Run on" choice is kept per gym in this browser: null is Auto (any machine that can take it).
function readRunOn(gymId) {
  try {
    return JSON.parse(localStorage.getItem(`gymhub:run-on:${gymId}`) || "null");
  } catch {
    return null;
  }
}

function writeRunOn(gymId, target) {
  if (["B200", "H100", TWO_GPUS].includes(target?.cloud)) return; // never persist a paid lab target
  try {
    if (target) localStorage.setItem(`gymhub:run-on:${gymId}`, JSON.stringify(target));
    else localStorage.removeItem(`gymhub:run-on:${gymId}`);
  } catch {}
}

function targetName(target) {
  if (target?.cloud === TWO_GPUS) return "Cloud 2 × T4 (Modal)";
  if (target?.cloud) return `Cloud ${target.cloud} (Modal)`;
  return target ? target.runner || target.pool_machine || "" : "";
}

// Fill a <select> with Auto and the machines this user may run the exercise on now
// (GET /api/run-targets). A saved choice that is not available now stays, marked offline, so the
// learner sees why a job waits. Hidden when there is nothing to choose from.
async function fillRunOn(select, gymId, slug, lang) {
  let choices = [];
  try {
    const params = new URLSearchParams({ gym: gymId, slug, lang });
    choices = (await api(`/api/run-targets?${params}`)).choices || [];
  } catch {}
  const native = gymId === "flash-kernels" && Object.hasOwn(flashHardware, slug);
  const preference = native ? null : readRunOn(gymId);
  // Preferences are per course. A Python CPU target cannot run its C++ or Rust variants.
  const saved = preference?.cloud === "CPU" && lang !== "python" ? null : preference;
  const key = (target) => JSON.stringify(target);
  const options = [native ? '<option value="">Run on: Select GPU</option>' : '<option value="">Run on: Auto</option>'];
  for (const choice of choices) {
    const label = `${choice.name} · ${choice.hardware}`;
    const title = choice.kind === "cloud"
      ? choice.blocked || "Each cloud run uses a fresh Modal sandbox and counts toward your daily allowance"
      : choice.via ? `Pool machine, via ${choice.via}` : "Your worker";
    options.push(`<option value="${esc(key(choice.target))}" title="${esc(title)}"${choice.blocked ? " disabled" : ""}>${esc(label)}</option>`);
  }
  const known = choices.some((choice) => key(choice.target) === key(saved));
  if (saved && !known) options.push(`<option value="${esc(key(saved))}">${esc(targetName(saved))} · offline</option>`);
  select.innerHTML = options.join("");
  select.value = saved ? key(saved) : "";
  select.classList.toggle("hidden", !choices.length && !saved);
  if (native) {
    select.title = "Choose a GPU explicitly. Each Modal run uses your cloud allowance.";
    return;
  }
  select.title = choices.some((choice) => choice.kind === "cloud")
    ? "Run on: Auto uses your own worker when one is online, else the cloud grader (Modal)"
    : "Run on: Auto picks any machine that can run it";
}

function runOnTarget(select, action = "run") {
  if (!select || !select.value) return null;
  try {
    const target = JSON.parse(select.value);
    return target.cloud === TWO_GPUS && action !== "run" ? null : target;
  } catch {
    return null;
  }
}

// "Ran on jetson (Orin) · via spark-runner", or "Running on jetson…" while it runs.
function whereLine(job) {
  if (!job.host) return "";
  const hardware = job.hardware ? ` (${job.hardware})` : "";
  const via = job.via ? ` · via ${job.via}` : "";
  if (job.status === "running") return `Running on ${job.host}${hardware}${via}…`;
  if (["done", "error", "cancelled"].includes(job.status)) return `Ran on ${job.host}${hardware}${via}`;
  return "";
}

// A job's output with where it runs or ran: a header while running, a footer once it ended.
function outputWithHost(job, empty) {
  const output = job.output || empty;
  const where = whereLine(job);
  if (!where) return output;
  if (job.status === "running") return `${where}\n\n${output}`;
  return `${output}${output && !output.endsWith("\n") ? "\n" : ""}\n— ${where}`;
}

// ---------- following a job ----------------------------------------------------------------------

// Follow a job until it ends: live Server-Sent Events, or polling if the stream is not available.
// Calls onUpdate(job) for every change and resolves with the final job.
function followJob(jobId, onUpdate) {
  return new Promise((resolve) => {
    let job = { id: jobId, output: "" };
    let done = false;
    let sawActive = false; // only a job seen queued or running notifies when it ends
    let source = null;
    const terminal = (item) => ["done", "error", "cancelled"].includes(item.status);
    const finish = (final) => {
      if (done) return;
      done = true;
      source?.close();
      if (sawActive && terminal(final)) notifyJobFinished(final);
      roundReview.code(final);
      resolve(final);
    };
    const poll = async () => {
      if (done) return;
      try {
        job = await api(`/api/jobs/${jobId}`);
        if (!terminal(job)) sawActive = true;
        onUpdate(job);
        if (terminal(job)) return finish(job);
      } catch {}
      state.pollTimer = setTimeout(poll, 1000);
    };
    if (!window.EventSource) return poll();
    source = new EventSource(`/api/jobs/${encodeURIComponent(jobId)}/events`);
    state.eventSource = source;
    source.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.status === "gone") return finish(job);
      const output = "output" in data ? data.output : (job.output || "") + (data.append || "");
      job = { ...job, ...data, output };
      delete job.append;
      if (!terminal(job)) sawActive = true;
      onUpdate(job);
      if (terminal(job)) finish(job);
    };
    source.onerror = () => {
      if (done) return;
      source.close();
      poll();  // the stream broke or is not allowed here: fall back to polling
    };
  });
}

// ---------- custom cases (shared by the simple page and the IDE) --------------------------------

const CASES_HELP = `One object per case, with every argument by name. Plain values are JSON. Tensors:
{"tensor": [[1, 2], [3, 4]]}  {"randn": [64, 128], "seed": 1}  {"rand": [1024]}
{"randint": [16], "low": 0, "high": 10}  {"zeros": [4]}  {"ones": [8]}  {"empty": [32]}  {"arange": 10}
Add "dtype": "int64" (or float16, bool, ...) when needed. Optional "_name" labels a case.
Keep sizes consistent with the size arguments (N, M, ...). The reference computes the expected output.`;

function formatCases(cases) {
  if (!cases.length) return "[]";
  return "[\n" + cases.map((item) => "  " + JSON.stringify(item)).join(",\n") + "\n]";
}

// Mount the custom-cases editor in `host` for one exercise. Returns {read, count, dispose}.
// With no Monaco (the plain editor on phones), the cases are a plain textarea too.
function mountCases(host, monaco, gymId, slug, template, onChange = () => {}) {
  const key = `gymhub:cases:${state.me.user.uid}:${gymId}:${slug}`;
  let saved = {};
  try {
    saved = JSON.parse(localStorage.getItem(key) || "{}");
  } catch {}
  host.innerHTML = `
    <div class="cases-bar">
      <b>Custom cases</b>
      <button data-act="add" ${template ? "" : "disabled"} title="Append the problem's example case as a starting point">Add example case</button>
      <button data-act="format">Format</button>
      <button data-act="clear">Clear</button>
      <label class="cases-only" title="Run only your cases, not the built-in ones"><input type="checkbox" data-act="only"> Only my cases</label>
      <span class="spacer"></span>
      <button data-act="help" class="ghost" title="Value format">Format help</button>
    </div>
    <pre class="cases-help hidden">${esc(CASES_HELP)}</pre>
    <div class="cases-editor"></div>
    <div class="cases-error"></div>`;
  const q = (selector) => host.querySelector(selector);
  q('[data-act="only"]').checked = Boolean(saved.only);
  const dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const editor = !monaco
    ? createPlainEditor(q(".cases-editor"), { value: saved.text || "[]", label: "Custom cases (JSON)", minHeight: 110 })
    : monaco.editor.create(q(".cases-editor"), {
    value: saved.text || "[]",
    language: "json",
    theme: dark ? "vs-dark" : "vs",
    automaticLayout: true,
    fixedOverflowWidgets: true,
    minimap: { enabled: false },
    lineNumbers: "off",
    folding: false,
    fontSize: 13,
    scrollBeyondLastLine: false,
    wordWrap: "on",
    renderLineHighlight: "none",
    overviewRulerLanes: 0,
  });

  function parse() {
    const text = editor.getValue().trim();
    if (!text) return { cases: [] };
    try {
      let cases = JSON.parse(text);
      if (!Array.isArray(cases)) cases = [cases];
      if (cases.some((item) => typeof item !== "object" || item === null || Array.isArray(item)))
        return { error: "Each case must be an object of arguments by name." };
      if (cases.length > 20) return { error: "At most 20 custom cases." };
      return { cases };
    } catch (error) {
      return { error: `Not valid JSON: ${error.message}` };
    }
  }

  function persist() {
    try {
      localStorage.setItem(key, JSON.stringify({ text: editor.getValue(), only: q('[data-act="only"]').checked }));
    } catch {}
    const parsed = parse();
    q(".cases-error").textContent = parsed.error || "";
    onChange(parsed.cases ? parsed.cases.length : 0);
  }

  editor.onDidChangeModelContent(persist);
  q('[data-act="only"]').addEventListener("change", persist);
  q(".cases-bar").addEventListener("click", (event) => {
    const action = event.target.closest("button")?.dataset.act;
    const parsed = parse();
    if (action === "add") {
      const cases = parsed.cases || [];
      editor.setValue(formatCases([...cases, template]));
    } else if (action === "format" && parsed.cases) {
      editor.setValue(formatCases(parsed.cases));
    } else if (action === "clear") {
      editor.setValue("[]");
    } else if (action === "help") {
      q(".cases-help").classList.toggle("hidden");
    }
  });
  persist();

  return {
    // {cases, only} for a run, or {error} when the JSON is not usable.
    read() {
      const parsed = parse();
      if (parsed.error) return parsed;
      return { cases: parsed.cases, only: q('[data-act="only"]').checked };
    },
    count: () => parse().cases?.length || 0,
    layout: () => editor.layout(),
    dispose: () => editor.dispose(),
  };
}

// ---------- submission viewer (shared by the simple page and the IDE) ------------------------------

// Show a stored submission's code, diffed against the editor or the previous submission.
// opts: {language(lang) -> Monaco id, current(lang) -> code in the editor or null, restore(code, lang)}
async function openSubmission(monaco, jobId, submissions, opts) {
  const job = await api(`/api/jobs/${encodeURIComponent(jobId)}/code`);
  const older = submissions
    .filter((item) => item.has_code && item.lang === job.lang && item.created_at < job.created_at)
    .sort((a, b) => b.created_at - a.created_at)[0];
  const current = opts.current(job.lang);
  const overlay = document.createElement("div");
  overlay.className = "diff-modal";
  overlay.innerHTML = `
    <div class="diff-box" role="dialog" aria-label="Submission code">
      <div class="diff-head">
        <b>Submission</b>
        <span class="muted">${ago(job.created_at)} · ${esc(job.lang)} · ${esc(actionLabel(job.action))}</span>
        ${statusBadge(job)}
        <select class="diff-against">
          ${current != null ? `<option value="current">Compare with your editor</option>` : ""}
          ${older ? `<option value="previous">Compare with the previous submission (${ago(older.created_at)})</option>` : ""}
          <option value="none">Just this submission</option>
        </select>
        <span class="spacer"></span>
        <button class="primary diff-restore" title="Load this code into the editor as an unsaved draft">Restore into editor</button>
        <button class="diff-close" title="Close (Esc)">✕</button>
      </div>
      <div class="diff-legend muted small"></div>
      <div class="diff-body"></div>
    </div>`;
  document.body.appendChild(overlay);
  const q = (selector) => overlay.querySelector(selector);
  const language = opts.language(job.lang);
  const dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  let widget = null;
  const models = [];
  const model = (text) => {
    const created = monaco.editor.createModel(text ?? "", language);
    models.push(created);
    return created;
  };

  async function show(mode) {
    widget?.dispose();
    models.splice(0).forEach((item) => item.dispose());
    const common = { readOnly: true, automaticLayout: true, theme: dark ? "vs-dark" : "vs", minimap: { enabled: false }, scrollBeyondLastLine: false, fontSize: 13 };
    if (mode === "none") {
      q(".diff-legend").textContent = "The code this submission ran.";
      widget = monaco.editor.create(q(".diff-body"), { ...common, model: model(job.code) });
      return;
    }
    let original = job.code;
    let modified = current;
    if (mode === "previous") {
      original = (await api(`/api/jobs/${encodeURIComponent(older.id)}/code`)).code;
      modified = job.code;
      q(".diff-legend").textContent = `Left: previous submission (${ago(older.created_at)}). Right: this submission.`;
    } else {
      q(".diff-legend").textContent = "Left: this submission. Right: the code in your editor now.";
    }
    const same = original === modified;
    if (same) q(".diff-legend").textContent += "  No differences.";
    widget = monaco.editor.createDiffEditor(q(".diff-body"), {
      ...common,
      renderSideBySide: window.innerWidth > 800,
      originalEditable: false,
      ignoreTrimWhitespace: false,
    });
    widget.setModel({ original: model(original), modified: model(modified) });
  }

  function close() {
    widget?.dispose();
    models.forEach((item) => item.dispose());
    overlay.remove();
    document.removeEventListener("keydown", onKey, true);
  }
  function onKey(event) {
    if (event.key === "Escape") {
      event.preventDefault();
      close();
    }
  }
  document.addEventListener("keydown", onKey, true);
  q(".diff-close").addEventListener("click", close);
  overlay.addEventListener("click", (event) => event.target === overlay && close());
  q(".diff-against").addEventListener("change", (event) => show(event.target.value));
  q(".diff-restore").addEventListener("click", () => {
    opts.restore(job.code, job.lang);
    close();
  });
  await show(q(".diff-against").value);
}

function historyRows(jobs) {
  return jobs
    .map(
      (job) => `<tr class="clickable" tabindex="0" role="button" data-job="${esc(job.id)}"><td class="muted">${ago(job.created_at)}</td><td>${esc(job.lang)}</td>
      <td>${esc(actionLabel(job.action))}</td><td>${statusBadge(job)}</td><td class="mono muted small">${esc(job.headline)}</td>
      <td class="muted small">${esc([job.host, job.hardware].filter(Boolean).join(" · "))}</td>
      <td class="row-actions">${job.has_code ? `<button class="ghost small-button" data-code="${esc(job.id)}" title="See the code, compare it, restore it">Code</button>` : ""}</td></tr>`
    )
    .join("");
}

function viewMode() {
  try {
    return localStorage.getItem("gymhub:view") === "ide" ? "ide" : "simple";
  } catch {
    return "simple";
  }
}

function setViewMode(mode) {
  try {
    localStorage.setItem("gymhub:view", mode);
  } catch {}
}

// ---------- router ----------------------------------------------------------------------------

function highlightNav(section) {
  paperQueue.badge();
  document.querySelectorAll("[data-nav]").forEach(link => {
    const active = link.dataset.nav === section;
    link.classList.toggle("active", active);
    if (active) {
      link.setAttribute("aria-current", "page");
      const nav = link.parentElement;
      if (nav.scrollWidth > nav.clientWidth) nav.scrollLeft = link.offsetLeft - nav.offsetLeft - 12;
    } else link.removeAttribute("aria-current");
  });
}

async function route() {
  if (!state.me) {
    renderSignIn();
    return;
  }
  clearTimers();
  const scope = state.selectionScope = {};
  // Plan links can contain agent-written text. Let the importer validate their encoding.
  const routeParts = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  const parts = routeParts[0] === "plans" ? routeParts : routeParts.map(decodeURIComponent);
  view.innerHTML = `<p class="muted loading">Loading…</p>`;
  try {
    if (parts[0] === "explore" || (parts[0] === "tasks" && !parts[1])) {
      // Keep old catalog bookmarks without adding a second history entry.
      location.replace("#/gyms");
      return;
    }
    if ((parts[0] === "gym" || parts[0] === "task") && parts.length === 3) {
      const here = location.hash;
      await restorePractice(here);
      if (location.hash !== here) return;
    } else {
      state.practicePaths = [];
    }
    const guided = pathFor(state.practicePaths, location.hash);
    // Hash navigation from the bottom of a long lesson can otherwise hide the resume action.
    if (guided || ["gym", "gyms", "tasks"].includes(parts[0]) || !parts.length) window.scrollTo(0, 0);
    const section = guided ? "gyms" : ["profile", "settings", "account"].includes(parts[0]) ? null : ["gym", "gyms", "ml100", "new-gym", "edit-gym"].includes(parts[0]) ? "gyms" : ["compute", "admin", "plans", "papers"].includes(parts[0]) ? parts[0] : ["challenge", "teams", "team-join"].includes(parts[0]) ? "challenge" : ["prep", "task", "tasks", "arena", "scenarios", "scenario", "skills", "replay", "workspace"].includes(parts[0]) ? "gyms" : "home";
    highlightNav(section);
    if (parts[0] === "admin") await renderAdmin();
    else if (parts[0] === "account" || parts[0] === "settings") await renderAccount();
    else if (parts[0] === "profile" && !parts[1]) await renderProfile();
    else if (location.hash === flashJourney.check) await renderProblem("flash-attention", "shard_merge", true);
    else if (parts[0] === "review" && parts.length === 3) await renderProblem(parts[1], parts[2], true);
    else if (parts[0] === "new-gym") await renderEditor(null);
    else if (parts[0] === "edit-gym" && parts.length === 2) await renderEditor(parts[1]);
    else if (parts[0] === "join" && parts.length === 3) await renderJoin(parts[1], parts[2]);
    else if (parts[0] === "gyms" && parts[1] === "gpu-design") {
      const program = await import("./gpu-design.js");
      await program.render();
    }
    else if (parts[0] === "gyms") await renderGyms();
    else if (parts[0] === "ml100") await ml100.render(parts);
    else if (parts[0] === "prep") await interviewPrep.render(parts);
    else if (parts[0] === "plans" && parts[1] === "scratch") await guestPractice.scratch(location.hash);
    else if (parts[0] === "plans") await studyPlans.render(parts);
    else if (parts[0] === "papers") await paperPaths.render(parts);
    else if (parts[0] === "compute") await renderCompute();
    else if (["tasks", "arena"].includes(parts[0])) location.replace("#/gyms"); // Old links to simulations and Arena.
    else if (parts[0] === "workspace" && (parts.length === 2 || parts[2] === "attempt") && state.me.env_tasks && state.me.hosted_agents)
      await renderHostedWorkspace(parts[1], parts[2] === "attempt");
    else if (parts[0] === "task" && parts.length === 3 && state.me.env_tasks) await renderEnvTask(parts[1], parts[2]);
    else if (parts[0] === "skills") await renderSkills();
    else if (parts[0] === "scenarios" && state.me.env_tasks) await renderScenarios();
    else if (parts[0] === "scenario" && parts.length === 2 && state.me.env_tasks) await renderScenario(parts[1]);
    else if (parts[0] === "replay" && parts.length === 2 && state.me.env_tasks) await renderSharedReplay(parts[1]);
    else if (parts[0] === "challenge") location.replace("#/gyms");
    else if (parts[0] === "teams" && state.me.env_tasks) await renderEnvTeams();
    else if (parts[0] === "profile" && state.me.env_tasks) await renderEnvProfile(parts[1] || "");
    else if (parts[0] === "team-join" && parts.length === 2 && state.me.env_tasks) await renderEnvTeamJoin(parts[1]);
    else if (parts[0] === "gym" && parts.length === 2) await renderGym(parts[1]);
    else if (parts[0] === "gym" && parts[1] === flashCourse.id && parts[2] === "study") await flashCourse.renderStudy(parts[3]);
    else if (parts[0] === "gym" && parts[2] === "diagnostic" && parts.length === 4) {
      await courseDiagnostic.render(parts[1], parts[3]);
    }
    else if (parts[0] === "gym" && parts.length >= 3) {
      if (parts[1] === "flash-kernels") {
        parts[1] = flashCourse.id;
        history.replaceState(null, "", courseHref(parts[1], parts[2]));
      }
      if (parts[1] === distributedLab && parts[3] === "in" && distributedParents.includes(parts[4])) {
        const parent = await courseOutline(parts[4]);
        if (parent.problems.some(item => item.sharedLab && item.slug === parts[2])) scope.labParent = parts[4];
      }
      await renderProblem(flashCourse.runtime(parts[1], parts[2]), parts[2]); // hands code exercises to the IDE view when that is chosen
      // A superseded lesson may finish loading after the next exercise has rendered.
      if (state.selectionScope !== scope) return;
      if (!document.body.classList.contains("ide-mode")) view.insertAdjacentHTML("afterbegin", practiceNext(location.hash));
      await mountCourseNav(scope.labParent || parts[1], parts[2]);
    }
    else await renderHome();
    // The reading agent has its own questions and selection handling.
    const independentCheck = parts[1] === "retention" || (parts[0] === "papers" && (parts[2] === "pilot" || parts[1] === "read"));
    if (!independentCheck && state.selectionScope === scope && (scope.reading || ["plans", "papers", "prep", "tasks", "task"].includes(parts[0]))) {
      studyPlans.selectionTools(scope);
    }
  } catch (error) {
    fail(error);
  }
}

// Rows and tree nodes that act as buttons (role="button", tabindex="0") open with Enter or Space,
// as a real button would.
document.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" && event.key !== " ") return;
  const target = event.target;
  if (target.getAttribute?.("role") !== "button" || target.tagName === "BUTTON") return;
  event.preventDefault();
  target.click();
});

let booted = false;

// A history entry may predate sign-out or a transfer in this browser.
window.addEventListener("pageshow", event => {
  if (event.persisted) location.reload();
});

async function boot(signedIn = false) {
  aiPicker.reset();
  // Invite links (#/invite/<code>) are remembered until sign-in uses them.
  const invite = location.hash.match(/^#\/invite\/([\w-]+)/);
  if (invite) {
    try { sessionStorage.setItem("gymhub:invite", invite[1]); } catch {}
    history.replaceState(null, "", "#/");
  }
  let me;
  try {
    me = await api("/api/me");
  } catch (error) {
    if (error.code === "not_invited") {
      // Behind IAP: Google already knows who this is. An invite link is all that is missing.
      const invite = pendingInvite();
      if (invite) {
        try {
          await api("/api/auth/accept-invite", { method: "POST", body: JSON.stringify({ invite }) });
          try { sessionStorage.removeItem("gymhub:invite"); } catch {}
          return boot(true);
        } catch (inviteError) {
          try { sessionStorage.removeItem("gymhub:invite"); } catch {}
          renderNoAccess(error.email, inviteError.message);
          return;
        }
      }
      renderNoAccess(error.email, error.message);
      return;
    }
    if (/sign in|session/i.test(error.message)) {
      renderSignIn();
      return;
    }
    // Keep the public links usable if the account API is unreachable.
    const intro = document.getElementById("home-intro");
    if (intro && !location.hash) {
      intro.insertAdjacentHTML("beforeend", '<p role="alert">Couldn’t load your account. <a href="/">Retry</a></p>');
      return;
    }
    fail(error);
    return;
  }
  const leftover = pendingInvite();
  if (leftover) {
    // Already signed in: a pilot invite still opens environment tasks for this account.
    try { sessionStorage.removeItem("gymhub:invite"); } catch {}
    const joined = await api("/api/me/invite", { method: "POST", body: JSON.stringify({ invite: leftover }) }).catch((error) => ({ error: error.message }));
    if (joined.pilot && !me.env_tasks) return boot(signedIn);
    if (joined.error) alert(joined.error);
  }
  const fromGuest = new URLSearchParams(location.search).has("signin");
  if (fromGuest) history.replaceState(null, "", "/" + location.hash);
  view.querySelector(".signin-dialog[open]")?.close();
  if (signedIn || fromGuest) await guestTransfer.offer(me.user);
  document.body.classList.remove("signed-out");
  state.me = me;
  state.practicePaths = [];
  state.learnFilters = null;
  document.getElementById("nav-needs")?.remove();
  if (me.env_tasks && typeof envNavNeeds === "function") envNavNeeds(true);
  renderUserMenu(me);
  watchMachines();
  if (!booted) {
    booted = true;
    window.removeEventListener("hashchange", publicBookmark);
    await api("/api/runners").then((data) => setRunnerPill(data.runners)).catch(() => {});
    setInterval(() => !document.hidden && state.me && api("/api/runners").then((data) => setRunnerPill(data.runners)).catch(() => {}), state.me?.runner_poll_ms || 30000);
    window.addEventListener("hashchange", route);
  }
  route();
}

// ---------- sign-in, user menu, admin -------------------------------------------------------------

function pendingInvite() {
  try {
    return sessionStorage.getItem("gymhub:invite");
  } catch {
    return null;
  }
}

// Old bookmarks keep the personalized workspace for members. A deliberate
// sign-in link preserves the original destination through authentication.
function publicBookmark() {
  if (state.me || pendingInvite() || new URLSearchParams(location.search).has("signin")) return false;
  const hash = location.hash;
  const course = hash.match(/^#\/gym\/([\w-]+)(?:\/([\w-]+))?\/?$/);
  let path;
  if (/^#\/(gyms|explore)\/?$/.test(hash)) path = "/gyms";
  else if (/^#\/(gyms\/gpu-design|skills|prep|ml100)(\/|$)/.test(hash)) {
    path = publicLibrary.href(hash);
    if (path.includes("?signin=")) return false;
  }
  else if (hash.startsWith("#/gym/flash-attention/study")) path = "/study/flash-attention#" + (hash.split("/")[4] || "");
  else if (course) {
    const [, gym, slug] = course;
    path = "/gyms/" + flashCourse.runtime(gym, slug) + (slug ? "/" + slug : "");
  } else if (hash === "#/papers") path = "/papers";
  else if (/^#\/papers(\/|$)/.test(hash)) path = "/guest" + hash;
  else if (/^#\/(tasks|arena)(\/|$)/.test(hash)) path = "/gyms";
  if (!path) return false;
  location.replace(path);
  return true;
}

async function renderSignIn(message = "") {
  aiPicker.reset();
  if (publicBookmark()) return;
  if (!booted) window.addEventListener("hashchange", publicBookmark);
  clearTimers();
  document.body.classList.remove("ide-mode");
  document.body.classList.add("signed-out");
  const config = await api("/api/auth/config").catch(() => ({}));
  const invite = pendingInvite();
  if (config.mode === "local") return renderLocalSignIn(config, invite, message);
  const courseEntry = !invite && new URLSearchParams(location.search).has("signin") && location.hash.startsWith("#/gym/");
  renderLanding(config, invite || courseEntry, message, `
    ${invite || courseEntry ? "" : '<span class="logo big" aria-hidden="true"></span>'}
    <h2>${courseEntry ? "Sign in to continue the course" : "Sign in to GymHub"}</h2>
    ${invite ? `<p class="invite-note">You have an invite. Sign in to accept it.</p>` :
      courseEntry ? "" : '<p class="muted">Save your progress, build a study plan and connect your own CPU or GPU.</p>'}
    <div id="google-button"></div>
    <p class="signin-error" role="alert" id="signin-error">${esc(message)}</p>
    <p class="muted small">${config.open_signup ? "Free. Sign in with any Google account to start." : "Invite-only. If you don't have access, ask the board's admin for an invite link."}</p>
    <p class="muted small">By signing in you agree to the <a href="/terms">terms of use</a> and the <a href="/privacy">privacy policy</a>.</p>`);
  if (!config.google_client_id) {
    document.getElementById("signin-error").textContent = "Sign-in is not configured on this board.";
    return;
  }
  await loadScript("https://accounts.google.com/gsi/client");
  google.accounts.id.initialize({
    client_id: config.google_client_id,
    callback: async ({ credential }) => {
      try {
        await api("/api/auth/google", { method: "POST", body: JSON.stringify({ credential, invite: pendingInvite() }) });
        try { sessionStorage.removeItem("gymhub:invite"); } catch {}
        boot(true);
      } catch (error) {
        document.getElementById("signin-error").textContent = error.message;
      }
    },
    ux_mode: "popup",
  });
  google.accounts.id.renderButton(document.getElementById("google-button"), { theme: "outline", size: "large", text: "signin_with", shape: "pill" });
}

// GYMHUB_AUTH=local: a name and a password kept by the board. An invite link opens the account form
// (or, from a reset link, the new-password form); otherwise the sign-in form.
async function renderLocalSignIn(config, invite, message = "") {
  const info = invite ? await api(`/api/auth/invite/${encodeURIComponent(invite)}`).catch((error) => ({ valid: false, reason: error.message })) : null;
  if (info && !info.valid) {
    try { sessionStorage.removeItem("gymhub:invite"); } catch {}
    message = message || info.reason;
  }
  const joining = info && info.valid;
  const nameField = (fixed) => fixed
    ? `<label>Name to sign in with <input name="username" value="${esc(fixed)}" readonly></label>`
    : `<label>Name to sign in with <input name="username" autocomplete="username" autocapitalize="none" spellcheck="false" required
         pattern="[a-z0-9][a-z0-9._\\-]{1,31}" title="2 to 32 lowercase letters, digits, dots, dashes or underscores"></label>`;
  const form = !joining
    ? `<form id="local-form" class="signin-form">
         ${nameField(null)}
         <label>Password <input name="password" type="password" autocomplete="current-password" required></label>
         <button class="primary">Sign in</button>
       </form>`
    : info.reset
      ? `<p class="invite-note">Pick a new password for <b>${esc(info.for)}</b>.</p>
         <form id="local-form" class="signin-form">${nameField(info.for)}
           <label>New password <input name="password" type="password" autocomplete="new-password" minlength="8" required></label>
           <button class="primary">Set password and sign in</button></form>`
      : `<p class="invite-note">You have an invite${info.role === "admin" ? " to be an admin of this board" : ""}. Create your account.</p>
         <form id="local-form" class="signin-form">
           <label>Your name <input name="name" autocomplete="name" placeholder="shown to others on this board"></label>
           ${nameField(info.for)}
           <label>Password <input name="password" type="password" autocomplete="new-password" minlength="8" required></label>
           <button class="primary">Create account</button></form>`;
  renderLanding(config, joining, message, `
    <h2>${joining ? info.reset ? "Reset your password" : "Create your account" : "Sign in to GymHub"}</h2>
    ${form}
    <p class="signin-error" role="alert" id="signin-error">${esc(message)}</p>
    <p class="muted small">${joining ? "Your name and password are kept by this board only." : "Invite-only. To join, or if you forgot your password, ask the board's admin for a link."}</p>`);
  document.getElementById("local-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.target));
    const button = event.target.querySelector("button");
    button.disabled = true;
    try {
      if (joining) {
        await api("/api/auth/register", { method: "POST", body: JSON.stringify({ ...data, name: data.name || "", invite }) });
        try { sessionStorage.removeItem("gymhub:invite"); } catch {}
      } else {
        await api("/api/auth/password", { method: "POST", body: JSON.stringify(data) });
      }
      boot(true);
    } catch (error) {
      document.getElementById("signin-error").textContent = error.message;
      button.disabled = false;
    }
  });
}

function tryChallengeLink() {
  return `<a class="button primary guest-start" href="/guest">Practice as a guest →</a>`;
}

function renderLanding(config, joining, message, card) {
  // Keep the form first for sign-in links, account errors and invitations.
  const home = !joining && !message && !new URLSearchParams(location.search).has("signin")
    && (!location.hash || location.hash === "#/");
  const previews = joining ? "" : learningPreview(true, home ? "h1" : "h2") + computePreview(true);
  const source = config.source_url || "";
  const signIn = `<div class="signin-card">${card}</div>`;
  view.innerHTML = `
  ${home ? previews : ""}
  <section class="signin landing-hero ${joining ? "joining" : ""}">
    ${goalIntro(true, joining, null, home ? "h2" : "h1")}
    ${home ? `<dialog class="signin-dialog" aria-labelledby="signin-title">
      ${signIn}
      <button class="signin-close" type="button" aria-label="Close sign in">×</button>
    </dialog>` : signIn}
  </section>
  ${home ? "" : previews}
  <section class="landing">
    <details class="fold"><summary>Explore the course catalog</summary>
      <div class="landing-gyms" id="landing-gyms"><p class="muted">Loading courses…</p></div>
    </details>
    <a href="https://doi.org/10.1007/s10648-020-09572-8" target="_blank" rel="noopener noreferrer">Research on active recall and spaced repetition</a>
    ${source ? `<a href="${esc(source)}" target="_blank" rel="noopener">Source and docs</a>` : ""}
  </section>`;
  bindGoal();
  renderShowcase();
}

async function renderShowcase() {
  const slot = document.getElementById("landing-gyms");
  if (!slot) return;
  const data = await api("/api/showcase").catch(() => null);
  if (!document.body.contains(slot)) return;
  for (const name of view.querySelectorAll(".welcome-intro [data-language]")) {
    if (!data?.gyms?.some(gym => gym.preview && gym.id === name.dataset.language)) continue;
    const link = document.createElement("a");
    link.href = "/gyms/" + name.dataset.language;
    link.textContent = name.textContent;
    name.replaceWith(link);
  }
  if (!data || !data.gyms.length) {
    slot.innerHTML = `<p class="muted">Write CUDA and Triton kernels, build attention layers in PyTorch or practice algorithms in Python and C++.</p>`;
    return;
  }
  const total = data.total_gyms > 1 ? `<p class="muted small landing-total">${data.total_exercises} activities in ${data.total_gyms} courses.</p>` : "";
  slot.innerHTML = data.gyms.map((gym) => `
    <div class="landing-gym">
      <div class="landing-gym-head">${courseMark(gym)}<b>${gym.preview ? `<a href="/gyms/${encodeURIComponent(gym.id)}">${esc(gym.title)}</a>` : esc(gym.title)}</b>${gym.gpu ? ` <span class="badge">NVIDIA GPU</span>` : ""}</div>
      ${gym.description && !/\bsimulat/i.test(gym.description) ? `<p class="muted small">${esc(gym.description)}</p>` : ""}
      <p class="small landing-gym-meta">${gym.problems} ${gym.problems === 1 ? "activity" : "activities"}${gym.langs.length ? ` · ${gym.langs.map(esc).join(", ")}` : ""}</p>
    </div>`).join("") + total;
}

function renderNoAccess(email, message) {
  clearTimers();
  document.body.classList.add("signed-out");
  view.innerHTML = `
    <section class="signin">
      <div class="signin-card">
        <span class="logo big"></span>
        <h1>GymHub</h1>
        <p class="landing-tagline">Understand a paper. Then build its key idea.</p>
        ${tryChallengeLink()}
        <p>You are signed in as <b>${esc(email || "an unknown account")}</b>.</p>
        <p class="signin-error">${esc(message || "This board is invite-only.")}</p>
        <p class="muted small">Ask the board's admin for an invite link and open it while signed in with this account.</p>
        <p><a class="button" href="/_gcp_iap/clear_login_cookie">Use a different Google account</a></p>
      </div>
    </section>`;
}

function loadScript(src) {
  if (document.querySelector(`script[src="${src}"]`)) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = src;
    script.async = true;
    script.onload = resolve;
    script.onerror = () => reject(new Error(`Could not load ${src}`));
    document.head.appendChild(script);
  });
}

function userAvatar(user) {
  return user.picture
    ? `<img class="avatar" src="${esc(user.picture)}" alt="" referrerpolicy="no-referrer">`
    : `<span class="avatar letter">${esc((user.name || user.email || "?")[0].toUpperCase())}</span>`;
}

function renderUserMenu(me) {
  const user = me.user;
  const slot = document.getElementById("user");
  slot.innerHTML = `<button class="small-button ghost" data-open-feedback>Feedback</button>
    <details class="menu user-menu"><summary title="${esc(user.email)}" aria-label="Account menu">${userAvatar(user)}</summary><div>
      <div class="user-who"><b>${esc(user.name || user.email)}</b><span class="muted small">${esc(user.email)} · ${esc(user.role)}</span>${usageLine()}</div>
      <a href="#/profile">${studioIcon("user")} Profile</a>
      ${guestTransfer.available(user.uid) ? '<button id="keep-guest">Keep guest work…</button>' : ""}
      <a href="#/settings">${studioIcon("settings")} Settings</a>
      <button data-open-feedback>${studioIcon("book")} Feedback</button>
      <a href="#/compute">${studioIcon("chip")} Compute</a>
      ${user.is_admin ? `<a href="#/admin">${studioIcon("shield")} Admin</a>` : ""}
      ${me.auth === "app" || me.auth === "local" ? `<button id="sign-out">${studioIcon("logout")} Sign out</button>` : ""}
      ${me.auth === "iap" ? `<a href="/_gcp_iap/clear_login_cookie">${studioIcon("logout")} Switch Google account</a>` : ""}
    </div></details>`;
  const keep = slot.querySelector("#keep-guest");
  if (keep) keep.onclick = async () => {
    keep.closest("details").open = false;
    if (await guestTransfer.offer(user)) location.reload();
  };
  const out = document.getElementById("sign-out");
  if (out)
    out.addEventListener("click", async () => {
      await api("/api/auth/logout", { method: "POST" }).catch(() => {});
      state.me = null;
      state.practicePaths = [];
      state.learnFilters = null;
      slot.innerHTML = "";
      try { google.accounts.id.disableAutoSelect(); } catch {}
      // Drop account-specific route and in-memory editors before a different member signs in.
      location.replace("/?signin=1");
    });
  slot.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => slot.querySelector("details").removeAttribute("open")));
}

// The report form opens under the gym's header; an admin sees it on the Admin page.
async function reportGym(gym, button) {
  const old = document.getElementById("report-form");
  if (old) return old.remove();
  const { reasons } = await api("/api/report-reasons");
  const form = document.createElement("form");
  form.id = "report-form";
  form.className = "panel admin-form";
  form.innerHTML = `<h3>Report "${esc(gym.title)}"</h3>
    <p class="muted small">Only this board's admins see reports, with your email. They can hide or remove the gym.</p>
    <label class="wide">What is wrong <select name="reason">${reasons.map((r) => `<option value="${esc(r.id)}">${esc(r.label)}</option>`).join("")}</select></label>
    <label class="wide">Details (optional unless you chose something else) <textarea name="details" rows="3" maxlength="2000" placeholder="Which exercise, and what you saw"></textarea></label>
    <button class="primary">Send report</button> <button type="button" class="ghost" data-cancel>Cancel</button> <span class="muted small" data-note></span>`;
  button.closest(".gym-intro").after(form);
  form.querySelector("[data-cancel]").addEventListener("click", () => form.remove());
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    try {
      await api(`/api/gyms/${encodeURIComponent(gym.id)}/report`, { method: "POST", body: JSON.stringify({ reason: data.get("reason"), details: data.get("details") || "" }) });
      form.innerHTML = `<p>Thanks. The board's admins will look at it.</p>`;
      button.disabled = true;
      button.textContent = "Reported";
    } catch (error) {
      form.querySelector("[data-note]").textContent = error.message;
    }
  });
}

// Content comments that did not become GitHub issues by themselves (gymhub/board/feedback.py).
function contentCommentsPanel(data) {
  if (!data.comments.length) return "";
  const label = { held: "waiting for you", queued: "waiting for GitHub", pending: "being filed" };
  return `<section class="panel"><h3>Content comments</h3>
    <p class="muted small">Comments on content become GitHub issues for the agents. These have not yet:
    learners' comments the model did not pass, and comments sent while the board had no GitHub token
    ${data.github ? "" : "(none set now: <code>deploy/gcp.sh ai-key github</code>, then deploy)"}.</p>
    ${data.github && data.comments.some((c) => c.status === "queued") ? `<p><button class="small-button" data-feedback="queued">File queued comments</button></p>` : ""}
    <table class="table"><thead><tr><th>where</th><th>comment</th><th>status</th><th></th></tr></thead><tbody>
    ${data.comments.map((c) => `<tr data-comment="${esc(c.id)}"><td><a href="${esc(c.page || "#/")}">${esc(c.location || "")}</a>
        <div class="muted small">${esc(c.repo || "")}</div></td>
      <td>${c.quote ? `<blockquote class="small">${esc(c.quote.slice(0, 300))}</blockquote>` : ""}${esc(c.comment)}
        ${c.reason ? `<div class="muted small">Model: ${esc(c.reason)}</div>` : ""}${c.error ? `<div class="muted small">${esc(c.error)}</div>` : ""}</td>
      <td>${esc(label[c.status] || c.status)}${c.admin ? "" : ` <span class="muted small">(learner)</span>`}
        <div class="muted small">${c.created_at ? ago(c.created_at) : ""}</div></td>
      <td class="row-actions"><button class="small-button" data-feedback="file">File issue</button>
        <button class="small-button ghost" data-feedback="dismiss">Dismiss</button></td></tr>`).join("")}
    </tbody></table></section>`;
}

function reportsPanel(gymReports) {
  if (!gymReports.reports.length) return "";
  const reason = (id) => gymReports.reasons[id] || id;
  return `<section class="panel"><h3>Reported gyms</h3>
    <p class="muted small">Hide makes a gym private and keeps it there until an admin makes it public again: its owner and editors still see it.
      Remove deletes it for everyone. Dismiss closes the reports and leaves the gym as it is.</p>
    <table class="table"><thead><tr><th>gym</th><th>reports</th><th>owner</th><th>now</th><th></th></tr></thead><tbody>
    ${gymReports.reports.map((g) => `<tr data-gym="${esc(g.id)}"><td><a href="#/gym/${encodeURIComponent(g.id)}">${esc(g.title)}</a>
        <ul class="small">${g.reports.map((r) => `<li><b>${esc(reason(r.reason))}</b>${r.details ? `: ${esc(r.details)}` : ""}
          <span class="muted">${esc(r.by || "")} ${r.at ? ago(r.at) : ""}</span></li>`).join("")}</ul></td>
        <td>${Number(g.count) || 0}</td><td>${esc(g.owner)}</td><td>${esc(g.hidden ? "hidden" : g.visibility)}</td>
        <td class="row-actions">${g.hidden ? "" : `<button class="small-button" data-moderate="hide">Hide</button> `}${g.uploaded ? `<button class="small-button ghost" data-moderate="remove">Remove</button> ` : ""}<button class="small-button ghost" data-moderate="dismiss">Dismiss</button></td></tr>`).join("")}
    </tbody></table></section>`;
}

// Private learning history stays separate from shareable practice results.
function memberBanner(user, subtitle, actions = "") {
  return `<section class="studio-feature studio-banner member-banner">
    <div class="member-identity">${userAvatar(user)}
      <div><h2>${esc(user.name || user.email || "Member")}</h2><p>${esc(subtitle)}</p></div>
    </div>${actions ? `<div class="studio-actions">${actions}</div>` : ""}
  </section>`;
}

function profileActivity(gyms) {
  const summary = summarize(gyms);
  const courses = gyms.filter(gym => Object.keys(gym.progress?.exercises || {}).length);
  const rows = courses.map(gym => {
    const exercises = practiceProblems(gym);
    const done = exercises.filter(problem => isSolved(gym, problem.slug)).length;
    return `<a class="member-course" href="#/gym/${encodeURIComponent(gym.id)}">
      ${courseMark(gym)}<div><h3>${esc(gym.title)}</h3>
        ${exercises.length ? `<span class="studio-progress"><progress value="${done}" max="${exercises.length}" aria-label="Exercises solved"></progress>
          ${done} / ${exercises.length} solved</span>` : ""}
      </div>${studioIcon("arrow")}</a>`;
  });
  return `<div class="member-grid">
    <section class="panel member-activity">
      <div class="member-heading"><span class="studio-mark green">${studioIcon("pulse")}</span><h2>Learning activity</h2></div>
      <div class="stat-row">
        <div><b>${summary.solved}</b><span>Exercises solved</span></div>
        <div><b>${summary.solvedThisWeek}</b><span>Solved in 7 days</span></div>
        <div><b>${summary.streak}</b><span>Day streak</span></div>
      </div>
      ${heatmap(summary.days)}
      <p class="muted">Course activity over the last 16 weeks</p>
    </section>
    <section class="panel member-courses">
      <div class="member-heading"><span class="studio-mark blue">${studioIcon("book")}</span><h2>My courses</h2>
        ${rows.length ? '<a href="#/gyms">Browse all</a>' : ""}</div>
      ${rows.length ? rows.slice(0, 3).join("") : `<p>Start a lesson or try an exercise to see your course progress here.</p>
        <a class="button" href="#/gyms">Explore courses ${studioIcon("arrow")}</a>`}
      ${rows.length > 3 ? `<details><summary>More courses (${rows.length - 3})</summary>${rows.slice(3).join("")}</details>` : ""}
    </section>
  </div>`;
}

async function renderProfile() {
  const here = location.hash;
  setCrumbs([]);
  const {user, env_tasks} = state.me;
  const [home, practice] = await Promise.all([
    api("/api/home?view=learn").catch(() => null),
    env_tasks ? api("/api/env/profile").catch(() => null) : null,
  ]);
  if (location.hash !== here || !state.me) return;
  const access = user.is_admin ? "Board admin" : "Member";
  view.innerHTML = `<div class="studio member-page">
    <header class="studio-head"><h1>Profile</h1>
      <a class="button studio-link" href="#/settings">${studioIcon("settings")} Settings</a></header>
    ${memberBanner(user, access + " · Personal learning overview",
      `<a href="#/gyms" class="button">Browse activities ${studioIcon("arrow")}</a>`)}
    ${home ? profileActivity(flashCourse.catalog(home.gyms)) : '<p class="panel">Course activity is unavailable. Reload to retry.</p>'}
    ${practice ? envPracticeProfiles(practice) : env_tasks ? '<p class="panel">Practice results are unavailable. Reload to retry.</p>' : ""}
  </div>`;
  if (practice) bindProfileSharing();
}

async function renderAccount() {
  const here = location.hash;
  setCrumbs([]);
  const {user, auth} = state.me;
  const hasAccount = auth !== "dev";
  const info = hasAccount ? await api("/api/me/deletion").catch(() => null) : null;
  if (location.hash !== here || !state.me) return;
  const gyms = (info?.gyms || []).map((gym) => {
    const people = gym.learners + gym.editors;
    return `<li><b>${esc(gym.title)}</b> <span class="muted small">${esc(gym.id)} · ${esc(gym.visibility)}${people ? ` · ${people} other ${people === 1 ? "person" : "people"}` : ""}</span></li>`;
  }).join("");
  const machines = (info?.machines || []).map((machine) => `<li>${esc(machine.name)}</li>`).join("");
  const identity = [user.email !== user.name ? user.email : "", user.is_admin ? "Board admin" : "Member"].filter(Boolean).join(" · ");
  view.innerHTML = `<div class="studio member-page account">
    <header class="studio-head"><h1>Settings</h1>
      <a class="button studio-link" href="#/profile">${studioIcon("user")} Profile</a></header>
    ${memberBanner(user, identity, `<a class="button" href="#/compute">${studioIcon("chip")} Manage compute</a>
      <a class="privacy-link" href="/privacy">Privacy policy</a>`)}
    <div class="member-grid">
      <section class="panel member-alerts">
        <div class="member-heading"><span class="studio-mark green">${studioIcon("bell")}</span><h2>Notifications</h2></div>
        ${notificationsPanel(true)}
        <div data-reading-email></div>
      </section>
      ${auth === "local" ? `<section class="panel">
        <div class="member-heading"><span class="studio-mark blue">${studioIcon("lock")}</span><h2>Password</h2></div>
        <form id="password-form">
          <label>Current password <input name="old" type="password" autocomplete="current-password" required></label>
          <label>New password <input name="new" type="password" autocomplete="new-password" placeholder="At least 8 characters" minlength="8" required></label>
          <div class="member-actions"><button class="primary">Change password</button>
            <span id="password-saved" role="status" class="muted"></span></div>
        </form>
      </section>` : ""}
      ${hasAccount ? `<section class="panel member-data">
        <div class="member-heading"><span class="studio-mark blue">${studioIcon("download")}</span><h2>Your data</h2></div>
        <p>Download your profile, progress, saved code, submissions and output as JSON. The file also includes courses, machines, token details and usage. Token secrets are excluded.</p>
        <a class="button" id="export-data" href="/api/me/export" download>${studioIcon("download")} Download my data</a>
      </section>` : ""}
    </div>
    ${info ? `<details class="panel danger-zone">
      <summary class="member-heading"><span class="studio-mark">${studioIcon("trash")}</span><h2>Delete your account</h2>${studioIcon("chevron")}</summary>
      <p>This immediately deletes your profile, progress, saved code, submissions, API tokens and usage records. <b>This cannot be undone.</b> To return, you’ll need a new invite and a new account.</p>
      ${gyms ? `<p><b>Gyms you own are deleted for everyone</b>, including all versions. To keep a gym, transfer it to another owner on its course page first.</p><ul>${gyms}</ul>` : ""}
      ${machines ? `<p><b>Machines you added will disconnect</b> and stop running jobs.</p><ul>${machines}</ul>` : ""}
      ${info.blocked ? `<p class="signin-error">${esc(info.blocked)}</p>`
        : `<label class="wide">Type your ${auth === "local" ? "name" : "email"} (${esc(info.email)}) to confirm
             <input id="delete-confirm" autocomplete="off" spellcheck="false"></label>
           <div class="member-actions"><button class="danger" id="delete-account" disabled>Delete my account</button>
             <span id="delete-error" role="alert" class="signin-error"></span></div>`}
    </details>` : hasAccount ? '<p class="panel" role="status">Account deletion details are unavailable. Reload to retry.</p>' : ""}
  </div>`;
  setupNotificationsPanel();
  readingEmail.mount(view.querySelector("[data-reading-email]"), true);
  document.getElementById("password-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const saved = document.getElementById("password-saved");
    const submit = event.target.querySelector("button");
    submit.disabled = true;
    saved.textContent = "Saving…";
    try {
      await api("/api/me/password", { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(event.target))) });
      event.target.reset();
      saved.textContent = "Password changed.";
    } catch (error) {
      saved.textContent = error.message;
    } finally {
      submit.disabled = false;
    }
  });
  const input = document.getElementById("delete-confirm");
  const button = document.getElementById("delete-account");
  if (!input) return;
  input.addEventListener("input", () => {
    button.disabled = input.value.trim().toLowerCase() !== info.email.toLowerCase();
  });
  button.addEventListener("click", async () => {
    input.disabled = button.disabled = true;
    try {
      await api("/api/me", { method: "DELETE", body: JSON.stringify({ confirm: input.value }) });
    } catch (error) {
      if (!button.isConnected) return;
      document.getElementById("delete-error").textContent = error.message;
      input.disabled = button.disabled = false;
      return;
    }
    studySkills.clearHistory();
    dailyPractice.clear();
    state.me = null;
    document.getElementById("user").innerHTML = "";
    try { google.accounts.id.disableAutoSelect(); } catch {}
    history.replaceState(null, "", "#/");
    renderSignIn("Your account and your data were deleted.");
  });
}

// The board's daily limits (gymhub/guard.py): what it used today, and a way out when an attack (or a busy
// day) made it rest.
function aiChoices(providers, chosen) {
  const list = providers.some(p => p.id === chosen) || !chosen ? providers : [{id: chosen, label: chosen + " (no key on this board)"}, ...providers];
  if (!list.length) return `<option value="">No model has a key yet</option>`;
  return list.map(p => `<option value="${esc(p.id)}"${p.id === chosen ? " selected" : ""}>${esc(p.label)}${p.model ? " · " + esc(p.model) : ""}</option>`).join("");
}

// Study plans this month per model: the planner picks a random plan model per plan, so this compares them.
function planModels(plans) {
  if (!plans) return "";
  const writers = plans.choices.length ? `Each plan goes to a random one of: ${esc(plans.choices.join(", "))}. DeepSeek writes it when none has a key, at the cap, or after they fail.`
    : "No Claude or OpenAI key: DeepSeek writes every plan.";
  const rows = plans.models.map(m => `<tr><td>${esc(m.label)} <span class="muted small">${esc(m.model)}</span></td><td>${Number(m.plans)}</td><td>${Number(m.failed)}</td>
    <td>${m.seconds == null ? "" : m.seconds + " s"}</td><td>${m.usd == null ? "" : "$" + m.usd.toFixed(4)}</td><td>${m.days ?? ""}</td></tr>`).join("");
  return `<h4>Study plans this month</h4><p class="muted small">${writers} Plans are charged to the board, not to members' AI budgets.</p>
    <table class="table" id="plan-models"><thead><tr><th>model</th><th>plans</th><th>failed</th><th>avg time</th><th>avg cost</th><th>avg days</th></tr></thead>
    <tbody>${rows || `<tr><td colspan="6" class="muted">No plans yet this month.</td></tr>`}</tbody></table>`;
}

function guardPanel(guard) {
  if (!guard) return "";
  const names = { reads: "Firestore reads", writes: "Firestore writes", egress: "data sent", requests: "requests" };
  const show = (kind, value) => kind === "egress" ? `${(value / 1e6).toFixed(1)} MB` : Number(value).toLocaleString();
  const rows = Object.keys(names).map((kind) => `<tr><td>${names[kind]}</td><td>${show(kind, guard.used[kind] || 0)}</td>
      <td class="muted">${guard.limits[kind] ? show(kind, guard.limits[kind]) : "no limit"}</td></tr>`).join("");
  return `<section class="panel"><h3>Daily limits</h3>
    <p class="muted small">So that nobody can run up your bill, the board rests for the rest of the UTC day when it passes a limit:
      only admins and their machines are served. ${guard.closing ? "Far too many requests also close it with the kill switch (deploy/gcp.sh reopen opens it). " : ""}
      New accounts today: ${Number(guard.signups) || 0}.</p>
    ${guard.resting ? `<p class="invite-note">Resting until 00:00 UTC: ${esc(guard.reason)}.
      <button class="small-button" id="guard-resume">Resume: allow another day's worth today</button></p>` : ""}
    <table class="table"><thead><tr><th>today</th><th>used</th><th>limit</th></tr></thead><tbody>${rows}</tbody></table>
  </section>`;
}

async function renderAdmin() {
  setCrumbs([]);
  if (!state.me?.user.is_admin) {
    view.innerHTML = `<section class="panel"><p>Only admins can see this page.</p></section>`;
    return;
  }
  const [users, invites, gymRequests, gymReports, contentComments] = await Promise.all([
    api("/api/admin/users"), api("/api/admin/invites"), api("/api/admin/gym-requests"), api("/api/admin/gym-reports"),
    api("/api/admin/content-feedback").catch(() => ({ comments: [], github: false })),
  ]);
  const settings = users.settings;
  const base = `${location.origin}${location.pathname}#/invite/`;
  const local = state.me.auth === "local";
  const pilotMode = users.env_tasks === "pilot";  // GYMHUB_ENV_TASKS=pilot: tasks only for pilot members
  const userRows = users.users
    .map(
      (user) => `<tr data-uid="${esc(user.uid)}">
        <td>${user.picture ? `<img class="avatar small" src="${esc(user.picture)}" alt="" referrerpolicy="no-referrer">` : ""} ${esc(user.name || "")}</td>
        <td>${esc(user.email)}</td>
        <td><select data-field="role"><option ${user.role === "member" ? "selected" : ""}>member</option><option ${user.role === "admin" ? "selected" : ""}>admin</option></select></td>
        <td><select data-field="status"><option ${user.status === "active" ? "selected" : ""}>active</option><option ${user.status === "disabled" ? "selected" : ""}>disabled</option>${user.status === "waiting" ? `<option selected>waiting</option>` : ""}</select></td>
        ${pilotMode ? `<td><select data-field="pilot"><option value="no" ${user.pilot ? "" : "selected"}>no</option><option value="yes" ${user.pilot ? "selected" : ""}>yes</option></select></td>` : ""}
        <td class="muted small">${esc(user.joined_by || "")}</td>
        <td class="muted small">${user.role === "admin" ? "no limits" : `${Math.round((user.usage?.seconds_today || 0) / 60)} min today · ${user.usage?.jobs_this_hour || 0} runs this hour`}</td>
        <td class="muted small">${user.last_login ? ago(user.last_login) : "never"}</td>
        ${local ? `<td class="row-actions">${user.uid.startsWith("l_") ? `<button class="small-button ghost" data-reset>Password reset link</button>` : ""}</td>` : ""}</tr>`
    )
    .join("");
  const inviteRows = invites.invites
    .map((invite) => {
      const expired = invite.expires_at < Date.now() / 1000;
      const used = invite.uses_left <= 0;
      const state_ = expired ? "expired" : used ? "used up" : `${invite.uses_left} of ${invite.uses_total} left`;
      return `<tr data-code="${esc(invite.code)}">
        <td><input class="invite-link" readonly value="${esc(base + invite.code)}"></td>
        <td>${esc(invite.email || "anyone")}${invite.pilot ? ` <span class="muted small">(pilot)</span>` : ""}</td><td class="muted small">${esc(invite.note || "")}</td>
        <td>${esc(state_)}</td><td class="muted small">${expired ? "expired" : `expires ${new Date(invite.expires_at * 1000).toLocaleDateString()}`}</td>
        <td class="row-actions"><button class="small-button" data-copy>Copy</button> <button class="small-button ghost" data-revoke>Revoke</button></td></tr>`;
    })
    .join("");
  view.innerHTML = `
    <h2 class="page-title">Admin</h2>
    <p><a href="#/ml100/reports">Review reported ML 100 solutions</a></p>
    <section class="panel" id="metrics-panel"><h3>Product metrics</h3><p class="muted small">Loading…</p></section>
    ${state.me.env_tasks && state.me.user?.is_admin ? `<section class="panel" id="env-pilot"><h3>Workspace pilot</h3>
      <button id="env-pilot-load">Load costs, feedback and host controls</button></section>` : ""}
    <section class="panel" id="health-panel"><h3>Health</h3><p class="muted small">Loading…</p></section>
    <p class="muted small">Gym uploads and every member's versions are on the <a href="#/gyms">Learn</a> page.</p>
    <section class="panel"><h3>Invite someone</h3>
      <form id="invite-form" class="admin-form">
        ${local
          ? `<label>Name <input name="email" autocapitalize="none" spellcheck="false" placeholder="optional: the account name it creates"></label>
             <label>Role <select name="role"><option>member</option><option>admin</option></select></label>`
          : `<label>Email <input name="email" type="email" placeholder="optional: only this account can use it"></label>`}
        <label>Uses <input name="uses" type="number" min="1" max="1000" value="1"></label>
        <label>Valid for (days) <input name="days" type="number" min="1" max="365" value="14"></label>
        <label>Note <input name="note" placeholder="optional"></label>
        ${pilotMode ? `<label class="check"><input type="checkbox" name="pilot"> Pilot: also opens environment tasks (works for existing accounts too)</label>` : ""}
        <button class="primary">Create invite link</button>
      </form>
      <table class="table"><thead><tr><th>link</th><th>for</th><th>note</th><th>uses</th><th>expiry</th><th></th></tr></thead>
        <tbody>${inviteRows || `<tr><td colspan="6" class="muted">No invites yet.</td></tr>`}</tbody></table>
    </section>
    <section class="panel"><h3>Users</h3>
      ${users.users.some((user) => user.status === "waiting")
        ? `<p class="invite-note">${users.users.filter((user) => user.status === "waiting").length} waiting to join. Set a status to <b>active</b> to let them in.</p>` : ""}
      <table class="table" id="users-table"><thead><tr><th>name</th><th>email</th><th>role</th><th>status</th>${pilotMode ? "<th>tasks pilot</th>" : ""}<th>joined via</th><th>usage</th><th>last sign-in</th>${local ? "<th></th>" : ""}</tr></thead>
        <tbody>${userRows || `<tr><td colspan="7" class="muted">Nobody has signed in yet.</td></tr>`}</tbody></table>
      <p class="muted small">Always admins (set on the server): ${esc(users.admin_emails.join(", ") || "none")}</p>
    </section>
    <section class="panel"><h3>Limits for members</h3>
      <p class="muted small">Only running code counts (Run, Submit, Bench). Saving is never limited, and admins have no limits. 0 means no limit.</p>
      <form id="limits-form" class="admin-form">
        <label>Runs per hour <input name="jobs_per_hour" type="number" min="0" max="10000" value="${users.limits.jobs_per_hour}"></label>
        <label>Machine minutes per day (UTC) <input name="minutes_per_day" type="number" min="0" max="1440" value="${users.limits.minutes_per_day}"></label>
        <label>Jobs waiting at once <input name="max_waiting" type="number" min="0" max="100" value="${users.limits.max_waiting}"></label>
        <button class="primary">Save limits</button> <span id="limits-saved" class="muted small"></span>
      </form>
    </section>
    <section class="panel"><h3>AI spend</h3>
      <p class="muted small">${users.ai.enabled ? "" : "The default tutor model has no key on this board. "}${users.ai.claude ? "" : "Essay grading needs an Anthropic API key. "}Everything the board spends on AI this month (tutor, study chat and essay grading, admins included): <b>$${users.ai.spent.usd.toFixed(2)}</b> over ${users.ai.spent.requests} requests. At the cap, the tutor pauses and essays are self-marked until the 1st (UTC). 0 means no cap.</p>
      <p class="muted small">Admins can choose any configured model. Signed-in members can use Haiku, Luna, Qwen4 and DeepSeek Flash where available. A restricted default automatically switches to an allowed model for members. Guests have no AI access.</p>
      <form id="ai-form" class="admin-form">
        <label>Monthly cap (USD) <input name="monthly_usd" type="number" min="0" max="100000" step="0.01" value="${users.ai.monthly_usd}"></label>
        <label>Tutor model <select name="tutor_provider">${aiChoices(users.ai.providers, users.ai.tutor_provider)}</select></label>
        <label>Study chat model <select name="chat_provider">${aiChoices([{id: "planner", label: "Study planner endpoint"}, ...users.ai.providers], users.ai.chat_provider)}</select></label>
        <button class="primary">Save</button> <span id="ai-saved" class="muted small"></span>
      </form>
      ${planModels(users.ai.plans)}
    </section>
    ${guardPanel(users.guard)}
    <section class="panel"><h3>Access settings</h3>
      <form id="settings-form" class="admin-form">
        <label class="wide">Anyone with an email at these domains can sign in without an invite
          <input name="domains" placeholder="example.com, school.edu" value="${esc(settings.allowed_domains.join(", "))}"></label>
        <label class="check"><input type="checkbox" name="open_signup" ${settings.open_signup ? "checked" : ""}>
          Open sign-up: anyone with a verified Google account can join as a member, without an invite.
          Turn this on to open the board to the public.</label>
        <label>Open sign-ups in all before the rest wait for you (${Number(settings.signups_so_far || 0)} so far; 0: no limit)
          <input name="signups_total" type="number" min="0" max="10000000" value="${Number(settings.signups_total ?? 50)}"></label>
        <label>New accounts a day (UTC) before the rest wait for you <input name="signups_per_day" type="number" min="0" max="100000"
          value="${Number(settings.signups_per_day ?? 100)}"></label>
        <label class="check"><input type="checkbox" name="approve_signups" ${settings.approve_signups ? "checked" : ""}>
          Approve every new account: open sign-up puts people on a waitlist, and you let them in here (Users, status <b>active</b>).
          This overrides the two numbers above: nobody gets in by themselves. Invite links still let people in at once.</label>
        ${settings.open_signup && settings.approve_signups ? `<p class="invite-note"><b>Every new account waits for you.</b>
          To let the first ${Number(settings.signups_total ?? 50) || "any number of"} open sign-ups in by themselves, untick "Approve every new account" and save.</p>` : ""}
        <label class="check"><input type="checkbox" name="members_can_run" ${settings.members_can_run ? "checked" : ""}>
          Members can run code. ${state.me?.pools
            ? "Their jobs run on the compute pool, in containers: no network, no access to the machine owner's files, limited memory and processes."
            : "Each member's runs are graded on their own worker (Compute page), never on anyone else's machine."}
          Their code and progress are kept separate.</label>
        <label class="check"><input type="checkbox" name="public_gyms_need_review" ${settings.public_gyms_need_review ? "checked" : ""}>
          An admin approves members' gyms before they become public (listed in Explore for everyone). On unless you turn it off.</label>
        <button class="primary">Save settings</button> <span id="settings-saved" class="muted small"></span>
      </form>
    </section>
    ${gymRequests.requests.length ? `<section class="panel"><h3>Gyms waiting to go public</h3>
      <table class="table"><thead><tr><th>gym</th><th>exercises</th><th>asked by</th><th>now</th><th></th></tr></thead><tbody>
      ${gymRequests.requests.map((r) => `<tr data-gym="${esc(r.id)}"><td><a href="#/gym/${encodeURIComponent(r.id)}">${esc(r.title)}</a>
          <div class="muted small">${esc(r.description || "")}</div></td><td>${Number(r.problems) || 0}</td>
          <td>${esc(r.requested_by || "")} <span class="muted small">${r.requested_at ? ago(r.requested_at) : ""}</span></td><td>${esc(r.visibility)}</td>
          <td class="row-actions"><button class="small-button" data-approve="1">Approve</button> <button class="small-button ghost" data-approve="0">Decline</button></td></tr>`).join("")}
      </tbody></table></section>` : ""}
    ${reportsPanel(gymReports)}
    ${contentCommentsPanel(contentComments)}`;
  bindPilotReport();
  view.querySelectorAll("[data-feedback]").forEach((button) =>
    button.addEventListener("click", async () => {
      const id = button.closest("tr")?.dataset.comment;
      try {
        if (id) await api(`/api/admin/content-feedback/${encodeURIComponent(id)}`, { method: "POST", body: JSON.stringify({ action: button.dataset.feedback }) });
        else await api("/api/admin/content-feedback-queued", { method: "POST" });
        renderAdmin();
      } catch (error) {
        alert(error.message);
      }
    }),
  );
  view.querySelectorAll("[data-moderate]").forEach((button) =>
    button.addEventListener("click", async () => {
      const gymId = button.closest("tr").dataset.gym;
      const action = button.dataset.moderate;
      let note = "";
      if (action === "hide" && (note = prompt(`Hide ${gymId}? Its owner sees this note:`, "Hidden after reports")) === null) return;
      if (action === "remove" && prompt(`Delete ${gymId} for everyone? Learners keep their progress. Type its id to confirm.`) !== gymId) return;
      try {
        await api(`/api/admin/gym-reports/${encodeURIComponent(gymId)}`, { method: "POST", body: JSON.stringify({ action, note }) });
        renderAdmin();
      } catch (error) {
        alert(error.message);
      }
    }),
  );
  view.querySelectorAll("[data-approve]").forEach((button) =>
    button.addEventListener("click", async () => {
      const gymId = button.closest("tr").dataset.gym;
      try {
        await api(`/api/admin/gym-requests/${encodeURIComponent(gymId)}`, { method: "POST", body: JSON.stringify({ approve: button.dataset.approve === "1" }) });
        renderAdmin();
      } catch (error) {
        alert(error.message);
      }
    }),
  );

  renderMetrics().catch(() => {});
  renderHealth().catch(() => {});
  document.getElementById("invite-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.target);
    try {
      const invite = await api("/api/admin/invites", {
        method: "POST",
        body: JSON.stringify({ email: form.get("email") || null, role: form.get("role") || "member", uses: Number(form.get("uses")), days: Number(form.get("days")), note: form.get("note") || "", pilot: form.get("pilot") === "on" }),
      });
      await navigator.clipboard?.writeText(base + invite.code).catch(() => {});
      renderAdmin();
    } catch (error) {
      alert(error.message);
    }
  });
  view.querySelectorAll("tr[data-code]").forEach((row) => {
    row.querySelector("[data-copy]").addEventListener("click", async () => {
      const input = row.querySelector(".invite-link");
      input.select();
      await navigator.clipboard?.writeText(input.value).catch(() => document.execCommand("copy"));
      row.querySelector("[data-copy]").textContent = "Copied";
    });
    row.querySelector("[data-revoke]").addEventListener("click", async () => {
      if (!confirm("Revoke this invite link?")) return;
      await api(`/api/admin/invites/${encodeURIComponent(row.dataset.code)}`, { method: "DELETE" });
      renderAdmin();
    });
  });
  view.querySelectorAll("#users-table [data-reset]").forEach((button) =>
    button.addEventListener("click", async () => {
      const uid = button.closest("tr").dataset.uid;
      try {
        const reset = await api(`/api/admin/users/${encodeURIComponent(uid)}/password-reset`, { method: "POST" });
        await navigator.clipboard?.writeText(base + reset.code).catch(() => {});
        renderAdmin();
      } catch (error) {
        alert(error.message);
      }
    })
  );
  document.getElementById("guard-resume")?.addEventListener("click", async () => {
    try {
      await api("/api/admin/guard/resume", { method: "POST" });
      renderAdmin();
    } catch (error) {
      alert(error.message);
    }
  });
  view.querySelectorAll("#users-table select").forEach((select) =>
    select.addEventListener("change", async () => {
      const uid = select.closest("tr").dataset.uid;
      try {
        await api(`/api/admin/users/${encodeURIComponent(uid)}`, { method: "POST", body: JSON.stringify({ [select.dataset.field]: select.dataset.field === "pilot" ? select.value === "yes" : select.value }) });
      } catch (error) {
        alert(error.message);
        renderAdmin();
      }
    })
  );
  document.getElementById("limits-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.target);
    try {
      await api("/api/admin/limits", {
        method: "PUT",
        body: JSON.stringify({
          jobs_per_hour: Number(form.get("jobs_per_hour")),
          minutes_per_day: Number(form.get("minutes_per_day")),
          max_waiting: Number(form.get("max_waiting")),
        }),
      });
      document.getElementById("limits-saved").textContent = "Saved.";
    } catch (error) {
      alert(error.message);
    }
  });
  document.getElementById("ai-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.target);
    try {
      const body = { monthly_usd: Number(form.get("monthly_usd")) };
      for (const name of ["tutor_provider", "chat_provider"]) if (form.get(name)) body[name] = form.get(name);
      await api("/api/admin/ai", { method: "PUT", body: JSON.stringify(body) });
      document.getElementById("ai-saved").textContent = "Saved.";
    } catch (error) {
      alert(error.message);
    }
  });
  document.getElementById("settings-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.target);
    try {
      await api("/api/admin/settings", {
        method: "PUT",
        body: JSON.stringify({
          allowed_domains: String(form.get("domains") || "").split(/[\s,]+/).filter(Boolean),
          members_can_run: form.get("members_can_run") === "on",
          public_gyms_need_review: form.get("public_gyms_need_review") === "on",
          open_signup: form.get("open_signup") === "on",
          approve_signups: form.get("approve_signups") === "on",
          signups_per_day: Number(form.get("signups_per_day") || 0),
          signups_total: Number(form.get("signups_total") || 0),
        }),
      });
      document.getElementById("settings-saved").textContent = "Saved.";
      const me = await api("/api/me");
      state.me = me;
    } catch (error) {
      alert(error.message);
    }
  });
}

// ---------- product metrics (admin; gymhub/metrics.py) ---------------------------------------------------

const ymd = (day) => `${day.slice(0, 4)}-${day.slice(4, 6)}-${day.slice(6, 8)}`;
const shortDay = (day) => new Date(`${ymd(day)}T00:00:00Z`).toLocaleDateString(undefined, { month: "short", day: "numeric", timeZone: "UTC" });

// One series over the last 30 days: thin bars from the baseline, a hover title on each, a table below for exact numbers.
function dailyBars(daily, field, label) {
  const width = 600, height = 90, gap = 2, n = daily.length;
  const max = Math.max(1, ...daily.map((d) => d[field]));
  const bar = (width - gap * (n - 1)) / n;
  const bars = daily.map((d, i) => {
    const h = d[field] ? Math.max(2, (d[field] / max) * (height - 4)) : 0;
    const x = i * (bar + gap);
    return `<g><title>${shortDay(d.day)}: ${d[field]} ${label}</title>
      <rect x="${x}" y="0" width="${bar}" height="${height}" fill="transparent"></rect>
      ${h ? `<rect x="${x}" y="${height - h}" width="${bar}" height="${h}" rx="2" fill="var(--accent)"></rect>` : ""}</g>`;
  }).join("");
  return `<figure class="metric-chart"><figcaption class="small">${label} per day, last ${n} days (UTC) <span class="muted">· peak ${max}</span></figcaption>
    <svg viewBox="0 0 ${width} ${height + 1}" preserveAspectRatio="none" role="img" aria-label="${label} per day, last ${n} days">
      ${bars}<line x1="0" x2="${width}" y1="${height + 0.5}" y2="${height + 0.5}" stroke="var(--line)"></line></svg>
    <div class="metric-axis muted small"><span>${shortDay(daily[0].day)}</span><span>${shortDay(daily[n - 1].day)}</span></div></figure>`;
}

// RFC 001 M4: each target against the validation window, the verdict, and the window's settings.
function goNoGo(v, pilot) {
  if (!v) return "";
  const label = { go: "GO", no_go: "NO-GO", in_progress: "in progress" }[v.verdict];
  const badge = { go: "good", no_go: "bad", in_progress: "wait" }[v.verdict];
  const names = { signups: "sign-ups", active_30d: "active (30 days)", weekly_returners: "weekly returners", paying: "paying" };
  const status = { met: "good", on_track: "run", behind: "bad", unknown: "" };
  const rows = v.rows.map((r) => `<tr><td>${names[r.name]}</td><td>${r.value ?? "–"}</td><td>${r.target}</td><td>${r.pace ?? "–"}</td>
      <td><span class="badge ${status[r.status]}">${esc(r.status.replace("_", " "))}</span></td></tr>`).join("");
  const window_ = v.started ? `Day ${v.days_elapsed} of ${v.weeks * 7}, ${v.days_left} days left.` : "Set the window's first day to see the pace.";
  const feedback = pilot ? `<p class="small">Pilot feedback: ${pilot.answers} answers from ${pilot.people} people;
      would do another next week: ${pilot.again == null ? "–" : `${Math.round(pilot.again * 100)}%`};
      would pay: ${pilot.would_pay.yes} yes, ${pilot.would_pay.maybe} maybe, ${pilot.would_pay.no} no; ${pilot.interviews} asked for a call.</p>` : "";
  return `<h4>Go / no-go <span class="badge ${badge}">${label}</span> <span class="muted small">${esc(window_)}</span></h4>
    <table class="table health-table"><thead><tr><th>target</th><th>now</th><th>goal</th><th>pace today</th><th></th></tr></thead><tbody>${rows}</tbody></table>
    ${feedback}
    <form id="validation-form" class="admin-form">
      <label>Window starts <input name="started" type="date" value="${v.started ? `${v.started.slice(0, 4)}-${v.started.slice(4, 6)}-${v.started.slice(6)}` : ""}"></label>
      <label>Weeks <input name="weeks" type="number" min="1" max="52" value="${v.weeks}"></label>
      <label>Paying (counted by hand) <input name="paying" type="number" min="0" value="${v.rows.find((r) => r.name === "paying").value ?? ""}"></label>
      <button class="small-button">Save</button> <button type="button" class="small-button ghost" id="validation-copy">Copy as Markdown</button>
      <span id="validation-saved" class="muted small"></span></form>`;
}

function wireGoNoGo(v) {
  const form = document.getElementById("validation-form");
  if (!form) return;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    const body = { weeks: Number(data.get("weeks")) };
    if (data.get("started")) body.started = String(data.get("started")).replaceAll("-", "");
    if (data.get("paying") !== "") body.paying = Number(data.get("paying"));
    try {
      await api("/api/admin/validation", { method: "PUT", body: JSON.stringify(body) });
      renderMetrics().catch(() => {});
    } catch (error) {
      document.getElementById("validation-saved").textContent = error.message;
    }
  });
  document.getElementById("validation-copy")?.addEventListener("click", async () => {
    await navigator.clipboard?.writeText(v.text).catch(() => {});
    document.getElementById("validation-saved").textContent = "Copied.";
  });
}

async function renderMetrics() {
  const host = document.getElementById("metrics-panel");
  if (!host) return;
  const m = await api("/api/admin/metrics");
  const s = m.summary, t = m.targets;
  const tile = (value, label, target) => `<div><b>${value == null ? "–" : Number(value).toLocaleString()}${target ? `<small class="muted"> / ${target}</small>` : ""}</b><span>${label}</span></div>`;
  const weeks = m.weeks.filter((w) => m.since && w.to >= m.since).map((w) => `<tr><td>${shortDay(w.from)} – ${shortDay(w.to)}</td><td>${w.active}</td>
      <td>${w.returners == null ? "–" : w.returners}</td><td>${w.signups}</td><td>${w.activations}</td><td>${w.completions}</td></tr>`).join("");
  const gyms = m.gyms.map((g) => `<tr><td>${esc(g.gym)}</td><td>${g.last_30d}</td><td>${g.all}</td></tr>`).join("");
  const tasks = m.tasks.map((g) => `<tr><td>${esc(g.task)}</td><td>${g.last_30d}</td><td>${g.all}</td></tr>`).join("");
  const days = [...m.daily].reverse().filter((d) => d.active || d.signups || d.activations || d.completions || d.waitlisted)
    .map((d) => `<tr><td>${shortDay(d.day)}</td><td>${d.active}</td><td>${d.signups}${d.waitlisted ? ` <span class="muted small">${d.waitlisted} waited</span>` : ""}</td><td>${d.activations}</td><td>${d.completions}</td></tr>`).join("");
  host.innerHTML = `<h3>Product metrics</h3>
    <p class="muted small">Counted by the board itself, members only (admins are left out). ${m.since ? `Counting since ${shortDay(m.since)}.` : "Nothing counted yet."}
      Targets are RFC 001's go/no-go numbers.</p>
    <div class="health-grid">
      ${tile(s.signups, "sign-ups", t.signups)}
      ${tile(s.active_30d, "active in the last 30 days", t.active_30d)}
      ${tile(s.weekly_returners, "weekly returners (active this week and last)", t.weekly_returners)}
      ${tile(s.paying, "paying (counted by hand)", t.paying)}
    </div>
    <div class="health-grid">
      ${tile(s.dau, "active today")}${tile(s.wau, "active in the last 7 days")}
      ${tile(s.activations, "activated (passed a first task)")}${tile(s.completions, "task completions")}
      ${tile(s.waitlist, "on the waitlist now")}
    </div>
    ${goNoGo(m.validation, m.pilot_feedback)}
    ${dailyBars(m.daily, "active", "active members")}
    <details><summary>Weeks</summary>
      <table class="table health-table"><thead><tr><th>7 days</th><th>active</th><th>returners</th><th>sign-ups</th><th>activated</th><th>completions</th></tr></thead><tbody>${weeks}</tbody></table></details>
    <details><summary>Days</summary>
      <table class="table health-table"><thead><tr><th>day</th><th>active</th><th>sign-ups</th><th>activated</th><th>completions</th></tr></thead>
        <tbody>${days || `<tr><td colspan="5" class="muted">Nothing yet.</td></tr>`}</tbody></table></details>
    <details><summary>Completions per gym</summary>
      <table class="table health-table"><thead><tr><th>gym</th><th>last 30 days</th><th>all</th></tr></thead>
        <tbody>${gyms || `<tr><td colspan="3" class="muted">Nothing yet.</td></tr>`}</tbody></table></details>
    <details><summary>Most completed tasks</summary>
      <table class="table health-table"><thead><tr><th>task</th><th>last 30 days</th><th>all</th></tr></thead>
        <tbody>${tasks || `<tr><td colspan="3" class="muted">Nothing yet.</td></tr>`}</tbody></table></details>
    <p class="muted small">Active: used the board while signed in that day. Activated: passed their first task. A completion is a member's first pass of a task (per language).
      Weekly returners were active in the last 7 days and the 7 before. Updated within about a minute, cached for 5. No third-party trackers: see the <a href="/privacy">privacy page</a>.</p>`;
  wireGoNoGo(m.validation);
}

// ---------- health (admin) ---------------------------------------------------------------------------

async function renderHealth() {
  const host = document.getElementById("health-panel");
  if (!host) return;
  const h = await api("/api/admin/health");
  const sec = (value) => (value == null ? "-" : value < 1 ? `${Math.round(value * 1000)} ms` : value < 120 ? `${value.toFixed(1)} s` : `${(value / 60).toFixed(1)} min`);
  const pct = (value) => (value == null ? "-" : `${(value * 100).toFixed(1)}%`);
  const label = (w) => (w.hours === 1 ? "last hour" : w.hours % 24 === 0 ? `last ${w.hours === 24 ? "day" : `${w.hours / 24} days`}` : `last ${w.hours} h`);
  const windows = h.windows;
  const row = (name, cell) => `<tr><th>${name}</th>${windows.map((w) => `<td>${cell(w)}</td>`).join("")}</tr>`;
  const spread = (s) => (s.n ? `${sec(s.p50)} <span class="muted small">p95 ${sec(s.p95)}</span>` : "-");
  const metrics = [
    row("jobs", (w) => `${w.jobs} <span class="muted small">${esc(Object.entries(w.by_action).map(([a, n]) => `${n} ${a}`).join(", "))}</span>`),
    row("queue wait, p50", (w) => spread(w.queue_wait_s)),
    row("run time, p50", (w) => spread(w.run_s)),
    row("error rate", (w) => (w.finished ? `${pct(w.error_rate)} <span class="muted small">${w.errors} of ${w.finished}</span>` : "-")),
    row("cancelled", (w) => `${w.cancelled}`),
  ].join("");
  const ids = [...new Set(windows.flatMap((w) => Object.keys(w.machines)))];
  const machines = ids
    .map((id) => {
      const first = windows.map((w) => w.machines[id]).find(Boolean);
      const cells = windows
        .map((w) => {
          const m = w.machines[id];
          if (!m) return `<td class="muted">-</td>`;
          const online = m.online_s == null ? "online time unknown" : `${sec(m.busy_s)} busy of ${sec(m.online_s)} online`;
          return `<td><b>${pct(m.utilization)}</b> <span class="muted small">${online}; ${m.jobs} jobs, ${m.errors} errors</span></td>`;
        })
        .join("");
      return `<tr><td>${esc(first.name)}</td><td class="muted small">${esc(first.hardware || "")}</td>${cells}</tr>`;
    })
    .join("");
  const heads = windows.map((w) => `<th>${label(w)}</th>`).join("");
  host.innerHTML = `<h3>Health</h3>
    <div class="health-grid">
      <div><b>${h.queued_now}</b><span>waiting now</span></div>
      <div><b>${h.running_now}</b><span>running now</span></div>
    </div>
    <table class="table health-table"><thead><tr><th></th>${heads}</tr></thead><tbody>${metrics}</tbody></table>
    ${machines ? `<h4>Machine utilization <span class="muted small">(busy time / online time)</span></h4>
      <table class="table health-table"><thead><tr><th>machine</th><th>hardware</th>${heads}</tr></thead><tbody>${machines}</tbody></table>` : ""}
    <p class="muted small">From the newest ${h.sampled} jobs${h.complete ? "" : " (fewer than all jobs of the period: the numbers cover only those)"}. Error rate counts machine jobs that ended in error. Every step of a job is also logged: in Cloud Logging, filter on jsonPayload.event="job_finished" (or job_created, job_leased, job_requeued).</p>`;
}

// ---------- uploaded gyms (admin) -------------------------------------------------------------

const VERSION_BADGE = { validating: "wait", published: "good", failed: "bad" };

function versionDetails(version) {
  const checks = version.checks || [];
  const failed = checks.filter((check) => !check.ok);
  const parts = [];
  if (version.status === "validating") parts.push(`<p class="muted small">A machine is checking this version…</p>`);
  if (checks.length) parts.push(`<p class="small">${checks.length - failed.length} of ${checks.length} checks passed.</p>`);
  if ((version.errors || []).length)
    parts.push(`<ul class="version-errors">${version.errors.map((error) => `<li>${esc(error)}</li>`).join("")}</ul>`);
  if ((version.warnings || []).length)
    parts.push(`<ul class="version-warnings muted small">${version.warnings.map((warning) => `<li>${esc(warning)}</li>`).join("")}</ul>`);
  return parts.join("");
}

async function loadVersions(box, current) {
  const since = box.dataset.revision;
  const { versions, revision, unchanged } = await api("/api/gym-versions" + (since ? "?since=" + encodeURIComponent(since) : ""));
  if (!current()) return false;
  if (unchanged) return box.dataset.pending === "true";
  box.dataset.revision = revision || "";
  const pending = versions.some((version) => version.status === "validating");
  box.dataset.pending = String(pending);
  if (!versions.length) {
    box.innerHTML = `<p class="muted small">No gyms uploaded yet.</p>`;
    return false;
  }
  box.innerHTML = `<table class="table versions-table"><thead><tr><th>gym</th><th>version</th><th>status</th><th>exercises</th><th>uploaded</th><th></th></tr></thead><tbody>
    ${versions
      .map(
        (version) => `<tr>
          <td>${version.status === "published" && version.live ? `<a href="#/gym/${encodeURIComponent(version.gym)}">${esc(version.title || version.gym)}</a>` : esc(version.title || version.gym)}<div class="muted small">${esc(version.gym)}</div></td>
          <td>v${version.version}${version.live ? ` <span class="badge good">live</span>` : ""}</td>
          <td><span class="badge ${VERSION_BADGE[version.status] || ""}">${esc(version.status)}</span></td>
          <td>${version.exercises ?? ""}</td>
          <td class="muted small">${esc(version.created_by || "")}<br>${ago(version.created_at)}</td>
          <td class="version-detail">${versionDetails(version)}</td></tr>`
      )
      .join("")}</tbody></table>`;
  return pending;
}

function setupGymUploads() {
  const panel = document.getElementById("create-gym");
  const box = panel.querySelector("#versions");
  let timer = null;
  let generation = 0;
  const refresh = async () => {
    clearTimeout(timer);
    const request = ++generation;
    const current = () => request === generation && panel.isConnected && panel.open && !document.hidden;
    if (!current()) return;
    try {
      const pending = await loadVersions(box, current);
      if (pending && current()) timer = setTimeout(refresh, box.dataset.revision ? 15000 : 3000);
    } catch (error) {
      if (!current()) return;
      delete box.dataset.revision;
      box.innerHTML = `<p class="error small">${esc(error.message)}</p>`;
    }
  };
  panel.addEventListener("toggle", refresh);
  document.addEventListener("visibilitychange", refresh);
  state.disposers.push(() => {
    generation++;
    clearTimeout(timer);
    document.removeEventListener("visibilitychange", refresh);
  });
  refresh();
  document.getElementById("upload-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const file = event.target.bundle.files[0];
    const result = document.getElementById("upload-result");
    const button = event.target.querySelector("button");
    if (!file) return;
    button.disabled = true;
    result.innerHTML = `<p class="muted small">Uploading ${esc(file.name)}…</p>`;
    try {
      const reply = await api("/api/gym-versions", { method: "POST", body: file,
        headers: { "Content-Type": /\.md$/i.test(file.name) ? "text/markdown" : "application/gzip" } });
      const version = reply.version;
      result.innerHTML = version.duplicate
        ? `<p class="small">This exact bundle is already v${version.version} (${esc(version.status)}).</p>`
        : `<p class="small">Uploaded ${esc(version.gym)} v${version.version}. Validation is queued.</p>` +
          (reply.warning ? `<p class="warning small">${esc(reply.warning)}</p>` : "");
      event.target.reset();
      clearTimeout(timer);
      refresh();
    } catch (error) {
      result.innerHTML = `<p class="error small">${esc(error.message)}</p>` +
        (error.errors?.length ? `<ul class="version-errors">${error.errors.map((item) => `<li>${esc(item)}</li>`).join("")}</ul>` : "");
    } finally {
      button.disabled = false;
    }
  });
}
// A separate URL keeps guest navigation away from account bootstrap, polling,
// invite redemption and the member router, even when this browser has a cookie.
if (location.pathname.replace(/\/$/, "") === "/guest") {
  state.guest = true;
  guestPractice.start();
} else if (document.body.classList.contains("public-library")) {
  state.guest = true;
  publicLibrary.start();
} else boot();
