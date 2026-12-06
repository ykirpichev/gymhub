"use strict";
// Environment tasks (RFC 001, docs/design/stateful-tasks/): the Tasks list and a task's page. Shown only when
// the board runs with GYMHUB_ENV_TASKS=1 (/api/me "env_tasks"). M1: the workspace is a container on your own
// machine (python -m gymhub.cli task ...); the page starts the session, shows the commands, takes the
// workspace snapshot (work.tar) as an upload, and shows the verdict.
// Uses helpers from app.js (api, esc, md, ago, view, state, setCrumbs). Loaded before app.js.

const ENV_ACTIVE = ["queued", "provisioning", "ready", "running"];
const ENV_WAITING = ["submitted", "verifying"];

async function renderEnvTasks() {
  setCrumbs([["Tasks", null]]);
  const data = await api("/api/env/tasks");
  const rows = data.tasks || [];
  const byGym = new Map();
  for (const task of rows) {
    if (!byGym.has(task.gym)) byGym.set(task.gym, []);
    byGym.get(task.gym).push(task);
  }
  const sections = [...byGym].map(([gym, tasks]) => `
    <section class="panel"><h3>${esc(tasks[0].gym_title || gym)}</h3>
      <ul class="env-list">${tasks.map((task) => `
        <li><a href="#/task/${encodeURIComponent(task.gym)}/${encodeURIComponent(task.slug)}">${esc(task.title)}</a>
          <span class="badge">${esc(task.difficulty || "")}</span>
          ${task.minutes ? `<span class="muted small">~${Number(task.minutes)} min</span>` : ""}
          <div class="muted small">${esc(task.summary || "")}</div></li>`).join("")}
      </ul></section>`);
  view.innerHTML = `
    <section class="panel"><h2>Environment tasks <span class="badge wait">preview</span></h2>
      <p class="muted">Real work in a real Linux workspace: a container on your own machine, with a terminal. When you
        submit, a fresh container checks your work against hidden tests.</p></section>
    ${sections.join("") || `<section class="panel"><p class="muted">No tasks are published on this board yet.</p></section>`}`;
}

function envMinutesLeft(session) {
  if (!session.deadline) return "";
  const left = Math.round((session.deadline - Date.now() / 1000) / 60);
  return left > 0 ? `${left} min left` : "time is up";
}

function envResult(session) {
  const result = session.result;
  if (!result) {
    if (ENV_WAITING.includes(session.state)) return `<p><span class="badge run">checking</span> A fresh container is running the hidden tests…</p>`;
    if (session.state === "failed") return `<p><span class="badge bad">failed</span> ${esc(session.error || "")}</p>`;
    return "";
  }
  if (result.message) return `<p><span class="badge wait">not scored</span> ${esc(result.message)}</p>`;
  const parts = Object.entries(result.components || {}).filter(([key]) => key !== "reward")
    .map(([key, value]) => `${esc(key.replace(/_/g, " "))} ${esc(value)}`);
  const badge = result.status === "passed" ? `<span class="badge good">passed</span>` : `<span class="badge bad">${esc(result.status)}</span>`;
  const tier = result.tier === "trusted_worker" ? "" : ` <span class="muted small">(self-reported)</span>`;
  return `<p>${badge} reward ${esc(result.reward)}${parts.length ? ` · ${parts.join(" · ")}` : ""}${tier}</p>`;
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
          <button class="primary">Submit</button></form>
        <div id="env-upload-result" class="small"></div></li>
    </ol>
    <p class="muted small">The container has no network and no Docker socket; the tests and the reference solution never
      come to your machine. Signed in with <code>python -m gymhub.cli login</code> on a board the CLI can reach,
      <code>task start ${esc(ref)}</code> and <code>task submit</code> do all of this from the terminal.</p>`;
}

async function envSha256(buffer) {
  const digest = await crypto.subtle.digest("SHA-256", buffer);
  return "sha256:" + [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

async function envUpload(sessionId, file) {
  const buffer = await file.arrayBuffer();
  const response = await fetch(`/api/env/sessions/${encodeURIComponent(sessionId)}/submit`, {
    method: "POST", body: buffer, credentials: "same-origin",
    headers: { "Content-Type": "application/x-tar", "X-Gymhub": "1", "Idempotency-Key": await envSha256(buffer) },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error((body.detail && (body.detail.message || body.detail)) || `${response.status} ${response.statusText}`);
  return body;
}

async function renderEnvTask(gym, slug) {
  const data = await api(`/api/env/tasks/${encodeURIComponent(gym)}/${encodeURIComponent(slug)}`);
  const task = data.task;
  const sessions = data.sessions || [];
  setCrumbs([["Tasks", "#/tasks"], [task.gym_title || gym, null], [task.title, null]]);
  const current = sessions.find((session) => ENV_ACTIVE.includes(session.state) || ENV_WAITING.includes(session.state));
  const limits = task.env?.limits || {};
  const requires = task.env?.requires || {};
  const facts = [
    task.difficulty && `<span class="badge">${esc(task.difficulty)}</span>`,
    task.minutes && `<span class="muted small">~${Number(task.minutes)} min</span>`,
    limits.wall_sec && `<span class="muted small">${Math.round(limits.wall_sec / 60)} min per session</span>`,
    requires.cpus && `<span class="muted small">${esc(requires.cpus)} CPU · ${Math.round((requires.memory_mb || 0) / 1024)} GiB</span>`,
  ].filter(Boolean).join(` <span class="muted small">·</span> `);
  // The statement usually opens with the title as its own heading: the page header already shows it.
  const hints = (Array.isArray(task.hints) ? task.hints : [task.hints]).filter((hint) => String(hint || "").trim());
  const statement = String(task.statement || "").replace(/^\s*#\s+(.+)\n/, (line, heading) => (heading.trim() === task.title ? "" : line));
  let work;
  if (!state.me?.can_run) {
    work = `<p class="muted">Running code is not enabled for your account on this board.</p>`;
  } else if (current && ENV_ACTIVE.includes(current.state)) {
    work = `<h3>Your session <span class="badge run">${esc(current.state)}</span> <span class="muted small">${esc(envMinutesLeft(current))}</span></h3>
      ${envCommands(task, current)}
      <p><button class="small-button" id="env-cancel">Give up this session</button></p>`;
  } else if (current) {
    work = `<h3>Your submission</h3>${envResult(current)}`;
  } else {
    const last = sessions[0];
    work = `${last?.result ? `<h3>Your last attempt</h3>${envResult(last)}` : ""}<p>A session gives you ${limits.wall_sec ? `${Math.round(limits.wall_sec / 60)} minutes` : "a fixed time"} in a fresh
      workspace. The clock starts now and does not stop when you close this page.</p>
      <p><button class="primary" id="env-start">Start a session</button></p><div id="env-start-result"></div>`;
  }
  const shown = current || (sessions[0]?.result ? sessions[0] : null);
  const history = sessions.filter((session) => session !== shown).slice(0, 10).map((session) => `
    <tr><td>${esc(ago(session.created_at))}</td><td>${esc(session.state)}</td><td>${session.result ? envResult(session) : ""}</td></tr>`).join("");
  view.innerHTML = `
    <section class="panel"><h2>${esc(task.title)}</h2><p>${facts}</p>
      <div class="markdown">${md(statement)}</div>
      ${hints.length ? `<details class="fold"><summary>Hints</summary><div class="markdown">${hints.map((hint) => md(typeof hint === "string" ? hint : hint.text || "")).join("")}</div></details>` : ""}
    </section>
    <section class="panel" id="env-work">${work}</section>
    ${history ? `<section class="panel"><h3>Earlier sessions</h3><table class="env-history"><tbody>${history}</tbody></table></section>` : ""}`;

  document.getElementById("env-start")?.addEventListener("click", async (event) => {
    event.target.disabled = true;
    try {
      await api("/api/env/sessions", { method: "POST", body: JSON.stringify({ gym, slug }) });
      await renderEnvTask(gym, slug);
    } catch (error) {
      event.target.disabled = false;
      document.getElementById("env-start-result").innerHTML = `<p class="error-text">${esc(error.message)}</p>`;
    }
  });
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
      await envUpload(current.session_id, file);
      await renderEnvTask(gym, slug);
    } catch (error) {
      event.target.querySelector("button").disabled = false;
      out.innerHTML = `<span class="error-text">${esc(error.message)}</span>`;
    }
  });
  // While the hidden tests run, look again every 4 s (one small read per look).
  if (current && ENV_WAITING.includes(current.state) && !current.result) {
    state.pollTimer = setTimeout(() => {
      if (location.hash === `#/task/${encodeURIComponent(gym)}/${encodeURIComponent(slug)}`) renderEnvTask(gym, slug).catch(fail);
    }, 4000);
  }
}
