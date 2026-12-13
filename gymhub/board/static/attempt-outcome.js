"use strict";
// What an attempt achieved and what it cost (#290; gymhub/envtasks/outcome.py), under the verdict after Submit.
// Uses helpers from app.js (api, esc). Loaded before app.js.

const OUTCOME_STATE = {settled: "settled", pending: "pending: more may arrive", estimate: "estimate",
  declared: "declared by you", unknown: "unknown"};

function outcomeUsd(value) {
  if (value == null) return "Unknown";
  if (value > 0 && value < 0.000001) return "&lt;$0.000001";
  return "$" + Number(value).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 6});
}

function outcomeSpend(spend) {
  if (!spend.lines.length) return `<p class="muted small">No spend was recorded for this attempt.</p>`;
  const rows = spend.lines.map(line => `<tr><td>${esc(line.label)}</td><td>${outcomeUsd(line.usd)}</td>
    <td><span class="badge ${line.state === "unknown" ? "bad" : line.state === "pending" ? "wait" : ""}">${esc(OUTCOME_STATE[line.state] || line.state)}</span></td></tr>`).join("");
  const total = spend.complete ? `<b>${outcomeUsd(spend.known_usd)}</b>`
    : `at least <b>${outcomeUsd(spend.known_usd)}</b> <span class="muted small">(${spend.state === "unknown" ? "part of it is unknown" : "some charges are still pending"})</span>`;
  return `<div class="attempt-scroll"><table class="table outcome-spend"><thead><tr><th>Spend</th><th>Amount</th><th>State</th></tr></thead>
    <tbody>${rows}</tbody><tfoot><tr><th scope="row">Total</th><td colspan="2">${total}</td></tr></tfoot></table></div>
    ${spend.over.length ? `<p class="small"><span class="badge bad">over budget</span> ${esc(spend.over.join(", ").replace(/_/g, " "))}</p>` : ""}`;
}

function outcomeChecks(checks) {
  if (!checks.scored) return `<p>${checks.status === "canceled" ? "Canceled before it was graded." : `Not graded (${esc(checks.status)}).`}</p>`;
  const parts = (checks.parts || []).map(p => `<li>${p.passed === true ? "✓" : p.passed === false ? "✗" : "–"} ${esc(p.title)}</li>`).join("");
  return `<p><b>${checks.status === "passed" ? "Passed" : "Not passing yet"}</b> · reward ${esc(checks.reward)} ·
      ${checks.verified ? "verified by a trusted worker" : "not independently verified"}${checks.wall_min != null ? ` · ${esc(checks.wall_min)} min wall time` : ""}</p>
    ${parts ? `<ul class="outcome-parts small">${parts}${checks.system_passed != null ? `<li>${checks.system_passed ? "✓" : "✗"} Whole-system check</li>` : ""}</ul>` : ""}`;
}

function outcomeAttribution(attribution) {
  if (!attribution.available) return "";
  const who = (name, kind) => name ? `${esc(name)}${kind === "agent" ? ' <span class="badge">agent</span>' : ""}` : '<span class="muted">nobody</span>';
  const rows = attribution.changes.map(c => `<tr><td>${esc(c.title)} <span class="badge ${c.kind === "judgment" ? "wait" : ""}">${esc(c.kind)}</span></td>
    <td>${who(c.proposed_by, c.proposed_by_kind)}</td><td>${c.reviewed_by ? who(c.reviewed_by, c.reviewed_by_kind) : '<span class="muted">no review</span>'}</td>
    <td class="small">${esc(c.requests)} request${c.requests === 1 ? "" : "s"}${c.sent_back ? `, ${esc(c.sent_back)} sent back` : ""}</td>
    <td>${c.done ? '<span class="badge good">passes</span>' : '<span class="badge bad">not done</span>'}</td></tr>`).join("");
  return `<h4>Who proposed and reviewed each change</h4>
    ${attribution.example ? `<p class="small"><b>A decision and its outcome.</b> ${esc(attribution.example)}</p>` : ""}
    <div class="attempt-scroll"><table class="table"><thead><tr><th>Part</th><th>Proposed by</th><th>Reviewed by</th><th>Requests</th><th>Check</th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
}

function outcomeBaseline(baseline, data) {
  if (!baseline.available) return `<h4>Compared with</h4><p class="muted small">No comparison. ${esc(baseline.explanation)}</p>`;
  const row = (label, roster, checks, spend) => `<tr><th scope="row">${label}<br><span class="muted small">${esc(roster || "unlabeled")}</span></th>
    <td>${checks.scored ? esc(checks.reward) : "–"}</td><td>${checks.wall_min != null ? esc(checks.wall_min) + " min" : "–"}</td>
    <td>${spend.complete ? outcomeUsd(spend.known_usd) : spend.state === "pending" ? "Pending" : "Unknown"}</td></tr>`;
  return `<h4>Compared with</h4><div class="attempt-scroll"><table class="table"><thead><tr><th>Attempt</th><th>Reward</th><th>Wall time</th><th>Cost</th></tr></thead>
    <tbody>${row("This attempt", data.roster, data.checks, data.spend)}${row("Your earlier attempt", baseline.roster, baseline.checks, baseline.spend)}</tbody></table></div>
    <p class="muted small">${esc(baseline.conditions)} Wall time includes idle time.</p>`;
}

function outcomePanel(data) {
  return `<details class="fold outcome" open><summary><b>What it achieved and what it cost</b></summary>
    ${outcomeChecks(data.checks)}
    ${outcomeSpend(data.spend)}
    ${outcomeAttribution(data.attribution)}
    ${outcomeBaseline(data.baseline, data)}
    <p class="muted small">${esc(data.note)}</p></details>`;
}

async function outcomeLoad(box) {
  if (!box) return;
  box.innerHTML = `<p class="muted small">Loading what this attempt achieved and cost…</p>`;
  try {
    const data = await api(`/api/env/sessions/${encodeURIComponent(box.dataset.session)}/outcome`);
    if (!box.isConnected) return;
    box.innerHTML = outcomePanel(data);
  } catch {
    if (box.isConnected) box.innerHTML = `<p class="muted small">Couldn't load what this attempt achieved and cost. Reload to try again.</p>`;
  }
}
