"use strict";
// Practice is available on all boards. Repository tasks require /api/me "env_tasks".
// The workspace is either a container on your own
// machine (python -m gymhub.cli task ...; the page shows the commands and takes the snapshot, work.tar, as an
// upload) or, where the board has a Modal task host, a terminal in the browser (M2: envTerminal). Then the verdict.
// Uses helpers from app.js (api, esc, md, ago, view, state, setCrumbs). Loaded before app.js.

const ENV_ACTIVE = ["queued", "provisioning", "ready", "running"];
const ENV_WAITING = ["submitted", "verifying"];

async function renderEnvTasks() {
  setCrumbs([]);
  const here = location.hash;
  const pilot = state.me?.env_tasks;
  const [home, data] = await Promise.all([
    api("/api/home").catch(() => ({gyms: []})),
    practiceTasks().then(tasks => ({tasks})),
  ]);
  if (location.hash !== here) return;
  const rows = data.tasks || [];
  if (pilot) state.me.practiceRepos = rows;
  state.practicePaths = practicePaths(home.gyms, rows);
  const resume = practiceResume(state.practicePaths, practicePosition());
  const items = practiceItems(home.gyms, rows);
  view.innerHTML = `<div class="studio practice-home">
    <header class="studio-head"><h1>Practice</h1>
      <nav class="studio-links" aria-label="Practice resources">
        <a href="#/tasks/engineering">${studioIcon("code")} AI Engineering Gym</a>
        <a href="#/tasks/benchmarks">${studioIcon("bot")} Agent benchmarks</a>
        <a href="#/skills">Engineering skills</a>
        ${pilot ? `<a href="#/scenarios" aria-label="Scenarios · Lead and review agent work">Scenarios</a><a href="#/teams">${studioIcon("network")} Teams and agents</a><a href="#/profile">${studioIcon("target")} Your profile</a>` : ""}
      </nav>
      ${rows.length ? `<a class="button studio-link" href="#/challenge">${studioIcon("trophy")} Weekly leaderboard</a>`
        : `<a class="button studio-link" href="#/gyms">${studioIcon("book")} Browse courses</a>`}
    </header>
    ${resume ? `<section class="panel practice-intro"><h2>Continue where you left off</h2><p>${esc(resume.path.title)} · Step ${resume.number} of ${resume.path.steps.length}</p><a class="button primary practice-resume" href="${resume.step.href}">Continue · ${esc(resume.step.title.replace(/^Lesson: /, ""))} →</a></section>` : ""}
    ${practiceFeature(rows.length > 0)}
    ${practiceLibrary(items)}
    ${pilot && !rows.length ? '<p class="muted">No repository tasks are published on this board yet.</p>' : ""}
    <section class="studio-feature practice-demo">
      <div><span class="studio-kicker">Incident simulation · 2 min</span>
        <h2>Stop the retry storm</h2>
        <p>A five-second slowdown is over. Why are requests still timing out? Adjust the retry budget to bring latency back under 400 ms.</p>
        <a class="button try-link" href="/static/try.html">Open full simulation ${studioIcon("arrow")}</a>
      </div>
      <div class="demo-controls">
        <div class="studio-head"><span>p99 response time</span><strong id="demo-tail" role="status"></strong></div>
        <svg viewBox="0 0 600 200" preserveAspectRatio="none" role="img" aria-label="Simulated response time over 40 seconds. Shading marks the slowdown.">
          <rect x="150" width="75" height="200" fill="#fbbf2440"/>
          <path d="M0 0H600M0 100H600M0 200H600" stroke="#ffffff45" stroke-width="2"/>
          <path d="M0 120H600" stroke="#ffc76a" stroke-dasharray="8 5" stroke-width="2"/>
          <polyline id="demo-curve" fill="none" stroke="#81ffbd" stroke-width="3" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>
        </svg>
        <div class="studio-head demo-ticks"><span>0 s</span><span>10</span><span>20</span><span>30</span><span>40 s</span></div>
        <label class="studio-head" for="demo-budget">Retry budget <output id="demo-limit" for="demo-budget"></output></label>
        <input id="demo-budget" type="range" min="0" max="30" step="5" value="30">
      </div>
    </section>
    ${state.practicePaths.length ? '<h2 class="section-title">Guided practice</h2>' : ""}
    ${practicePanel(state.practicePaths, resume)}
    ${interviewPrep.entry(home.gyms)}
    ${pilot && state.me?.user?.is_admin ? `<section class="panel" id="env-pilot"><h3>Pilot (admins)</h3>
      <button id="env-pilot-load">Load costs, feedback and host controls</button></section>` : ""}
  </div>`;
  visualLabs.preview(view.querySelector(".lab-feature canvas"));
  wirePracticeLibrary(items);
  const slider = view.querySelector("#demo-budget");
  const link = view.querySelector(".try-link");
  slider.oninput = () => {
    const budget = slider.valueAsNumber;
    const trace = retryTrace(3, 100, budget === 30 ? 100 : budget);
    const value = budget === 30 ? "Unlimited" : budget + "%";
    slider.setAttribute("aria-valuetext", value);
    view.querySelector("#demo-limit").textContent = value;
    const tail = view.querySelector("#demo-tail");
    tail.textContent = trace.tail + " ms · " + (trace.passed ? "Recovered" : "Over target");
    tail.classList.toggle("miss", !trace.passed);
    view.querySelector("#demo-curve").setAttribute("points", retryPoints(trace.series));
    link.href = "/static/try.html" + (budget === 30 ? "" : "?budget=" + budget);
  };
  slider.oninput();
  // This report scans everyone's recent sessions and feedback. Only fetch it on request.
  document.getElementById("env-pilot-load")?.addEventListener("click", async event => {
    const button = event.currentTarget;
    button.disabled = true;
    button.textContent = "Loading…";
    try { await envPilotPanel(); }
    catch {
      button.textContent = "Couldn’t load the pilot report. Try again";
      button.disabled = false;
    }
  });
}

function envFeedbackSummary(f) {
  if (!f) return "";
  const pct = (value) => (value == null ? "–" : `${Math.round(value * 100)}%`);
  const rows = f.tasks.map((t) => `<tr><td>${esc(t.task)}</td><td>${t.answers}</td><td>${t.realistic}</td>
      <td>${t.size.too_short} / ${t.size.right} / ${t.size.too_long}</td><td>${pct(t.verdict_matched)}</td><td>${pct(t.again)}</td>
      <td>${t.would_pay.yes} / ${t.would_pay.maybe} / ${t.would_pay.no}</td></tr>`).join("");
  const comments = f.comments.map((c) => `<li><span class="muted">${esc(c.task)} · ${esc(ago(c.at))}</span>
      ${c.broke ? `<b>broke:</b> ${esc(c.broke)} ` : ""}${esc(c.comment)}${c.learned ? `<div><b>Next time</b> · ${esc(c.learned)}</div>` : ""}</li>`).join("");
  const calls = f.interviews.map((r) => `<tr><td>${esc(r.name)}</td><td>${esc(r.email)}</td><td class="muted small">${esc(r.from_task)} · ${esc(ago(r.at))}</td>
      <td><label class="check"><input type="checkbox" data-contacted="${esc(r.uid)}" ${r.contacted ? "checked" : ""}> contacted</label></td></tr>`).join("");
  return `<h4>Feedback</h4>
    <p class="small">${f.answers} answers from ${f.people} people. Would do another next week: <b>${pct(f.again)}</b>.
      Would pay for a monthly set: ${f.would_pay.yes} yes, ${f.would_pay.maybe} maybe, ${f.would_pay.no} no.
      Interview script: docs/design/stateful-tasks/interviews.md.</p>
    ${rows ? `<table class="table"><thead><tr><th>task</th><th>answers</th><th>realistic (1–5)</th><th>size short / right / long</th>
      <th>verdict matched</th><th>again</th><th>pay yes / maybe / no</th></tr></thead><tbody>${rows}</tbody></table>` : ""}
    ${comments ? `<details><summary>Comments</summary><ul class="small">${comments}</ul></details>` : ""}
    <h4>Asked for a call (${f.interviews.length})</h4>
    ${calls ? `<table class="table"><tbody>${calls}</tbody></table>` : `<p class="muted small">Nobody yet.</p>`}`;
}

function envPilotCosts(rows) {
  if (!rows?.length) return "";
  const hosted = rows.some(row => row.hosted?.recorded);
  const usd = (value) => value == null ? "–" : (value > 0 && value < 0.000001 ? "&lt;$0.000001"
    : "$" + Number(value).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 6 }));
  const component = (cost, starts) => `<td>${Number(cost.recorded)} of ${Number(starts)} recorded
    <div class="small muted">Subtotal ${usd(cost.subtotal_usd)} · mean ${usd(cost.mean_usd)}</div></td>`;
  return `<h3>Costs in recent sessions</h3>
    <table class="table"><thead><tr><th>Roster</th><th>Sandbox and checks (estimate)</th><th>Model spend (declared)</th></tr></thead>
    <tbody>${rows.map((row) => `<tr><td>${esc(row.roster)}</td>${component(row.sandbox, row.starts)}${component(row.declared, row.starts)}</tr>`).join("")}</tbody></table>
    ${hosted ? `<h4>Hosted costs and attempt totals</h4>
      <table class="table"><thead><tr><th>Roster</th><th>Component</th><th>Coverage and cost</th></tr></thead><tbody>
      ${rows.filter(row => row.hosted?.recorded).map(row => [["Hosted inference", row.hosted], ["OpenCode worker", row.worker],
        ["Controller", row.controller], ["Attempt total (estimate)", row.total]].map(([label, cost]) =>
        `<tr><td>${esc(row.roster)}</td><td>${label}</td>${component(cost, row.starts)}</tr>`).join("")).join("")}
      </tbody></table>` : ""}
    <p class="small muted">Each mean requires a recorded value for every start in that row, including failed and unfinished sessions.
      A dash means unavailable. Declarations may be partial. Compute estimates exclude shared infrastructure.</p>`;
}

// Admins: pilot analytics and the board's Modal estimate (gymhub/envtasks/spend.py, /api/env/admin/pilot).
async function envPilotPanel() {
  const panel = document.getElementById("env-pilot");
  if (!panel) return;
  const data = await api("/api/env/admin/pilot");
  if (!panel.isConnected) return;
  const usd = (value) => `$${Number(value || 0).toFixed(2)}`;
  const seconds = (value) => (value == null ? "–" : `${Number(value).toFixed(1)} s`);
  const rows = data.tasks.map((task) => `<tr><td>${esc(task.task)}</td><td>${task.starts}</td><td>${task.remote}</td>
      <td>${task.people}</td><td>${task.submitted}</td><td>${task.passed}</td><td>${task.best_reward ?? "–"}</td>
      <td>${task.infra_failures}</td><td>${seconds(task.start_wait_s_median)} / ${seconds(task.start_wait_s_max)}</td>
      <td>${task.verify_ms_median == null ? "–" : seconds(task.verify_ms_median / 1000)}</td><td>${usd(task.modal_usd_14d)}</td></tr>`).join("");
  const week = data.spend.slice(0, 7).map((day) => `<span class="badge">${esc(day.day.slice(5))} ${usd(day.usd)}</span>`).join(" ");
  panel.innerHTML = `<h3>Pilot (admins)</h3>
    <p class="small">Modal today: <b>${usd(data.spent_today_usd)}</b> of ${data.limit_usd ? usd(data.limit_usd) : "no limit"}
      (new browser workspaces pause at the limit until 00:00 UTC). Last 7 days: ${week}</p>
    <p class="muted small">The latest ${data.tasks.reduce((n, t) => n + t.starts, 0)} sessions span ${data.people} accounts, including owners of agent runs.
      Submissions include pending results. Passes and best grades require trusted workers.
      Modal estimates cover separate UTC calendar days. Check the provider dashboard for the bill.</p>
    <p class="small"><button class="small-button" id="env-wake">Wake the task host</button>
      <span class="muted small" id="env-wake-result">It runs only when woken (no schedule): sessions and submissions wake it; use this if one seems stuck.</span></p>
    <table class="table"><thead><tr><th>task</th><th>starts</th><th>browser</th><th>accounts</th><th>submitted</th><th>passed</th>
      <th>best</th><th>infra fails</th><th>start wait (median / max)</th><th>verify</th><th>Modal 14 d</th></tr></thead>
      <tbody>${rows || `<tr><td colspan="11" class="muted">No sessions yet.</td></tr>`}</tbody></table>
    ${envPilotCosts(data.session_costs)}
    ${envFeedbackSummary(data.feedback)}`;
  document.getElementById("env-wake")?.addEventListener("click", async (event) => {
    event.target.disabled = true;
    const out = document.getElementById("env-wake-result");
    try {
      const done = await api("/api/env/admin/wake", { method: "POST", body: "{}" });
      out.textContent = done.hosts ? `Woken (${done.hosts} host${done.hosts === 1 ? "" : "s"}).` : "No task host has given the board a wake link yet: deploy it (Modal task host workflow).";
    } catch (error) {
      out.textContent = error.message;
    }
    event.target.disabled = false;
  });
  panel.querySelectorAll("[data-contacted]").forEach((box) => box.addEventListener("change", () =>
    api(`/api/env/admin/interviews/${encodeURIComponent(box.dataset.contacted)}`, { method: "POST", body: JSON.stringify({ contacted: box.checked }) }).catch(() => {})));
}

function envMinutesLeft(session) {
  if (!session.deadline) return "";
  const left = Math.round((session.deadline - Date.now() / 1000) / 60);
  return left > 0 ? `${left} min left` : "time is up";
}

// A team task (RFC 002): its parts, each scored on its own, and the system check on top.
function envTeamParts(team, components) {
  const parts = team?.parts || [];
  if (!parts.length) return "";
  const mark = (key) => (components ? (components[key] == null ? `<span class="muted">unreported</span>` : components[key] === 1 ? `<span class="badge good">fixed</span>` : `<span class="badge bad">not yet</span>`) : "");
  const rows = parts.map((part) => `<tr><td>${esc(part.title)}${part.kind === "judgment" ? ` <span class="badge wait" title="A policy or trade-off call: a person approves this part's requests">judgment</span>` : ""}</td><td class="muted small">${(part.paths || []).map((path) => `<code>${esc(path)}</code>`).join(" ")}</td>
      <td class="small">${Math.round(Number(part.weight) * 100)}%</td><td>${mark(`part_${part.id}`)}</td></tr>`).join("");
  const system = team.system ? `<tr><td><b>${esc(team.system.title)}</b></td><td class="muted small">needs every part</td>
      <td class="small">${Math.round(Number(team.system.weight) * 100)}%</td><td>${mark("system")}</td></tr>` : "";
  return `<div class="attempt-scroll"><table class="env-history env-parts"><tbody>${rows}${system}</tbody></table></div>`;
}

// What an attempt used and cost against its budget (gymhub/envtasks/budget.py).
function envUsage(usage, live = false) {
  if (!usage) return "";
  const usd = (value) => value > 0 && value < 0.000001 ? "<$0.000001"
    : "$" + Number(value).toLocaleString("en-US", { minimumFractionDigits: 4, maximumFractionDigits: 6 });
  const known = usage.known_usd == null ? "" : ` · estimated so far ${usd(usage.known_usd)}`;
  const details = [usage.sandbox_pending ? "Final workspace cost pending"
    : usage.hosted_pending ? "Final inference cost pending"
    : usage.cost_usd == null ? "Cost unknown" : `Estimated cost ${usd(usage.cost_usd)}`];
  if (usage.cost_usd == null) details[0] += known;
  if (live && usage.cost_usd != null) details[0] = `Estimated attempt cost so far ${usd(usage.cost_usd)}`;
  if (usage.usd_hosted != null) details.push(`hosted inference ${usd(usage.usd_hosted)}`);
  if (usage.usd_worker != null) details.push(`OpenCode worker ${usd(usage.usd_worker)}`);
  if (usage.usd_controller != null) details.push(`controller ${usd(usage.usd_controller)}`);
  if (usage.usd_declared != null) details.push(`declared model spend ${usd(usage.usd_declared)}`);
  if (usage.usd_sandbox != null) details.push(`estimated sandbox and checks ${usd(usage.usd_sandbox)}`);
  if (!live && usage.agent_minutes != null) details.push(`up to ${usage.agent_minutes} agent-minutes`);
  if (!live && usage.merge_checks != null) details.push(`${usage.merge_checks} merge checks`);
  const over = usage.over?.length ? ` <span class="badge bad">over budget: ${esc(usage.over.join(", "))}</span>` : "";
  return `<p class="muted small">${esc(details.join(" · "))}${over}</p>`;
}

// Wire an element once: the team panel's wiring runs on every poll, also over parts it did not redraw
// (someone typing there), and a listener added twice acts twice.
function envOnce(el, type, fn) {
  if (!el) return;
  el.__wired = el.__wired || {};
  if (el.__wired[type]) return;
  el.__wired[type] = true;
  el.addEventListener(type, fn);
}

const envTeamCost = {};  // session id -> the spend typed next to Submit main (kept across the panel's redraws)

function envResult(session, team = null) {
  const out = envResultBody(session, team);
  const board = session.result && session.result.reward != null && session.competition_id
    ? `<p><a class="primary-link" href="#/challenge/${encodeURIComponent(session.competition_id)}">See where this puts you on the leaderboard →</a></p>` : "";
  return out + board;
}

// Only use the matching task's published check names. Older revisions may score different parts.
function envCheckSummary(team, components) {
  const checks = team.parts.map(part => ({...part, key: "part_" + part.id}));
  if (team.system) checks.push({...team.system, key: "system"});
  const passed = checks.filter(check => components[check.key] === 1);
  const missing = checks.filter(check => components[check.key] == null);
  const next = checks.find(check => components[check.key] === 0);
  const focus = next?.paths?.[0];
  const suggestion = next && (next.key !== "system" || passed.length === team.parts.length)
    ? `<p>Next, ${focus ? `check <code>${esc(focus)}</code> against its contract` : "run the parts together and inspect the system check"}.
       Look for a case that reproduces “${esc(next.title)}”.</p>` : "";
  return `<div class="check-summary"><strong>${passed.length} of ${checks.length} checks passed</strong>
    ${missing.length ? ` · ${missing.length} unreported` : ""}
    ${passed.length ? `<div>Passed · ${passed.map(item => esc(item.paths?.[0] || item.title)).join(", ")}</div>` : ""}
    ${suggestion}</div>`;
}

function envElapsed(result) {
  if (!Number.isFinite(result.elapsed_ms)) return "Unknown";
  const seconds = Math.round(result.elapsed_ms / 1000);
  return `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
}

function envComparison(session, earlier) {
  if (!session.task_version_id || !session.result?.tier || session.result.reward == null || session.result.message) return "";
  const matches = earlier.filter(other => other.task_version_id === session.task_version_id &&
    (other.competition_id || "") === (session.competition_id || "") && other.result?.tier === session.result.tier &&
    other.result.reward != null && !other.result.message);
  const previous = matches.find(other => other.entrant?.view !== session.entrant?.view) || matches[0];
  if (!previous) return "";
  const row = (attempt, label) => {
    const {result, entrant} = attempt;
    const usage = result.usage;
    const cost = usage?.hosted_pending ? "Pending" : usage?.cost_usd == null ? "Unknown" : "$" + Number(usage.cost_usd).toFixed(6);
    return `<tr><th scope="row">${label}<br><span class="muted small">${esc(entrant?.view || "Unlabeled")}</span></th>
      <td>${esc(result.reward)}</td><td>${envElapsed(result)}</td><td>${cost}</td></tr>`;
  };
  return `<details class="fold"><summary>Compare attempts on this version</summary>
    <div class="attempt-scroll"><table class="table"><thead><tr><th>Roster</th><th>Reward</th><th>Elapsed</th><th>Est. cost</th></tr></thead>
    <tbody>${row(session, "Latest")}${row(previous, "Earlier")}</tbody></table></div>
    <p class="small muted">The comparison favors a different roster type. Both results have the same grading tier and come from practice or the same competition.
      Elapsed time includes idle time. Costs can include declared spend. A roster shows who could participate.</p></details>`;
}

function envResultBody(session, team = null) {
  const result = session.result;
  if (!result) {
    if (ENV_WAITING.includes(session.state)) return `<p><span class="badge run">checking</span> A fresh container is running the hidden tests…</p>`;
    if (session.state === "failed") return `<p><span class="badge bad">failed</span> ${esc(session.error || "")}</p>`;
    return "";
  }
  if (result.message) return `<p><span class="badge wait">not scored</span> ${esc(result.message)}</p>`;
  const badge = result.status === "passed" ? `<span class="badge good">passed</span>` : `<span class="badge bad">${esc(result.status)}</span>`;
  const grading = result.tier === "trusted_worker" ? "graded by a trusted worker"
    : result.tier === "self_reported" ? "self-reported" : "grading source unknown";
  const elapsed = Number.isFinite(result.elapsed_ms) ? " · " + envElapsed(result) + " elapsed" : "";
  const tier = ` <span class="muted small">(${grading})${elapsed}</span>`;
  if (team?.parts?.length && result.components) {
    return `<p>${badge} reward ${esc(result.reward)}${tier}</p>${envCheckSummary(team, result.components)}${envTeamParts(team, result.components)}${envUsage(result.usage)}`;
  }
  const parts = Object.entries(result.components || {}).filter(([key]) => key !== "reward")
    .map(([key, value]) => `${esc(key.replace(/_/g, " "))} ${esc(value)}`);
  return `<p>${badge} reward ${esc(result.reward)}${parts.length ? ` · ${parts.join(" · ")}` : ""}${tier}</p>${envUsage(result.usage)}`;
}

function envWho(session) {
  const team = session.entrant || {};
  if (!session.entrant_id || session.entrant_id.startsWith("solo_")) {
    return session.started_by?.kind === "agent" ? ` <span class="muted small">started by agent ${esc(session.started_by.id)}</span>` : "";
  }
  const by = session.started_by?.kind === "agent" ? `, started by agent ${esc(session.started_by.id)}` : "";
  return ` <span class="muted small">as <b>${esc(team.name || "a team")}</b> (${esc(team.view || "")}${by})</span>`;
}

function envSoloCost(session) {
  if (session.team || !session.agents?.length) return "";
  return `<div class="small"><label>Model spend for this attempt (USD, optional)
    <input id="env-solo-cost" type="number" min="0" max="999999.999999" step="any" inputmode="decimal"
      aria-describedby="env-cost-help" style="width:9em"></label>
    <div class="muted" id="env-cost-help">Leave blank if unknown. Enter 0 only for free use.
      ${session.where === "remote" ? "This amount applies only when you press Submit here." : ""}</div></div>`;
}

function envSoloCostHeaders() {
  const amount = document.getElementById("env-solo-cost")?.value;
  return amount ? { "X-Agent-Cost-Usd": amount } : {};
}

function envCommands(task, session) {
  const id = session.session_id;
  const ref = `${task.gym_id}/${task.task_id}`;
  const image = task.image ? ` --image ${task.image}` : ` --build <the task's environment folder>`;
  const workdir = task.env?.workdir && task.env.workdir !== "/app" ? ` --workdir ${task.env.workdir}` : "";
  return `
    <ol class="env-steps">
      <li>Start the workspace on your machine (needs Docker and a checkout of <a href="https://github.com/ykirpichev/gymhub" target="_blank" rel="noopener">gymhub</a> with <code>pip install -e .</code>):
        <pre>python -m gymhub.cli task start ${esc(ref)} --session ${esc(id)}${esc(image)}${esc(workdir)}</pre></li>
      <li>Work in it: <pre>python -m gymhub.cli task shell ${esc(id)}</pre></li>
      <li>When you are done, freeze it into a file (the workspace stops changing):
        <pre>python -m gymhub.cli task snapshot ${esc(id)} -o work.tar</pre></li>
      <li>Upload <code>work.tar</code> here:
        <form id="env-upload" class="admin-form"><input name="work" type="file" accept=".tar,application/x-tar" required>
          ${envSoloCost(session)}
          <button class="primary">Submit</button></form>
        <div id="env-upload-result" class="small"></div></li>
    </ol>
    <p class="muted small">The container has no network and no Docker socket; the tests and the reference solution never
      come to your machine. Signed in with <code>python -m gymhub.cli login</code> on a board the CLI can reach,
      <code>task start ${esc(ref)}</code> and <code>task submit</code> do all of this from the terminal.</p>`;
}

// What a workspace is, for people who ask "can I install things?": no network, the task's image has the
// tools, and only the project folder is saved and checked.
function envWorkspaceNote(task) {
  const workdir = esc(task?.env?.workdir || "/app");
  return `<details class="fold small"><summary>What is in the workspace, and can I install packages?</summary>
    <ul class="small">
      <li><b>Nothing to install.</b> The task's image already has what the task needs (the language, its test tools, git where the task uses it).</li>
      <li><b>No internet inside</b>, on purpose: <code>pip install</code>, <code>apt</code> and <code>curl</code> cannot download anything. This is the same for people and agents.</li>
      <li><b>Only <code>${workdir}</code> is saved and checked.</b> The hidden tests run in a fresh copy of the image with your <code>${workdir}</code>, so anything
        changed elsewhere in the sandbox does not count. Need a helper? Write it as a file in <code>${workdir}</code>.</li>
      <li><b>Using an agent:</b> your agent runs where you already use it, with its own model key. On a team attempt, press Connect next to it:
        it gets a sandbox of its own like this one and works in it through tools. Add agents on <a href="#/teams">Teams and agents</a>.</li>
    </ul></details>`;
}

// A browser workspace (gymhub/envtasks/remote.py): VS Code (gymhub/envtasks/ide.py) and the task host's
// terminal (ttyd), each in a frame behind a secret link only the session's team gets. Both frames stay in
// the page and the tabs only show one or the other, so switching never reconnects either. Without the
// editor (an older task host, or it did not start) it is the terminal alone, as before.
function envWorkspaceFrames(termUrl, ideUrl, height, tabsId) {
  const frame = (url, title, show, extra) => `<iframe ${show ? `src="${esc(url)}"` : `data-src="${esc(url)}"`} title="${title}"
      allow="clipboard-read; clipboard-write" referrerpolicy="no-referrer" ${extra}
      style="width:100%;height:${height}px;border:1px solid var(--border, #ccc);border-radius:6px;background:#1f1f1f;${show ? "" : "display:none"}"></iframe>`;
  if (!ideUrl) {
    return `<div class="env-terminal">${frame(termUrl, "Terminal", true, "")}</div>
      <p class="small"><a href="${esc(termUrl)}" target="_blank" rel="noopener noreferrer">Open the terminal in a new tab</a></p>`;
  }
  return `<div class="env-ws-tabs" id="${tabsId}" role="tablist">
      <button class="small-button env-ws-tab active" data-pane="ide" role="tab" aria-selected="true">VS Code</button>
      <button class="small-button env-ws-tab" data-pane="term" role="tab" aria-selected="false">Terminal only</button>
      <a class="small" href="${esc(ideUrl)}" target="_blank" rel="noopener noreferrer">Open VS Code in a new tab</a>
      <span class="muted small">· Python, Rust and C/C++ are indexed (go to definition, hover, errors as you type). Ctrl+\` opens a terminal inside it.</span></div>
    <div class="env-terminal">${frame(ideUrl, "VS Code", true, `data-pane="ide"`)}${frame(termUrl, "Terminal", false, `data-pane="term"`)}</div>`;
}

// One listener for every workspace's tabs (the boxes are redrawn, the document is not).
document.addEventListener("click", (event) => {
  const tab = event.target.closest?.(".env-ws-tab");
  if (!tab) return;
  const tabs = tab.closest(".env-ws-tabs");
  const box = (tabs?.closest(".pair-bar") || tabs)?.nextElementSibling;
  if (!box) return;
  tabs.querySelectorAll(".env-ws-tab").forEach((other) => {
    other.classList.toggle("active", other === tab);
    other.setAttribute("aria-selected", other === tab ? "true" : "false");
  });
  box.querySelectorAll("iframe[data-pane]").forEach((frame) => {
    const shown = frame.dataset.pane === tab.dataset.pane;
    if (shown && !frame.getAttribute("src") && frame.dataset.src) frame.setAttribute("src", frame.dataset.src);
    frame.style.display = shown ? "" : "none";
    if (shown && tabs.closest(".pair-bar")) {
      const link = tabs.querySelector("a");
      link.href = frame.src;
      link.title = "Open " + frame.title + " in a new tab";
      link.setAttribute("aria-label", link.title);
    }
  });
});

function envTerminal(session, remote, compact = false) {
  if (["queued", "provisioning"].includes(session.state)) {
    return `<p><span class="badge run">starting</span> Starting your workspace… This usually takes a few seconds.</p>`;
  }
  if (session.submit_requested_at) {
    return `<p><span class="badge run">saving</span> Saving your workspace for the hidden tests…</p>`;
  }
  if (!session.terminal_url) return `<p class="muted">The workspace is not reachable.</p>`;
  const frames = envWorkspaceFrames(session.terminal_url, session.ide_url, session.ide_url ? 640 : 480, "env-ws-tabs-main");
  const info = `<p class="small muted">Keep these links to yourself. They open your offline workspace.
      The workspace ends ${Math.round((remote.idle_sec || 300) / 60)} minutes after the last editor or terminal closes.</p>`;
  const submit = `${session.submit_error ? `<p class="error-text small">${esc(session.submit_error)}</p>` : ""}
    ${envSoloCost(session)}
    <p><button class="primary" id="env-submit-remote">Submit</button>
      <span class="muted small">Freezes the workspace and runs the hidden tests in a fresh copy of it.</span></p>
    <div id="env-submit-result" class="small"></div>`;
  if (!compact) return frames + info + submit;
  return `${frames}<div class="pair-info">${info}</div>
    <dialog class="pair-submit" aria-label="Submit workspace">${submit}</dialog>`;
}

async function envSha256(buffer) {
  const digest = await crypto.subtle.digest("SHA-256", buffer);
  return "sha256:" + [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

async function envUpload(sessionId, file, costHeaders) {
  const buffer = await file.arrayBuffer();
  const response = await fetch(`/api/env/sessions/${encodeURIComponent(sessionId)}/submit`, {
    method: "POST", body: buffer, credentials: "same-origin",
    headers: { "Content-Type": "application/x-tar", "X-Gymhub": "1", "Idempotency-Key": await envSha256(buffer), ...costHeaders },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error((body.detail && (body.detail.message || body.detail)) || `${response.status} ${response.statusText}`);
  return body;
}

// A team task's shared main (gymhub/envtasks/teamwork.py, RFC 002 step 2): live score, roles, who does which
// part, the merge queue (review, force), notes, and the lead's "Submit main".
const ENV_MERGE_BADGES = { merged: "good", queued: "run", checking: "run", awaiting_review: "run", conflict: "bad",
  regressed: "bad", rejected: "bad", error: "bad", over_budget: "bad", no_change: "" };

// Remote team sessions: a browser workspace of your own, started from main, saved into the merge queue.
function envMyWorkspace(team, me) {
  const ws = me.workspace;
  const parts = `<select id="env-ws-part"><option value="">any part</option>${team.parts.map((part) => `<option value="${esc(part.id)}">${esc(part.title || part.id)}</option>`).join("")}</select>`;
  if (!ws || ["ended", "failed"].includes(ws.state)) {
    return `<h4>Your workspace</h4>${ws?.error ? `<p class="muted small">${esc(ws.error)}</p>` : ""}
      <p><button class="primary" id="env-ws-start">Start my workspace</button>
      <span class="muted small">VS Code and a terminal of your own, starting from main as it is now (rev ${esc(team.main?.rev ?? 0)}). It counts as one of today's browser workspaces.</span></p>`;
  }
  if (ws.state === "queued") return `<h4>Your workspace</h4><p><span class="badge run">starting</span> Starting your workspace…</p>`;
  return `<h4>Your workspace</h4>
    ${envWorkspaceFrames(ws.terminal_url || "", ws.ide_url, ws.ide_url ? 560 : 380, "env-ws-tabs-mine")}
    <p class="small muted">Only you have these links. It ends after ${esc(Math.round(300 / 60))} minutes with no editor or terminal open.</p>
    <div id="env-ws-bar"></div>`;
}

// Under the terminal, redrawn without touching it (a redraw of the terminal would reconnect it): which
// main revision the workspace has, bringing in a newer one, and sending the work to the merge queue.
function envMyWorkspaceBar(team, me) {
  const ws = me.workspace || {};
  const parts = `<select id="env-ws-part"><option value="">any part</option>${team.parts.map((part) => `<option value="${esc(part.id)}">${esc(part.title || part.id)}</option>`).join("")}</select>`;
  return `${envWorkspaceSync(team, ws)}
    <p>${parts} <button class="primary" id="env-ws-save" ${ws.saving || ws.syncing ? "disabled" : ""}>${ws.saving ? "Saving…" : "Ask to merge my workspace"}</button>
      <button class="small-button" id="env-ws-stop">End my workspace</button></p>`;
}

function envWorkspaceSync(team, ws) {
  return `<p class="muted small">Your workspace has main rev ${esc(ws.rev)}.</p>
    ${ws.error ? `<p class="error-text small">${esc(ws.error)}</p>` : ""}
    ${ws.syncing ? `<p class="small"><span class="badge run">bringing in main</span> Main's changes are being merged into your workspace…</p>`
    : Number(team.main?.rev ?? 0) > Number(ws.rev) ? `<p class="small"><span class="badge wait">main moved</span> Main is at rev ${esc(team.main.rev)}; your workspace started from rev ${esc(ws.rev)}.
        <button class="small-button" id="env-ws-sync" ${ws.saving ? "disabled" : ""}>Bring in main</button>
        <span class="muted">Your own changes stay. A file both of you changed keeps yours, with main's beside it as <code>file.main</code>.</span></p>`
      : ws.sync_note ? `<p class="muted small">${esc(ws.sync_note)}</p>` : ""}`;
}

function envTeamPanel(team, me, where = "local", lanes = {}, sid = "") {
  const roles = team.roles || {};
  const lead = (me.roles || []).includes("lead");
  const reviewer = (me.roles || []).includes("reviewer");
  const members = Object.keys(roles);
  const main = team.main || {};
  const who = (member) => esc((team.names || {})[member] || member);
  const rows = members.map((member) => `<tr><td>${who(member)}${member === me.member ? " <span class=\"muted small\">(you)</span>" : ""}</td>
      <td>${esc((roles[member] || []).join(", "))}</td>
      <td class="small">${esc(Object.entries(team.assignments || {}).filter(([, who]) => who === member).map(([part]) => part).join(", "))}</td></tr>`).join("");
  const assign = lead && team.parts.length ? `<form id="env-team-assign" class="admin-form inline">
      <select name="part">${team.parts.map((part) => `<option value="${esc(part.id)}">${esc(part.title || part.id)}</option>`).join("")}</select>
      <select name="member">${members.map((member) => `<option value="${esc(member)}">${who(member)}</option>`).join("")}</select>
      <button class="small-button">Assign</button></form>` : "";
  const merges = (team.merges || []).slice().reverse().slice(0, 20).map((merge) => {
    const actions = [];
    const lane = lanes[merge.merge_id];
    if (!["conflict", "error"].includes(merge.state)) {
      const review = merge.state === "awaiting_review" && reviewer && merge.author !== me.member &&
        (!merge.review_by || merge.review_by === me.member);
      actions.push(`<button class="small-button" data-diff="${esc(merge.merge_id)}">${review ? "Review patch" : "Changes"}</button>`);
    }
    if (merge.state === "regressed" && lead) actions.push(`<button class="small-button" data-force="${esc(merge.merge_id)}">Take it anyway</button>`);
    const why = merge.conflicts?.length ? `conflicts in ${merge.conflicts.map(esc).join(", ")}`
      : merge.regressions?.length ? `lowers ${merge.regressions.map(esc).join(", ")}` : esc(merge.error || "");
    return `<tr><td>#${esc(merge.seq)}</td><td>${who(merge.author)}${merge.part ? ` <span class="muted small">${esc(merge.part)}</span>` : ""}${merge.planted ? ` <span class="badge bad" title="A planted request: plausible and wrong">planted</span>` : ""}${merge.message ? `<div class="muted small">${esc(merge.message)}</div>` : ""}${envMergeReport(merge, lane)}</td>
      <td><span class="badge ${ENV_MERGE_BADGES[merge.state] || ""}">${esc(String(merge.state).replace("_", " "))}</span>
        ${merge.reward != null ? `<span class="small">reward ${esc(merge.reward)}</span>` : ""} <span class="muted small">${why}</span></td>
      <td>${actions.join(" ")}</td></tr>`;
  }).join("");
  const log = (team.log || []).slice(-8).reverse().map((event) => `<li><span class="muted">${esc(ago(event.at))}</span>
      <b>${who(event.by)}</b> ${esc(event.text)}</li>`).join("");
  const spaces = Object.entries(team.workspaces || {}).filter(([, ws]) => ["queued", "ready"].includes(ws.state))
    .map(([member]) => who(member));
  const open = where === "remote" && spaces.length ? `<p class="muted small">Workspaces open: ${spaces.join(", ")}</p>` : "";
  return `${open}<h3>Team main <span class="badge">rev ${esc(main.rev ?? 0)}</span>
      ${main.reward != null ? `<span class="small">reward ${esc(main.reward)}</span>` : ""}
      <span class="muted small">${esc(team.checks)} of ${esc(team.max_checks)} merge checks used</span></h3>
    ${main.components ? envTeamParts({ parts: team.parts, system: team.system }, main.components) : `<p class="muted small">Nothing merged yet.</p>`}
    <table><thead><tr><th>Member</th><th>Roles</th><th>Parts</th></tr></thead><tbody>${rows}</tbody></table>${assign}
    <h4>Merge your work into main</h4>
    <p class="muted small">Freeze your workspace with <code>task snapshot</code> (or use <code>task merge</code> from the terminal) and
      upload it. Main is checked with the hidden tests after each merge; a merge that lowers a part waits for the lead${team.requires_reviewer ? ", and every merge needs a reviewer's approval" : ""}.
      <code>task sync</code> brings main's changes into your workspace.</p>
    <form id="env-team-merge" class="admin-form"><input name="work" type="file" accept=".tar,application/x-tar" required>
      <select name="part"><option value="">any part</option>${team.parts.map((part) => `<option value="${esc(part.id)}">${esc(part.title || part.id)}</option>`).join("")}</select>
      <label class="small">started from rev <input name="from_rev" type="number" min="0" max="${esc(main.rev ?? 0)}" value="${esc(main.rev ?? 0)}" style="width:5em"></label>
      <button class="primary">Ask to merge</button></form><div id="env-team-out" class="small"></div>
    ${merges ? `<table class="env-history"><tbody>${merges}</tbody></table>` : ""}
    <form id="env-team-note" class="admin-form inline"><input name="text" maxlength="500" placeholder="Note to the team" required>
      <button class="small-button">Post</button></form>
    ${log ? `<ul class="small env-team-log">${log}</ul>` : ""}
    ${lead ? `<p><label class="small">Model spend for agents you run yourself, US$ (optional)
        <input id="env-team-cost" type="number" min="0" step="0.01" inputmode="decimal" placeholder="e.g. 1.40" value="${esc(envTeamCost[sid] ?? "")}" style="width:7em"></label>
      <span class="muted small">Use your provider’s usage page. The leaderboard labels this as declared. GymHub tracks hosted inference separately.</span></p>
      <p><button class="primary" id="env-team-submit" ${main.rev ? "" : "disabled"}>Submit main</button>
      <span class="muted small">Ends the attempt for everyone, agents too: main at rev ${esc(main.rev ?? 0)} gets the hidden tests as your team's submission.</span></p>` : ""}`;
}

// A merge request's lane (RFC 003: review by risk) and its author's report, under its row's title.
function envMergeReport(merge, lane) {
  const report = merge.report || {};
  const lines = [["Changed", report.changed], ["Checked", report.checked], ["Left", report.left]].filter(([, text]) => text)
    .map(([label, text]) => `<div class="muted small"><b>${label}:</b> ${esc(text)}</div>`).join("");
  const badge = !lane ? "" : lane.lane === "fast" ? `<div class="small"><span class="badge good" title="Its card is exact, it stays in its card's files and carries no unconfirmed default: any reviewer who is not its author may approve">fast lane</span></div>`
    : lane.lane === "person" ? `<div class="small"><span class="badge wait">needs a person</span> <span class="muted">${lane.reasons.map(esc).join("; ")}</span></div>`
      : `<div class="small"><span class="badge bad">lead decides</span> <span class="muted">${lane.reasons.map(esc).join("; ")}</span></div>`;
  return lines + badge;
}

// Who is on the attempt and what each one is doing right now. An agent says it through its runner
// (`task teammate --run`) or `task say`; the board knows when it last heard from it.
function envTeamNow(board, team, me) {
  const who = (member) => esc((team.names || {})[member] || member);
  const nowSec = Date.now() / 1000;
  const rows = Object.keys(team.roles || {}).map((member) => {
    const agent = (board.agents || {})[member];
    const cards = (board.cards || []).filter((card) => card.owner === member && ["claimed", "review"].includes(card.state));
    const said = (board.now || {})[member];
    const heard = Math.max(Number((board.heard || {})[member] || 0), Number(said?.at || 0), ...cards.map((card) => Number(card.renewed_at || 0)));
    const what = agent?.hosted ? `<span class="badge">hosted</span> OpenCode · ${esc(agent.hosted.name)}` : agent
      ? `<span class="badge">agent</span> <span class="muted small">${esc([agent.harness, agent.model].filter(Boolean).join(" · ") || "not declared")}</span>
         <div class="muted small">runs on ${agent.sponsor === me.uid ? "your" : `${who(agent.sponsor)}'s`} machine</div>`
      : `<span class="badge">person</span>`;
    const live = agent?.hosted ? `<span class="badge run">${esc(agent.hosted.state)}</span>` : !agent ? "" : !heard ? `<span class="badge wait">not started</span>`
      : nowSec - heard < 330 ? `<span class="badge good">live</span> <span class="muted small">heard from ${esc(ago(heard))}</span>`
        : `<span class="badge bad">silent</span> <span class="muted small">last heard from ${esc(ago(heard))}</span>`;
    const holds = cards.map((card) => `<b>${esc(card.title)}</b> <span class="muted small">${card.state === "review" ? "in review" : "in work"}</span>`).join(", ")
      || `<span class="muted">no card</span>`;
    const doing = said && nowSec - said.at < 3600 ? `${esc(said.text)} <span class="muted small">${esc(ago(said.at))}</span>` : `<span class="muted small">${agent ? "" : "people don't report; see their cards"}</span>`;
    return `<tr><td>${who(member)}${member === me.member ? ` <span class="muted small">(you)</span>` : ""}<div class="muted small">${esc((team.roles[member] || []).join(", "))}</div></td>
      <td>${what}</td><td>${holds}</td><td class="small">${live}${live && doing ? "<br>" : ""}${doing}</td></tr>`;
  }).join("");
  return `<h3>Team now</h3>
    <table class="env-now"><thead><tr><th>Member</th><th>Who</th><th>Card</th><th>Doing now</th></tr></thead><tbody>${rows}</tbody></table>`;
}

// The guide on a running team attempt: three steps, with what is done ticked. It is drawn in its own box
// and only when something in it changes, so an open step stays open. An agent's owner presses Connect:
// the page makes a token for this attempt only and shows what to paste into that agent. In a browser
// attempt that is the attempt's MCP link (gymhub/envtasks/mcp.py: the agent gets tools and a hosted
// workspace, nothing to install); with one's own Docker it is the `task join` line. A single task's agent
// (solo_mcp.py) connects the same way, from envSoloAgents below.
// "<session>/<member>" (or "<session>/*" for a swarm link, "<session>/<agent>" on a single task) ->
// {url, token, code, kind, setup, prompt, swarm}: made in this tab and kept in memory only (a token is shown
// once; model settings are never stored or sent anywhere).
const envJoin = {};
const ENV_PROMPT_ONE = "Use the gymhub tools: join this GymHub team attempt and follow the instructions the gymhub server gives you. Keep reading your inbox (wait 25) until the attempt is over.";
const ENV_PROMPT_SOLO = "Use only the gymhub tools: this GymHub task lives in a workspace behind them, not on this machine. Call task first, work with run, read_file and write_file, check your work, then call submit once.";
// Prompts for interactive clients. All three use the same MCP permissions.
const ENV_HANDOFF = {
  chat: ["Chat with me", "Call task and chat using the gymhub tools. Read my messages and reply via chat. Answer questions without edits. Only implement when I request it, test the changes and report back via chat. Do not submit. Check chat again on each follow-up."],
  review: ["Patch for my review", "Use only the gymhub tools in this shared workspace. Call task first. Reproduce the issue, make a minimal patch and test it. Show me the diff, test results and remaining risks. Stop before submit. I will review and submit in the browser."],
  diagnose: ["Investigate only", "Use only the gymhub tools. Read task and inspect the shared workspace without modifying files. Report the likely cause, supporting evidence and a test plan. Do not edit or submit."],
  finish: ["Fix and submit", ENV_PROMPT_SOLO],
};
const ENV_CLIENTS = [["claude", "Claude Code"], ["codex", "Codex (open source)"], ["cursor", "Cursor"],
  ["opencode", "OpenCode (open source)"], ["sdk", "GymHub reference agent (open source, Python)"],
  ["other", "Another MCP client or your own harness (OpenHands, Goose...)"]];
const ENV_CLIENT_GROUPS = [["Open source: the model you choose, local ones too", ["opencode", "codex", "sdk"]],
  ["Coding agents", ["claude", "cursor"]], ["Your own", ["other"]]];
const ENV_REPO = "https://github.com/ykirpichev/gymhub";
const ENV_OPENCODE_DOCS = "https://opencode.ai/docs/mcp-servers/";

function envJoinCode(board, session, token) {
  return btoa(JSON.stringify({ b: board, s: session, t: token })).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

// Which program the declared harness (or model) names: a label the owner typed, used only to preselect. A
// program it does not name is "another MCP client", never silently one of the others.
function envClientKind(declared) {
  const text = String(declared || "").toLowerCase();
  if (/open\s*code/.test(text)) return "opencode";
  if (text.includes("gymhub") || text.includes("reference")) return "sdk";
  if (/another|openhands|goose|aider|\bmcp\b/.test(text)) return "other";
  const named = ENV_CLIENTS.find(([key]) => key !== "other" && text.includes(key));
  if (named) return named[0];
  return text.includes("gpt") || text.includes("openai") ? "codex" : "other";
}

function envClientPicker(key, kind) {
  const label = Object.fromEntries(ENV_CLIENTS);
  return `<label class="small muted env-connect-pick">Agent program <select data-client="${esc(key)}" data-focus="client/${esc(key)}">${ENV_CLIENT_GROUPS.map(([group, kinds]) => `<optgroup label="${esc(group)}">${kinds.map((value) => `<option value="${value}" ${value === kind ? "selected" : ""}>${esc(label[value])}</option>`).join("")}</optgroup>`).join("")}</select></label>`;
}

// A word for a POSIX shell (sh, bash, zsh): as is when it is plainly safe, else in single quotes.
function envShellWord(text) {
  const value = String(text);
  return /^[A-Za-z0-9_./:%@+-]+$/.test(value) && !value.startsWith("-") ? value : `'${value.replace(/'/g, `'\\''`)}'`;
}

// Which model a program uses. The browser only writes the lines: the program, on the owner's machine, reaches
// the model with a key from that terminal. GymHub never contacts the endpoint or sees a key.
// sdk: agents/gymhub_agent/models.py from_spec (claude:<model>, openai:<model>[@base_url]), Chat Completions.
// opencode: its own model, or an OpenAI-compatible provider in its config (Chat Completions).
// codex: its own model, or a model provider that serves the OpenAI Responses API.
const ENV_BACKENDS = {
  sdk: [["anthropic", "Anthropic (Claude)"], ["openai", "OpenAI"], ["custom", "OpenAI-compatible endpoint (local server or another provider)"]],
  opencode: [["own", "The model you set up in OpenCode"], ["custom", "OpenAI-compatible endpoint (local server or another provider)"]],
  codex: [["own", "The model you set up in Codex"], ["custom", "Your own endpoint with the OpenAI Responses API"]],
};
const ENV_KEY_VAR = { sdk: "OPENAI_API_KEY", opencode: "MODEL_API_KEY", codex: "MODEL_API_KEY" };

function envSetupDefaults() {
  return { backend: { sdk: "anthropic", opencode: "own", codex: "own" }, models: { anthropic: "claude-opus-5-5", openai: "", custom: "" },
    endpoint: "", tools: false, responses: false, version: "v2" };
}

function envModelError(model) {
  if (!model) return "Enter the model's identifier.";
  if (model.length > 200) return "At most 200 characters.";
  if (/[\s\u0000-\u001f\u007f-\u009f]/.test(model)) return "No spaces or control characters.";
  if (model.startsWith("-")) return "It cannot start with a dash.";
  if (model.includes("@")) return "It cannot contain @: the reference agent reads what follows @ as the endpoint.";
  return "";
}

function envEndpointError(text) {
  if (!text) return "Enter the endpoint's base URL, such as http://localhost:11434/v1.";
  if (text.length > 500) return "At most 500 characters.";
  if (/[^\x21-\x7e]/.test(text)) return "Only a plain URL: no spaces, control or non-ASCII characters.";
  if (!/^https?:\/\//i.test(text)) return "An absolute URL that starts with http:// or https://.";
  if (text.includes("@")) return "No user name or password (no @) in the URL: the key goes in an environment variable on your machine.";
  if (/[?#\\]/.test(text)) return "No query (?), fragment (#) or backslash: just the base URL.";
  let url;
  try { url = new URL(text); } catch { return "This is not a valid URL."; }
  if (!["http:", "https:"].includes(url.protocol) || !url.hostname || url.username || url.password) return "An absolute http:// or https:// URL with a host name.";
  return "";
}

// {ok, backend, model, endpoint, errors}: ok only when every field the choice needs is valid. Programs without
// a model choice are always ok. Nothing falls back to another provider or model.
function envSetupCheck(kind, setup) {
  const backend = ENV_BACKENDS[kind] ? setup.backend[kind] : "own";
  if (backend === "own") return { ok: true, backend, errors: {} };
  const model = (setup.models[backend] || "").trim();
  const endpoint = setup.endpoint.trim();
  const errors = { model: envModelError(model) };
  if (backend === "custom") {
    errors.endpoint = envEndpointError(endpoint);
    errors.tools = setup.tools ? "" : "Confirm that this model calls tools: the agent works only through tool calls.";
    if (kind === "codex") errors.responses = setup.responses ? "" : "Confirm that this endpoint serves the OpenAI Responses API: Codex needs it.";
  }
  return { ok: !Object.values(errors).some(Boolean), backend, model, endpoint, errors };
}

function envDomId(key, what) {
  return `env-c-${[...String(key)].map((c) => c.codePointAt(0).toString(16)).join("-")}-${what}`;
}

// The model fields of one connection (reference agent, OpenCode, Codex): what they need, nothing more.
function envSetupForm(key, made) {
  const kind = made.kind;
  if (!ENV_BACKENDS[kind]) return "";
  const setup = made.setup;
  const { backend, errors } = envSetupCheck(kind, setup);
  const id = (what) => envDomId(key, what);
  const error = (what) => `<div class="error-text small" id="${id(`${what}-error`)}" data-setup-error="${what}">${esc(errors[what] || "")}</div>`;
  const described = (what, hint) => `aria-describedby="${hint ? `${id(`${what}-hint`)} ` : ""}${id(`${what}-error`)}" aria-invalid="${errors[what] ? "true" : "false"}"`;
  const version = kind !== "opencode" ? "" : `<label for="${id("version")}">OpenCode version</label>
    <select id="${id("version")}" data-setup-version="${esc(key)}" data-focus="version/${esc(key)}" aria-describedby="${id("version-hint")}">
      <option value="v2" ${setup.version !== "v1" ? "selected" : ""}>2.x (current: mcp.servers)</option>
      <option value="v1" ${setup.version === "v1" ? "selected" : ""}>1.x (opencode-ai 1.x: mcp.gymhub)</option></select>
    <div class="muted small" id="${id("version-hint")}">Their settings differ: pick the version you run (<code>opencode --version</code>).</div>`;
  const hint = {
    "sdk/anthropic": "Uses the Anthropic key in that terminal (ANTHROPIC_API_KEY, or <code>ant auth login</code>).",
    "sdk/openai": "Uses OPENAI_API_KEY in that terminal, with OpenAI's API. Pick a model that supports tool (function) calling. If OPENAI_BASE_URL is set there, the openai library sends your key to that address instead: unset it, or choose an OpenAI-compatible endpoint.",
    "sdk/custom": "A compatible server with the Chat Completions API and tool calls: a local one (Ollama, vLLM, llama.cpp, LM Studio...) or another provider. Your machine reaches it, not GymHub.",
    "opencode/own": "OpenCode uses the model you set up in it (hosted or local), with its own provider settings and keys.",
    "opencode/custom": "A compatible server with the Chat Completions API and tool calls: a local one (Ollama, vLLM, llama.cpp, LM Studio...) or another provider. OpenCode reaches it from your machine, not GymHub.",
    "codex/own": "Codex uses the model and sign-in you set up in it.",
    "codex/custom": "Codex talks to its model with the OpenAI Responses API (/v1/responses), not Chat Completions. Use only a server that implements it, with tool calls: many compatible servers serve only Chat Completions, and Codex cannot use those.",
  }[`${kind}/${backend}`];
  const chooser = `<label for="${id("backend")}">${kind === "sdk" ? "Model backend" : "Model"}</label>
    <select id="${id("backend")}" data-setup-backend="${esc(key)}" data-focus="backend/${esc(key)}" aria-describedby="${id("backend-hint")}">${ENV_BACKENDS[kind].map(([value, label]) => `<option value="${value}" ${value === backend ? "selected" : ""}>${esc(label)}</option>`).join("")}</select>
    <div class="muted small" id="${id("backend-hint")}">${hint}</div>`;
  if (backend === "own") return `<div class="env-connect-form" data-setup-form="${esc(key)}">${version}${chooser}</div>`;
  const placeholder = { anthropic: "claude-opus-5-5", openai: "gpt-5.5", custom: "qwen3-coder" }[backend];
  const model = `<label for="${id("model")}">Model identifier</label>
    <input id="${id("model")}" data-setup-model="${esc(key)}" data-focus="model/${esc(key)}" value="${esc(setup.models[backend])}"
      placeholder="${placeholder}" maxlength="200" autocomplete="off" autocapitalize="off" spellcheck="false" ${described("model", true)}>
    <div class="muted small" id="${id("model-hint")}">${backend === "anthropic" ? "As the provider names it." : "As the server names it. It must call tools (functions): GymHub cannot check that."}</div>${error("model")}`;
  if (backend !== "custom") return `<div class="env-connect-form" data-setup-form="${esc(key)}">${version}${chooser}${model}</div>`;
  const example = kind === "codex" ? "http://localhost:8000/v1" : "http://localhost:11434/v1";
  const check = (what, text) => `<label class="check"><input type="checkbox" data-setup-${what}="${esc(key)}" data-focus="${what}/${esc(key)}" ${setup[what] ? "checked" : ""} ${described(what, false)}>
      <span>${text}</span></label>${error(what)}`;
  const keyVar = ENV_KEY_VAR[kind];
  return `<div class="env-connect-form" data-setup-form="${esc(key)}">${version}${chooser}${model}
    <label for="${id("endpoint")}">Endpoint base URL</label>
    <input id="${id("endpoint")}" data-setup-endpoint="${esc(key)}" data-focus="endpoint/${esc(key)}" value="${esc(setup.endpoint)}"
      placeholder="${example}" maxlength="500" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" ${described("endpoint", true)}>
    <div class="muted small" id="${id("endpoint-hint")}">${kind === "codex" ? `For example <code>${example}</code>, if your server there serves the Responses API.`
      : `For example <code>${example}</code>, where Ollama serves this API by default.`} Nothing is checked there from here: run the server and get the model yourself.</div>${error("endpoint")}
    ${check("tools", "This model supports tool calling on that server")}
    ${kind === "codex" ? check("responses", "This endpoint serves the OpenAI Responses API (/v1/responses)") : ""}
    <p class="muted small">${kind === "sdk" ? "The agent" : kind === "opencode" ? "OpenCode" : "Codex"} sends ${keyVar} from your terminal to this endpoint. Set it to <b>this endpoint's own key</b>;
      a local server without sign-in usually accepts any value (<code>export ${keyVar}=local</code>). Changing the endpoint never makes another provider's key safe to send there.</p></div>`;
}

// What the owner pastes, per agent program: [[caption, text], ...], or null while the model settings are not
// valid (then nothing can be copied). Every value a person or the board supplied is quoted for the shell (or
// serialized as JSON/TOML). Claude Code, Codex, OpenCode and the reference agent are checked end to end by
// examples/agent-clients/check.py (workflow "Agent clients check"): keep them in step.
function envConnectSnippets(kind, made, prompt) {
  const { url, token } = made;
  const setup = made.setup || envSetupDefaults();
  const ENV_PROMPT = prompt || made.prompt || ENV_PROMPT_ONE;
  const sh = envShellWord;
  const check = envSetupCheck(kind, setup);
  if (!check.ok) return null;
  const custom = check.backend === "custom";
  const keyNote = (name) => `Set ${name} in that terminal to this endpoint's own key first (a local server without sign-in usually accepts any value, such as local). It is never part of these lines and GymHub never sees it; never send another provider's key to this endpoint.`;
  if (kind === "claude") return [["In a terminal, where you use Claude Code", `claude mcp remove gymhub\nclaude mcp add --transport http gymhub ${sh(url)} --header ${sh(`Authorization: Bearer ${token}`)}\nclaude --allowedTools "mcp__gymhub" -- ${sh(ENV_PROMPT)}`],
    ["", "The first line drops the gymhub server an earlier attempt added in this folder (it says none was found the first time; that is fine). --allowedTools lets it use the GymHub tools without asking each time (they act only on this attempt and its sandbox); the -- ends the list of tools so the prompt is not read as one. Leave both out to approve each call."]];
  if (kind === "codex") {
    // The provider is one TOML inline table in one -c argument: JSON strings are valid TOML basic strings for the
    // validated (printable ASCII) endpoint, and the whole argument is one shell word.
    const provider = `model_providers.my_model={name="My model server",base_url=${JSON.stringify(check.endpoint || "")},env_key="MODEL_API_KEY",wire_api="responses"}`;
    const model = custom ? ` -c model_provider=my_model -c ${sh(provider)} -m ${sh(check.model)}` : "";
    return [["In a terminal, where you use Codex", `export GYMHUB_TOKEN=${sh(token)}\ncodex mcp remove gymhub 2>/dev/null\ncodex mcp add gymhub --url ${sh(url)} --bearer-token-env-var GYMHUB_TOKEN\ncodex${model} -c mcp_servers.gymhub.tool_timeout_sec=660 -c 'mcp_servers.gymhub.default_tools_approval_mode="approve"' ${sh(ENV_PROMPT)}`],
      ["", `Codex asks before every MCP tool and stops a tool after 60 s unless told otherwise: the two mcp_servers settings let it use the GymHub tools and wait for a long test run (up to 10 minutes).${custom ? ` The model_provider settings point Codex at your endpoint for this run only. ${keyNote("MODEL_API_KEY")}` : ""}`]];
  }
  if (kind === "cursor") return [["Put in .cursor/mcp.json of the folder you open in Cursor (or ~/.cursor/mcp.json)", JSON.stringify({ mcpServers: { gymhub: { url, headers: { Authorization: `Bearer ${token}` } } } }, null, 2)],
    ["Then tell Cursor's agent", ENV_PROMPT]];
  if (kind === "opencode") {
    // The token and any model key stay out of the file: OpenCode reads them from the environment ({env:...}).
    if (setup.version === "v1") {
      // OpenCode 1.x (opencode-ai 1.19): mcp.<name> and provider.<id> with the AI SDK's openai-compatible package.
      const config = { ...(custom ? { provider: { "my-model": { npm: "@ai-sdk/openai-compatible", name: "My model server",
        options: { baseURL: check.endpoint, apiKey: "{env:MODEL_API_KEY}" }, models: { [check.model]: { name: check.model } } } } } : {}),
      mcp: { gymhub: { type: "remote", url, headers: { Authorization: "Bearer {env:GYMHUB_TOKEN}" } } } };
      return [["OpenCode 1.x: merge into opencode.jsonc (in the folder you open OpenCode in, or your global OpenCode config); keep your other settings", JSON.stringify(config, null, 2)],
        ["", `Add only ${custom ? "mcp.gymhub and provider.my-model" : "mcp.gymhub"} (replace a gymhub entry an earlier attempt added).`],
        ["In a terminal in that folder", `export GYMHUB_TOKEN=${sh(token)}\nopencode run${custom ? ` -m ${sh(`my-model/${check.model}`)}` : ""} ${sh(ENV_PROMPT)}`],
        ["", `${custom ? keyNote("MODEL_API_KEY") : "Uses the model you set up in OpenCode."} Leave out run and the prompt to work in OpenCode's own screen, and paste the prompt there.`]];
    }
    // OpenCode 2.x: mcp.servers (ENV_OPENCODE_DOCS) and providers.<id> with OpenCode's openai-compatible package.
    const server = { type: "remote", url, oauth: false, codemode: false, protocol: "legacy",
      headers: { Authorization: "Bearer {env:GYMHUB_TOKEN}" }, timeout: { execution: 660000 } };
    const config = { mcp: { servers: { gymhub: server } }, ...(custom ? { providers: { "my-model": { name: "My model server", env: ["MODEL_API_KEY"],
      package: "@opencode/ai/providers/openai-compatible", settings: { baseURL: check.endpoint },
      models: { [check.model]: { name: check.model, capabilities: { tools: true } } } } } } : {}) };
    return [["OpenCode 2.x: merge into opencode.jsonc (in the folder you open OpenCode in, or your global OpenCode config); keep your other settings", JSON.stringify(config, null, 2)],
      ["", `Add only the gymhub entry under mcp.servers${custom ? " and providers.my-model" : ""} (replace one an earlier attempt added). protocol "legacy" skips probing for the newer MCP protocol and oauth false uses the header; timeout.execution is optional, in milliseconds: one tool call may run 11 minutes, as a test run can take 10.`],
      ["In the terminal where you start OpenCode", `export GYMHUB_TOKEN=${sh(token)}\nopencode`],
      [custom ? `In OpenCode, choose the model "${check.model}" of "My model server", then tell it` : "Choose your model in OpenCode as you usually do (hosted or a local server: OpenCode's own provider settings), then tell it", ENV_PROMPT],
      ["", `${custom ? `${keyNote("MODEL_API_KEY")} ` : ""}If OpenCode asks before using a GymHub tool, allow it: the tools act only on this attempt and its sandbox.`]];
  }
  if (kind === "sdk") {
    const spec = check.backend === "anthropic" ? `claude:${check.model}` : check.backend === "openai" ? `openai:${check.model}` : `openai:${check.model}@${check.endpoint}`;
    const extra = check.backend === "anthropic" ? "claude" : "openai";
    const note = check.backend === "anthropic" ? "Set your Anthropic key in that terminal first (ANTHROPIC_API_KEY or ant auth login)."
      : check.backend === "openai" ? "Set OPENAI_API_KEY in that terminal first." : keyNote("OPENAI_API_KEY");
    return [["In a terminal (Python 3.10+)", `pip install "gymhub-agent[${extra}] @ git+${ENV_REPO}#subdirectory=agents"\nexport GYMHUB_TOKEN=${sh(token)}\npython -m gymhub_agent --url ${sh(url)}${made.swarm ? " --swarm" : ""} --model ${sh(spec)}`],
      ["", `${note}${check.backend === "custom" ? "" : " It is never part of this command and GymHub never sees it."}${made.swarm ? " --swarm runs one agent per seat." : ""}`]];
  }
  return [["Any MCP client or your own harness: a remote MCP server (Streamable HTTP) at this address", url],
    ["with this header on every request", `Authorization: Bearer ${token}`], ["Then tell your agent", ENV_PROMPT],
    ["", "If your client limits how long a tool call may take, allow 11 minutes: a test run can take 10. Writing your own harness? The open-source reference agent (agents/ in the gymhub repository) is a small MCP client and agent loop to start from, with Anthropic, OpenAI and OpenAI-compatible model adapters."]];
}

const ENV_SWARM_PROMPT = "Use the gymhub tools. You run a whole team on this GymHub attempt: call the team tool, then work the cards with one sub-agent per seat (each passes its seat as the argument named as). The lead seat adds cards, decides and calls submit_main when main is good.";

// One snippet: a caption and a block to copy, or (no caption) a short note under the one before.
function envSnippet(key) {
  return ([caption, text], index) => (caption ? `<div class="muted small">${esc(caption)}:</div><pre data-agent-cmd="${esc(key)}/${index}">${esc(text)}</pre>
    <button class="small-button" data-copy="${esc(key)}/${index}" data-focus="copy/${esc(key)}/${index}">Copy</button><span class="muted small env-copy-note" role="status"></span>` : `<div class="muted small">${esc(text)}</div>`);
}

function envSetupOutput(key, made) {
  const snippets = envConnectSnippets(made.kind, made);
  return snippets ? snippets.map(envSnippet(key)).join("") : `<p class="small muted" data-setup-invalid>Fix the model settings above to get the setup.</p>`;
}

// A new connection: its token and address, the program its declared harness names, default model settings.
function envMade(base, sessionId, token, declared, extra = {}) {
  return { url: `${base}/api/env/mcp/${sessionId}`, token, code: envJoinCode(base, sessionId, token), kind: envClientKind(declared),
    setup: envSetupDefaults(), ...extra };
}

// Everything under a connected agent in a browser attempt: the program picker, its model and what to paste.
function envConnectBody(key, made) {
  const docs = made.kind === "sdk" ? `<div class="muted small">The reference agent is open source: <a data-focus="docs/sdk/${esc(key)}" href="${ENV_REPO}/tree/main/agents" target="_blank" rel="noopener">agents/ in the gymhub repository</a>.</div>`
    : made.kind === "opencode" ? `<div class="small"><a data-focus="docs/opencode/${esc(key)}" href="${ENV_OPENCODE_DOCS}" target="_blank" rel="noopener">OpenCode: MCP servers</a></div>` : "";
  const handoff = made.handoff && made.kind !== "sdk" ? `<div class="agent-handoff">
    <label>Agent instructions <select data-handoff="${esc(key)}" data-focus="handoff/${esc(key)}">
      ${Object.entries(ENV_HANDOFF).map(([id, [label]]) => `<option value="${id}" ${made.handoff === id ? "selected" : ""}>${label}</option>`).join("")}
    </select></label>
    <p class="small muted">This changes the prompt below. The agent still has permission to edit and submit. Copy the updated instructions before starting your client.</p>
  </div>` : made.handoff ? '<p class="small muted">The reference agent runs its own prompt and can submit automatically.</p>' : "";
  return `${envClientPicker(key, made.kind)}${handoff}${envSetupForm(key, made)}<div data-setup-out="${esc(key)}">${envSetupOutput(key, made)}</div>${docs}
    <div class="muted small">The status above turns <b>live</b> only when your agent's first call reaches GymHub.</div>`;
}

function envSwarmBlock(board, session, mine) {
  const made = envJoin[`${session.session_id}/*`];
  if (!made) return `<p><button class="small-button" data-join="*" data-focus="join/*">Connect all ${mine.length} with one link</button>
    <span class="muted small">for an orchestrator that runs them all (one program, many sub-agents)</span></p>`;
  return `<div class="env-swarm"><b>One link for all ${mine.length} seats</b>
    ${envConnectBody("*", made)}
    <div class="muted small">Each call names its seat with <code>as</code> (${mine.map((member) => `<code>${esc(member)}</code>`).join(", ")}).
      A program that cannot do that uses one seat's own address: <code>${esc(made.url)}/SEAT</code>, same token.
      Shown once; opens this attempt only, for 24 hours.</div></div>`;
}

const ENV_OPEN_MODELS = `<b>Open models:</b> after Connect, pick <b>OpenCode</b>, <b>Codex</b> (with an endpoint that serves the Responses API) or the open-source
  <b>GymHub reference agent</b>. Each runs on your machine with a model you choose, including a local OpenAI-compatible server. A model declared on the team is only a label.`;

function envTeamGuide(board, team, me, session) {
  const who = (member) => esc((team.names || {})[member] || member);
  const members = Object.keys(team.roles || {});
  const agents = Object.entries(board.agents || {});
  const hosted = session.where === "remote";
  const nowSec = Date.now() / 1000;
  const heard = (member) => Math.max(Number((board.heard || {})[member] || 0), Number((board.now || {})[member]?.at || 0));
  const isLive = (member) => heard(member) && nowSec - heard(member) < 330;
  const started = agents.filter(([member, agent]) => agent.hosted ? hostedActive(agent.hosted) : isLive(member));
  const lead = (me.roles || []).includes("lead");
  const leadName = members.find((member) => (team.roles[member] || []).includes("lead"));
  const tick = (done) => (done ? `<span class="badge good">done</span> ` : "");
  const agentRows = agents.map(([member, agent]) => {
    if (hostedActive(agent.hosted)) return `<li><b>${who(member)}</b> <span class="badge run">${esc(agent.hosted.state)}</span> Hosted OpenCode · ${esc(agent.hosted.name)}</li>`;
    const state = agent.hosted ? `<span class="badge">${esc(agent.hosted.state)}</span>` : isLive(member) ? `<span class="badge good">live</span>` : heard(member) ? `<span class="badge bad">stopped</span>` : `<span class="badge wait">not connected</span>`;
    const head = `<b>${who(member)}</b> ${state}`;
    if (agent.sponsor !== me.uid) return `<li>${head} <span class="muted small">${who(agent.sponsor)} connects it: they see how here.</span></li>`;
    const made = envJoin[`${session.session_id}/${member}`];
    if (!made) return `<li>${head} <button class="${isLive(member) ? "small-button" : "primary"}" data-join="${esc(member)}" data-focus="join/${esc(member)}">${isLive(member) ? "Connect again" : "Connect"}</button></li>`;
    const body = hosted ? envConnectBody(member, made)
      : [["In a terminal on the machine where this agent lives", `python -m gymhub.cli task join ${made.code}`]].map(envSnippet(member)).join("");
    return `<li>${head} ${body}
      <div class="muted small">Shown once. The token opens this attempt only and works for 24 hours.</div></li>`;
  }).join("");
  const mine = agents.filter(([, agent]) => agent.sponsor === me.uid).map(([member]) => member);
  const swarm = hosted && mine.length > 1 && !mine.some(id => hostedActive(board.agents[id].hosted)) ? envSwarmBlock(board, session, mine) : "";
  const noPeople = agents.length === members.length;
  const boxes = board.sandboxes || {};
  const cost = hosted && (boxes.open || boxes.minutes) ? `<p class="muted small" id="env-swarm-cost">Agent workspaces: ${boxes.open} open, ${Math.round(boxes.minutes)} sandbox minutes so far
      (about $${Number(boxes.usd || 0).toFixed(2)}). A workspace closes 15 minutes after its agent's last step, and all close at submit.</p>` : "";
  const how = hosted && state.me?.hosted_agents?.launch_available
    ? `<p class="muted small">For an agent you run yourself, use Connect. Hosted OpenCode starts from the panel above.</p>` : hosted
    ? `<p class="muted small">Your agent runs where you already use it, with its own model key. Connecting gives it this attempt's tools and a workspace
        of its own here (a sandbox with no internet): nothing to install. It counts as one of your browser workspaces for today.</p>
      <p class="muted small env-open-models">${ENV_OPEN_MODELS}</p>`
    : `<p class="muted small">This attempt uses each member's own Docker, so the line starts a sandbox on your machine and runs your agent on it
        (needs Docker, your agent's CLI and <a data-focus="docs/docker" href="${ENV_REPO}" target="_blank" rel="noopener">gymhub</a>).
        Start an attempt <b>in the browser</b> to connect agents with one link and nothing to install.</p>`;
  const steps = [
    [agents.length > 0, "Add agents to the team", `<p class="small">This attempt has ${members.length - agents.length} ${members.length - agents.length === 1 ? "person" : "people"} and ${agents.length} agent${agents.length === 1 ? "" : "s"}.
        People and agents are added on <a data-focus="guide/teams" href="#/teams">Teams and agents</a>; a new attempt picks them up.</p>`],
    [agents.length > 0 && started.length === agents.length, `Connect each agent${agents.length ? ` (${started.length} of ${agents.length} live)` : ""}`,
      agents.length ? `${swarm}<ul class="env-guide-agents">${agentRows}</ul>${how}${cost}` : `<p class="small">No agents on this attempt.</p>`],
    noPeople ? [false, "Let them run", `<ul class="small"><li>No person plays on this team, so nothing waits for you: the lead agent (${who(leadName)})
          adds cards, hands them out, decides and submits main; agent reviewers approve each other's requests, never their own.</li>
        <li>You see everything here and act as the lead whenever you want: <b>Hand to…</b>, answer an ask, or <b>Submit main</b> yourself.</li>
        <li>The limits are the task's time, ${members.length} workspaces and the merge checks; a team's cost is shown next to its score.</li></ul>`]
    : [false, "Work together", `<ul class="small"><li>${team.directed
          ? "Agents wait for instructions. Open an agent’s chat to draft a plan request or delegate an available card. Edit the message and press <b>Send</b>."
          : "Agents can take open cards. To choose work for one, use <b>Hand to…</b> on a card."}</li>
        <li>Look under <b>Needs you</b> for questions and review requests. Inspect the diff and ask for test evidence before approving.</li>
        <li><b>Team now</b> shows what each one is doing. When main is good, ${lead ? "press" : `the lead (${who(leadName)}) presses`} <b>Submit main</b>.</li></ul>`],
  ];
  const next = steps.findIndex(([done]) => !done);
  const closed = localStorage.getItem("gymhub.teamGuide") === "closed";
  return `<details class="fold env-guide" id="env-guide" ${closed ? "" : "open"}><summary data-focus="guide/title"><h3>Working with agents</h3>
      <span class="muted small">3 steps</span></summary>
    <ol class="env-steps">${steps.map(([done, title, body], index) => `<li><details ${index === next ? "open" : ""}><summary data-focus="guide/step/${index}">${tick(done)}<b>${title}</b></summary>${body}</details></li>`).join("")}</ol>
  </details>`;
}

// Draw `html` into `box` unless nothing changed or someone is using a control there that a redraw would disturb
// (typing, or a control without a stable data-focus); with `force`, always. `after` runs on the new content
// (wiring); then the focused control and its caret are put back.
function envDrawKeeping(box, html, force, after) {
  const active = box.contains(document.activeElement) ? document.activeElement : null;
  const typing = active?.matches("textarea, input:not([type=checkbox]):not([type=radio]):not([type=button])");
  if (box.dataset.html === html || (!force && active && (typing || !active.dataset.focus))) return false;
  const focus = active?.dataset.focus;
  const caret = active && ["text", "url", "search", ""].includes(active.type ?? "x") ? [active.selectionStart, active.selectionEnd] : null;
  box.dataset.html = html;
  box.innerHTML = html;
  after();
  const again = focus && box.querySelector(`[data-focus="${CSS.escape(focus)}"]`);
  if (again) {
    again.focus();
    if (caret && again.setSelectionRange) again.setSelectionRange(...caret);
  }
  return true;
}

// Draw the guide into its box: not under someone using a field there (a poll must not drop what they type),
// keeping open steps open, with the focused control (and the caret) back where it was after a redraw.
function envGuideDraw(guideBox, board, team, me, session, force = false) {
  const openSteps = [...guideBox.querySelectorAll("ol > li > details")].map((step) => step.open);
  envDrawKeeping(guideBox, envTeamGuide(board, team, me, session), force, () => {
    if (openSteps.length) guideBox.querySelectorAll("ol > li > details").forEach((step, index) => { step.open = openSteps[index]; });
    envTeamGuideWire(guideBox, board, session, () => envGuideDraw(guideBox, board, team, me, session, true));
  });
}

// Copy only what is shown, and say "Copied" only when the clipboard took it; else select it to copy by hand.
async function envCopy(root, button) {
  const block = root.querySelector(`[data-agent-cmd="${CSS.escape(button.dataset.copy)}"]`);
  const note = button.nextElementSibling?.classList.contains("env-copy-note") ? button.nextElementSibling : null;
  try {
    if (!navigator.clipboard?.writeText) throw new Error("no clipboard");
    await navigator.clipboard.writeText(block.textContent);
    button.textContent = "Copied";
    if (note) note.textContent = "";
  } catch {
    button.textContent = "Copy";
    const range = document.createRange();
    range.selectNodeContents(block);
    getSelection().removeAllRanges();
    getSelection().addRange(range);
    if (note) note.textContent = " Not copied: this page cannot use the clipboard here. The text is selected; copy it with Ctrl+C (⌘C on a Mac).";
  }
}

function envCopyWire(root) {
  root.querySelectorAll("[data-copy]").forEach((button) => button.addEventListener("click", () => envCopy(root, button)));
}

// Typing in the model fields updates their errors and the lines in place (no redraw, so the field keeps focus,
// caret and text); a choice (program, version, backend) redraws, keeping everything typed for each.
function envSetupRefresh(box, key, made) {
  const form = box.querySelector(`[data-setup-form="${CSS.escape(key)}"]`);
  const out = box.querySelector(`[data-setup-out="${CSS.escape(key)}"]`);
  if (!out) return;
  const { errors } = envSetupCheck(made.kind, made.setup);
  form?.querySelectorAll("[data-setup-error]").forEach((node) => {
    const what = node.dataset.setupError;
    node.textContent = errors[what] || "";
    form.querySelector(`[aria-describedby~="${node.id}"]`)?.setAttribute("aria-invalid", errors[what] ? "true" : "false");
  });
  out.innerHTML = envSetupOutput(key, made);
  envCopyWire(out);
}

// The controls of every connection in `box` (team seats, a swarm link, a single task's agent): `made(key)` finds
// its settings, `redraw()` draws the box again.
function envConnectWire(box, made, redraw) {
  const on = (attr, event, apply, draw) => box.querySelectorAll(`[data-${attr}]`).forEach((control) => control.addEventListener(event, () => {
    const key = control.getAttribute(`data-${attr}`);
    const entry = made(key);
    apply(entry, control);
    if (draw) redraw(); else envSetupRefresh(box, key, entry);
  }));
  on("client", "change", (entry, control) => { entry.kind = control.value; }, true);
  on("handoff", "change", (entry, control) => {
    entry.handoff = control.value;
    entry.prompt = ENV_HANDOFF[entry.handoff][1];
  }, true);
  on("setup-version", "change", (entry, control) => { entry.setup.version = control.value; }, true);
  on("setup-backend", "change", (entry, control) => { entry.setup.backend[entry.kind] = control.value; }, true);
  on("setup-model", "input", (entry, control) => { entry.setup.models[entry.setup.backend[entry.kind]] = control.value; });
  on("setup-endpoint", "input", (entry, control) => { entry.setup.endpoint = control.value; });
  on("setup-tools", "change", (entry, control) => { entry.setup.tools = control.checked; });
  on("setup-responses", "change", (entry, control) => { entry.setup.responses = control.checked; });
  envCopyWire(box);
}

function envTeamGuideWire(box, board, session, redraw) {
  box.querySelector("#env-guide")?.addEventListener("toggle", (event) => {
    if (event.target.id === "env-guide") localStorage.setItem("gymhub.teamGuide", event.target.open ? "open" : "closed");
  });
  box.querySelectorAll("[data-join]").forEach((button) => button.addEventListener("click", async () => {
    const member = button.dataset.join;
    button.disabled = true;
    try {
      const reply = await api(`/api/env/entrants/${encodeURIComponent(board.setup.entrant_id)}/agent-tokens`, { method: "POST",
        body: JSON.stringify({ agent_id: member, name: "team attempt", hours: 24, session_id: session.session_id }) });
      const base = reply.board_url || board.setup.board_url || location.origin;
      const agent = (board.agents || {})[member] || {};
      envJoin[`${session.session_id}/${member}`] = envMade(base, session.session_id, reply.token.token, agent.harness || agent.model,
        member === "*" ? { prompt: ENV_SWARM_PROMPT, swarm: true } : {});
      redraw();
      // The next thing to do is pick the program: the focus goes there (or to the first line, with Docker).
      (box.querySelector(`[data-client="${CSS.escape(member)}"]`) || box.querySelector(`[data-copy^="${CSS.escape(member)}/"]`))?.focus();
    } catch (error) {
      button.disabled = false;
      button.insertAdjacentHTML("afterend", ` <span class="error-text small">${esc(error.message)}</span>`);
    }
  }));
  envConnectWire(box, (key) => envJoin[`${session.session_id}/${key}`], redraw);
}

// The team's board (gymhub/envtasks/teamboard.py, RFC 003): what needs you now, the work cards, asks with a
// default, and the team's decisions and findings. Agents use the same through the API.
function envBoardPanel(board, team, me) {
  const who = (member) => esc((team.names || {})[member] || member);
  const tag = (member) => (board.kinds || {})[member] === "agent" ? ` <span class="badge" title="An agent, run by the member who brought it">agent</span>` : "";
  const lead = (me.roles || []).includes("lead");
  const decides = me.kind === "human" || lead;
  const cards = board.cards || [];
  const title = (id) => esc(cards.find((card) => card.id === id)?.title || id);
  const members = Object.keys(team.roles || {});
  const todo = (board.todo || []).filter((item) => !["card", "open_card"].includes(item.kind)).map((item) => {
    if (item.kind === "ask") {
      const ask = item.ask;
      const answers = ask.options?.length
        ? ask.options.map((option) => `<button class="small-button" data-answer="${esc(ask.id)}" data-text="${esc(option)}">${esc(option)}${option === ask.default ? " (their default)" : ""}</button>`).join(" ")
        : `<form class="admin-form inline" data-answer-form="${esc(ask.id)}"><input name="text" maxlength="500" placeholder="Your answer" required>
            <button class="small-button">Answer</button></form>${ask.default ? ` <button class="small-button" data-answer="${esc(ask.id)}" data-text="${esc(ask.default)}">Agree with the default</button>` : ""}`;
      return `<li>${ask.blocking ? `<span class="badge bad">waiting on you</span> ` : ""}<b>${who(ask.by)}</b>${tag(ask.by)} asks${ask.card ? ` <span class="muted small">(${title(ask.card)})</span>` : ""}: ${esc(ask.text)}
        ${ask.default ? `<div class="muted small">If nobody answers, they go on with: <b>${esc(ask.default)}</b></div>` : ""}<div>${answers}</div></li>`;
    }
    if (item.kind === "review") {
      const merge = (team.merges || []).find((entry) => entry.merge_id === item.merge) || {};
      const report = [["Changed", merge.report?.changed], ["Checked", merge.report?.checked], ["Left", merge.report?.left]].filter(([, text]) => text)
        .map(([label, text]) => `<div class="muted small"><b>${label}:</b> ${esc(text)}</div>`).join("");
      const assumed = (merge.assumptions || []).map((id) => (board.asks || []).find((ask) => ask.id === id)).filter(Boolean)
        .map((ask) => `<div class="small"><span class="badge wait">not confirmed</span> ${esc(ask.text)} <span class="muted">They went with:</span> <b>${esc(ask.default)}</b></div>`).join("");
      const act = `<div><button class="small-button" data-diff="${esc(item.merge)}">Review patch</button>
        ${item.why_not ? `<span class="muted small">${esc(item.why_not)}</span>` : ""}</div>`;
      return `<li><b>Review #${esc(item.n)}</b> by ${who(item.author)}${tag(item.author)}${item.card ? ` <span class="muted small">(${title(item.card)})</span>` : ""}: ${item.lane === "fast" ? `<span class="badge good">fast lane</span>` : `<span class="badge wait">needs a person</span> <span class="muted small">${item.reasons.map(esc).join("; ")}</span>`}
        ${merge.reward != null ? `<span class="small">main would score ${esc(merge.reward)}</span>` : ""}${report}${assumed}${act}</li>`;
    }
    if (item.kind === "quiet") return `<li><b>${title(item.card)}</b> has been quiet for 10 minutes (held by ${who(item.owner)}). <button class="small-button" data-card-act="release" data-card="${esc(item.card)}">Free the card</button></li>`;
    if (item.kind === "regressed") return `<li><b>#${esc(item.n)}</b> by ${who(item.author)} lowers ${item.regressions.map(esc).join(", ")}: take it or leave it under Merges below.</li>`;
    return `<li><b>Your request #${esc(item.n)}</b> ${item.kind === "conflict" ? `conflicts with main in ${item.files.map(esc).join(", ")}` : `was rejected${item.comment ? `: ${esc(item.comment)}` : ""}`}. <span class="muted small">Sync with main, fix it and ask again.</span></li>`;
  }).join("");
  const rows = cards.map((card) => {
    const mine = card.owner === me.member;
    const waits = (card.depends_on || []).filter((id) => cards.find((other) => other.id === id)?.state !== "done");
    const actions = [];
    if (card.state === "open" && !waits.length) actions.push(`<button class="small-button" data-card-act="claim" data-card="${esc(card.id)}">Take it</button>`);
    if (["claimed", "review"].includes(card.state) && (mine || lead)) actions.push(`<button class="small-button" data-card-act="release" data-card="${esc(card.id)}">Free it</button>`);
    if (card.state !== "done" && (mine || lead)) {
      actions.push(`<select data-card-hand="${esc(card.id)}" class="small"><option value="">Hand to…</option>${members.filter((member) => member !== card.owner).map((member) => `<option value="${esc(member)}">${who(member)}</option>`).join("")}</select>`);
    }
    if (card.state !== "done" && !card.part && (mine || lead)) actions.push(`<button class="small-button" data-card-act="done" data-card="${esc(card.id)}">Done</button>`);
    if (decides && card.state !== "done") actions.push(`<button class="small-button" data-card-kind="${esc(card.id)}" data-kind="${card.kind === "exact" ? "judgment" : "exact"}" title="Exact: well specified, fits an agent, may take the fast lane. Judgment: a person approves it.">Make it ${card.kind === "exact" ? "judgment" : "exact"}</button>`);
    // An agent keeps its card by reading its inbox: when it was last heard from, and a warning when the card is about to be freed.
    const left = card.lease_until ? Math.round(card.lease_until - Date.now() / 1000) : null;
    const seen = card.state === "claimed" && card.lease_until
      ? `<div class="${left < 90 ? "error-text" : "muted"} small">heard from ${esc(ago(card.renewed_at || card.claimed_at || card.touched_at))}${left < 90 ? `, freed in ${Math.max(0, left)} s unless it reads its inbox` : ""}</div>` : "";
    const state = { open: waits.length ? `waits for ${waits.map(title).join(", ")}` : "open", claimed: card.quiet ? "quiet" : "in work", review: "in review", done: "done" }[card.state] || card.state;
    const edit = decides && card.state !== "done" ? `<details class="fold small"><summary>Edit the brief</summary>
        <form class="admin-form" data-card-edit="${esc(card.id)}"><input name="goal" maxlength="500" value="${esc(card.goal || "")}" placeholder="Goal: what this card is for">
          <input name="done_when" maxlength="500" value="${esc(card.done_when || "")}" placeholder="Done when…"><button class="small-button">Save</button></form></details>` : "";
    return `<tr><td><b>${esc(card.title)}</b> <span class="badge ${card.kind === "judgment" ? "wait" : ""}">${esc(card.kind)}</span>
        ${card.goal ? `<div class="small">${esc(card.goal)}</div>` : ""}${edit}
        ${card.done_when ? `<div class="muted small">Done when: ${esc(card.done_when)}</div>` : ""}${card.handoff && card.state !== "done" ? `<div class="muted small">Handoff: ${esc(card.handoff)}</div>` : ""}</td>
      <td>${card.owner ? `${who(card.owner)}${tag(card.owner)}${mine ? ` <span class="muted small">(you)</span>` : ""}` : `<span class="muted">nobody</span>`}</td>
      <td><span class="badge ${card.state === "done" ? "good" : card.quiet ? "wait" : ""}">${esc(state)}</span>${seen}</td><td>${actions.join(" ")}</td></tr>`;
  }).join("");
  const add = decides ? `<form id="env-card-add" class="admin-form inline"><input name="title" maxlength="80" placeholder="New card: what to do" required>
      <select name="kind"><option value="exact">exact</option><option value="judgment">judgment</option></select><button class="small-button">Add card</button></form>` : "";
  const record = (board.record || []).slice(-8).reverse().map((entry) => `<li><span class="badge ${entry.kind === "decision" ? "good" : ""}">${esc(entry.kind)}</span>
      <b>${who(entry.by)}</b>${tag(entry.by)}${entry.card ? ` <span class="muted small">(${title(entry.card)})</span>` : ""}: ${esc(entry.text)} <span class="muted small">${esc(ago(entry.at))}</span></li>`).join("");
  const open = (board.asks || []).filter((ask) => ask.state === "open" && ask.by === me.member).map((ask) => `<li class="muted small">You asked: ${esc(ask.text)} (going on with: ${esc(ask.default || "waiting")})
      <button class="small-button" data-withdraw="${esc(ask.id)}">Withdraw</button></li>`).join("");
  const cardOptions = `<option value="">no card</option>${cards.filter((card) => card.state !== "done").map((card) => `<option value="${esc(card.id)}">${esc(card.title)}</option>`).join("")}`;
  const busy = new Set(cards.filter((card) => ["claimed", "review"].includes(card.state)).map((card) => card.owner));
  const idle = members.filter((member) => !busy.has(member) && (team.roles[member] || []).some((role) => ["worker", "lead"].includes(role)));
  const free = idle.length && cards.some((card) => card.state === "open")
    ? `<p class="small">Free now: ${idle.map((member) => `${who(member)}${tag(member)}`).join(", ")}. <span class="muted">Hand one of them an open card.</span></p>` : "";
  const bell = "Notification" in window && Notification.permission === "default"
    ? ` <button class="small-button" id="env-needs-allow" title="A browser notification when an ask or a review arrives while this tab is in the background">Notify me</button>` : "";
  return `<h3>Needs you ${todo ? `<span class="badge wait">${(board.todo || []).filter((item) => !["card", "open_card"].includes(item.kind)).length}</span>` : ""}${bell}</h3>
    ${todo ? `<ul class="env-inbox">${todo}</ul>` : `<p class="muted small">Nothing is waiting on you. Agents ask here when they need a decision, and reviews show up here.</p>`}
    ${envTeamNow(board, team, me)}
    <h3>Cards</h3>${free}
    <p class="muted small">One owner per card. An agent holds one card and loses it if it stops for ${Math.round((board.limits?.agent_lease_seconds || 300) / 60)} minutes; a person holds up to two until they let go.</p>
    <table><thead><tr><th>Card</th><th>Owner</th><th>State</th><th></th></tr></thead><tbody>${rows}</tbody></table>${add}
    <div id="env-board-out" class="small"></div>
    <details class="fold"><summary>Ask a teammate</summary>
      <form id="env-ask" class="admin-form"><select name="to"><option value="anyone">any person</option><option value="lead">the lead</option>${members.filter((member) => member !== me.member).map((member) => `<option value="${esc(member)}">${who(member)}</option>`).join("")}</select>
        <select name="card">${cardOptions}</select>
        <input name="text" maxlength="500" placeholder="Your question" required>
        <input name="default" maxlength="500" placeholder="What you will do if nobody answers">
        <label class="small"><input name="blocking" type="checkbox"> I can't go on without an answer</label>
        <button class="small-button">Ask</button></form></details>
    ${open ? `<ul>${open}</ul>` : ""}
    <h4>Decisions and findings</h4>
    <form id="env-record" class="admin-form inline"><select name="kind">${decides ? `<option value="decision">decision</option>` : ""}<option value="finding">finding</option><option value="handoff">handoff</option></select>
      <select name="card">${cardOptions}</select><input name="text" maxlength="500" placeholder="What the team should know" required><button class="small-button">Post</button></form>
    ${record ? `<ul class="small env-team-log">${record}</ul>` : `<p class="muted small">Nothing written down yet. Decisions come from a person or the lead; anyone adds findings.</p>`}`;
}

function envBoardWire(box, id, act) {
  if (!box) return;
  const base = `/api/env/sessions/${id}/team`;
  const post = (path, body = {}, method = "POST") => act(api(`${base}${path}`, { method, body: JSON.stringify(body) }));
  box.querySelectorAll("[data-card-act]").forEach((button) => envOnce(button, "click", () =>
    post(`/cards/${encodeURIComponent(button.dataset.card)}/${button.dataset.cardAct}`)));
  box.querySelectorAll("[data-card-hand]").forEach((select) => envOnce(select, "change", () => {
    if (select.value) post(`/cards/${encodeURIComponent(select.dataset.cardHand)}/hand`, { to: select.value });
  }));
  box.querySelectorAll("[data-card-kind]").forEach((button) => envOnce(button, "click", () =>
    post(`/cards/${encodeURIComponent(button.dataset.cardKind)}`, { kind: button.dataset.kind }, "PATCH")));
  box.querySelectorAll("[data-answer]").forEach((button) => envOnce(button, "click", () =>
    post(`/asks/${encodeURIComponent(button.dataset.answer)}/answer`, { text: button.dataset.text })));
  box.querySelectorAll("[data-answer-form]").forEach((form) => envOnce(form, "submit", (event) => {
    event.preventDefault();
    const text = form.text.value;
    form.text.blur();
    post(`/asks/${encodeURIComponent(form.dataset.answerForm)}/answer`, { text });
  }));
  box.querySelectorAll("[data-withdraw]").forEach((button) => envOnce(button, "click", () =>
    post(`/asks/${encodeURIComponent(button.dataset.withdraw)}/withdraw`)));
  const submit = (formId, path, fields) => envOnce(document.getElementById(formId), "submit", (event) => {
    event.preventDefault();
    const body = fields(event.target);
    document.activeElement?.blur();
    post(path, body);
  });
  envOnce(document.getElementById("env-needs-allow"), "click", async (event) => {
    const result = await Notification.requestPermission();
    event.target.outerHTML = `<span class="muted small">${result === "granted" ? "Notifications are on for this browser." : "Notifications are off in this browser."}</span>`;
  });
  box.querySelectorAll("[data-card-edit]").forEach((form) => envOnce(form, "submit", (event) => {
    event.preventDefault();
    const body = { goal: form.goal.value, done_when: form.done_when.value };
    document.activeElement?.blur();
    post(`/cards/${encodeURIComponent(form.dataset.cardEdit)}`, body, "PATCH");
  }));
  submit("env-card-add", "/cards", (form) => ({ title: form.title.value, kind: form.kind.value }));
  submit("env-ask", "/asks", (form) => ({ to: form.to.value, card: form.card.value, text: form.text.value, default: form.default.value, blocking: form.blocking.checked }));
  submit("env-record", "/record", (form) => ({ kind: form.kind.value, card: form.card.value, text: form.text.value }));
}

// After a team attempt: the board, read-only, and how the team worked (teamboard.summary).
function envSummaryPanel(summary, names) {
  const who = (member) => esc(names[member] || member || "nobody");
  const tag = (kind) => (kind === "agent" ? ` <span class="badge">agent</span>` : "");
  const kinds = Object.fromEntries(summary.members.map((member) => [member.id, member.kind]));
  const notes = summary.notes.map((note) => `<li>${esc(note)}</li>`).join("");
  const cards = summary.cards.map((card) => `<tr><td><b>${esc(card.title)}</b> <span class="badge ${card.kind === "judgment" ? "wait" : ""}">${esc(card.kind)}</span></td>
      <td>${card.landed_by ? `${who(card.landed_by)}${tag(card.landed_by_kind)}` : card.owner ? `${who(card.owner)}${tag(kinds[card.owner])} <span class="muted small">(held)</span>` : `<span class="muted">nobody</span>`}</td>
      <td class="small">${card.state === "done" ? `<span class="badge good">done</span>` : `<span class="badge bad">not done</span>`} ${esc(card.requests)} request${card.requests === 1 ? "" : "s"}${card.rejected ? `, ${esc(card.rejected)} rejected` : ""}</td>
      <td class="muted small">${card.approved_by ? `approved by ${who(card.approved_by)}${card.lane ? ` (${esc(card.lane)} lane)` : ""}` : ""}${card.given_back_by ? ` given back by ${who(card.given_back_by)}` : ""}</td></tr>`).join("");
  const members = summary.members.map((member) => `<tr><td>${who(member.id)}${tag(member.kind)} <span class="muted small">${esc((member.roles || []).join(", "))}</span></td>
      <td class="small">${esc(member.landed)} of ${esc(member.requests)} landed</td><td class="small">${esc(member.asks)} asked · ${esc(member.answers)} answered</td><td class="small">${esc(member.reviews)} reviewed</td></tr>`).join("");
  const asks = summary.asks.map((ask) => `<li><b>${who(ask.by)}</b>${tag(ask.by_kind)}: ${esc(ask.text)}
      <div class="muted small">${ask.default ? `Default given: ${esc(ask.default)}. ` : ""}${ask.answer
    ? `${who(ask.answered_by)} answered after ${esc(ask.wait_min)} min: <b>${esc(ask.answer)}</b>${ask.confirmed === false ? ` <span class="badge">answer differs from default</span>` : ask.confirmed === true ? ` <span class="badge">answer matches default</span>` : ""}`
    : `<span class="badge wait">no recorded answer</span>`}</div></li>`).join("");
  const decisions = (summary.decisions || []).map((entry) => `<li><b>${who(entry.by)}</b>: ${esc(entry.text)}</li>`).join("");
  const attention = summary.attention || {};
  const facts = [`${esc(attention.asks_to_people || 0)} ask${attention.asks_to_people === 1 ? "" : "s"} to people`,
    attention.answer_min == null ? "" : `answered in ${esc(attention.answer_min)} min (median)`,
    attention.lane_reviewed ? `${esc(attention.fast_lane || 0)} of ${esc(attention.lane_reviewed)} landings through the fast lane` : "",
    attention.review_wait_min == null ? "" : `a person's review took ${esc(attention.review_wait_min)} min (median)`].filter(Boolean).join(" · ");
  return `<details class="fold" open><summary><b>How the team worked</b></summary>
    <p class="muted small">${facts}</p>
    ${notes ? `<ul class="env-inbox">${notes}</ul>` : `<p class="muted small">No summary observations recorded.</p>`}
    <table><thead><tr><th>Card</th><th>Landed by</th><th>Requests</th><th></th></tr></thead><tbody>${cards}</tbody></table>
    <table class="env-history"><tbody>${members}</tbody></table>
    ${asks ? `<h4>Asks</h4><ul class="small">${asks}</ul>` : ""}${decisions ? `<h4>Decisions</h4><ul class="small">${decisions}</ul>` : ""}</details>`;
}

// After Submit: the verdict, where it ranks this week, what the cost line means, and where to go next.
function envFinish(session, task, openWeek = null, earlier = []) {
  const result = session.result || {};
  const usage = result.usage || {};
  const agents = Number(session.entrant?.agents || 0);
  const scored = result.reward != null && !result.message;
  const head = !scored ? "Not scored" : result.status === "passed" ? "Task passed" : result.reward > 0 ? "Partial progress" : "Task graded";
  const sameVersion = !task.id || task.id === session.task_version_id;
  const cost = scored && usage.sandbox_pending
    ? `<p class="small">Waiting for the task host to report final workspace costs.</p>`
    : scored && usage.hosted_pending
    ? `<p class="small">Hosted spending includes settled calls only. Check back for the final charge.</p>`
    : scored && usage.cost_usd == null && (agents || session.agents?.length)
    ? `<p class="small">The total is unknown. Next time, if you know the model spend for agents you ran yourself,
        enter it next to <b>${session.team ? "Submit main" : "Submit"}</b> before submitting in the browser.
        The leaderboard ranks unknown costs last in cost views.</p>` : "";
  const week = session.competition_id && scored;
  return `<div class="env-finish"><h3>${esc(head)}${envWho(session)}</h3>${envResultBody(session, sameVersion ? task.team : null)}
    <div id="env-outcome" data-session="${esc(session.session_id)}"></div>
    ${!session.competition_id ? `<p class="small">Practice result: this does not enter the weekly leaderboard.${openWeek ? " To compete, start a new weekly challenge attempt." : ""}</p>` : ""}
    ${week ? `<p id="env-finish-rank" data-competition="${esc(session.competition_id)}" data-name="${esc(session.entrant?.name || "")}" class="small">Finding your place on this week's leaderboard…</p>` : ""}
    ${cost}
    ${session.team ? `<p class="muted small">The attempt is closed for everyone: connected agents now get "the attempt is over". A new attempt gives
      them new Connect commands (the old link and token stop working).</p>` : ""}
    <p class="env-finish-next">${week ? `<a class="button primary" href="#/challenge/${encodeURIComponent(session.competition_id)}">See the leaderboard</a>` : ""}
      <a class="button" href="#/tasks">Try another task</a>
      <a class="button" href="#env-again" data-again>Play this again</a></p></div>`;
}

async function envFinishRank(box) {
  if (!box) return;
  try {
    const board = await api(`/api/env/competitions/${encodeURIComponent(box.dataset.competition)}/standings`);
    const mine = (board.rows || []).filter((row) => row.mine);
    const row = mine.find((r) => r.name === box.dataset.name) || mine[0];
    box.innerHTML = row?.rank
      ? `You are <b>#${esc(row.rank)}</b> of ${esc(board.total)} on this week's leaderboard${row.name ? ` as ${esc(row.name)}` : ""}
         (your best attempt per task counts).`
      : row ? "This attempt is on the leaderboard, shown but not ranked (over budget)." : "Your entry appears on the leaderboard once its result lands.";
  } catch {
    box.remove();
  }
}

// This is a member's projection of retained events, not a complete account of the attempt.
const ENV_REPLAY_KINDS = { card_added: "Card added", claimed: "Card claimed", released: "Card released", handed: "Card handed over",
    card_done: "Card marked done", lease_expired: "Card lease expired", decision: "Decision recorded", finding: "Finding recorded",
    handoff: "Handoff recorded", ask: "Question recorded", answered: "Answer recorded", overturned: "Answer differs from default",
    review_needed: "Review requested", conflict: "Merge conflict recorded", rejected: "Merge request rejected", regressed: "Regression recorded",
    merged: "Merge recorded", message: "Message recorded", directed: "Directed mode selected", autonomous: "Autonomous mode selected" };

function envReplayKind(kind) {
  return ENV_REPLAY_KINDS[kind] || "Other recorded event";
}

function envReplayPanel(replay) {
  if (replay?.schema !== "gymhub.team_replay.v1" || replay.kind !== "team_board_event_projection") throw new Error("Unsupported replay");
  if (replay.status === "unavailable") return `<p class="muted">Recorded history is unavailable for this attempt.</p>`;
  if (replay.status !== "available" || !Array.isArray(replay.events) || replay.events.length > 300 || !replay.coverage) throw new Error("Invalid replay");
  const coverage = replay.coverage;
  const older = coverage.history === "prefix_dropped";
  const gaps = coverage.contiguous === false;
  const omitted = (coverage.omitted?.unknown_kind || 0) + (coverage.omitted?.malformed || 0) + (coverage.omitted?.ambiguous_actor || 0);
  const rows = replay.events.map((event) => {
    const actor = event.actor?.ref === "you" ? "You" : event.actor?.ref === "board" ? "GymHub" : event.actor?.ref || "Unknown actor";
    const elapsed = typeof event.elapsed_s === "number" && Number.isFinite(event.elapsed_s) ? `${event.elapsed_s} s` : "time unavailable";
    const refs = Object.values(event.refs || {}).map((ref) => esc(ref)).join(", ");
    return `<li><b>${esc(envReplayKind(event.kind))}</b> · ${esc(actor)}
      <span class="muted small">(${esc(elapsed)})</span>${refs ? `<div class="small">${refs}</div>` : ""}</li>`;
  }).join("");
  return `<p class="small">Showing ${replay.events.length} recorded event${replay.events.length === 1 ? "" : "s"} visible to you.
      ${older ? "Older records are no longer kept." : ""}
      ${gaps ? "There are gaps in the retained records." : ""}
      ${omitted ? "Some retained records could not be shown." : ""}</p>
    <p class="muted small">This is a partial record of coordination, not a measure of ability or total contribution.
      The board keeps at most 300 events and does not record every action. Names and message text are omitted;
      labels are local to this view, but teammates may recognize the context.</p>
    ${rows ? `${typeof replayPlayerHtml === "function" ? replayPlayerHtml(replay.events) : ""}
      <details class="fold"${typeof replayPlayerHtml === "function" ? "" : " open"}><summary>All ${replay.events.length} events</summary>
      <p class="muted small">Times are seconds from the first shown event with a time, using the stored board clock.
      Negative values indicate that clock moved backwards.</p><ol class="env-inbox">${rows}</ol></details>`
    : `<p class="muted">No retained events are visible in this view.</p>`}`;
}

function envReplayWire(box, sessionId) {
  const section = document.createElement("details");
  section.className = "fold";
  section.innerHTML = `<summary>Coordination replay</summary>
    <p class="small">Load your own view of the retained team events. Available to roster members only.</p>
    <button type="button" data-replay-load aria-disabled="false">Load replay</button>
    <p class="small" role="status" data-replay-status></p><div data-replay-result></div>`;
  box.appendChild(section);
  const button = section.querySelector("[data-replay-load]");
  const status = section.querySelector("[data-replay-status]");
  const result = section.querySelector("[data-replay-result]");
  button.addEventListener("click", async () => {
    if (button.hidden || button.getAttribute("aria-disabled") === "true") return;
    button.setAttribute("aria-disabled", "true");
    status.textContent = "Loading replay…";
    result.innerHTML = "";
    try {
      const data = await api(`/api/env/sessions/${encodeURIComponent(sessionId)}/team/replay`);
      if (!section.isConnected || box.dataset.session !== sessionId) return;
      result.innerHTML = envReplayPanel(data.replay);
      if (data.replay.status === "available" && typeof replayWire === "function") replayWire(result, data.replay.events);
      if (data.replay.status === "available" && data.replay.events.length && typeof replayShareWire === "function")
        replayShareWire(result, sessionId);
      status.textContent = data.replay.status === "unavailable" ? "History unavailable." : "Replay loaded.";
      button.textContent = "Reload replay";
    } catch (error) {
      if (!section.isConnected || box.dataset.session !== sessionId) return;
      if (error.status === 403) {
        status.textContent = "You do not have access to this personal replay. Only participating members can view their own events; summary access alone is not enough.";
        button.hidden = true;
        status.tabIndex = -1;
        status.focus();
      } else {
        status.textContent = "Replay could not be loaded. Try again.";
        button.textContent = "Try again";
      }
    } finally {
      if (section.isConnected) button.setAttribute("aria-disabled", "false");
    }
  });
}

function envEvidencePanel(report) {
  const h = report.hosted;
  const money = n => n == null ? "unknown" : "$" + Number(n).toLocaleString("en-US", {minimumFractionDigits:2, maximumFractionDigits:9});
  const labels = {task:"Pinned task and image", snapshot:"Submitted main snapshot", human_lead:"Human lead submitted",
    trusted_worker:"Trusted worker", scored:"Complete module and system scores"};
  const checks = Object.entries(labels).map(([key, label]) =>
    `<li>${label} · ${report.checks[key] ? "confirmed" : "unconfirmed"}</li>`).join("");
  const duration = report.elapsed_ms == null ? "unknown" : (report.elapsed_ms / 1000).toFixed(1) + " s";
  const scores = Object.entries(report.scores).map(([key, v]) =>
    `${esc(key.replace(/^part_/, ""))} ${v == null ? "—" : Number(v).toLocaleString("en-US", {style:"percent", maximumFractionDigits:1})}`).join(" · ");
  return `<h4>${report.verified ? "Verified result" : "Incomplete verification"} · ${esc(report.status || "no verdict")}</h4>
    <p>${esc(report.task)} · main rev ${esc(report.revision)} · ${duration} from ready to submission</p>
    <p>${scores}</p><ul>${checks}</ul>
    ${h ? `<h4>Hosted agents</h4><p>${esc(h.models.join(", "))} · ${esc(h.runs)} runs · ${esc(h.cleanup_reports)} cleanup reports</p>
      <p>${esc(h.calls)} settled calls · ${esc(h.input_tokens)} input and ${esc(h.output_tokens)} output tokens</p>
      <p>Inference ${h.inference_usd == null ? `unsettled · ${esc(h.unresolved_calls)} unresolved calls` : money(h.inference_usd)}
      · shared cap ${money(h.budget_usd)}${h.within_budget === false ? " · over budget" : ""}</p>` : "<p>No hosted usage record.</p>"}
    <p>Estimated sandbox cost ${money(report.sandbox_estimate_usd)}</p>
    <p class="muted small">Private report. Verification checks the board’s records. Worker cleanup reports and hosted charges have no independent provider confirmation. This report awards no Arena score.</p>
    <button type="button" data-report-download>Export report</button>`;
}

function envEvidenceWire(box, sessionId) {
  const section = document.createElement("section");
  section.className = "fold";
  section.innerHTML = '<button type="button">Load run report</button><div aria-live="polite" class="small"></div>';
  box.appendChild(section);
  const button = section.querySelector("button"), out = section.querySelector("div");
  button.onclick = async () => {
    if (button.disabled) return;
    button.disabled = true;
    out.textContent = "Checking run records…";
    try {
      const report = await api(`/api/env/sessions/${encodeURIComponent(sessionId)}/team/evidence`);
      if (!section.isConnected || box.dataset.session !== sessionId) return;
      out.innerHTML = envEvidencePanel(report);
      button.textContent = "Refresh run report";
      out.querySelector("[data-report-download]").onclick = () => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], {type:"application/json"}));
        a.download = "gymhub-run-report.json";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      };
    } catch {
      out.textContent = "The run report is unavailable.";
    } finally {
      button.disabled = false;
    }
  };
}

async function envSummaryLoad(box) {
  if (!box) return;
  const sessionId = box.dataset.session;
  try {
    const data = await api(`/api/env/sessions/${encodeURIComponent(sessionId)}/team/summary`);
    if (!box.isConnected || box.dataset.session !== sessionId) return;
    box.innerHTML = envSummaryPanel(data.summary, data.names || {});
    envReplayWire(box, sessionId);
    if (data.can_inspect_evidence) envEvidenceWire(box, sessionId);
  } catch {
    /* played alone, or not a member of that attempt's team: nothing to show */
  }
}

// A person should not have to watch the page: the tab's title counts what waits on them, and a new ask,
// review or rejection that arrives while the tab is in the background raises a browser notification
// (if allowed; notify.js). Nothing is stored: what was already seen is kept per page load.
const envNeeds = { session: "", seen: null, title: "" };
function envNeedsYou(session, board, team) {
  const items = (board.todo || []).filter((item) => !["card", "open_card"].includes(item.kind));
  const key = (item) => `${item.kind}:${item.ask?.id || item.merge || item.card || ""}`;
  if (!envNeeds.title) {
    envNeeds.title = document.title;
    window.addEventListener("hashchange", () => { document.title = envNeeds.title; envNeeds.session = ""; });
  }
  document.title = items.length ? `(${items.length}) ${envNeeds.title}` : envNeeds.title;
  const fresh = envNeeds.session === session.session_id && envNeeds.seen ? items.filter((item) => !envNeeds.seen.has(key(item))) : [];
  envNeeds.session = session.session_id;
  envNeeds.seen = new Set(items.map(key));
  if (!fresh.length || !document.hidden || typeof notify !== "function") return fresh;
  const who = (member) => (team.names || {})[member] || member;
  const item = fresh[0];
  const text = item.kind === "ask" ? [`${who(item.ask.by)} asks${item.ask.blocking ? " and is waiting" : ""}`, item.ask.text + (item.ask.default ? ` (default: ${item.ask.default})` : "")]
    : item.kind === "review" ? [`Review #${item.n} by ${who(item.author)}`, item.lane === "fast" ? "Fast lane" : (item.reasons || []).join("; ")]
      : item.kind === "quiet" ? ["A card has gone quiet", `Held by ${who(item.owner)}`]
        : item.kind === "regressed" ? [`Request #${item.n} lowers a check`, (item.regressions || []).join(", ")]
          : [`Your request #${item.n} ${item.kind === "conflict" ? "conflicts with main" : "was rejected"}`, item.comment || (item.files || []).join(", ")];
  notify(fresh.length > 1 ? `${fresh.length} things need you on the team task` : text[0], String(text[1] || "").slice(0, 160), location.hash);
  return fresh;
}

// Give waiting reviews their own link so Practice always opens the paths.
const envNav = { at: 0 };
function envNeedsLink(href, count, blocking) {
  document.getElementById("nav-needs")?.remove();
  if (!count) return;
  const link = document.createElement("a");
  link.id = "nav-needs";
  link.href = href;
  link.className = "badge " + (blocking ? "bad" : "wait");
  link.textContent = count;
  link.title = "Asks and reviews waiting on your team";
  link.setAttribute("aria-label", count + " team items waiting");
  document.getElementById("nav-tasks")?.after(link);
}

async function envNavNeeds(force = false) {
  if (!force && Date.now() - envNav.at < 60000) return;
  const me = state.me;
  envNav.at = Date.now();
  const data = await api("/api/env/team/needs").catch(() => null);
  if (!data || !state.me?.env_tasks || state.me.user?.uid !== me.user?.uid) return;
  const first = data.sessions?.[0];
  envNeedsLink(first ? `#/task/${encodeURIComponent(first.gym)}/${encodeURIComponent(first.slug)}` : "",
    first ? data.count : 0, data.sessions?.some(row => row.blocking));
}
window.addEventListener("hashchange", () => { if (state.me?.env_tasks) envNavNeeds(); });

function envNavCount(items) {
  envNav.at = Date.now();
  envNeedsLink(location.hash, items.length, items.some(item => item.rank === 1));
}

// Look at the team again (only the team panel: the page's terminals stay connected), every 4 s while a
// merge is checked or a workspace starts or saves.
function envTeamPoll(session, rerender, delay = 4000) {
  const here = location.hash;
  clearTimeout(state.teamTimer);
  state.teamTimer = setTimeout(async () => {
    if (location.hash !== here || !document.getElementById("env-team")) return;
    const again = await envTeamWire(session, rerender).catch(() => false);
    // Otherwise look every 20 s while the tab is shown: an agent's ask or a review may have arrived.
    if (again) envTeamPoll(session, rerender);
    else envTeamPoll(session, rerender, document.visibilityState === "visible" ? 20000 : 60000);
  }, delay);
}

// The team room (teamboard.message, RFC 003): who is doing what as a graph (people, their agents, main) and
// a chat beside it: the whole team, or a direct line to any one member. An agent reads its messages at the
// top of its inbox; a person's words to their own agents (or the lead's) are instructions to them, the rest
// is information. The composer is drawn once, so a redraw never eats what someone is typing.
const envRoomSel = {};  // session -> the member (or "team") the chat shows

function envRoomGraph(board, team, me, session) {
  const who = (m) => (team.names || {})[m] || m;
  const kinds = board.kinds || {};
  const members = Object.keys(team.roles || {});
  const people = members.filter((m) => kinds[m] !== "agent");
  const agents = members.filter((m) => kinds[m] === "agent");
  const nowSec = Date.now() / 1000;
  const heard = (m) => Math.max(Number((board.heard || {})[m] || 0), Number((board.now || {})[m]?.at || 0));
  const live = (m) => heard(m) && nowSec - heard(m) < 330;
  const cards = board.cards || [];
  const asks = (board.asks || []).filter((a) => a.state === "open");
  const merges = (team.merges || []).filter((m) => ["queued", "checking", "awaiting_review"].includes(m.state));
  const pos = {};
  const row = (list, y) => list.forEach((m, i) => { pos[m] = [((i + 0.5) / list.length) * 100, y]; });
  row(people, 16); row(agents, 50); pos.main = [50, 84];
  const edges = [];
  for (const a of agents) {
    const sponsor = (board.agents || {})[a]?.sponsor;
    if (pos[sponsor]) edges.push([sponsor, a, "#9ca3af", "5 5", ""]);
  }
  for (const m of merges) if (pos[m.author]) edges.push([m.author, "main", "#2563eb", "", `#${m.seq} ${m.state === "awaiting_review" ? "to review" : "checking"}`]);
  for (const a of asks) {
    const to = a.to === "anyone" ? (people[0] || "") : a.to;
    if (pos[a.by] && pos[to]) edges.push([a.by, to, "#c2410c", "3 4", "asks"]);
  }
  const lines = edges.map(([from, to, color, dash]) => `<line x1="${pos[from][0]}" y1="${pos[from][1]}" x2="${pos[to][0]}" y2="${pos[to][1]}"
      stroke="${color}" stroke-width="2" ${dash ? `stroke-dasharray="${dash}"` : ""} vector-effect="non-scaling-stroke"></line>`).join("");
  const labels = edges.filter((e) => e[4]).map(([from, to, color, , text]) => `<span class="env-room-edge" style="left:${(pos[from][0] + pos[to][0]) / 2}%;top:${(pos[from][1] + pos[to][1]) / 2}%;color:${color}">${esc(text)}</span>`).join("");
  const sel = envRoomSel[session.session_id] || "team";
  const node = (m) => {
    const card = cards.find((c) => c.owner === m && ["claimed", "review"].includes(c.state));
    const agent = (board.agents || {})[m];
    const doing = agent?.hosted ? hostedProgress(agent.hosted, board, team) :
      (board.now || {})[m]?.text || (card ? card.title : kinds[m] === "agent" ? (live(m) ? (team.directed ? "waiting for instructions" : "waiting for work") : "not connected") : "");
    const sub = agent?.hosted ? agent.hosted.name : kinds[m] === "agent" ? `agent${agent?.sponsor === me.uid ? " · yours" : ""}${agent?.model ? ` · ${agent.model}` : ""}` : `person${m === me.member ? " (you)" : ""}`;
    const dot = kinds[m] === "agent" ? ((agent?.hosted ? hostedActive(agent.hosted) : live(m)) ? "good" : "idle") : "person";
    return `<button class="env-room-node ${sel === m ? "active" : ""}" data-room="${esc(m === me.member ? "team" : m)}" title="${esc([who(m), sub, doing].filter(Boolean).join(" · "))}" style="left:${pos[m][0]}%;top:${pos[m][1]}%">
      <span class="env-room-name"><span class="env-room-dot ${dot}"></span>${esc(who(m))}</span>
      <span class="env-room-sub">${esc(sub)} · ${esc((team.roles[m] || []).join(", "))}</span>
      ${doing ? `<span class="env-room-doing">${esc(doing)}</span>` : ""}</button>`;
  };
  const main = team.main || {};
  const parts = Object.entries(main.components || {}).filter(([k]) => k.startsWith("part_")).map(([k, v]) => `${k.slice(5)} ${v === 1 ? "✓" : "–"}`).join(" ");
  const columns = Math.max(1, people.length, agents.length);
  return `<div class="room-viewport"><div class="env-room-graph" style="min-width:${columns * 172}px"><svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none">${lines}</svg>${labels}
      ${members.map(node).join("")}
      <button class="env-room-node main ${sel === "team" ? "active" : ""}" data-room="team" style="left:50%;top:84%">
        <span class="env-room-name"><span class="env-room-dot main"></span>Team main</span>
        <span class="env-room-sub">rev ${Number(main.rev || 0)} · reward ${main.reward == null ? "–" : Number(main.reward).toFixed(2)}</span>
        ${parts ? `<span class="env-room-doing">${esc(parts)}</span>` : ""}</button></div></div>
    <div class="env-room-legend small muted"><span>Merge request</span><span>Question</span><span>Sponsor</span></div>`;
}

function envRoomSplit(room) {
  const handle = room.querySelector(".env-room-split");
  const key = "gymhub.room.graphWidth";
  let width = 30;
  function resize(value, save = true) {
    width = Math.min(60, Math.max(20, Math.round(value)));
    room.style.setProperty("--graph-width", width + "%");
    handle.setAttribute("aria-valuenow", width);
    handle.setAttribute("aria-valuetext", width + "% graph");
    if (save) {
      try { localStorage.setItem(key, width); } catch {}
    }
  }
  try { resize(Number(localStorage.getItem(key)) || width, false); } catch {}
  handle.onpointerdown = event => {
    if (event.button !== 0 || !event.isPrimary) return;
    handle.setPointerCapture(event.pointerId);
    handle.classList.add("dragging");
  };
  handle.onpointermove = event => {
    if (!handle.hasPointerCapture(event.pointerId)) return;
    const rect = room.getBoundingClientRect();
    resize(100 * (event.clientX - rect.left - handle.offsetWidth / 2) / rect.width, false);
  };
  handle.onlostpointercapture = () => {
    handle.classList.remove("dragging");
    resize(width);
  };
  handle.ondblclick = () => resize(30);
  handle.onkeydown = event => {
    const next = {ArrowLeft: width - 2, ArrowRight: width + 2, Home: 20, End: 60, Enter: 30}[event.key];
    if (next == null) return;
    event.preventDefault();
    resize(next);
  };
  const toggle = room.querySelector(".env-room-toggle");
  toggle.onclick = () => toggle.setAttribute("aria-expanded", toggle.getAttribute("aria-expanded") !== "true");
}

// Messages are untrusted. Keep raw HTML inert and render Mermaid in an isolated
// frame without board credentials, forms, popups or access to the parent DOM.
function envRoomDiagram(source) {
  if (typeof MERMAID_URL === "undefined") return "";
  const dark = darkTheme();
  const nonce = btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(16))));
  const documentText = `<!doctype html>
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'nonce-${nonce}'; style-src 'unsafe-inline'">
    <style>
      body { margin:0; font:13px system-ui; color:${dark ? "#ddd" : "#333"} }
      svg { display:block; margin:auto; width:100%; height:100vh; max-width:none !important; pointer-events:none }
      pre { white-space:pre-wrap; overflow-wrap:anywhere }
    </style>
    <div id="status">Loading diagram…</div><pre>${esc(source)}</pre>
    <script nonce="${nonce}" src="${MERMAID_URL}"></script>
    <script nonce="${nonce}">
      (async () => {
        try {
          mermaid.initialize({startOnLoad:false, securityLevel:"strict", theme:"${dark ? "dark" : "neutral"}",
            flowchart:{htmlLabels:false}, suppressErrorRendering:true});
          const {svg} = await mermaid.render("drawing", document.querySelector("pre").textContent);
          document.body.innerHTML = svg;
        } catch {
          document.getElementById("status").textContent = "Diagram unavailable. Check the syntax or connection.";
        }
      })();
    </script>`;
  return `<iframe sandbox="allow-scripts" referrerpolicy="no-referrer" title="Mermaid diagram" loading="lazy" srcdoc="${esc(documentText)}"></iframe>`;
}

function envRoomExpand(frame) {
  const viewer = document.createElement("dialog");
  viewer.className = "room-viewer";
  viewer.setAttribute("aria-label", "Diagram viewer");
  viewer.innerHTML = `<div class="room-tools">
    <button aria-label="Zoom out" data-zoom="-25">−</button><output>100%</output>
    <button aria-label="Zoom in" data-zoom="25">+</button><button class="primary">Close</button>
    </div><div class="room-canvas"></div>`;
  const canvas = viewer.querySelector(".room-canvas");
  const image = frame.cloneNode();
  canvas.append(image);
  let zoom = 100;
  viewer.querySelectorAll("[data-zoom]").forEach(button => button.onclick = () => {
    zoom = Math.max(50, Math.min(400, zoom + Number(button.dataset.zoom)));
    image.style.width = image.style.height = zoom + "%";
    viewer.querySelector("output").textContent = zoom + "%";
  });
  viewer.querySelector(".primary").onclick = () => viewer.close();
  viewer.onclose = () => viewer.remove();
  frame.closest(".env-room").append(viewer);
  viewer.showModal();
}

function envRoomContent(text) {
  const inline = value => esc(value).replace(/`([^`\n]+)`|\*\*([^*\n]+)\*\*/g,
    (_, code, bold) => code ? `<code>${code}</code>` : `<strong>${bold}</strong>`);
  const blocks = /^```([^\n]*)\n([\s\S]*?)^```[ \t]*$/gm;
  let html = "", last = 0;
  for (const match of text.matchAll(blocks)) {
    html += inline(text.slice(last, match.index));
    const lang = match[1].trim().toLowerCase();
    const source = match[2].replace(/\n$/, "");
    const frame = lang === "mermaid" ? envRoomDiagram(source) : "";
    const code = lang === "diff" ? source.split("\n").map(line =>
      `<span class="${line.startsWith("+") ? "added" : line.startsWith("-") ? "removed" : ""}">${esc(line)}</span>`).join("\n") : esc(source);
    html += `<div class="room-block"><div class="room-tools"><b>${esc(lang || "code")}</b>
      ${frame ? '<button type="button" data-source>Source</button><button type="button" data-expand>Expand</button>' : ""}
      <button type="button" data-copy>Copy code</button></div>${frame}<pre ${frame ? "hidden" : ""}><code>${code}</code></pre></div>`;
    last = match.index + match[0].length;
  }
  return html + inline(text.slice(last));
}

function envRoomLog(log, chat, sel, team, board, me) {
  const who = m => m === me.member ? "You" : team.names?.[m] || m;
  const follow = log.dataset.roomKey !== sel || log.scrollHeight - log.scrollTop - log.clientHeight < 48;
  log.dataset.roomKey = sel;
  // Keep unchanged diagrams, expanded source and scroll position across polls.
  const visible = new Map(chat.map(m => [m.id, m]));
  for (const row of [...log.children]) {
    const latest = visible.get(row.message?.id);
    if (!latest || latest.n !== row.message?.n || latest.text !== row.message?.text) row.remove();
  }
  if (!chat.length) {
    log.innerHTML = `<div class="room-empty"><b>${sel === "team" ? "Start a conversation" : "Message " + esc(who(sel))}</b>
      <span>Ask a question, sketch a diagram or share a code change.</span></div>`;
    return;
  }
  chat.forEach((m, index) => {
    const existing = log.children[index];
    if (existing && existing.message.id === m.id) {
      existing.querySelector("time").textContent = ago(m.at);
      return;
    }
    const row = document.createElement("div");
    row.message = m;
    const mine = m.by === me.member;
    const instructs = mine && board.kinds?.[m.to] === "agent" &&
      (board.agents?.[m.to]?.sponsor === me.uid || team.roles[me.member]?.includes("lead"));
    row.className = "env-room-msg" + (mine ? " mine" : "");
    row.innerHTML = `<div class="room-meta muted small"><b>${esc(who(m.by))}${sel === "team" || m.to === me.member || mine ? "" : " → " + esc(who(m.to))}</b>
      ${mine && m.to === "team" ? '<span class="badge">to everyone</span>' : instructs ? '<span class="badge good">instruction</span>' : ""}
      ${m.by_kind === "agent" ? '<span class="badge">agent</span>' : ""}
      <time>${esc(ago(m.at))}</time>${m.edited ? " · edited" : ""}
      ${mine && !m.hosted_run_id ? '<button type="button" data-edit>Edit</button>' : '<button type="button" data-reuse>Edit copy</button>'}</div>
      <div class="env-room-bubble">${envRoomContent(m.text)}</div>`;
    log.insertBefore(row, log.children[index] || null);
  });
  if (follow) log.scrollTop = log.scrollHeight;
}

function envRoomComposer(box, session, redraw) {
  const form = box.querySelector("#env-room-form");
  const input = form.elements.text;
  const submit = form.querySelector("[type=submit]");
  const preview = form.querySelector(".room-preview");
  const toggle = form.querySelector("[data-preview]");
  const editing = form.querySelector(".room-editing");
  const out = box.querySelector("#env-room-out");
  const drafts = new Map();
  let current;
  const update = () => {
    const size = Array.from(input.value).length;
    const empty = !input.value.trim();
    const busy = current.pending;
    box.querySelector("#agent-drafts").hidden = Boolean(input.value || current.edit);
    editing.hidden = !current.edit;
    submit.textContent = busy ? "Sending…" : current.edit ? "Save edit" : "Send";
    submit.disabled = busy || empty || size > 4000 || input.value.trim() === current.edit?.text;
    input.readOnly = busy;
    form.querySelectorAll("[data-insert]").forEach(button => button.disabled = busy || input.hidden);
    form.querySelector("[data-cancel]").disabled = busy;
    toggle.disabled = empty || size > 4000;
    toggle.textContent = input.hidden ? "Write" : "Preview";
    form.querySelector("output").textContent = size > 3400 ? size + " / 4000" : "";
    out.textContent = current.error || (size > 4000 ? "Shorten the message to 4,000 characters." : "");
    if (!input.hidden) {
      input.style.height = "auto";
      input.style.height = Math.min(176, input.scrollHeight + 2) + "px";
    }
  };
  function write() {
    preview.hidden = true;
    preview.replaceChildren();
    input.hidden = false;
    input.value = current.value;
    update();
  }
  input.oninput = () => {
    current.value = input.value;
    current.error = "";
    update();
  };
  input.onkeydown = event => {
    if (event.key === "Escape" && current.edit && !current.pending) form.querySelector("[data-cancel]").click();
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      if (!submit.disabled) form.requestSubmit();
    }
  };
  toggle.onclick = () => {
    if (input.hidden) { write(); input.focus(); return; }
    preview.innerHTML = envRoomContent(input.value);
    input.hidden = true;
    preview.hidden = false;
    update();
  };
  form.querySelector("[data-cancel]").onclick = () => {
    current.edit = null;
    current.value = current.saved;
    current.error = "";
    write();
    input.focus();
  };
  const samples = {diagram: "flowchart LR\n  Input --> Process --> Output", code: "Your code here", diff: "-old line\n+new line"};
  box.querySelector(".env-room-right").addEventListener("click", async event => {
    const button = event.target.closest("button");
    if (!button) return;
    const block = button.closest(".room-block");
    if (block) {
      const frame = block.querySelector("iframe");
      const pre = block.querySelector("pre");
      if (button.hasAttribute("data-copy")) {
        try { await navigator.clipboard.writeText(pre.textContent); button.textContent = "Copied"; }
        catch { button.textContent = "Copy failed"; }
        setTimeout(() => { button.textContent = "Copy code"; }, 1800);
      } else if (button.hasAttribute("data-source")) {
        pre.hidden = !pre.hidden;
        frame.hidden = !pre.hidden;
        button.textContent = pre.hidden ? "Source" : "Diagram";
        block.querySelector("[data-expand]").hidden = !pre.hidden;
      } else if (button.hasAttribute("data-expand")) {
        envRoomExpand(frame);
      }
      return;
    }
    if (current.pending) return;
    const message = button.closest(".env-room-msg")?.message;
    if (message && button.hasAttribute("data-edit")) {
      if (current.edit) { out.textContent = "Save or cancel the current edit first."; return; }
      current.saved = input.value;
      current.edit = message;
      current.value = message.text;
      current.error = "";
      write();
      input.focus();
    } else if (message && button.hasAttribute("data-reuse")) {
      if (current.edit) { out.textContent = "Save or cancel the current edit first."; return; }
      current.value = (input.value ? input.value + "\n\n" : "") + message.text;
      write();
      input.focus();
    } else if (button.dataset.insert) {
      const kind = button.dataset.insert;
      const lang = kind === "diagram" ? "mermaid" : kind === "code" ? "" : kind;
      const start = input.selectionStart, end = input.selectionEnd;
      const sample = input.value.slice(start, end) || samples[kind];
      const prefix = (start && input.value[start - 1] !== "\n" ? "\n" : "") + "```" + lang + "\n";
      input.setRangeText(prefix + sample + "\n```\n", start, end);
      input.setSelectionRange(start + prefix.length, start + prefix.length + sample.length);
      input.oninput();
      input.focus();
    }
  });
  form.onsubmit = async event => {
    event.preventDefault();
    if (submit.disabled) return;
    const draft = current, {edit, value: text} = draft;
    const to = input.dataset.recipient;
    draft.pending = true;
    draft.error = "";
    update();
    try {
      const url = "/api/env/sessions/" + encodeURIComponent(session.session_id) + "/team/messages";
      await api(edit ? url + "/" + encodeURIComponent(edit.id) : url, {
        method: edit ? "PATCH" : "POST", body: JSON.stringify(edit ? {n: edit.n, text} : {to, text})
      });
      draft.value = edit ? draft.saved : "";
      draft.edit = null;
      if (draft === current) {
        write();
        const log = box.querySelector("#env-room-chat");
        log.scrollTop = log.scrollHeight;
        input.focus();
      }
      box.sentAt = Date.now();
      redraw();
    } catch (error) {
      draft.error = error.message;
    } finally {
      draft.pending = false;
      if (draft === current) update();
    }
  };
  return sel => {
    if (input.dataset.recipient === sel) { update(); return; }
    input.dataset.recipient = sel;
    if (!drafts.has(sel)) drafts.set(sel, {value: ""});
    current = drafts.get(sel);
    write();
  };
}

function envRoomChat(board, team, me, session) {
  const who = (m) => (m === me.member ? "You" : (team.names || {})[m] || m);
  const kinds = board.kinds || {};
  const sel = envRoomSel[session.session_id] || "team";
  const others = Object.keys(team.roles || {}).filter((m) => m !== me.member);
  const tabs = [["team", "Team"], ...others.map((m) => [m, who(m)])].map(([key, label]) =>
    `<button data-room="${esc(key)}" aria-pressed="${sel === key}" class="${sel === key ? "active" : ""}">${esc(label)}${kinds[key] === "agent" ? ` <span class="badge">agent</span>` : ""}</button>`).join("");
  const chat = (board.chat || []).filter((m) => (sel === "team" ? m.to === "team" : m.to !== "team" && (m.by === sel || m.to === sel)));
  const directs = board.agents?.[sel]?.sponsor === me.uid || team.roles[me.member]?.includes("lead");
  const about = sel === "team"
    ? "Everyone can read this. " + (team.roles[me.member]?.includes("lead") ? "All agents follow your instructions." : "Only your agents follow your instructions.")
    : kinds[sel] === "agent"
      ? (directs ? `${who(sel)} reads your instructions at its next step.` : "Only the agent’s sponsor or lead can give it instructions.")
      : `Direct messages with ${who(sel)}.`;
  return { tabs, about, chat };
}

// A single column keeps long module names readable in the resizable chat sidebar.
// Draw explicit prerequisites separately from the paths into the shared main branch.
function envTaskGraph(cards, team, selected) {
  const ordered = [], index = new Map();
  while (ordered.length < cards.length) {
    const ready = cards.filter(c => !index.has(c.id) && (c.depends_on || []).every(id => index.has(id)));
    if (!ready.length) break;
    for (const card of ready) {
      index.set(card.id, ordered.length);
      ordered.push(card);
    }
  }
  const unresolved = cards.filter(c => !index.has(c.id));
  const rows = [...ordered, ...unresolved];
  const y = i => i * 64 + 28;
  const lines = [];
  const link = (from, to, main, active) => {
    const x = main ? 4 : 12 + (from % 3) * 5;
    lines.push(`<path class="${main ? "integration" : "dependency"} ${active ? "current" : ""}"
      d="M32 ${y(from)} H${x} V${y(to)} H31 m-4 -4 l4 4 -4 4"/>`);
  };
  const nodes = rows.map((card, i) => {
    const deps = card.depends_on || [];
    const active = selected === card;
    const blocked = deps.some(id => ordered[index.get(id)]?.state !== "done");
    if (index.has(card.id)) {
      for (const id of deps) link(index.get(id), i, false, active || selected?.id === id);
      if (card.part) link(i, rows.length, true, active);
    }
    const status = !index.has(card.id) ? "Unresolved" : blocked && card.state === "open" ? "Blocked" :
      ({open:"Ready", claimed:"In progress", review:"Review", done:"Done"})[card.state] || card.state;
    const owner = card.owner ? team.names?.[card.owner] || card.owner : "Unassigned";
    return `<button type="button" data-room-card="${esc(card.id)}" aria-pressed="${active}" title="${esc(card.title)}">
      <span class="env-room-name">${esc(card.title)}</span>
      <span class="env-room-sub"><span class="env-room-dot ${card.state === "done" ? "good" : card.owner ? "person" : "idle"}"></span>${esc(status)} · ${esc(owner)}</span></button>`;
  }).join("");
  const needs = selected?.depends_on || [];
  const checks = Object.entries(team.main?.components || {}).filter(([k]) => k.startsWith("part_"));
  const preview = checks.length ? `${checks.filter(([,v]) => v === 1).length}/${checks.length} parts passed` : "No checks yet";
  return `<div class="room-tasks">
    <svg width="32" height="${y(rows.length)+8}" aria-hidden="true">${lines.join("")}</svg>${nodes}
    <button type="button" data-room="team"><span class="env-room-name">Team main · rev ${Number(team.main?.rev || 0)}</span>
      <span class="env-room-sub">Preview · ${preview}</span></button></div>
    ${unresolved.length ? '<p role="alert">Check for missing or circular dependencies.</p>' : ""}
    <div class="room-task-note small">${selected ? `<b>${esc(selected.title)}</b>
      ${needs.length ? `<div>Needs ${esc(needs.map(id => cards.find(c => c.id === id)?.title || id).join(", "))}</div>` : ""}
      <div>${esc(selected.goal || selected.done_when || selected.id)}</div>
      ${!selected.owner && selected.state === "open" && selected.kind === "exact" && needs.every(id => ordered[index.get(id)]?.state === "done")
        ? "Choose an agent in chat to draft a delegation." : ""}` : "Select a task to see its requirements and open its owner’s chat."}
      <div class="muted">Solid lines show dependencies. Dashed lines lead to main.</div></div>`;
}

function envRoom(box, board, team, me, session, redraw) {
  if (!box.querySelector("#env-room-chat")) {
    box.innerHTML = `<section class="env-room">
      <div class="env-room-left" id="env-room-left">
        <h3>Who is doing what</h3>
        <button type="button" class="env-room-toggle" aria-expanded="false" aria-controls="env-room-graph">Team graph</button>
        <div id="env-room-mode" class="small"></div><div id="env-room-graph"></div>
      </div>
      <div class="env-room-split" role="separator" tabindex="0" aria-orientation="vertical" aria-label="Resize team graph"
        aria-controls="env-room-left" aria-valuemin="20" aria-valuemax="60" aria-valuenow="30"
        title="Drag or use arrow keys to resize. Double-click to reset."></div>
      <div class="env-room-right">
        <div class="room-heading"><h3>Team chat</h3><div class="tabs env-room-tabs" id="env-room-tabs"></div></div>
        <p class="muted small" id="env-room-about"></p>
        <div id="env-room-chat" class="env-room-chat" role="log" aria-label="Conversation"></div>
        <div id="agent-drafts"></div>
        <form id="env-room-form" class="env-room-form">
          <div class="room-editing small" hidden>Editing a message · Agents may have acted on the original.
            <button type="button" data-cancel>Cancel</button></div>
          <label class="visually-hidden" for="env-room-text">Message</label>
          <textarea id="env-room-text" name="text" rows="2" aria-describedby="room-help"></textarea>
          <div class="room-preview env-room-bubble" hidden></div>
          <div class="room-tools">
            <button type="button" data-insert="diagram" title="Insert a Mermaid flowchart"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5.5 1h5v4h-5zM1 11h5v4H1zM10 11h5v4h-5zM8 5v3M3.5 11V8h9v3"/></svg>Diagram</button>
            <button type="button" data-insert="code" title="Insert a code block">Code</button>
            <button type="button" data-insert="diff" title="Show added and removed lines">Diff</button>
            <button type="button" data-preview>Preview</button>
            <output class="small muted"></output>
            <button type="submit" class="primary">Send</button>
          </div>
        </form>
        <div id="env-room-out" role="alert" class="small error-text"></div>
        <div id="room-help" class="small muted">Enter to send · Shift + Enter for a new line</div>
      </div></section>`;
    envRoomSplit(box.querySelector(".env-room"));
    box.selectChat = envRoomComposer(box, session, redraw);
  }
  const cards = board.cards || [];
  const tasks = !!(box.showTasks && cards.length);
  const selected = tasks ? cards.find(c => c.id === box.taskId) : null;
  const graph = tasks ? envTaskGraph(cards, team, selected) : envRoomGraph(board, team, me, session);
  const { tabs, about, chat } = envRoomChat(board, team, me, session);
  const set = (id, html) => { const el = box.querySelector(id); if (el.dataset.html !== html) { el.dataset.html = html; el.innerHTML = html; return true; } return false; };
  const lead = (team.roles[me.member] || []).includes("lead");
  const agentsHere = Object.values(board.kinds || {}).includes("agent");
  set("#env-room-mode", (!agentsHere ? "" : lead
    ? `<label><input type="checkbox" id="env-room-directed" ${team.directed ? "checked" : ""}> Agents wait for my instructions</label>
       <span class="muted">${team.directed ? "They take no card on their own: tell them in the chat what to do." : "They take open cards and work on their own; the chat still reaches them."}</span>`
    : `<span class="muted">${team.directed ? "Agents wait for instructions from their owner or the lead." : "Agents take open cards on their own."}</span>`)
    + (agentsHere && typeof modeLine === "function" ? modeLine(team, lead) : ""));
  if (typeof modeWire === "function") modeWire(box, session.session_id, redraw);
  const toggle = box.querySelector("#env-room-directed");
  if (toggle) toggle.onchange = async () => {
    try {
      await api(`/api/env/sessions/${encodeURIComponent(session.session_id)}/team/directed`, { method: "POST", body: JSON.stringify({ on: toggle.checked }) });
      redraw();
    } catch (error) {
      box.querySelector("#env-room-out").innerHTML = `<span class="error-text">${esc(error.message)}</span>`;
    }
  };
  const views = cards.length ? `<div class="tabs room-views">
    <button type="button" data-view="people" aria-pressed="${!tasks}">People</button>
    <button type="button" data-view="tasks" aria-pressed="${tasks}">Tasks · ${cards.filter(c => c.state === "done").length}/${cards.length}</button></div>` : "";
  set("#env-room-graph", views + graph);
  box.querySelectorAll(".room-views button").forEach(button => button.onclick = () => {
    box.showTasks = button.dataset.view === "tasks";
    envRoom(box, board, team, me, session, redraw);
    box.querySelector('.room-views [aria-pressed="true"]').focus({preventScroll:true});
  });
  box.querySelectorAll("[data-room-card]").forEach(button => button.onclick = () => {
    box.taskId = button.dataset.roomCard;
    const owner = cards.find(c => c.id === box.taskId)?.owner;
    if (owner) envRoomSel[session.session_id] = owner === me.member ? "team" : owner;
    envRoom(box, board, team, me, session, redraw);
    box.querySelector('[data-room-card][aria-pressed="true"]').focus({preventScroll:true});
  });
  set("#env-room-tabs", tabs);
  set("#env-room-about", esc(about));
  const sel = envRoomSel[session.session_id] || "team";
  envRoomLog(box.querySelector("#env-room-chat"), chat, sel, team, board, me);
  // Draft only in a direct chat. Never send or assign work on a suggestion click.
  const canDirect = board.kinds?.[sel] === "agent" && (lead || board.agents?.[sel]?.sponsor === me.uid);
  const available = (selected ? [selected] : cards).find(card => card.state === "open" && card.kind === "exact" &&
    (card.depends_on || []).every(id => cards.find(other => other.id === id)?.state === "done"));
  const busy = cards.some(card => card.owner === sel && ["claimed", "review"].includes(card.state));
  const drafts = canDirect ? [
    ...(!busy && available ? [["Delegate a card", `Take card ${available.id} (${available.title}). Reproduce the issue, make the smallest fix, then request review with the tests you ran.`]] : []),
    ["Draw a diagram", "Show how the relevant components interact in a fenced mermaid flowchart. Explain the key dependency."],
    ["Suggest edits", "Show the smallest proposed change in a fenced diff block. Explain how to test it and wait for my review before editing files."],
    ["Clarify task", "What does this task ask us to change, and how can we check it?"],
    ["Give a hint", "Give me one hint about the next step without revealing the solution."],
    ["Explain code", "Walk me through the relevant code and the edge case it misses."],
    ["Ask for evidence", (selected ? `For ${selected.title}, show` : "Show") + " the failing case before the change and the passing result after it. Which edge cases are still untested?"],
    ["Request a plan", "Before editing, send me your plan, the files you expect to touch and any decisions you need from me."],
  ] : [];
  set("#agent-drafts", drafts.map(([label], i) => `<button class="small-button" data-draft="${i}">${label}</button>`).join(""));
  const input = box.querySelector("#env-room-text");
  box.selectChat(sel);
  const suggestions = box.querySelector("#agent-drafts");
  suggestions.querySelectorAll("button").forEach(button => button.onclick = () => {
    if (input.value) return;
    input.value = drafts[button.dataset.draft][1];
    input.oninput();
    input.focus();
  });
  input.placeholder = sel === "team" ? "Message the team…" : `Message ${(team.names || {})[sel] || sel}…`;
  box.querySelectorAll("[data-room]").forEach((button) => { button.onclick = () => { envRoomSel[session.session_id] = button.dataset.room; envRoom(box, board, team, me, session, redraw); box.querySelector("#env-room-text").focus(); }; });
}

// The dialog belongs to the team session, outside the panels replaced by each poll.
// All entry points use the same diff and the server's existing reviewer permissions.
function envReviewWire(box, session, team, me, lanes, refresh) {
  const find = id => (team.merges || []).find(m => m.merge_id === id);
  const canReview = m => m?.state === "awaiting_review" && me.roles?.includes("reviewer") && m.author !== me.member &&
    (!m.review_by || m.review_by === me.member);
  const room = box.querySelector(".room-heading");
  if (room) {
    const next = team.merges?.find(canReview);
    let jump = room.querySelector("[data-diff]");
    if (!next) jump?.remove();
    else {
      if (!jump) {
        jump = document.createElement("button");
        jump.className = "small-button primary";
        room.append(jump);
      }
      jump.dataset.diff = next.merge_id;
      jump.textContent = "Review patch #" + next.seq;
    }
  }
  const open = box.querySelector(".patch-review");
  if (open) {
    const latest = find(open.dataset.merge);
    open.syncReview(latest, canReview(latest), lanes?.[open.dataset.merge]);
  }
  for (const button of box.querySelectorAll("[data-diff]")) {
    button.setAttribute("aria-haspopup", "dialog");
    button.onclick = () => {
      const merge = find(button.dataset.diff);
      if (!merge || box.querySelector(".patch-review")) return;
      envReviewPatch(box, session.session_id, merge, team,
        canReview(merge), lanes?.[merge.merge_id], refresh);
    };
  }
}

function envReviewChecks(team, merge) {
  // Only display checks named in the task. A proposed merge can fix one part
  // while the rest of the team's implementation still has failing checks.
  if (merge.reward == null) return "";
  const parts = (team.parts || []).map(part => ["part_" + part.id, part.title || part.id]);
  if (team.system) parts.push(["system", team.system.title || "System"]);
  const checks = parts.map(([key, title]) => {
    const score = merge.components?.[key];
    const result = score == null ? "Unreported" : score === 1 ? "Passed" : score === 0 ? "Failed" : "Partial";
    return `<span class="badge ${score === 1 ? "good" : score === 0 ? "bad" : ""}">${esc(title)} · ${result}</span>`;
  });
  return `<div class="patch-checks small"><b>Board checks</b> ${checks.join("") || "Score " + esc(merge.reward)}</div>`;
}

function envReviewPatch(box, sid, merge, team, reviewer, lane, refresh) {
  const author = team.names?.[merge.author] || merge.author;
  const path = `/api/env/sessions/${encodeURIComponent(sid)}/team/merges/${encodeURIComponent(merge.merge_id)}`;
  const dialog = document.createElement("dialog");
  dialog.className = "patch-review";
  dialog.dataset.merge = merge.merge_id;
  dialog.setAttribute("aria-labelledby", "patch-title");
  dialog.innerHTML = `<header><div><h2 id="patch-title">Patch #${esc(merge.seq)} · ${esc(author)}</h2>
    <span class="small muted" data-summary>Loading changes…</span></div>
    <button type="button" data-close aria-label="Close patch" autofocus>Close</button></header>
    <div class="patch-body">
      ${merge.message ? `<p>${esc(merge.message)}</p>` : ""}
      ${envReviewChecks(team, merge)}
      ${Object.keys(merge.report || {}).length ? '<b class="small">Author’s report</b>' : ""}
      ${envMergeReport(merge, lane)}
      ${merge.review?.comment ? `<p><b>Feedback</b> ${esc(merge.review.comment)}</p>` : ""}
      <div data-files></div>
    </div>
    <footer>
      <div data-status role="status" class="small"></div>
      <div data-error role="alert" class="error-text small"></div>
      <div data-controls ${reviewer ? "" : "hidden"}>
        <label>Feedback for ${esc(author)} <span data-count class="small muted" aria-hidden="true"></span>
          <textarea rows="2" maxlength="500" placeholder="What should change, and how can the author check it?"></textarea>
        </label>
        <div class="small muted">Enter feedback to request a new version and reject this one. Approval merges into team main only.</div>
        <div class="patch-actions">
          <button type="button" data-action="reject">Reject</button>
          <button type="button" data-action="request">Request changes</button>
          <button type="button" data-action="approve">Approve</button>
        </div>
      </div>
    </footer>`;
  const el = selector => dialog.querySelector(selector);
  const input = el("textarea"), status = el("[data-status]"), error = el("[data-error]");
  const actions = el(".patch-actions");
  let loading = true, busy = false, finished = false;
  const controls = () => {
    const blocked = loading || busy || finished;
    input.readOnly = busy || finished;
    el("[data-close]").disabled = busy;
    el("[data-count]").textContent = input.value.length + " / 500";
    const feedback = Boolean(input.value.trim());
    const approve = el('[data-action="approve"]'), request = el('[data-action="request"]');
    approve.disabled = blocked || !lane || Boolean(lane.why_not) || feedback;
    request.disabled = blocked || !feedback;
    approve.classList.toggle("primary", !feedback);
    request.classList.toggle("primary", feedback);
    el('[data-action="reject"]').disabled = blocked || feedback;
  };
  const finish = message => {
    finished = true;
    status.textContent = message;
    actions.hidden = true;
    el("[data-controls]").hidden = !input.value;
    controls();
  };
  dialog.syncReview = (latest, allowed, policy) => {
    if (finished || busy) return;
    if (!latest || latest.state !== merge.state || latest.base_rev !== merge.base_rev || (reviewer && !allowed)) {
      finish("This review changed. Close the patch and reopen it to see the latest version.");
      return;
    }
    lane = policy;
    status.textContent = reviewer ? (!policy ? "Waiting for review permissions…" : policy.why_not || "")
      : "Status · " + latest.state.replaceAll("_", " ");
    controls();
  };
  input.oninput = controls;
  dialog.oncancel = event => { if (busy) event.preventDefault(); };
  el("[data-close]").onclick = () => dialog.close();
  dialog.onclose = () => dialog.remove();
  actions.onclick = async event => {
    const button = event.target.closest("[data-action]");
    if (!reviewer || !button || button.disabled || busy || finished) return;
    const approve = button.dataset.action === "approve";
    const comment = input.value.trim();
    busy = true;
    error.textContent = "";
    status.textContent = "Saving review…";
    controls();
    try {
      const result = await api(path + "/review", {method:"POST", body:JSON.stringify({approve, comment, base_rev:merge.base_rev})});
      const outcome = result.merge.state;
      input.value = "";
      finish(approve ? (outcome === "merged" ? "Approved and merged into team main." :
        merge.review_by ? "Main changed. Review this patch again after the new checks." : "Approved. The board is checking the patch again.")
        : comment ? "Changes requested. Feedback sent to the author’s inbox." : "Patch rejected. Team main is unchanged.");
    } catch (e) {
      status.textContent = "";
      error.textContent = e.message;
      if ([403,404,409].includes(e.status)) finish("Review unavailable. Close this patch to check the latest state.");
    } finally {
      busy = false;
      controls();
      if (dialog.isConnected) refresh();
    }
  };
  box.append(dialog);
  dialog.syncReview(merge, reviewer, lane);
  dialog.showModal();
  const load = async () => {
    error.textContent = "";
    el("[data-files]").replaceChildren();
    try {
      const diff = await api(path + "/diff");
      if (!dialog.isConnected) return;
      if (diff.merge_id !== merge.merge_id || (reviewer && diff.against_rev !== merge.base_rev)) {
        el("[data-summary]").textContent = "Review out of date";
        finish("This patch has changed. Reopen it to review the latest version.");
        return;
      }
      const count = diff.files.length;
      el("[data-summary]").textContent = `Against main rev ${diff.against_rev} · ${count} file${count === 1 ? "" : "s"}`;
      el("[data-files]").innerHTML = diff.files.map(file => {
        const lines = file.diff?.split("\n").map((line, i) => {
          const kind = i < 2 ? "meta" : line[0] === "+" ? "add" : line[0] === "-" ? "del" : line.startsWith("@@") ? "hunk" : "";
          return `<span class="${kind}">${esc(line)}</span>`;
        });
        return `<details open><summary><code>${esc(file.path)}</code> <span class="small muted">${esc(file.status)}</span></summary>
          ${file.note ? `<p class="small">${esc(file.note)}</p>` : ""}
          ${lines ? `<pre class="env-diff-text" tabindex="0">${lines.join("\n")}</pre>` : file.note ? "" : "<p>No text changes.</p>"}</details>`;
      }).join("");
      loading = false;
      controls();
    } catch (e) {
      el("[data-summary]").textContent = "Changes unavailable";
      error.textContent = e.message;
      const retry = document.createElement("button");
      retry.textContent = "Retry loading changes";
      retry.onclick = load;
      el("[data-files]").append(retry);
    }
  };
  load();
}

async function envTeamWire(session, rerender) {
  const box = document.getElementById("env-team");
  if (!box) return;
  const id = encodeURIComponent(session.session_id);
  // Both at once, then every box in its final place: the page does not grow and jump in steps while it loads.
  const path = `/api/env/sessions/${id}/team`;
  const hosted = state.me?.hosted_agents && session.where === "remote";
  const data = await api(path + "?panel=true" + (hosted ? "&hosted=true" : ""));
  const board = data.panel ?? await api(path+"/board").catch(() => null);
  if (!box.isConnected) return false;
  // Your own terminal lives in its own box, redrawn only when it changes (a redraw would reconnect it).
  if (!box.querySelector("#env-team-body")) {
    box.innerHTML = `<div id="env-room-box"></div><div id="env-ws-box"></div><div id="env-guide-box"></div><div id="env-board-body"></div><div id="env-team-body"></div>`;
  }
  const wsBox = box.querySelector("#env-ws-box");
  const ws = data.me.workspace || {};
  const sign = session.where === "remote" ? JSON.stringify([ws.state, ws.terminal_url, ws.ide_url, ws.state === "ready" ? "" : [ws.error, data.team.main?.rev]]) : "";
  if (wsBox.dataset.sign !== sign) {
    wsBox.dataset.sign = sign;
    wsBox.innerHTML = session.where === "remote" ? envMyWorkspace(data.team, data.me) : "";
  }
  if (!board) box.closest("#env-work")?.querySelectorAll(".env-terminal").forEach(frame => frame.chat?.([], null));
  if (typeof workspaceChecks === "function") workspaceChecks(wsBox,session);
  const bar = wsBox.querySelector("#env-ws-bar");
  const barSign = JSON.stringify([ws.saving, ws.error, data.team.main?.rev, ws.rev, ws.syncing, ws.sync_note]);
  if (bar && bar.dataset.sign !== barSign) {
    bar.dataset.sign = barSign;
    bar.innerHTML = envMyWorkspaceBar(data.team, data.me);
  }
  const hostedBusy = board && await hostedTeam(box, session, board.board, data.team,
    { ...data.me, uid: board.me.uid }, () => envTeamPoll(session, rerender, 0), data.hosted);
  if (!box.isConnected) return false;
  if (board) envRoom(box.querySelector("#env-room-box"), board.board, data.team, { ...data.me, kind: board.me.kind, uid: board.me.uid }, session, () => envTeamPoll(session, rerender, 0));
  const boardBox = box.querySelector("#env-board-body");
  const guideBox = box.querySelector("#env-guide-box");
  if (board && guideBox) {
    const me = { ...data.me, kind: board.me.kind, uid: board.me.uid };
    envGuideDraw(guideBox, board.board, data.team, me, session);
  }
  // Don't redraw the board under someone who is typing an answer, an ask or a note.
  const boardHtml = board ? envBoardPanel(board.board, data.team, { ...data.me, kind: board.me.kind, uid: board.me.uid }) : "";
  if (board && boardBox.dataset.html !== boardHtml
      && !(boardBox.contains(document.activeElement) && ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName))) {
    boardBox.dataset.html = boardHtml;
    boardBox.innerHTML = boardHtml;
  }
  if (board && ["ready", "running"].includes(session.state)) envNeedsYou(session, board.board, data.team);
  if (board) envNavCount((board.board.todo || []).filter((item) => !["card", "open_card"].includes(item.kind)));
  const teamBody = box.querySelector("#env-team-body");
  // Not under someone typing (a note, the spend next to Submit main): a redraw would drop what they type.
  const teamHtml = envTeamPanel(data.team, data.me, session.where, board?.board.lanes || {}, session.session_id);
  if (teamBody.dataset.html !== teamHtml && !(teamBody.contains(document.activeElement) && ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName))) {
    teamBody.dataset.html = teamHtml;
    teamBody.innerHTML = teamHtml;
  }
  const out = document.getElementById("env-team-out");
  const refresh = () => envTeamPoll(session, rerender, 0);
  const act = async (promise, whole = false) => {
    try {
      await promise;
      await (whole ? rerender() : refresh());
    } catch (error) {
      for (const where of [out, document.getElementById("env-board-out")]) if (where) where.innerHTML = `<span class="error-text">${esc(error.message)}</span>`;
    }
  };
  envBoardWire(boardBox, id, act);
  envOnce(document.getElementById("env-team-assign"), "submit", (event) => {
    event.preventDefault();
    act(api(`/api/env/sessions/${id}/team/assign`, { method: "POST", body: JSON.stringify({ part: event.target.part.value, member: event.target.member.value }) }));
  });
  envOnce(document.getElementById("env-team-note"), "submit", (event) => {
    event.preventDefault();
    act(api(`/api/env/sessions/${id}/team/notes`, { method: "POST", body: JSON.stringify({ text: event.target.text.value }) }));
  });
  envReviewWire(box, session, data.team, data.me, board?.board.lanes, refresh);
  // onclick, not addEventListener: this box is redrawn only when it changes, and every poll runs this wiring
  // again (piled-up listeners sent one start per poll from a single click).
  const wsStart = document.getElementById("env-ws-start");
  if (wsStart) wsStart.onclick = (event) => {
    event.target.disabled = true;
    act(api(`/api/env/sessions/${id}/team/workspace`, { method: "POST", body: "{}" }));
  };
  const wsOn = (sel, fn) => { const el = document.getElementById(sel); if (el) el.onclick = fn; };
  wsOn("env-ws-save", (event) => {
    event.target.disabled = true;
    act(api(`/api/env/sessions/${id}/team/workspace/save`, { method: "POST", body: JSON.stringify({ part: document.getElementById("env-ws-part").value }) }));
  });
  wsOn("env-ws-sync", (event) => {
    event.target.disabled = true;
    act(api(`/api/env/sessions/${id}/team/workspace/sync`, { method: "POST", body: "{}" }));
  });
  wsOn("env-ws-stop", () => act(api(`/api/env/sessions/${id}/team/workspace/stop`, { method: "POST", body: "{}" })));
  box.querySelectorAll("[data-force]").forEach((button) => envOnce(button, "click", () => act(api(
    `/api/env/sessions/${id}/team/merges/${encodeURIComponent(button.dataset.force)}/force`, { method: "POST", body: "{}" }))));
  const costBox = document.getElementById("env-team-cost");
  if (costBox) costBox.oninput = () => { envTeamCost[session.session_id] = costBox.value; };
  envOnce(document.getElementById("env-team-submit"), "click", (event) => {
    event.target.disabled = true;
    const cost = String(envTeamCost[session.session_id] ?? "").trim();
    act(api(`/api/env/sessions/${id}/team/submit`, { method: "POST", body: "{}",
      headers: { "Idempotency-Key": `team-main-${data.team.main.rev}`, ...(cost ? { "X-Agent-Cost-Usd": cost } : {}) } }), true);
  });
  envOnce(document.getElementById("env-team-merge"), "submit", async (event) => {
    event.preventDefault();
    const file = event.target.work.files[0];
    if (!file) return;
    const buffer = await file.arrayBuffer();
    out.textContent = "Uploading…";
    act(fetch(`/api/env/sessions/${id}/team/merges`, {
      method: "POST", body: buffer, credentials: "same-origin",
      headers: { "Content-Type": "application/x-tar", "X-Gymhub": "1", "Idempotency-Key": `${await envSha256(buffer)}@${event.target.from_rev.value}`,
        "X-Part": event.target.part.value, "X-From-Rev": event.target.from_rev.value },
    }).then(async (response) => {
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error((body.detail && (body.detail.message || body.detail)) || `${response.status} ${response.statusText}`);
    }));
  });
  // Also check for replies every 4 s for the first minute after sending.
  const chatting = !document.hidden && Date.now() - box.querySelector("#env-room-box").sentAt < 60000;
  return chatting || hostedBusy || data.team.merges.some((merge) => ["queued", "checking"].includes(merge.state))
    || data.me.workspace?.state === "queued" || Boolean(data.me.workspace?.saving) || Boolean(data.me.workspace?.syncing);
}

// After a scored attempt: the pilot's five questions (gymhub/envtasks/feedback.py, pilot.md), once per session.
function envFeedbackForm() {
  const radios = (name, options) => options.map(([value, label]) =>
    `<label class="check"><input type="radio" name="${name}" value="${value}"> ${label}</label>`).join(" ");
  return `<details class="fold" open id="env-feedback"><summary>Two minutes: what did you think?</summary>
    <form class="admin-form" id="env-feedback-form">
      <p class="small">How realistic was it? ${radios("realistic", [[1, "1"], [2, "2"], [3, "3"], [4, "4"], [5, "5 (like real work)"]])}</p>
      <p class="small">The size for the clock: ${radios("size", [["too_short", "too short"], ["right", "about right"], ["too_long", "too long"]])}</p>
      <p class="small">Did the verdict match what you thought you had done? ${radios("verdict_matched", [["yes", "yes"], ["no", "no"]])}</p>
      <label class="wide">Did anything break (terminal, saving, submit, verdict)? <input name="broke" maxlength="1000" placeholder="optional"></label>
      <p class="small">Would you do another one next week? ${radios("again", [["yes", "yes"], ["no", "no"]])}</p>
      <p class="small">Would you pay for a new set every month? ${radios("would_pay", [["yes", "yes"], ["maybe", "maybe"], ["no", "no"]])}</p>
      <label class="wide">What would you do differently next time? <input name="learned" maxlength="1000" placeholder="Optional · a technique, mistake or decision"></label>
      <label class="wide">Anything else? <input name="comment" maxlength="1000" placeholder="what felt fake, what you'd want next"></label>
      <label class="check"><input type="checkbox" name="interview"> I'm happy to talk for 20 minutes about it (we'll email you)</label>
      <button class="primary">Send</button> <span id="env-feedback-out" class="small"></span></form></details>`;
}

function envWireFeedback(session, rerender) {
  const form = document.getElementById("env-feedback-form");
  if (!form) return;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    const body = {
      realistic: Number(data.get("realistic")) || null, size: data.get("size"), verdict_matched: data.get("verdict_matched"),
      again: data.get("again"), would_pay: data.get("would_pay"), broke: data.get("broke") || "", comment: data.get("comment") || "",
      learned: data.get("learned") || "", interview: data.get("interview") === "on",
    };
    try {
      await api(`/api/env/sessions/${encodeURIComponent(session.session_id)}/feedback`, { method: "POST", body: JSON.stringify(body) });
      document.getElementById("env-feedback").outerHTML = `<p class="small">Thanks: that goes straight into the next tasks.</p>`;
    } catch (error) {
      document.getElementById("env-feedback-out").innerHTML = `<span class="error-text">${esc(error.message)}</span>`;
    }
  });
}

// This changes only how a new attempt starts; completed practice is never promoted into a challenge.
function envAttemptPicker(task, week) {
  const choose = week && (task.modes || []).includes("practice");
  return `${choose ? `<p><label>Attempt type <select id="env-attempt-mode" aria-describedby="env-attempt-policy">
    <option value="challenge">Weekly challenge</option><option value="practice">Practice</option></select></label></p>` : ""}
    <div class="small" id="env-attempt-policy" role="status" aria-atomic="true"></div>`;
}

function envBudgetNote(budget, agents = 0) {
  if (!budget) return "";
  const seconds = agents ? Math.floor(60 * Number(budget.agent_minutes) / agents) : 0;
  const clock = seconds ? `With ${agents} ${agents === 1 ? "agent" : "agents"}, the roster budget allows up to ${Math.floor(seconds / 60)} min ${seconds % 60} sec.` : "";
  return `<p class="muted small">Per attempt · $${Number(budget.usd)} · ${Number(budget.agent_minutes)} agent-minutes · ${Number(budget.merge_checks)} merge checks.
    Each rostered agent uses one agent-minute per minute. Task and challenge deadlines can shorten the session. ${clock}
    External model charges depend on your provider. Undeclared model spend stays unknown.</p>`;
}

function envAttemptSummary(data, mode, team) {
  const practice = mode === "practice";
  const terms = practice ? null : data.attempt_policy;
  const name = team && !team.solo ? team.name : "Just me";
  const agents = team?.members.filter(m => m.kind === "agent").length || 0;
  const limit = agents ? terms?.agent_attempt_limit : terms?.attempt_limit;
  const destination = practice ? "Practice · This session does not enter the weekly leaderboard."
    : `Weekly challenge · <a href="#/challenge/${encodeURIComponent(data.week.competition_id)}">${esc(data.week.title)}</a>.
      The best eligible trusted grade counts. Over-budget results cannot rank.`;
  const different = !practice && data.weekly_task && data.weekly_task.id !== data.task.id;
  const teamRule = !practice && (data.weekly_task?.team ?? data.task.team?.parts?.length) ? " Weekly team tasks require at least two members." : "";
  return `<p>${destination}${different ? " The challenge uses a different pinned version from the practice task shown here." : ""}</p>
    <p><b>Selected roster · ${esc(name)}</b>${limit ? ` · Submission limit per task for this entry is ${Number(limit)}.` : ""}${teamRule}
      ${terms?.agent_attempt_limit ? `Each team with agents, including a new quick team, shares a limit of ${Number(terms.agent_attempt_limit)} submissions per task.` : ""}</p>
    ${envBudgetNote(practice ? data.practice_budget : terms?.budget, agents)}
    <p class="muted small">A hosted workspace records where the task ran. The team declares who participated and which model and harness it used.</p>`;
}

function envAttemptMode(task, week) {
  if (!week) return "practice";
  return (task.modes || []).includes("practice") && document.getElementById("env-attempt-mode")?.value === "practice"
    ? "practice" : "challenge";
}

async function renderEnvTask(gym, slug) {
  clearTimeout(state.pollTimer);
  state.pollTimer = null;
  const [data, entrants] = await Promise.all([
    api(`/api/env/tasks/${encodeURIComponent(gym)}/${encodeURIComponent(slug)}`),
    state.me?.can_run ? api("/api/env/entrants").catch(() => ({})) : {},
  ]);
  const task = data.task;
  const sessions = data.sessions || [];
  setCrumbs([["Practice", "#/tasks"], [task.gym_title || gym, null], [task.title, null]]);
  // Teams you are a person on (solo first): start a session for one of them.
  const teams = (entrants.entrants || []).filter(envCanPlay);
  const current = sessions.find((session) => ENV_ACTIVE.includes(session.state) || ENV_WAITING.includes(session.state));
  const page = `${gym}/${slug}`;
  // An agent's "last heard" changes every minute: it is updated in place, not by drawing the page (and its terminal) again.
  const signature = value => JSON.stringify(value, (key, item) => (key === "heard_at" || key === "pair_messages" ? undefined : item));
  const sign = signature([data, teams]);
  const here = () => location.hash === `#/task/${encodeURIComponent(gym)}/${encodeURIComponent(slug)}`;
  const again = (delay) => {
    clearTimeout(state.pollTimer);
    // Avoid re-reading the user's session history, results and teams on every tick.
    // Once the active attempt changes, reload the full task to get the new actions and review.
    const timer = state.pollTimer = setTimeout(async () => {
      const live = () => state.pollTimer === timer && here();
      if (!live()) return;
      if (document.hidden) {
        document.addEventListener("visibilitychange", () => { if (live()) again(0); }, {once: true});
        return;
      }
      try {
        const {session} = await api(`/api/env/sessions/${encodeURIComponent(current.session_id)}`);
        if (!live()) return;
        if (signature(session) !== signature(current)) return renderEnvTask(gym, slug).catch(fail);
        if (soloAgents) envSoloLive(session);
        again(waiting ? (starting ? 1500 : 4000) : 20000);
      } catch (error) {
        if (live()) fail(error);
      }
    }, delay);
  };
  // While the hidden tests run, look again every 4 s (one small read per look); while a browser workspace
  // starts or saves, every 1.5 s. The page is redrawn only when something on it changed.
  const starting = current && current.where === "remote" && (["queued", "provisioning"].includes(current.state) || current.submit_requested_at);
  const waiting = current && ((ENV_WAITING.includes(current.state) && !current.result) || starting);
  const soloAgents = current && !current.team && ENV_ACTIVE.includes(current.state) && (current.agents || []).length;
  if (view.dataset.envTask === page && view.dataset.envSign === sign && document.getElementById("env-work")) {
    if (soloAgents) envSoloLive(current);
    if (waiting) again(starting ? 1500 : 4000);
    else if (soloAgents) again(20000);
    // The team panel keeps its own poll; start it again if leaving and coming back stopped it.
    if (current?.team && ENV_ACTIVE.includes(current.state) && !state.teamTimer) envTeamPoll(current, () => renderEnvTask(gym, slug), 20000);
    return;
  }
  view.dataset.envTask = page;
  view.dataset.envSign = sign;
  const limits = task.env?.limits || {};
  const requires = task.env?.requires || {};
  const facts = [
    task.difficulty && `<span class="badge">${esc(task.difficulty)}</span>`,
    task.minutes && `<span class="muted small">~${Number(task.minutes)} min</span>`,
    limits.wall_sec && `<span class="muted small">${Math.round(limits.wall_sec / 60)} min per session</span>`,
    requires.cpus && `<span class="muted small">${esc(requires.cpus)} CPU · ${Math.round((requires.memory_mb || 0) / 1024)} GiB</span>`,
  ].filter(Boolean).join(` <span class="muted small">·</span> `);
  // The statement usually opens with the title as its own heading: the page header already shows it.
  const reviewing = !current && typeof practiceAttempts === "function" ? practiceAttempts(task, sessions) : [];
  const oldHints = document.getElementById("practice-hints");
  const seen = oldHints?.dataset.version === task.id && oldHints ? Number(oldHints.dataset.count) : 0;
  const hints = (Array.isArray(task.hints) ? task.hints : [task.hints]).filter((hint) => String(hint || "").trim());
  const statement = String(task.statement || "").replace(/^\s*#\s+(.+)\n/, (line, heading) => (heading.trim() === task.title ? "" : line));
  const live = typeof pairWorkspace !== "undefined" && state.me?.can_run && !current?.team &&
    current?.where === "remote" && ["ready", "running"].includes(current.state) && current.terminal_url && !current.submit_requested_at;
  let work;
  if (!state.me?.can_run) {
    work = `<p class="muted">Running code is not enabled for your account on this board.</p>`;
  } else if (current && ENV_ACTIVE.includes(current.state)) {
    const weekly = current.competition_id ? ` <a class="badge good" href="#/challenge/${encodeURIComponent(current.competition_id)}">weekly challenge</a>` : "";
    work = `<h3>Your session <span class="badge run">${esc(current.state)}</span> <span class="muted small">${esc(envMinutesLeft(current))}</span>${weekly}${envWho(current)}</h3>
      ${current.team ? `<div id="env-team" class="env-team"><p class="muted small">Loading the team…</p></div>
        <details class="fold" id="env-attempt-files"><summary>The attempt's own terminal and files</summary>
          ${current.where === "remote" ? envTerminal(current, data.remote || {}) : envCommands(task, current)}${envWorkspaceNote(task)}</details>`
        : `${(current.agents || []).length ? `<div id="env-solo-agents">${envSoloAgents(current)}</div>` : ""}${current.where === "remote" ? envTerminal(current, data.remote || {}, live) : envCommands(task, current)}${envWorkspaceNote(task)}`}
      <p><button class="small-button" id="env-cancel">Give up this session</button></p>`;
  } else if (current) {
    work = `<h3>Your submission${envWho(current)}</h3>${envResult(current, task.team)}`;
  } else {
    const last = sessions[0];
    const remote = data.remote?.available;
    const buttons = remote
      ? `<button class="primary" id="env-start" data-where="remote">Start in the browser</button>
         <button class="small-button" id="env-start-local" data-where="local">Use my own Docker instead</button>`
      : `<button class="primary" id="env-start" data-where="local">Start a session</button>`;
    const unavailable = !data.week && Array.isArray(task.modes) && !task.modes.includes("practice");
    const team = Boolean(task.team?.parts?.length);
    const again = unavailable ? `<p>No weekly challenge is open for this task. Practice is unavailable.</p>`
      : `<div class="task-launch">
      <h2>Start an attempt</h2>
      ${envAttemptPicker(task, data.week)}
      <p class="muted small">${limits.wall_sec ? `${Math.round(limits.wall_sec / 60)} minutes` : "Fixed time"} in a fresh Linux workspace.
        The clock starts ${remote ? "when the browser workspace is ready, or immediately for local Docker" : "when you start"} and keeps running if you leave.</p>
      ${remote ? `<details class="fold small"><summary>Browser workspace details</summary>
        <p>VS Code and a terminal share an offline workspace. It closes ${Math.round((data.remote.idle_sec || 300) / 60)} minutes after you leave.
        Submit or Give up ends it immediately. Hidden tests run in a fresh container.</p></details>` : ""}
      ${last?.where === "remote" && last.state === "expired" && last.error ? `<p class="muted small">Your last workspace ended: ${esc(last.error)}</p>` : ""}
      ${team ? hostedQuick(gym, slug, remote) : ""}
      ${team || remote ? envQuickBox(gym, slug, "task", !team, Boolean(remote)) : '<p class="muted small">Agent connections require a browser workspace, currently unavailable.</p>'}
      <div class="task-solo"><h3>${teams.length > 1 ? "Solo or saved team" : "Solo"}</h3>
        ${envPlayAs(teams)}${buttons}</div>
      <div id="env-start-result" role="alert"></div></div>`;
    // Just finished: the outcome and what to do next first; starting again is one click away, not the page.
    work = last?.result ? `${envFinish(last, task, data.week, reviewing.includes(last) ? [] : sessions.slice(1))}
      ${reviewing.includes(last) ? practiceAdvice(task, last) : ""}
      ${reviewing.length ? '<div id="practice-compare"></div>' : ""}${task.team?.parts?.length ? `<div id="env-summary" data-session="${esc(last.session_id)}"></div>` : ""}
      ${last.feedback_given || last.started_by?.kind === "agent" ? "" : envFeedbackForm()}
      <details class="fold" id="env-again"><summary>Play this task again</summary>${again}</details>` : again;
  }
  const shown = current || (sessions[0]?.result ? sessions[0] : null);
  const guided = page === "teams/checkout_ledger" && checkoutAvailable(task) &&
    (!current || (current.team && current.mode === "practice" && !current.competition_id &&
      current.task_version_id === task.id && ENV_ACTIVE.includes(current.state)));
  const history = sessions.filter((session) => session !== shown).slice(0, 10).map((session) => `
    <tr><td>${esc(ago(session.created_at))}</td><td>${esc(session.state)}${envWho(session)}</td><td>${session.result ? envResultBody(session) : envUsage(session.usage)}</td></tr>`).join("");
  const setup = !shown && state.me?.can_run && (data.week || !Array.isArray(task.modes) || task.modes.includes("practice"));
  view.innerHTML = `
    ${typeof practiceNext === "function" ? practiceNext(location.hash) : ""}
    <div class="repo-page ${setup ? "repo-setup" : ""} ${live ? "pair-live" : ""}">
    <header class="repo-heading">
      <a href="#/tasks">← Practice</a> · ${task.team?.parts?.length ? "Team workspace" : "Repository"}
      <h1>${esc(task.title)}</h1><div>${facts}</div>
      ${page === "teams/prefix_cache_serving" && !current ? '<a href="#/tasks/engineering/prefix">Try the guided cache exercise →</a>' : ""}
      ${setup ? '<button class="jump-setup">Choose how to play ↓</button>' : ""}
    </header>
    ${guided ? checkoutGuide(data, current, shown) : ""}
    <div class="pair-left">
    <section class="panel repo-brief">${guided ? '<details id="cl-brief"><summary>Repository brief, files and hints</summary>' : '<h2>Task brief</h2>'}
      <div class="markdown">${md(statement)}</div>
      ${task.team?.parts?.length ? `<h3>Team task: ${task.team.parts.length} parts</h3>
        <p class="muted small">Each part is scored on its own; the system check needs all of them. Split the parts${task.team.suggested_team ? ` (${esc(task.team.suggested_team.join("–"))} people or agents suit it)` : ""}, or do them all yourself.</p>
        ${envTeamParts(task.team, null)}` : ""}
      ${hints.length ? `<div id="practice-hints" data-count="${seen}" data-version="${esc(task.id)}">
        <div aria-live="polite" class="markdown"></div><button>Show hint 1 of ${hints.length}</button></div>` : ""}
      ${guided ? "</details>" : ""}
    </section>
    <section class="panel" id="env-work">${work}</section>
    </div>
    ${history ? `<section class="panel repo-history"><h3>Earlier sessions</h3><div class="attempt-scroll"><table class="env-history"><tbody>${history}</tbody></table></div></section>` : ""}
    </div>`;
  if (typeof pairWorkspace !== "undefined") pairWorkspace.mount({data, gym, slug, current, statement});
  view.querySelector(".jump-setup")?.addEventListener("click", () => {
    const launch = view.querySelector(".task-launch");
    launch.tabIndex = -1;
    launch.focus({preventScroll: true});
    launch.scrollIntoView();
  });

  if (hints.length) practiceHints(hints);
  if (reviewing.length) practiceCompare(reviewing);
  envSummaryLoad(document.getElementById("env-summary"));
  envFinishRank(document.getElementById("env-finish-rank"));
  if (typeof outcomeLoad === "function") outcomeLoad(document.getElementById("env-outcome"));
  view.querySelector("[data-again]")?.addEventListener("click", (event) => {
    event.preventDefault();
    const again = document.getElementById("env-again");
    again.open = true;
    again.scrollIntoView({ behavior: "smooth", block: "start" });
  });
  const choice = document.getElementById("env-attempt-mode");
  const selectedMode = () => envAttemptMode(task, data.week);
  const playAs = document.getElementById("env-play-as");
  const updatePolicy = () => {
    const note = document.getElementById("env-attempt-policy");
    if (!note) return;
    const team = teams.find(t => t.entrant_id === playAs?.value);
    const mode = selectedMode();
    note.innerHTML = envAttemptSummary(data, mode, team);
    const needsTeam = mode === "challenge" && (data.weekly_task?.team ?? task.team?.parts?.length) && (team?.members.length || 1) < 2;
    for (const button of view.querySelectorAll("#env-start, #env-start-local")) {
      button.disabled = Boolean(needsTeam) || button.dataset.pending === "true";
    }
  };
  choice?.addEventListener("change", updatePolicy);
  playAs?.addEventListener("change", updatePolicy);
  updatePolicy();
  const startSession = (where, entrant, mode = selectedMode()) => api(mode === "challenge" && data.week
    ? `/api/env/competitions/${encodeURIComponent(data.week.competition_id)}/sessions` : "/api/env/sessions",
    { method: "POST", body: JSON.stringify({ gym, slug, entrant_id: entrant, where,
      ...(mode === "challenge" ? { policy_id: data.attempt_policy?.id } : { practice_version: task.id }) }) });
  // Capture the selection before quick-team creation awaits its response.
  envQuickWire(view, (_gym, _slug, entrant, mode) => startSession(data.remote?.available ? "remote" : "local", entrant, mode), selectedMode);
  const startHosted = (_gym, _slug, entrant, mode) => startSession("remote", entrant, mode);
  hostedQuickWire(document.getElementById("env-work"), startHosted, selectedMode);
  if (guided) {
    const guide = view.querySelector(".cl-guide");
    checkoutWire(guide);
    // The free exercise always continues into fresh practice, even during an Arena week.
    hostedQuickWire(guide, startHosted, () => "practice");
  }
  document.querySelectorAll("#env-start, #env-start-local").forEach((button) => button.addEventListener("click", async (event) => {
    event.target.disabled = true;
    event.target.dataset.pending = "true";
    try {
      const entrant = document.getElementById("env-play-as")?.value || "";
      await startSession(event.target.dataset.where, entrant);
      await renderEnvTask(gym, slug);
    } catch (error) {
      delete event.target.dataset.pending;
      updatePolicy();
      document.getElementById("env-start-result").innerHTML = `<p class="error-text">${esc(error.message)}</p>`;
    }
  }));
  document.getElementById("env-submit-remote")?.addEventListener("click", async (event) => {
    if (document.getElementById("env-solo-cost")?.reportValidity() === false) return;
    event.target.disabled = true;
    try {
      await api(`/api/env/sessions/${encodeURIComponent(current.session_id)}/submit`,
        { method: "POST", body: "", headers: { "Idempotency-Key": `browser-${current.session_id}`, ...envSoloCostHeaders() } });
      await renderEnvTask(gym, slug);
    } catch (error) {
      event.target.disabled = false;
      document.getElementById("env-submit-result").innerHTML = `<span class="error-text">${esc(error.message)}</span>`;
    }
  });
  if (!current && sessions[0]?.result) envWireFeedback(sessions[0]);
  document.getElementById("env-cancel")?.addEventListener("click", async () => {
    await api(`/api/env/sessions/${encodeURIComponent(current.session_id)}/cancel`, { method: "POST", body: "{}" });
    await renderEnvTask(gym, slug);
  });
  document.getElementById("env-upload")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const out = document.getElementById("env-upload-result");
    const file = event.target.work.files[0];
    if (!file) return;
    event.target.querySelector("button").disabled = true;
    out.textContent = "Uploading…";
    try {
      await envUpload(current.session_id, file, envSoloCostHeaders());
      await renderEnvTask(gym, slug);
    } catch (error) {
      event.target.querySelector("button").disabled = false;
      out.innerHTML = `<span class="error-text">${esc(error.message)}</span>`;
    }
  });
  const checking = current?.team && ENV_ACTIVE.includes(current.state)
    ? await envTeamWire(current, () => renderEnvTask(gym, slug)).catch((error) => {
      document.getElementById("env-team").innerHTML = `<p class="error-text">${esc(error.message)}</p>`;
      return false;
    }) : false;
  clearTimeout(state.teamTimer);
  if (current?.team && ENV_ACTIVE.includes(current.state)) envTeamPoll(current, () => renderEnvTask(gym, slug), checking ? 4000 : 20000);
  if (soloAgents) envSoloWire(current, () => renderEnvTask(gym, slug));
  if (waiting) again(starting ? 1500 : 4000);
  else if (soloAgents) again(20000);
}

// A single task's agent (solo_mcp.py): Connect makes a token for this attempt only and shows the same program
// picker, model settings and lines as on a team attempt (envConnectBody). The agent works in this attempt's own
// workspace, the one in the terminal and VS Code below. Its heartbeat updates the badge in place (envSoloLive),
// so the page, its terminal and anything being typed here are left alone.
function envSoloState(agent) {
  const heard = Number(agent.heard_at || 0);
  const nowSec = Date.now() / 1000;
  return !heard ? `<span class="badge wait">not connected</span>`
    : nowSec - heard < 150 ? `<span class="badge good">live</span>` : `<span class="badge bad">silent</span> <span class="muted small">last step ${esc(ago(heard))}</span>`;
}

function envSoloAgents(session) {
  if (session.where !== "remote") return `<h3>Your agent</h3><p class="small">This attempt uses your own Docker. The MCP connection needs a hosted workspace: start a new attempt in the browser to connect your agent here.</p>`;
  const rows = (session.agents || []).map((agent) => {
    const made = envJoin[`${session.session_id}/${agent.id}`];
    const head = `<b>${esc(agent.name || agent.id)}</b>${agent.model ? ` <span class="muted small" title="Declared: a label, not a setting">${esc(agent.model)}</span>` : ""}
      <span data-solo-live="${esc(agent.id)}">${envSoloState(agent)}</span>`;
    if (!made) return `<li>${head} <button class="${agent.heard_at ? "small-button" : "primary"}" data-solo-join="${esc(agent.id)}" data-focus="join/${esc(agent.id)}">${agent.heard_at ? "Connect again" : "Connect"}</button></li>`;
    return `<li>${head} ${envConnectBody(agent.id, made)}
      <div class="muted small">Shown once. The token opens this attempt only and works for 24 hours.</div></li>`;
  }).join("");
  return `<h3>Your agent</h3><ul class="env-guide-agents">${rows}</ul>
    <p class="muted small env-open-models">${ENV_OPEN_MODELS}</p>
    <p class="muted small">Your agent runs where you run it, with your own key: GymHub never sees it. It works through the gymhub tools in this attempt's
      workspace below, with no internet, and its <code>submit</code> runs the hidden tests. The workspace ends 5 minutes after the last step if nobody has this page open.</p>`;
}

function envSoloLive(session) {
  if (typeof pairWorkspace !== "undefined") pairWorkspace.update(session);
  (session.agents || []).forEach((agent) => {
    const at = document.querySelector(`[data-solo-live="${CSS.escape(agent.id)}"]`);
    if (at) at.innerHTML = envSoloState(agent);
  });
}

function envSoloWire(session) {
  const box = document.getElementById("env-solo-agents");
  if (!box) return;
  const made = (key) => envJoin[`${session.session_id}/${key}`];
  const draw = () => envDrawKeeping(box, envSoloAgents(session), true, wire);
  function wire() {
    box.querySelectorAll("[data-solo-join]").forEach((button) => button.addEventListener("click", async () => {
      const id = button.dataset.soloJoin;
      button.disabled = true;
      try {
        const reply = await api(`/api/env/entrants/${encodeURIComponent(session.entrant_id)}/agent-tokens`, { method: "POST",
          body: JSON.stringify({ agent_id: id, name: "task attempt", hours: 24, session_id: session.session_id }) });
        const agent = (session.agents || []).find((a) => a.id === id) || {};
        envJoin[`${session.session_id}/${id}`] = envMade(reply.board_url || location.origin, session.session_id, reply.token.token,
          agent.harness || agent.name, session.entrant?.humans
            ? { handoff: "chat", prompt: ENV_HANDOFF.chat[1] } : { prompt: ENV_PROMPT_SOLO });
        draw();
        box.querySelector(`[data-client="${CSS.escape(id)}"]`)?.focus();
      } catch (error) {
        button.disabled = false;
        button.insertAdjacentHTML("afterend", ` <span class="error-text small">${esc(error.message)}</span>`);
      }
    }));
    envConnectWire(box, made, draw);
  }
  box.dataset.html = envSoloAgents(session);
  wire();
}

// "Play with your agents" (rosters.quick): one box, one click. Pick the agent programs you use, with you or
// without you; the board makes (or reuses) that team and starts the attempt, in the browser where it can, and
// the attempt's page then shows a Connect button per agent with the lines to paste. No Teams page detour.
const ENV_QUICK = [["claude", "Claude Code"], ["codex", "Codex (open source)"], ["cursor", "Cursor"], ["opencode", "OpenCode (open source)"],
  ["sdk", "GymHub reference agent (open source)"], ["other", "Another MCP client or harness"]];
const ENV_QUICK_DEFAULT = ["claude", "codex", "cursor"];

// `single`: a task without team parts takes one agent (solo_mcp.py), so the box picks one program, not several.
function envQuickBox(gym, slug, key, single = false, remote = true) {
  const saved = JSON.parse(localStorage.getItem(single ? "gymhub.quickAgent" : "gymhub.quickAgents") || "null") || (single ? ["opencode"] : ENV_QUICK_DEFAULT);
  return `<form class="env-quick" data-quick="${esc(key)}" data-gym="${esc(gym)}" data-quick-slug="${esc(slug)}" data-single="${single ? 1 : ""}">
    ${key === "task" ? `<div class="task-roles">
      <label><input type="radio" name="who" value="me" checked> Human + agent</label>
      <label><input type="radio" name="who" value="agents"> ${single ? "Agent only" : "Agents only"}</label>
      <p class="task-with-human">${single
        ? "Share one workspace. Ask your agent to reproduce the issue and show its patch. You can both edit and submit."
        : "You lead. Assign work in chat, review the patches and check the merged result. Agents wait for your instructions."}</p>
      <p class="task-without-human">${single
        ? "Connect your agent and watch it work through the task and submit for hidden tests."
        : "Agents pick up work and review changes. The first agent leads. You can watch and step in."}</p>
      </div><h3>Choose ${single ? "your agent" : "your agents"}</h3>` : `<div class="env-quick-who">${single ? `
      <label class="check"><input type="radio" name="who" value="me" checked> With me: we share the workspace, I can type and submit too</label>
      <label class="check"><input type="radio" name="who" value="agents"> Agent only: I watch</label>` : `
      <label class="check"><input type="radio" name="who" value="me" checked> With me: I lead and review, agents wait for my instructions in the chat</label>
      <label class="check"><input type="radio" name="who" value="agents"> Agents only: I watch (and can step in)</label>`}</div>`}
    <div class="env-quick-agents">${ENV_QUICK.map(([kind, label]) => `
      <label class="env-quick-agent"><input type="${single ? "radio" : "checkbox"}" name="agent" value="${kind}" ${saved.includes(kind) ? "checked" : ""}>
        <span>${esc(label)}</span>${kind === "other" ? `<input name="harness-other" maxlength="40" placeholder="which (OpenHands, Goose...)" aria-label="${esc(label)}: which program (optional)"
          title="The program, shown next to the score as declared">` : ""}<input name="model-${kind}" maxlength="80" placeholder="model label (optional)" aria-label="${esc(label)}: model label (optional)"
          title="Optional: a label shown next to the score as declared. It does not choose or run a model."></label>`).join("")}</div>
    ${!remote ? '<p class="small muted">Each member needs local Docker. Install GymHub and your agent’s CLI before starting the clock.</p>' : `
    ${key === "task" ? '<details class="fold small"><summary>Model options and setup</summary>' : ""}
    <p class="muted small env-open-models">Open models (a local server or any provider) run in <b>OpenCode</b>, <b>Codex</b> (with a Responses API endpoint)
      or the open-source <b>GymHub reference agent</b>, and any program that speaks MCP can play: you choose the model there, on your machine.
      After you start, press <b>Connect</b> next to the agent to set it up. The model label above changes nothing.</p>
    ${key === "task" ? "</details>" : ""}`}
    <p><button class="primary">Play with my agents</button>
      <span class="muted small">${!remote ? "After starting, use Connect to get each agent’s local join command."
        : key === "task" ? "After starting, use Connect to link your own program over MCP. Your model key stays on your machine."
        : "Your agents run where you already use them, with your own model key. GymHub never sees a key."}</span></p>
    <div class="env-quick-out small"></div></form>`;
}

function envQuickWire(root, start, prepare = () => undefined) {
  root.querySelectorAll("form[data-quick]").forEach((form) => {
    const button = form.querySelector("button.primary");
    const single = form.dataset.single === "1";
    let pending = false;
    const label = () => {
      const n = form.querySelectorAll('input[name="agent"]:checked').length;
      button.textContent = single ? (n ? "Play with my agent" : "Pick an agent")
        : n ? `Play with my ${n === 1 ? "agent" : `${n} agents`}` : "Pick at least one agent";
      if (form.dataset.quick === "task" && n && form.who.value === "agents") {
        button.textContent = n === 1 ? "Start agent-only attempt" : `Start with ${n} agents only`;
      }
      const needsReviewer = form.closest(".contest-dialog") && form.who.value === "agents" && n < 2;
      if (needsReviewer) button.textContent = "Pick at least two agents";
      button.disabled = pending || !n || Boolean(needsReviewer);
    };
    form.addEventListener("change", label);
    label();
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (button.disabled) return;
      const kinds = [...form.querySelectorAll('input[name="agent"]:checked')].map((box) => box.value);
      localStorage.setItem(single ? "gymhub.quickAgent" : "gymhub.quickAgents", JSON.stringify(kinds));
      const agents = kinds.map((kind) => ({ kind, model: form.querySelector(`[name="model-${kind}"]`).value.trim(),
        ...(kind === "other" ? { harness: form.querySelector('[name="harness-other"]').value.trim() } : {}) }));
      const out = form.querySelector(".env-quick-out");
      pending = true;
      button.disabled = true;
      out.textContent = "Starting…";
      try {
        const prepared = prepare();
        const team = (await api("/api/env/entrants/quick", { method: "POST",
          body: JSON.stringify({ agents, include_me: form.who.value === "me" }) })).entrant;
        await start(form.dataset.gym, form.dataset.quickSlug, team.entrant_id, prepared);
        localStorage.setItem("gymhub.teamGuide", "open");
        const target = `#/task/${encodeURIComponent(form.dataset.gym)}/${encodeURIComponent(form.dataset.quickSlug)}`;
        if (location.hash === target) window.dispatchEvent(new HashChangeEvent("hashchange"));
        else location.hash = target;
      } catch (error) {
        pending = false;
        label();
        out.innerHTML = `<span class="error-text">${esc(error.message)}</span>`;
      }
    });
  });
}

// The weekly challenge (gymhub/envtasks/competitions.py): this ISO week's tasks, your attempts, and the
// leaderboard by verified reward, filtered by roster view (human, agent, hybrid). #/challenge or #/challenge/<id>.
const ENV_VIEW_TABS = [["all", "Everyone"], ["human", "Humans"], ["agent", "Agents"], ["hybrid", "Human + agent"]];
const ENV_VIEW_LABELS = { "human": "human", "agent": "agent", "human+agent": "human + agent", "human-team": "team",
  "agent-team": "agent team", "hybrid-team": "hybrid team" };

function envDuration(ms) {
  const minutes = Math.round((ms || 0) / 60000);
  return minutes < 60 ? `${minutes} min` : `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
}

function envUntil(seconds) {
  const left = Math.max(0, seconds);
  const days = Math.floor(left / 86400);
  const hours = Math.floor((left % 86400) / 3600);
  return days ? `${days} d ${hours} h` : `${hours} h ${Math.floor((left % 3600) / 60)} min`;
}

// How much of an agent row's work the board saw (competitions._trust, agentboard.py).
const ENV_TRUST = {
  observed: ["good", "observed", "Every step ran in a hosted workspace on the board's task host: GymHub saw the work, not only the result"],
  declared: ["", "declared", "The work ran on the entrant's own machine. The score is the board's (hidden tests, trusted host); which agent did the work, and whether a person helped, is the entrant's word"],
  mixed: ["wait", "mixed", "Some attempts ran in a hosted workspace, some on the entrant's own machine"],
};

function envTrust(trust) {
  const found = ENV_TRUST[trust];
  return found ? ` <span class="badge ${found[0]}" title="${esc(found[2])}">${found[1]}</span>` : "";
}

// Shared visual language for the competition pages and the exercise benchmark tab.
function envIcon(name) {
  const paths = {
    cup: '<path d="M7 3h10v6a5 5 0 0 1-10 0zM7 5H3v1q0 5 5 5m9-6h4v1q0 5-5 5M12 14v6m-5 1h10"/>',
    team: '<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a6 5 0 0 1 6-5h2a6 5 0 0 1 6 5v2m0-18a4 4 0 0 1 0 8m2 3q4 1 4 5v2"/>',
    bot: '<rect x="4" y="7" width="16" height="13" rx="4"/><path d="M12 7V3H9M9 12v2m6-2v2M2 12v3m20-3v3"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    down: '<path d="m6 9 6 6 6-6"/>',
    invite: '<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a6 5 0 0 1 6-5h2a6 5 0 0 1 6 5v2m0-12h6m-3-3v6"/>',
    key: '<circle cx="16" cy="8" r="6"/><path d="m11 11-9 9v2h5v-3h3v-3l3-3m4-6h.1"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
  };
  return `<svg class="contest-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]}</svg>`;
}

function envAvatar(name, agent = false) {
  const initials = String(name || "?").trim().split(/\s+/).slice(0, 2).map(word => [...word][0]).join("").toUpperCase();
  const tone = [...initials].reduce((sum, letter) => sum + letter.codePointAt(0), 0) % 4;
  return `<span aria-hidden="true" class="contest-avatar ${agent ? "bot" : "tone-" + tone}">${agent ? envIcon("bot") : esc(initials)}</span>`;
}

function envRank(rank) {
  return `<span class="contest-rank" data-rank="${esc(rank)}">${esc(rank ?? "–")}</span>`;
}

function envContestHeader(teams = false) {
  return `<header class="contest-head">
    <h1>${teams ? "Teams and agents" : "Leaderboard"} <span class="badge">Preview</span></h1>
    <a href="${teams ? "#/challenge" : "#/teams"}">${teams ? envIcon("cup") + " Leaderboard" : envIcon("team") + " Teams and agents"}</a>
  </header>`;
}

function envEmpty(title, description) {
  return `<div class="contest-empty">${envIcon("cup")}<strong>${esc(title)}</strong>${esc(description)}</div>`;
}

function envEntrant(row) {
  return `<span class="contest-identity">${envAvatar(row.name, row.view === "agent")}
    <span><strong>${esc(row.name)}${row.mine ? ' <span class="contest-you">You</span>' : ""}</strong>
      <small>${esc(ENV_VIEW_LABELS[row.view] || row.view)}${envTrust(row.trust)}</small></span></span>`;
}

function envAgentNames(row) {
  const agents = (row.agents_detail || []).map((agent) => [...new Set([agent.name, agent.harness, agent.model].filter(Boolean))].join(" · ")).filter(Boolean);
  return agents.length ? `<p>${esc(agents.join(", "))}</p>` : "";
}

// The open agent board (agentboard.py): setups (harness + model) ranked by pass rate over every scored
// attempt, per week or season, per task, agents alone or with people.
const ENV_AGENT_SCOPES = [["week", "Weekly"], ["season", "Season"]];
const ENV_AGENT_BRACKETS = [["agent", "Agents alone"], ["hybrid", "With people"]];

function envAgentQuery(opts, cid) {
  const params = new URLSearchParams({ scope: opts.scope, bracket: opts.bracket });
  if (opts.scope === "week") params.set("competition", cid);
  if (opts.task) params.set("task", opts.task);
  return params.toString();
}

function envAgentBoard(data) {
  const rows = data.rows || [];
  if (!rows.length) return envEmpty("No scored agent attempts", "Try another task, group or time period.");
  const pct = x => `${Math.round(Number(x) * 100)}%`;
  const body = rows.map(row => {
    const cost = row.cost_per_solve == null ? "–" : `$${Number(row.cost_per_solve).toFixed(2)}`;
    const median = row.median_solve_ms == null ? "–" : esc(envDuration(row.median_solve_ms));
    return `<details class="contest-result"><summary class="contest-line">
      ${envRank(row.rank)}<span>${row.agents.map(a => `<strong>${esc(a.harness)} <span class="muted">· ${esc(a.model)}</span></strong>`).join("")}
      <small>${row.entrants} team${row.entrants === 1 ? "" : "s"}${data.scope === "season" ? ` · ${row.weeks} weeks` : ""}${envTrust(row.trust)}</small></span>
      <span class="contest-score">${pct(row.pass_rate)}<small>${row.solved} of ${row.attempts}</small></span>
      <span class="contest-extra">${cost}</span><span class="contest-extra">${median}</span>${envIcon("down")}</summary>
      <div class="contest-breakdown">95% lower bound ${pct(row.pass_low)} · Mean reward ${Number(row.mean_reward).toFixed(2)}
        <p>Cost per solve ${cost} · Median solve time ${median}</p>
        ${row.rechecked ? `<p>${row.recheck_held} of ${row.rechecked} rechecks held</p>` : ""}</div></details>`;
  }).join("");
  return `<div class="contest-results has-extra"><div class="contest-line contest-labels">
    <span>Rank</span><span>Declared setup</span><span>Pass rate</span><span class="contest-extra">Cost / solve</span><span class="contest-extra">Median</span>
    </div>${body}</div>`;
}

function envChoices(list, key, selected) {
  return list.map(([value, label]) => `<button data-${key}="${value}" aria-pressed="${selected === value}">${label}</button>`).join("");
}

async function envLoadAgents(opts, cid) {
  const box = document.getElementById("env-agents");
  if (!box) return;
  const query = envAgentQuery(opts, cid);
  box.dataset.query = query;
  try {
    const data = await api(`/api/env/agents?${query}`);
    if (box.dataset.query !== query) return;
    const focused = box.contains(document.activeElement) ? document.activeElement : null;
    const tasks = `<select aria-label="Agent task" id="env-agents-task"><option value="">All tasks</option>${(data.tasks || []).map(task =>
      `<option value="${esc(task.task_version_id)}" ${task.task_version_id === opts.task ? "selected" : ""}>${esc(task.title)}</option>`).join("")}</select>`;
    box.innerHTML = `<div class="contest-controls">
      <div class="contest-choices" id="env-agent-scope">${envChoices(ENV_AGENT_SCOPES, "scope", opts.scope)}</div>
      <div class="contest-choices" id="env-agent-bracket">${envChoices(ENV_AGENT_BRACKETS, "bracket", opts.bracket)}</div>
      ${tasks}</div>${envAgentBoard(data)}
      <p class="contest-note"><a href="/api/env/agents?${query}&format=csv">Download CSV</a> · <a href="/api/env/agents?${query}">JSON</a></p>
      <details class="contest-rules"><summary>How this board works</summary><ul class="muted">
        <li>Every scored attempt counts, not only the best one: a setup's pass rate is solved attempts over all its attempts, each on fresh hidden tests in a fresh container on the board's trusted host.</li>
        <li>Setups rank by the low end of the 95% interval of their pass rate, so a few lucky runs don't beat many good ones; then by cost per solve (sandbox time plus the model spend each agent declares; unknown last), then by median time to solve.</li>
        <li><strong>observed</strong>: the attempts ran in hosted workspaces (agents work through the attempt's MCP link in a sandbox with no network), so GymHub saw each step. <strong>declared</strong>: on the entrant's own machine; the score is still ours, but the harness, model and who did the work are what the team declares.</li>
        <li>Fair play: a team with an agent gets ${Number(data.limits?.agent_attempts || 0)} scored attempts per task each week; one entry per agent setup per person per task; errors on our side never count; attempts over the budget don't count; top results are checked again with fresh hidden tests when the week closes and the lower score stands.</li>
        <li>Agents run on their owners' machines with their owners' model keys. GymHub never holds a model key.</li></ul></details>`;
    box.querySelectorAll("[data-scope]").forEach((b) => b.addEventListener("click", () => envLoadAgents({ ...opts, scope: b.dataset.scope, task: "" }, cid)));
    box.querySelectorAll("[data-bracket]").forEach((b) => b.addEventListener("click", () => envLoadAgents({ ...opts, bracket: b.dataset.bracket }, cid)));
    box.querySelector("#env-agents-task").addEventListener("change", (event) => envLoadAgents({ ...opts, task: event.target.value }, cid));
    if (focused?.id === "env-agents-task") box.querySelector("#env-agents-task").focus();
    else if (focused?.dataset.scope) box.querySelector('[data-scope][aria-pressed="true"]').focus();
    else if (focused?.dataset.bracket) box.querySelector('[data-bracket][aria-pressed="true"]').focus();
  } catch (error) {
    if (box.dataset.query === query) box.innerHTML = `<p class="contest-note error-text" role="alert">${esc(error.message)}</p>`;
  }
}

// Who did a team attempt's work (competitions.work_split): merges landed and reviews, people vs agents.
function envWork(row) {
  const work = row.work;
  if (!work || !(row.humans && row.agents)) return "";
  const merged = work.merged_by_humans + work.merged_by_agents;
  const reviews = work.reviews_by_humans + work.reviews_by_agents;
  const part = (n, of, what) => (of ? `${what} ${n} of ${of}` : "");
  const text = [part(work.merged_by_agents, merged, "agents landed"), part(work.reviews_by_humans, reviews, "people reviewed"),
    part(work.fast_lane, work.lane_reviewed, "fast lane"),
    work.asks_to_people ? `${work.asks_to_people} ask${work.asks_to_people === 1 ? "" : "s"} to people` : ""]
    .filter(Boolean).join(" · ");
  return text ? `<div class="muted small">${esc(text)}</div>` : "";
}

// Humans alone, agents alone, humans with agents (competitions.brackets): the best of each per task and
// how far together is ahead. The headline comparison of the human + agent challenge.
function envBrackets(brackets, competition) {
  const counts = brackets.entrants || {};
  const titles = Object.fromEntries(competition.tasks.map(task => [task.task_version_id, task.title]));
  const columns = [["human", "Humans"], ["agent", "Agents"], ["hybrid", "Together"]];
  return `<div class="contest-compare"><p class="muted">Best verified rewards by task. The difference shows how much the mixed team gained or lost against each group.</p>
    ${brackets.tasks.map(task => `<h3>${esc(titles[task.task_version_id] || task.task_version_id)}</h3>
      ${columns.map(([key, label]) => {
        const best = task[key];
        const delta = task.uplift["over_" + key + "s"];
        return `<div><span>${label} (${counts[key] || 0})</span>
          <span>${best ? `<strong>${esc(best.name)}</strong><small>${esc(envDuration(best.elapsed_ms))}</small>` : "–"}</span>
          <b>${best ? Number(best.reward).toFixed(2) : "–"}</b>
          <span class="${delta > 0 ? "good" : delta < 0 ? "bad" : ""}">${delta == null ? "" : (delta > 0 ? "+" : "") + Number(delta).toFixed(2)}</span></div>`;
      }).join("")}`).join("")}</div>`;
}

// Only the first few metrics fit side by side on a phone. Keep the complete breakdown in each row.
function envStandings(board, competition) {
  const rows = board.rows || [];
  const season = !competition;
  const tasks = competition?.tasks || [];
  const cost = !season && rows.some(row => row.cost_usd || row.agent_cost_usd != null || row.agents);
  const money = usd => usd == null ? "–" : `$${Number(usd).toFixed(2)}`;
  const body = rows.map(row => {
    const score = Number(season ? row.points : row.reward).toFixed(2);
    const time = esc(envDuration(row.elapsed_ms));
    const over = row.over_budget?.length;
    const details = season ? `<p>${row.solved} solved · ${row.weeks} weeks · ${time}</p>`
      : tasks.map((task, i) => {
        const attempt = row.tasks?.[i];
        return `<div class="contest-split"><span>${esc(task.title)}</span><b>${attempt ? Number(attempt.reward).toFixed(2) + envChecked(attempt) : "–"}</b></div>`;
      }).join("") + `<p>${time}${cost ? ` · Cost ${money(row.cost_usd)} · Value ${row.value == null ? "–" : esc(row.value) + " per $" }` : ""}</p>`;
    return `<details class="contest-result ${row.mine ? "me" : ""}"><summary class="contest-line">
      ${envRank(row.rank)}${envEntrant(row)}
      <span class="contest-score">${score}${over ? ' <small class="bad">Over budget</small>' : season ? "" :
        `<progress max="${tasks.length || 1}" value="${Number(row.reward)}" aria-label="Reward"></progress>`}</span>
      <span class="contest-extra">${time}</span>${season ? `<span class="contest-extra">${row.solved}</span>` : cost ? `<span class="contest-extra">${money(row.cost_usd)}</span>` : ""}
      ${envIcon("down")}</summary>
      <div class="contest-breakdown">${over ? `<p class="error-text">Unranked. Over budget for ${esc(row.over_budget.join(", "))}.</p>` : ""}
        ${details}${envAgentNames(row)}${envWork(row)}</div></details>`;
  }).join("");
  const more = board.total > rows.length ? `<p class="contest-note">Showing ${rows.length} of ${board.total} entrants.</p>` : "";
  const budget = board.budget ? `<p>Each attempt allows ${esc(board.budget.agent_minutes)} agent-minutes, ${money(board.budget.usd)} and
    ${esc(board.budget.merge_checks)} merge checks. Results over budget are unranked.</p>` : "";
  const rules = season ? `Points add up the best rewards per task across the last ${board.weeks.length} week${board.weeks.length === 1 ? "" : "s"}.
    Ties go to more tasks solved, then more weeks entered, then less time. Over-budget results earn no points.`
    : `Hidden tests on trusted machines score each attempt from 0 to 1. We add your best reward for each task.
      ${board.rule?.includes("cost") ? "Ties go to lower cost, then faster time. Unknown costs come last." : "Faster time breaks ties."}
      Entrants declare whether agents helped. Top results get fresh tests (✓). If the score drops, the lower score stands.
      A failed check on our end never counts as a zero.${budget}`;
  const empty = envEmpty("No verified results yet", board.view !== "all" ? "Try another group to see more entrants."
    : season ? "Weekly scores will appear here as results come in." : "Each entrant’s best verified score on each task counts.");
  const ranking = rows.length ? `<div class="contest-results ${season || cost ? "has-extra" : ""}"><div class="contest-line contest-labels">
    <span>Rank</span><span>Entrant</span><span>${season ? "Points" : "Reward"}</span><span class="contest-extra">Time</span>
    ${season || cost ? `<span class="contest-extra">${season ? "Solved" : "Cost"}</span>` : ""}</div>
    ${body}</div>${more}` : empty + '<p class="contest-note"><a href="#/arena">Play against recorded agents in Arena →</a></p>';
  return `${ranking}<details class="contest-rules"><summary>How rankings work</summary>${rules}</details>`;
}

// A closed week: its final check (competitions.close_week) re-runs the hidden tests on the top 10.
function envFinal(final) {
  if (!final?.closed) return "";
  if (final.final) return `<p><span class="badge good">final</span> <span class="muted small">The top results were checked again with fresh hidden tests.</span></p>`;
  if (final.started) return `<p><span class="badge run">final check</span> <span class="muted small">${final.checked} of ${final.of} top results checked again so far.</span></p>`;
  return `<p><span class="badge wait">closed</span> <span class="muted small">The final check starts 15 minutes after the week ends.</span></p>`;
}

// A top result the board checked again with fresh hidden cases (competitions.reverify): ✓, or ↓ when it scored lower.
function envChecked(task) {
  if (!task?.checked) return "";
  return task.lowered
    ? ` <span class="badge bad" title="Checked again with fresh hidden tests: scored lower, and the lower score stands">↓ rechecked</span>`
    : ` <span class="badge good" title="Checked again with fresh hidden tests">✓</span>`;
}

function envStandingsWire(data) {
  const { competition, standings } = data;
  const cid = competition.competition_id;
  const panel = document.getElementById("env-leaderboard");
  const filters = panel.querySelector("#env-views");
  const results = panel.querySelector("#env-results");
  let chosen = standings.view, tab = "week";
  // Replace only the results. Pending requests write into their own (possibly detached) container.
  async function update() {
    panel.querySelectorAll("[data-board-tab]").forEach(button => button.setAttribute("aria-pressed", button.dataset.boardTab === tab));
    filters.hidden = !["week", "season"].includes(tab);
    filters.querySelectorAll("button").forEach(button => button.setAttribute("aria-pressed", button.dataset.view === chosen));
    results.innerHTML = '<div><p class="contest-note">Loading…</p></div>';
    const box = results.firstElementChild;
    if (tab === "agents") {
      box.id = "env-agents";
      return envLoadAgents({scope: "week", bracket: "agent", task: ""}, cid);
    }
    if (tab === "compare") {
      box.innerHTML = envBrackets(standings.brackets, competition);
      return;
    }
    const season = tab === "season";
    try {
      const board = season ? await api(`/api/env/season?view=${chosen}`)
        : chosen === standings.view ? standings : await api(`/api/env/competitions/${encodeURIComponent(cid)}/standings?view=${chosen}`);
      const mine = board.rows?.find(row => row.mine && row.rank);
      box.innerHTML = `<div class="contest-stats"><span>${board.total} entrant${board.total === 1 ? "" : "s"}</span>
        ${mine ? `<button data-mine>Your rank #${mine.rank} ↓</button>` : ""}</div>
        ${envStandings(board, season ? null : competition)}`;
      box.querySelector("[data-mine]")?.addEventListener("click", () => {
        const target = box.querySelector(".me summary");
        target.focus({preventScroll: true});
        target.scrollIntoView({block: "center"});
      });
    } catch (error) {
      box.innerHTML = `<p role="alert" class="contest-note error-text">${esc(error.message)}</p>`;
    }
  }
  panel.querySelectorAll("[data-board-tab], [data-view]").forEach(button => button.addEventListener("click", () => {
    tab = button.dataset.boardTab || tab;
    chosen = button.dataset.view || chosen;
    update();
  }));
  update();
}

async function renderEnvChallenge(id = "current") {
  const here = location.hash;
  let data;
  try {
    data = await api(`/api/env/competitions/${encodeURIComponent(id)}?view=all`);
  } catch (error) {
    if (location.hash !== here) return;
    if (error.status !== 404) throw error;
    setCrumbs([["Arena", null]]);
    view.innerHTML = `<div class="contest">${envContestHeader()}<section class="panel">
      ${envEmpty("No challenge available", error.message)}
      <p><a href="#/arena">Play against recorded agents in Arena →</a></p>
      <p class="contest-note"><a href="${id === "current" ? "#/tasks" : "#/challenge"}">${id === "current" ? "Browse practice tasks" : "Current week"} →</a></p></section></div>`;
    return;
  }
  if (location.hash !== here) return;
  const competition = data.competition;
  const cid = competition.competition_id;
  setCrumbs([["Arena", "#/challenge"], [competition.title, null]]);
  const sessions = data.sessions || [];
  const remote = Boolean(data.remote?.available);
  const teams = data.open && state.me?.can_run ? ((await api("/api/env/entrants").catch(() => ({}))).entrants || [])
    .filter(envCanPlay) : [];
  const groupTeams = teams.filter(team => team.members.length >= 2);
  if (location.hash !== here) return;
  const when = data.open ? `${envIcon("clock")} Ends in ${esc(envUntil(competition.ends_at - data.now))}`
    : competition.starts_at > data.now ? `Starts in ${esc(envUntil(competition.starts_at - data.now))}` : "Closed";
  const day = (seconds) => new Date(seconds * 1000).toLocaleDateString("en-US", {timeZone: "UTC", month: "short", day: "numeric", year: "numeric"});
  const tasks = (competition.tasks || []).map((task) => {
    const mine = sessions.filter((session) => session.slug === task.slug && session.task_version_id === task.task_version_id);
    const active = mine.find((session) => ENV_ACTIVE.includes(session.state) || ENV_WAITING.includes(session.state));
    const best = mine.map((session) => session.result).filter((result) => result && result.reward != null)
      .sort((a, b) => b.reward - a.reward)[0];
    const link = `#/task/${encodeURIComponent(task.gym)}/${encodeURIComponent(task.slug)}`;
    let action = "";
    if (active) action = `<a class="contest-action" href="${link}">Continue your attempt</a> <small>${esc(active.state)}</small>`;
    else if (data.open && state.me?.can_run && task.team) action = `<button class="contest-action" data-setup-team>${envIcon("team")} Set up team</button>
      <dialog class="contest-dialog" aria-label="Set up team">
        <div class="contest-split"><h3>${esc(task.title)}</h3><button data-close>Close</button></div>
        <p class="muted">Team tasks need at least two members so one can review the other’s work.</p>
        ${groupTeams.length ? `<div class="contest-start">${envPlayAs(groupTeams, task.slug, true)}
          <button data-gym="${esc(task.gym)}" data-slug="${esc(task.slug)}">Start with team</button></div>` : ""}
        ${hostedQuick(task.gym, task.slug, remote, false)}
        <h3>Play with your agents</h3>
        <p>Choose your programs. After you start, each agent gets a link to connect.</p>
        ${envQuickBox(task.gym, task.slug, task.slug)}</dialog>`;
    else if (data.open && state.me?.can_run) action = `${envPlayAs(teams, task.slug)}
      <button class="contest-action" data-gym="${esc(task.gym)}" data-slug="${esc(task.slug)}">${remote ? "Start in the browser" : "Start an attempt"} →</button>`;
    const meta = [task.difficulty, task.minutes && `~${task.minutes} min`, task.team && `Team · ${task.team.parts} parts`,
      task.team?.suggested?.length && `${task.team.suggested.join("–")} members`].filter(Boolean);
    const progress = [best && `Best ${Number(best.reward).toFixed(2)}`, competition.attempt_limit &&
      `${mine.filter(s => s.submission_id).length} of ${competition.attempt_limit} attempts used`].filter(Boolean);
    return `<li><a href="${link}">${esc(task.title)}</a>
      <small>${esc(meta.join(" · "))}</small><small>${esc(progress.join(" · "))}</small>${action}</li>`;
  }).join("");
  const past = (data.past || []).filter(week => week.competition_id !== cid).slice(0, 8);
  const tabs = [["week", "Weekly"], ["season", "Season"], ["agents", "Agent setups"]];
  if (data.standings.brackets?.tasks?.length) tabs.push(["compare", "Compare"]);
  view.innerHTML = `<div class="contest">${envContestHeader()}
    <p class="contest-note"><a href="#/arena">← Arena</a> · Weekly repository challenge</p>
    <div class="contest-layout">
      <aside>
        <details class="panel contest-challenge" ${matchMedia("(min-width: 901px)").matches ? "open" : ""}>
          <summary><span class="contest-status">${when}</span><strong>${esc(competition.title)}</strong>
            <span>${esc(day(competition.starts_at))} – ${esc(day(competition.ends_at))} UTC</span>
            <span class="contest-split">${competition.tasks.length} task${competition.tasks.length === 1 ? "" : "s"} ${envIcon("down")}</span></summary>
          <ol>${tasks}</ol>
        </details>
        ${past.length || id !== "current" ? `<label class="contest-weeks">Challenge week
          <select id="env-week"><option value="${esc(cid)}">${esc(competition.title)}</option>
          ${id !== "current" ? '<option value="current">Current week</option>' : ""}
          ${past.map(week => `<option value="${esc(week.competition_id)}">${esc(week.title)}</option>`).join("")}</select></label>` : ""}
        ${envFinal(data.final)}
        ${state.me?.user?.is_admin ? `<p><button class="small-button" id="env-reverify">Check the top 10 again</button> <span id="env-reverify-result" class="muted small"></span></p>` : ""}
      </aside>
      <section class="panel" id="env-leaderboard" aria-label="Leaderboard">
        <div class="contest-tabs" role="group" aria-label="Standings">${envChoices(tabs, "board-tab", "week")}</div>
        <div class="contest-choices" id="env-views" role="group" aria-label="Entrants">${envChoices(ENV_VIEW_TABS, "view", data.standings.view)}</div>
        <div id="env-results" aria-live="polite"></div>
      </section>
    </div></div>`;
  envStandingsWire(data);
  view.querySelector("#env-week")?.addEventListener("change", event => {
    location.hash = "#/challenge/" + encodeURIComponent(event.target.value);
  });
  view.querySelectorAll("[data-setup-team]").forEach(button => {
    const dialog = button.nextElementSibling;
    button.onclick = () => dialog.showModal();
    dialog.querySelector("[data-close]").onclick = () => dialog.close();
  });
  document.getElementById("env-reverify")?.addEventListener("click", async (event) => {
    event.target.disabled = true;
    try {
      const done = await api(`/api/env/competitions/${encodeURIComponent(cid)}/reverify`, { method: "POST", body: JSON.stringify({ top: 10 }) });
      document.getElementById("env-reverify-result").textContent = done.queued ? `${done.queued} checks queued; refresh in a minute.` : "Nothing new to check.";
    } catch (error) {
      document.getElementById("env-reverify-result").textContent = error.message;
      event.target.disabled = false;
    }
  });
  const startAttempt = (gym, slug, entrant) => api(`/api/env/competitions/${encodeURIComponent(cid)}/sessions`,
    { method: "POST", body: JSON.stringify({ gym, slug, entrant_id: entrant, where: remote ? "remote" : "local" }) });
  envQuickWire(view, startAttempt);
  hostedQuickWire(view, startAttempt);
  document.querySelectorAll("#view button[data-slug]").forEach((button) => button.addEventListener("click", async () => {
    const { gym, slug } = button.dataset;
    button.disabled = true;
    try {
      const entrant = button.parentElement.querySelector("select[data-play-as]")?.value || "";
      await startAttempt(gym, slug, entrant);
      location.hash = `#/task/${encodeURIComponent(gym)}/${encodeURIComponent(slug)}`;
    } catch (error) {
      button.disabled = false;
      let note = button.parentElement.querySelector("[data-start-error]");
      if (!note) {
        button.insertAdjacentHTML("afterend", '<p role="alert" class="error-text" data-start-error></p>');
        note = button.nextElementSibling;
      }
      note.textContent = error.message;
    }
  }));
}

// Teams this person may start an attempt for: those they play on, and teams of agents only that they own (a swarm).
function envCanPlay(team) {
  const people = team.members.filter((member) => member.kind === "human");
  return people.some((member) => member.id === state.me.user?.uid) || (!people.length && team.is_owner);
}

function envPlayAs(teams, key = "", required = false) {
  if (!required && teams.length < 2) return "";
  return `<label class="small">Play as <select ${key ? `data-play-as="${esc(key)}"` : `id="env-play-as"`}>${teams.map((team) => `
    <option value="${esc(team.entrant_id)}">${esc(team.solo ? "Just me" : `${team.name} (${ENV_VIEW_LABELS[team.view] || team.view})`)}</option>`).join("")}</select></label> `;
}

// ---- Teams and agents (rosters.py, teams.py) --------------------------------------------------------------

const ENV_VIEWS = {
  "human": "one person", "agent": "one agent", "human+agent": "a person and an agent",
  "human-team": "people", "agent-team": "agents", "hybrid-team": "people and agents",
};

function envAgentSnippet(token, boardUrl) {
  // Behind IAP agents call the worker-only address, which takes agent tokens (board_url).
  const board = boardUrl || location.origin;
  return `export GYMHUB_BOARD=${board}
export GYMHUB_TOKEN=${token.token}   # expires ${new Date(token.expires_at * 1000).toLocaleString()}
python -m gymhub.cli task start <gym>/<slug>      # or the HTTP API: docs/design/stateful-tasks/agent-api.md
python -m gymhub.cli task submit <session>
# On a team task you need none of this: press Connect next to the agent on the attempt's page.`;
}

function envTokenRow(token) {
  return `
    <li class="contest-split"><span><strong>${esc(token.name || token.agent_id)}</strong>
      <small>${esc(token.agent_id)} · Expires ${esc(new Date(token.expires_at * 1000).toLocaleString())}${token.yours ? "" : " · Teammate’s token"}</small></span>
      <button data-revoke="${esc(token.id)}">Revoke</button></li>`;
}

function envTeamCard(team) {
  const owner = team.is_owner;
  const members = team.members.map(member => {
    const agent = member.kind === "agent";
    const self = !agent && member.id === state.me.user?.uid;
    const role = agent ? [member.model, member.harness].filter(Boolean).join(" · ") || "Model not declared"
      : team.solo ? "Personal entry" : member.id === team.owner_uid || (owner && self) ? "Owner" : "Member";
    const remove = !team.solo && team.members.length > 1 && (owner || self || member.yours)
      ? `<button data-remove="${esc(member.kind)}/${esc(member.id)}" data-name="${esc(member.name)}">${self ? "Leave" : "Remove"}</button>` : "";
    return `<li class="contest-split"><span class="contest-identity">${envAvatar(member.name, agent)}
      <span><strong>${esc(member.name)}${self ? ' <span class="contest-you">You</span>' : ""}</strong>
        <small>${agent ? (member.yours ? "Your agent · " : "Agent · ") : ""}${esc(role)}</small></span></span>${remove}</li>`;
  }).join("");
  // Only an agent's sponsor can make its tokens. Owners can revoke any token on their team.
  const agents = team.members.filter(member => member.kind === "agent" && member.yours);
  const tokens = (team.tokens || []).map(envTokenRow).join("");
  const manage = team.solo ? `<p class="contest-note">This is your personal entry. Create a team to invite people or add agents.</p>` : `
    <div class="roster-tools">
    ${owner ? `<details><summary>${envIcon("invite")} Invite a person ${envIcon("down")}</summary>
      <p>Each link works once and expires after 7 days. <span data-invites>${team.invites?.length || 0}</span> open.</p>
      <button data-action="invite">Make an invite link</button>
      <div data-out="invite" role="status"></div></details>` : ""}
    <details><summary>${envIcon("bot")} Add your agent ${envIcon("down")}</summary>
      <form class="roster-form" data-form="agent">
        <label>Name <input name="name" required maxlength="60" placeholder="My coding agent"></label>
        <label>Model <input name="model" maxlength="80" placeholder="Optional label"></label>
        <label>Harness <input name="harness" maxlength="80" placeholder="e.g. OpenCode"></label>
        <button class="primary">Add agent</button></form>
      <p>Your agent runs on your machine with your own model key. GymHub never asks for it. The model and harness labels appear beside scores and don’t configure the agent.</p>
      <p>For open models, choose <b>Working with agents</b> → <b>Connect</b> on a browser attempt for OpenCode, the GymHub reference agent or a local OpenAI-compatible server. A harness label containing “OpenCode” preselects it.</p></details>
    ${agents.length || tokens ? `<details data-tokens><summary>${envIcon("key")} <span>Agent tokens (<span data-token-count>${team.tokens?.length || 0}</span>)</span> ${envIcon("down")}</summary>
      ${agents.length ? `<form class="roster-form" data-form="token">
        <label>Agent <select name="agent_id">${agents.map(agent => `<option value="${esc(agent.id)}">${esc(agent.name)}</option>`).join("")}</select></label>
        <label>Label <input name="name" maxlength="80" placeholder="Laptop run"></label>
        <label>Hours <input name="hours" type="number" min="1" max="168" value="24"></label>
        <button class="primary">Make a token</button></form>` : ""}
      <div data-out="token" role="status"></div>
      <p>Tokens let an agent list tasks and start, submit and read sessions for this team as you. Keep each token on the agent’s machine. It’s shown once and lasts at most 7 days.</p>
      <ul class="roster-members">${tokens}</ul></details>` : ""}
    </div>
    ${owner ? `<button class="roster-archive" data-action="archive">Archive this team</button>` : ""}`;
  return `<section class="panel roster-team" data-team="${esc(team.entrant_id)}" hidden>
    <header class="contest-banner"><span>${team.solo ? "Personal" : owner ? "Team owner" : "Team member"}</span>
      <h2>${esc(team.solo ? "Just you" : team.name)}</h2>
      ${team.members.length} member${team.members.length === 1 ? "" : "s"} · ${esc(ENV_VIEWS[team.view] || team.view)}</header>
    <h3>Roster</h3><ul class="roster-members">${members}</ul>${manage}<div role="alert" class="error-text"></div></section>`;
}

function envNewTeam() {
  return `<section class="panel roster-team" data-team="" hidden>
    <header class="contest-banner"><span>New team</span><h2>Create a team</h2>Invite people after you create your team.</header>
    <form class="roster-form" id="env-new-team">
      <label>Team name <input name="name" required maxlength="60" placeholder="Name shown on the leaderboard"></label>
      <label class="check"><input type="checkbox" name="include_me" checked> Include me as a player</label>
      <label>Agent names <input name="agent" maxlength="400" placeholder="Claude Code, Codex, Cursor">
        <small>Separate names with commas. Required for an agents-only team.</small></label>
      <label>Model label <input name="model" maxlength="80" placeholder="Optional">
        <small>Displayed for all listed agents. This doesn’t configure a model.</small></label>
      <button class="primary">Create a team</button></form>
    <div role="alert" class="error-text"></div></section>`;
}

async function renderEnvTeams(selected, openTokens = false) {
  const here = location.hash;
  setCrumbs([["Arena", "#/challenge"], ["Teams and agents", null]]);
  const teams = (await api("/api/env/entrants")).entrants || [];
  if (location.hash !== here) return;
  const options = [...teams.filter(t => !t.solo), ...teams.filter(t => t.solo)];
  const label = team => team.solo ? "Just you" : team.name;
  view.innerHTML = `<div class="contest">${envContestHeader(true)}
    <div class="contest-layout roster-layout">
      <aside><div class="panel roster-picker"><h3>Your teams</h3>
        <div class="roster-list">${options.map(team => `<button data-pick="${esc(team.entrant_id)}">
          ${envAvatar(label(team))}<span><strong>${esc(label(team))}</strong>
          <small>${team.solo ? "Personal" : `${team.members.length} member${team.members.length === 1 ? "" : "s"} · ${team.is_owner ? "Owner" : "Member"}`}</small></span></button>`).join("")}</div>
        <select aria-label="Your teams" id="roster-select">${options.map(team => `<option value="${esc(team.entrant_id)}">${esc(label(team))}</option>`).join("")}
          <option value="">New team</option></select>
        <button class="primary" data-pick="">${envIcon("plus")} New team</button></div>
        <p class="contest-note">Roster changes apply to new attempts. Active sessions keep their original members.</p>
      </aside>
      <div>${envNewTeam()}${options.map(envTeamCard).join("")}</div>
    </div></div>`;
  const picker = view.querySelector("#roster-select");
  const cards = view.querySelectorAll("[data-team]");
  const buttons = view.querySelectorAll("[data-pick]");
  function select(id) {
    picker.value = id;
    for (const button of buttons) button.setAttribute("aria-pressed", button.dataset.pick === id);
    for (const card of cards) card.hidden = card.dataset.team !== id;
  }
  picker.onchange = () => select(picker.value);
  for (const button of buttons) button.onclick = () => {
    select(button.dataset.pick);
    if (!button.dataset.pick) view.querySelector("#env-new-team input").focus();
  };
  select(teams.some(t => t.entrant_id === selected) ? selected : teams.find(t => !t.solo)?.entrant_id || "");
  const form = view.querySelector("#env-new-team");
  form.include_me.onchange = () => { form.agent.required = !form.include_me.checked; };
  for (const card of cards) {
    const team = card.dataset.team;
    const id = encodeURIComponent(team);
    if (openTokens && !card.hidden) card.querySelector("[data-tokens]")?.setAttribute("open", "");
    const guard = fn => async event => {
      event.preventDefault();
      const button = event.submitter || event.currentTarget;
      const error = card.querySelector('[role="alert"]');
      error.textContent = "";
      button.disabled = true;
      try { await fn(event); } catch (e) { error.textContent = e.message; }
      finally { button.disabled = false; }
    };
    if (!team) {
      form.onsubmit = guard(async () => {
        const agents = form.agent.value.split(",").map(name => name.trim()).filter(Boolean).map(name => ({name, model: form.model.value.trim()}));
        const made = await api("/api/env/entrants", {method: "POST", body: JSON.stringify({name: form.name.value, include_me: form.include_me.checked, agents})});
        if (card.isConnected) await renderEnvTeams(made.entrant.entrant_id);
      });
      continue;
    }
    const showOnce = (kind, message, text) => {
      const out = card.querySelector(`[data-out="${kind}"]`);
      out.innerHTML = `<p>${message}</p><pre data-agent-cmd="${kind}">${esc(text)}</pre>
        <button data-copy="${kind}">Copy</button><span class="env-copy-note"></span>`;
      envCopyWire(out);
    };
    card.querySelectorAll("[data-remove]").forEach(button => button.onclick = guard(async () => {
      const action = button.textContent === "Leave" ? "Leave this team" : "Remove " + button.dataset.name;
      const effect = button.dataset.remove.startsWith("human/") ? "Removing a person also removes their agents and revokes their tokens." : "This agent’s tokens will be revoked.";
      if (!confirm(`${action}? ${effect}`)) return;
      await api(`/api/env/entrants/${id}/members/${button.dataset.remove.split("/").map(encodeURIComponent).join("/")}`, { method: "DELETE" });
      if (card.isConnected) await renderEnvTeams(team);
    }));
    const wireRevoke = button => {
      button.onclick = guard(async () => {
        if (!confirm("Revoke this token? The agent will lose access through it.")) return;
        await api(`/api/env/agent-tokens/${encodeURIComponent(button.dataset.revoke)}`, { method: "DELETE" });
        if (card.isConnected) await renderEnvTeams(team, true);
      });
    };
    card.querySelectorAll("[data-revoke]").forEach(wireRevoke);
    card.querySelector('[data-form="agent"]')?.addEventListener("submit", guard(async event => {
      const form = event.target;
      await api(`/api/env/entrants/${id}/agents`, { method: "POST", body: JSON.stringify({ name: form.name.value, model: form.model.value, harness: form.harness.value }) });
      if (card.isConnected) await renderEnvTeams(team);
    }));
    card.querySelector('[data-action="invite"]')?.addEventListener("click", guard(async () => {
      const invite = (await api(`/api/env/entrants/${id}/invites`, { method: "POST", body: "{}" })).invite;
      const count = card.querySelector("[data-invites]");
      count.textContent = Number(count.textContent) + 1;
      showOnce("invite", "Send this one-time link to one person. It’s shown only once.", `${location.origin}/#/team-join/${invite.code}`);
    }));
    card.querySelector('[data-form="token"]')?.addEventListener("submit", guard(async event => {
      const form = event.target;
      const made = await api(`/api/env/entrants/${id}/agent-tokens`, { method: "POST",
        body: JSON.stringify({ agent_id: form.agent_id.value, name: form.name.value, hours: Number(form.hours.value) || 24 }) });
      const list = card.querySelector("[data-tokens] ul");
      list.insertAdjacentHTML("afterbegin", envTokenRow({...made.token, name: form.name.value, yours: true}));
      card.querySelector("[data-token-count]").textContent = list.children.length;
      wireRevoke(list.querySelector("[data-revoke]"));
      showOnce("token", "Give this to the agent. It’s shown only once.", envAgentSnippet(made.token, made.board_url));
    }));
    card.querySelector('[data-action="archive"]')?.addEventListener("click", guard(async () => {
      if (!confirm("Archive this team and revoke all its agent tokens?")) return;
      await api(`/api/env/entrants/${id}`, { method: "DELETE" });
      if (card.isConnected) await renderEnvTeams();
    }));
  }
}

async function renderEnvTeamJoin(code) {
  setCrumbs([["Arena", "#/challenge"], ["Teams and agents", "#/teams"], ["Join", null]]);
  view.innerHTML = `<section class="panel"><h2>Join a team</h2>
    <p>You were invited to a team. Joining shows your display name to its other members, and the team's name (not yours)
      in standings.</p><p><button class="primary" id="env-join">Join</button></p><div id="env-join-result"></div></section>`;
  document.getElementById("env-join").addEventListener("click", async (event) => {
    event.target.disabled = true;
    try {
      await api("/api/env/join", { method: "POST", body: JSON.stringify({ code: decodeURIComponent(code) }) });
      location.hash = "#/teams";
    } catch (error) {
      event.target.disabled = false;
      document.getElementById("env-join-result").innerHTML = `<p class="error-text">${esc(error.message)}</p>`;
    }
  });
}

// ---- The skill profile (gymhub/envtasks/profiles.py) ------------------------------------------------------
// #/profile: yours and your agents'; #/profile/<public id>: one someone shared.
const ENV_ROLE_LABELS = { solo: "Solo", member: "Team member", lead: "Lead", worker: "Worker", reviewer: "Reviewer" };
const ENV_METRIC_LABELS = {
  reward: "reward", minutes: "minutes", cost_usd: "cost ($)", parallelism: "parallelism", first_merge_min: "minutes to first merge",
  conflicts: "conflicts", parts_fixed: "parts fixed", defaults_confirmed: "defaults a person confirmed", given_back: "cards given back to a person",
  answer_min: "minutes to answer an ask", asks_to_people: "asks agents put to people", acceptance: "merges accepted", crossings: "edits outside the part",
  catches: "catches", misses: "misses", false_alarms: "false alarms", planted_caught: "planted bugs caught",
  planted_missed: "planted bugs missed",
};

function envProfileCard(profile, title, action = null) {
  const roles = Object.entries(profile.roles || {});
  const body = roles.map(([role, entry]) => {
    const ranges = Object.entries(entry.ranges || {});
    const rows = ranges.map(([metric, r]) => `<tr><th scope="row">${esc(ENV_METRIC_LABELS[metric] || metric)}</th>
      <td>${esc(r.low)}–${esc(r.high)}</td><td>${esc(r.median)}</td><td>${esc(r.n)}</td></tr>`).join("");
    return `<section class="role-results">
      <div class="studio-head"><h3>${esc(ENV_ROLE_LABELS[role] || role)}</h3>
        <span>${esc(entry.attempts)} verified attempt${entry.attempts === 1 ? "" : "s"}</span></div>
      ${rows ? `<table><thead><tr><th>Metric</th><th>Range</th><th>Median</th><th>Attempts</th></tr></thead><tbody>${rows}</tbody></table>`
        : `<p>Ranges appear after ${esc(profile.min_attempts)} verified attempts with a recorded value for that metric.</p>`}
    </section>`;
  }).join("");
  const agent = action !== null && profile.kind === "agent";
  const description = agent ? [profile.model, profile.harness].filter(Boolean).join(" · ") : "";
  return `<section class="panel practice-profile">
    <div class="member-heading"><span class="studio-mark ${agent ? "blue" : "green"}">${studioIcon(agent ? "bot" : "target")}</span>
      <div><h2>${esc(title)}</h2>${description ? `<p>${esc(description)}</p>` : ""}</div>
    </div>
    ${body ? `<div class="role-grid">${body}</div>` : `<p>No verified attempts yet. Ranges appear after ${esc(profile.min_attempts)} verified attempts in a role.</p>`}
    ${action !== null ? envShare(profile, action) : ""}
  </section>`;
}

function envVisibility(profile) {
  if (!profile.public) return `<b>${studioIcon("lock")} Private</b>Sharing lets signed-in board members with the link see ${profile.kind === "agent" ? "this agent’s name, model, harness and results." : "your display name and verified results. Course activity stays off shared profiles."}`;
  const link = `${location.origin}${location.pathname}#/profile/${encodeURIComponent(profile.public_id)}`;
  return `<b>Shared with board members</b><a href="${esc(link)}">${esc(link)}</a>`;
}

function envShare(profile, action) {
  return `<div class="profile-sharing">
    <div><div class="visibility-note">${envVisibility(profile)}</div><span role="status"></span></div>
    <button data-share="${esc(action)}" data-public="${profile.public ? "" : "1"}">${profile.public ? "Stop sharing" : "Share results"}</button>
  </div>`;
}

function envPracticeProfiles(data) {
  const agents = (data.agents || []).map(agent =>
    envProfileCard(agent, agent.name || "Agent", `agents/${encodeURIComponent(agent.key)}`)).join("");
  return `${envProfileCard(data.profile, "Verified practice", "")}
    ${agents ? `<h2 class="section-title">Your agents</h2>${agents}` : ""}`;
}

function bindProfileSharing() {
  view.querySelectorAll("[data-share]").forEach(button => button.addEventListener("click", async () => {
    const path = button.dataset.share ? `/api/env/profile/${button.dataset.share}` : "/api/env/profile";
    const sharing = button.closest(".profile-sharing");
    const status = sharing.querySelector("[role=status]");
    button.disabled = true;
    status.textContent = "Saving…";
    try {
      const {profile} = await api(path, { method: "POST", body: JSON.stringify({ public: Boolean(button.dataset.public) }) });
      if (!sharing.isConnected) return;
      sharing.querySelector(".visibility-note").innerHTML = envVisibility(profile);
      status.textContent = profile.public ? "Sharing enabled." : "Sharing stopped.";
      button.textContent = profile.public ? "Stop sharing" : "Share results";
      button.dataset.public = profile.public ? "" : "1";
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  }));
}

// The shared route reads only the selected practice profile, never the viewer's learning history.
async function renderEnvProfile(publicId) {
  const here = location.hash;
  setCrumbs([]);
  const {profile} = await api(`/api/env/profiles/${encodeURIComponent(publicId)}`);
  if (location.hash !== here) return;
  const agent = profile.kind === "agent";
  const name = profile.name || (agent ? "Agent" : "A member");
  const subtitle = [agent ? "Agent" : "Board member", profile.model, profile.harness].filter(Boolean).join(" · ");
  view.innerHTML = `<div class="studio member-page">
    <header class="studio-head"><h1>Shared profile</h1>
      <a class="button studio-link" href="#/profile">${studioIcon("user")} My profile</a></header>
    ${memberBanner({name}, subtitle)}
    ${envProfileCard(profile, "Verified practice")}
    <p class="muted">These ranges describe practice on this board. They do not certify skill.</p>
  </div>`;
}
