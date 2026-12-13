"use strict";
// How agents may work on a team attempt (#288; gymhub/envtasks/practice_modes.py): Coach, Pair programmer,
// Autonomous, Team lead. Everyone sees the current mode; the human lead changes it. The board enforces it.
// Choosing a mode starts nothing. Uses helpers from app.js (api, esc). Loaded before envtasks.js.

const MODE_LABELS = {coach: "Coach", pair: "Pair programmer", autonomous: "Autonomous", team_lead: "Team lead"};

function modeLine(team, lead) {
  const mode = team.practice_mode;
  return `<div class="practice-mode small">Way of working: <b>${mode ? esc(MODE_LABELS[mode] || mode) : "not set (agents keep their roles)"}</b>
    ${lead ? `<details class="fold" data-mode-picker><summary>Change how agents may work</summary><div data-mode-body>
      <p class="muted small">Loading…</p></div></details>` : ""}</div>`;
}

function modeTable(data) {
  const cell = (on) => on ? '<td aria-label="yes">✓</td>' : '<td aria-label="no">–</td>';
  const actions = [["read", "Read code"], ["claim", "Take cards"], ["run", "Run commands"], ["write", "Write files"],
    ["merge", "Request merges"], ["review", "Review changes"], ["submit", "Submit"]];
  return `<div class="attempt-scroll"><table class="table small"><thead><tr><th>Agents may</th>
    ${data.modes.map(m => `<th>${esc(m.label)}</th>`).join("")}</tr></thead><tbody>
    ${actions.map(([key, label]) => `<tr><th scope="row">${label}</th>${data.modes.map(m => cell(m.agents[key])).join("")}</tr>`).join("")}
    </tbody></table></div>`;
}

function modeForm(data, note = "", confirm = null) {
  const options = data.modes.map(m => `<label class="scenario-option"><input type="radio" name="mode" value="${esc(m.id)}"
      ${m.id === data.mode ? "checked" : ""} ${m.unsupported ? "disabled" : ""}>
      <span><b>${esc(m.label)}</b> · ${esc(m.summary)}
        <span class="muted small"><br>Cost: ${esc(m.cost)} Review: ${esc(m.review)}${m.unsupported ? `<br><b>Unavailable:</b> ${esc(m.unsupported)}` : ""}</span></span></label>`).join("");
  return `<form data-mode-form><fieldset><legend class="small">Only you, the lead, choose. Changing the mode never starts an agent or a model call.</legend>
      ${options}</fieldset>
    ${confirm ? `<p class="small" role="alert">${esc(confirm.message)}</p>
      <button type="button" class="primary" data-mode-confirm="${esc(confirm.mode)}">Give agents more permissions: ${esc(MODE_LABELS[confirm.mode])}</button>
      <button type="button" data-mode-cancel>Keep ${esc(MODE_LABELS[data.mode] || "the current mode")}</button>`
      : `<button type="submit">Apply</button>`}
    <span class="small" role="status">${esc(note)}</span></form>
    <details class="fold small"><summary>What agents may do in each mode</summary>${modeTable(data)}</details>`;
}

async function modeWire(box, sessionId, redraw) {
  const picker = box.querySelector("[data-mode-picker]");
  if (!picker || picker.dataset.wired) return;
  picker.dataset.wired = "1";
  const body = picker.querySelector("[data-mode-body]");
  const url = `/api/env/sessions/${encodeURIComponent(sessionId)}/team/mode`;
  let data = null;
  const render = (note = "", confirm = null) => {
    body.innerHTML = modeForm(data, note, confirm);
    const form = body.querySelector("[data-mode-form]");
    const send = async (mode, confirmed) => {
      try {
        data = await api(url, {method: "POST", body: JSON.stringify({mode, confirm: confirmed})});
        render(`Now ${MODE_LABELS[data.mode] || "not set"}.`);
        if (typeof redraw === "function") redraw();
      } catch (error) {
        if (error.status === 409 && /Confirm/.test(error.message)) render("", {mode, message: error.message});
        else render(error.message || "Couldn't change the mode.");
      }
    };
    form.addEventListener("submit", event => {
      event.preventDefault();
      const mode = form.mode.value;
      if (mode && mode !== data.mode) send(mode, false);
    });
    body.querySelector("[data-mode-confirm]")?.addEventListener("click", event => send(event.currentTarget.dataset.modeConfirm, true));
    body.querySelector("[data-mode-cancel]")?.addEventListener("click", () => render());
  };
  picker.addEventListener("toggle", async () => {
    if (!picker.open || data) return;
    try { data = await api(url); render(); }
    catch (error) { body.innerHTML = `<p class="small">${esc(error.message || "Couldn't load the modes.")}</p>`; }
  });
}
