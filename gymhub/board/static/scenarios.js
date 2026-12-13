"use strict";
// Practice scenarios for leading and reviewing agent work (#289; gymhub/envtasks/scenarios.py).
// #/scenarios lists them with filters and a resume link; #/scenario/<id> shows the evidence, takes the
// decision (checked on the board) and then the debrief and the task it continues in.
// Uses helpers from app.js (api, esc, md, view, state, setCrumbs). Loaded before app.js.

const SCENARIO_STATUS = {not_started: "", decided: "Decided · task next", complete: "✓ Complete"};

function scenarioBadges(s) {
  return `<span class="badge">${esc(s.category)}</span>
    <span class="badge">${esc(s.difficulty)}</span>
    <span class="muted small">~${Number(s.minutes)} min</span>
    ${s.simulated ? '<span class="badge good" title="No model is called and nothing is billed">Simulation · free</span>'
      : '<span class="badge run" title="The decision is free; the task runs in a workspace with your own agent">Decision free · then a workspace</span>'}`;
}

function scenarioResume(rows) {
  return rows.find(s => s.progress.status === "decided") || rows.find(s => s.progress.status === "not_started") || null;
}

async function renderScenarios() {
  setCrumbs([["Practice", "#/tasks"], ["Scenarios", null]]);
  const here = location.hash;
  const data = await api("/api/env/scenarios");
  if (location.hash !== here) return;
  const rows = data.scenarios;
  const filters = state.scenarioFilters || (state.scenarioFilters = {category: "", difficulty: "", open: false});
  const shown = rows.filter(s => (!filters.category || s.category === filters.category)
    && (!filters.difficulty || s.difficulty === filters.difficulty) && (!filters.open || s.progress.status !== "complete"));
  const resume = scenarioResume(rows);
  const done = rows.filter(s => s.progress.status === "complete").length;
  const option = (value, label, current) => `<option value="${esc(value)}"${value === current ? " selected" : ""}>${esc(label)}</option>`;
  view.innerHTML = `<section class="panel practice-intro"><div>
      <h2>Lead and review agent work</h2>
      <p>Each scenario starts with one decision you make from real-looking evidence. The board checks it and explains
        every option. Most then continue in a repository task where you work with your own agent.</p>
      <p class="muted small">${done} of ${rows.length} complete. Decisions are free and never call a model.</p></div>
      ${resume ? `<a class="button primary" href="#/scenario/${encodeURIComponent(resume.id)}">
        ${resume.progress.status === "decided" ? "Continue" : "Start"} · ${esc(resume.title)} →</a>` : ""}</section>
    <form class="panel scenario-filters" aria-label="Filter scenarios">
      <label>Category <select name="category">${option("", "All", filters.category)}
        ${data.categories.map(c => option(c, c, filters.category)).join("")}</select></label>
      <label>Difficulty <select name="difficulty">${option("", "All", filters.difficulty)}
        ${["easy", "medium", "hard"].map(d => option(d, d, filters.difficulty)).join("")}</select></label>
      <label class="check"><input type="checkbox" name="open"${filters.open ? " checked" : ""}> Hide completed</label>
    </form>
    <section class="panel"><ul class="env-list scenario-list">${shown.map(s => `
      <li data-scenario="${esc(s.id)}"><a href="#/scenario/${encodeURIComponent(s.id)}">${esc(s.title)}</a>
        ${scenarioBadges(s)}
        ${SCENARIO_STATUS[s.progress.status] ? `<b class="small">${SCENARIO_STATUS[s.progress.status]}</b>` : ""}
        <div class="muted small">${esc(s.brief)}</div></li>`).join("") || '<li class="muted">No scenario matches these filters.</li>'}
    </ul></section>`;
  view.querySelector(".scenario-filters").addEventListener("change", event => {
    const form = event.currentTarget;
    state.scenarioFilters = {category: form.category.value, difficulty: form.difficulty.value, open: form.open.checked};
    renderScenarios();
  });
}

function scenarioOutcome(s) {
  const p = s.progress;
  const options = s.decision.options.map(o => {
    const mark = o.correct ? "✓" : "✗";
    const yours = [o.id === p.first ? "your first choice" : "", o.id === p.last && p.last !== p.first ? "your latest" : ""].filter(Boolean).join(", ");
    return `<li class="${o.correct ? "good" : ""}"><b aria-hidden="true">${mark}</b> <b>${esc(o.label)}</b>
      ${o.correct ? '<span class="badge good">best choice</span>' : ""}${yours ? ` <span class="badge">${yours}</span>` : ""}
      <div class="small">${esc(o.why)}</div></li>`;
  }).join("");
  const task = s.task;
  const next = !task ? `<p class="muted">This scenario is a simulation: you're done once you've decided.</p>`
    : p.task_available ? `<p><a class="button primary" href="#/task/${encodeURIComponent(task.gym)}/${encodeURIComponent(task.slug)}">
        ${p.task_passed ? "✓ Passed · open the task again" : "Continue in the task"} →</a></p>`
    : `<p class="muted">This board doesn't publish the task this scenario continues in yet.</p>`;
  return `<section class="panel" aria-live="polite"><h3>${p.first_correct ? "Right on the first try" : "Your first choice wasn't the best one"}</h3>
      <ul class="scenario-options">${options}</ul></section>
    <section class="panel"><h3>Debrief</h3><div class="markdown">${md(s.debrief)}</div></section>
    <section class="panel"><h3>Next</h3>
      ${task ? `<p><b>With your agent.</b> ${esc(s.agent_role)}</p>` : ""}
      <p class="muted small"><b>How it is checked.</b> ${esc(s.checks)}</p>${next}</section>`;
}

async function renderScenario(id) {
  const here = location.hash;
  const s = await api(`/api/env/scenarios/${encodeURIComponent(id)}`);
  if (location.hash !== here) return;
  setCrumbs([["Practice", "#/tasks"], ["Scenarios", "#/scenarios"], [s.title, null]]);
  const decided = s.progress.status !== "not_started";
  const form = `<form class="panel scenario-decision"><fieldset><legend><h3>${esc(s.decision.prompt)}</h3></legend>
      ${s.decision.options.map(o => `<label class="scenario-option"><input type="radio" name="option" value="${esc(o.id)}"
        ${o.id === s.progress.last ? "checked" : ""} required> ${esc(o.label)}</label>`).join("")}
    </fieldset><button class="primary" type="submit">${decided ? "Try another answer" : "Decide"}</button>
    <span class="muted small" role="status"></span></form>`;
  view.innerHTML = `<section class="panel"><h2>${esc(s.title)}</h2><p>${scenarioBadges(s)}</p>
      <p>${esc(s.brief)}</p><p class="muted small"><b>You start with</b> ${esc(s.starter)}</p></section>
    <section class="panel"><h3>Evidence</h3><div class="markdown">${md(s.evidence)}</div></section>
    ${form}
    <div id="scenario-outcome">${decided ? scenarioOutcome(s) : ""}</div>`;
  view.querySelector(".scenario-decision").addEventListener("submit", async event => {
    event.preventDefault();
    const formEl = event.currentTarget;
    const option = formEl.option.value;
    const button = formEl.querySelector("button");
    const note = formEl.querySelector("[role=status]");
    if (!option) return;
    button.disabled = true;
    note.textContent = "Checking…";
    try {
      const out = await api(`/api/env/scenarios/${encodeURIComponent(id)}/decision`, {method: "POST", body: JSON.stringify({option})});
      if (location.hash !== here) return;
      await renderScenario(id); // the server's view: first choice, latest choice and the debrief
      document.getElementById("scenario-outcome")?.scrollIntoView({block: "start"});
      void out;
    } catch (error) {
      note.textContent = error.message || "Couldn't record your decision. Try again.";
      button.disabled = false;
    }
  });
}
