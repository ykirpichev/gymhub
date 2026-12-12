"use strict";

// An explicit admin preview of stored evidence, never an execution or export surface.
function arenaInteger(value, max = Number.MAX_SAFE_INTEGER) {
  return Number.isSafeInteger(value) && value >= 0 && value <= max;
}
function arenaPolicyReady(edition) {
  const p = edition?.policy;
  return edition?.state === "frozen" && p?.schema === 1 && p.ranking_rule === "resolved-rate@1"
    && ["all-starts@1", "exclude-infra@1"].includes(p.denominator_rule)
    && Array.isArray(p.task_versions) && p.task_versions.length > 0 && p.task_versions.length <= 100
    && arenaInteger(p.attempt_limit, 128) && p.attempt_limit > 0
    && [p.starts_at, p.ends_at, p.budget?.wall_sec, p.budget?.compute_micro_usd, p.budget?.model_micro_usd].every(x => arenaInteger(x));
}
function arenaMoney(micro) {
  return `$${(micro / 1000000).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 6 })}`;
}
function arenaPolicy(edition) {
  if (!edition) return "";
  if (!arenaPolicyReady(edition)) return '<p>This edition is not supported by the preview. Select a frozen schema-1 edition with a supported ranking policy.</p>';
  const p = edition.policy;
  return `<h3>Frozen policy</h3><dl class="arena-meta">
    <dt>Ranking</dt><dd>Resolved attempts / ${p.denominator_rule === "all-starts@1" ? "all admitted starts" : "admitted starts excluding trusted infrastructure errors"}. Every counted start contributes once.</dd>
    <dt>Attempts</dt><dd>Up to ${p.attempt_limit} starts per entrant and task; ${p.task_versions.length} task versions.</dd>
    <dt>Edition caps per attempt</dt><dd>${p.budget.wall_sec} seconds; compute ${arenaMoney(p.budget.compute_micro_usd)}; model ${arenaMoney(p.budget.model_micro_usd)}. A task may set smaller limits. These are policy limits, not measured charges.</dd>
    <dt>Policy identity</dt><dd><code>${esc(edition.policy_digest)}</code></dd>
    <dt>Cohort policy reference</dt><dd><code>${esc(p.cohort_digest)}</code> (not a verified cohort membership list)</dd></dl>`;
}
function arenaReport(report, edition, entrants) {
  if (report?.schema !== 1 || report.kind !== "benchmark_standings" || report.edition_id !== edition.id
      || report.policy_digest !== edition.policy_digest || report.scope !== "caller-selected-roster"
      || report.trace_basis !== "references-only" || report.consistency !== "per-document" || report.verification_basis !== "stored-writer-claims"
      || report.ranking_rule !== edition.policy.ranking_rule || report.denominator_rule !== edition.policy.denominator_rule
      || report.cohort_digest !== edition.policy.cohort_digest || !Array.isArray(report.rows)
      || report.rows.length !== entrants.length || report.rows.length > 64) throw new Error("Invalid preview");
  const counts = ["started", "completed", "scored", "resolved", "failed", "infra_errors", "infra_excluded",
    "unverified_results", "efficiency_eligible", "unknown_model_cost", "unknown_compute_cost", "unfinished", "denominator",
    "accepted_submissions", "awaiting_result", "revised_starts", "rechecked_starts", "changed_verdict_starts", "corrected_starts"];
  const tasks = [...edition.policy.task_versions].sort();
  const rate = row => {
    if (row.denominator === 0) {
      if (row.resolved_rate !== null) throw new Error("Invalid rate");
      return "No rate";
    }
    if (row.resolved_rate?.numerator !== row.resolved || row.resolved_rate?.denominator !== row.denominator) throw new Error("Invalid rate");
    return `${row.resolved} / ${row.denominator} (${(100 * row.resolved / row.denominator).toFixed(1)}%)`;
  };
  const checked = row => {
    if (!arenaInteger(row.started, 512) || counts.some(key => !arenaInteger(row[key], row.started))
        || row.completed + row.unfinished !== row.started || row.resolved + row.failed !== row.scored
        || row.scored + row.infra_errors > row.completed || row.infra_excluded > row.infra_errors
        || row.scored + row.infra_excluded + row.unverified_results > row.started
        || (edition.policy.denominator_rule === "all-starts@1" && row.infra_excluded !== 0)
        || row.denominator !== row.started - row.infra_excluded || row.efficiency_eligible > row.scored
        || row.scored + row.awaiting_result > row.accepted_submissions || row.awaiting_result > row.unfinished
        || row.changed_verdict_starts > row.rechecked_starts || row.rechecked_starts > row.revised_starts
        || row.corrected_starts > row.revised_starts || row.revised_starts > row.completed
        || row.rechecked_starts + row.corrected_starts < row.revised_starts
        || row.rechecked_starts > row.accepted_submissions - row.awaiting_result
        || row.accepted_submissions > row.completed + row.awaiting_result) throw new Error("Invalid counts");
    return rate(row);
  };
  if (JSON.stringify(report.rows.map(row => row.entrant_id).sort()) !== JSON.stringify([...entrants].sort())) throw new Error("Wrong roster");
  let starts = 0, previous = null, rank = null;
  const rows = report.rows.map((row, index) => {
    const resolved = checked(row);
    starts += row.started;
    if (starts > 512) throw new Error("Too many starts");
    // Compare exact fractions, before rounding for display. Unranked rows always come last.
    if (row.denominator) {
      const delta = previous ? row.resolved * previous.denominator - previous.resolved * row.denominator : 0;
      if (previous && (!previous.denominator || delta > 0)) throw new Error("Invalid ranking order");
      if (!previous || delta < 0) rank = index + 1;
    } else {
      rank = null;
    }
    if (row.rank !== rank || (previous && rank === previous.rank && row.entrant_id <= previous.entrant_id)) {
      throw new Error("Invalid rank or tie order");
    }
    previous = row;
    if (!Array.isArray(row.tasks) || row.tasks.length !== tasks.length
        || JSON.stringify(row.tasks.map(t => t.task_version_id).sort()) !== JSON.stringify(tasks)
        || row.coverage?.total_tasks !== tasks.length || !arenaInteger(row.coverage.started_tasks, tasks.length)) throw new Error("Invalid coverage");
    const claims = row.participation_claims;
    const modes = ["pending", "unknown", "human", "agent", "mixed"];
    const levels = ["pending", "declared", "observed_workspace", "controlled"];
    if (!claims || modes.some(k => !arenaInteger(claims.declared_modes?.[k], 512))
        || levels.some(k => !arenaInteger(claims.evidence_levels?.[k], 512))) throw new Error("Invalid claims");
    const taskRows = row.tasks.map(t => {
      const result = checked(t);
      if (t.started > edition.policy.attempt_limit) throw new Error("Attempt limit exceeded");
      return `<tr><th scope="row"><code>${esc(t.task_version_id)}</code></th><td>${t.started}</td><td>${esc(result)}</td>
        <td>${t.failed}</td><td>${t.unfinished}</td><td>${t.accepted_submissions}</td><td>${t.awaiting_result}</td><td>${t.revised_starts}</td>
        <td>${t.rechecked_starts}</td><td>${t.changed_verdict_starts}</td><td>${t.corrected_starts}</td></tr>`;
    }).join("");
    const pending = claims.declared_modes.pending;
    if (counts.some(k => row.tasks.reduce((total, t) => total + t[k], 0) !== row[k])
        || row.coverage.started_tasks !== row.tasks.filter(t => t.started > 0).length
        || modes.reduce((total, k) => total + claims.declared_modes[k], 0) !== row.started
        || levels.reduce((total, k) => total + claims.evidence_levels[k], 0) !== row.started
        || pending !== claims.evidence_levels.pending || pending > row.unfinished || row.awaiting_result > pending
        || pending + row.revised_starts > row.started) throw new Error("Inconsistent attempt totals");
    return `<article class="panel"><h3>${esc(row.entrant_id)}</h3>
      <p>Rank: ${row.rank ?? "not ranked"} · Resolved rate: <b>${esc(resolved)}</b> · Task coverage: ${row.coverage.started_tasks} / ${row.coverage.total_tasks}</p>
      <dl class="arena-meta"><dt>Attempt outcomes</dt><dd>${row.started} started; ${row.completed} completed; ${row.scored} scored; ${row.resolved} resolved; ${row.failed} failed; ${row.unfinished} unfinished.</dd>
      <dt>Submission history</dt><dd>Accepted submissions ${row.accepted_submissions} · Awaiting a first result ${row.awaiting_result} · Revised starts ${row.revised_starts}.
        Each start counts once using its latest result.</dd>
      <dt>Revision history</dt><dd>Rechecked starts ${row.rechecked_starts} · Verdict changed at least once ${row.changed_verdict_starts} · Infrastructure corrections on ${row.corrected_starts} starts.
        One start can have both a correction and a recheck.</dd>
      <dt>Trace coverage</dt><dd>${claims.evidence_levels.observed_workspace + claims.evidence_levels.controlled} of ${row.started} starts reference participation evidence.
        This preview reads only references. It cannot verify the contents or completeness of a trace.</dd>
      <dt>Infrastructure and verification</dt><dd>${row.infra_errors} reported infrastructure errors; ${row.infra_excluded} trusted and excluded by policy; ${row.unverified_results} unverified results.</dd>
      <dt>Cost evidence</dt><dd>Model cost unknown for ${row.unknown_model_cost} / ${row.started} starts; compute cost unknown for ${row.unknown_compute_cost} / ${row.started} starts.
        ${row.efficiency_eligible} scored starts have both costs marked measured. Charge amounts are not provided by this preview.</dd>
      <dt>Starts by declared mode</dt><dd>${modes.map(k => `${esc(k)}: ${claims.declared_modes[k]}`).join("; ")}</dd>
      <dt>Starts by evidence level</dt><dd>${levels.map(k => `${esc(k.replaceAll("_", " "))}: ${claims.evidence_levels[k]}`).join("; ")}</dd></dl>
      <details><summary>Per-task coverage and outcomes</summary><div class="arena-table" role="region" aria-label="Per-task results for ${esc(row.entrant_id)}" tabindex="0">
        <table class="table"><thead><tr><th scope="col">Task version</th><th scope="col">Starts</th><th scope="col">Resolved rate</th><th scope="col">Failed</th><th scope="col">Unfinished</th>
          <th scope="col">Receipts</th><th scope="col">Awaiting result</th><th scope="col">Revised starts</th>
          <th scope="col">Rechecked</th><th scope="col">Verdict changed</th><th scope="col">Corrected</th></tr></thead><tbody>${taskRows}</tbody></table></div></details></article>`;
  }).join("");
  return `<h2 tabindex="-1" id="arena-result-heading">Standings preview</h2>
    <p>This is the roster you selected, not a certified or complete cohort. Reads are consistent per document, not a sealed snapshot.</p>
    <p>Verification and participation are stored writer claims. Participation labels do not establish human-only work, autonomy, or ability. Missing results remain unfinished starts. Ties share a rank and are listed by entrant ID.</p>
    ${rows}<details><summary>Preview provenance</summary><dl class="arena-meta"><dt>Roster digest</dt><dd><code>${esc(report.roster_digest)}</code></dd>
      <dt>Source digest</dt><dd><code>${esc(report.source_digest)}</code></dd></dl><p>Digests identify the read inputs; they are not attestations or an anonymous export.</p></details>`;
}

async function renderArenaPreview() {
  setCrumbs([{ label: "Admin", href: "#/admin" }]);
  if (!state.me?.user?.is_admin || !state.me.arena_preview) {
    view.innerHTML = '<section class="panel"><h2>Arena preview unavailable</h2><p>This admin preview is not enabled for this session.</p></section>';
    return;
  }
  view.innerHTML = `<section class="arena-preview"><h2>Arena standings preview</h2>
    <p>Inspect stored results with an explicit roster. This page cannot start attempts, execute benchmarks, or publish standings.</p>
    <p>Roster identifiers and results are private admin data. This page does not save them to browser storage.</p>
    <div class="panel"><button type="button" id="arena-load">Load editions</button> <button type="button" id="arena-next" hidden>Next page</button>
      <p class="muted small">Up to 20 editions per request. Pages are not a snapshot; reload to see editions inserted behind the current page.</p>
      <label>Edition / frozen policy <select id="arena-edition" disabled><option value="">Load editions first</option></select></label>
      <div id="arena-policy"></div>
      <form id="arena-form" autocomplete="off"><label for="arena-roster">Entrant IDs (one per line)</label>
        <textarea id="arena-roster" rows="5" maxlength="8256" autocomplete="off" spellcheck="false" autocapitalize="none" aria-describedby="arena-roster-help"></textarea>
        <p class="muted small" id="arena-roster-help">1–64 unique IDs, up to 128 entrant/task cells and 512 admitted starts. Use only the roster you intend to inspect.</p>
        <button id="arena-submit" type="submit" disabled>Load standings preview</button>
      </form><p id="arena-status" role="status" aria-live="polite"></p></div><div id="arena-results"></div></section>`;
  const root = view.querySelector(".arena-preview");
  const find = id => root.querySelector(`#arena-${id}`);
  let editions = [], after = null, busy = false, generation = 0, denied = false;
  const present = () => root.isConnected;
  const status = message => { find("status").textContent = message; };
  const selected = () => editions.find(item => item.id === find("edition").value);
  const clear = () => { generation++; find("results").replaceChildren(); };
  const buttons = value => {
    busy = value;
    for (const name of ["load", "next", "submit"]) find(name).setAttribute("aria-disabled", String(value || denied));
  };
  const failure = error => {
    clear();
    if (error?.status === 401 || error?.status === 403) {
      denied = true;
      if (state.me) state.me.arena_preview = false;
      editions = []; after = null;
      find("edition").replaceChildren();
      find("next").hidden = true;
      for (const control of root.querySelectorAll("input,select,textarea,button")) control.disabled = true;
      find("roster").value = "";
      find("policy").replaceChildren();
      status("Admin access is no longer available. Sign in again to continue.");
    } else if (error?.name === "AbortError") status("The preview request timed out. Try again.");
    else if (error?.status === 404) status("This edition or preview is unavailable. Reload the editions to try again.");
    else if (error?.status === 409) status("The stored data cannot produce this complete preview. No partial results are shown.");
    else status("The preview could not be loaded. Check the selection and try again.");
  };
  find("edition").onchange = () => {
    clear();
    find("policy").innerHTML = arenaPolicy(selected());
    find("submit").disabled = !arenaPolicyReady(selected());
    status("Selection changed. Load a new standings preview.");
  };
  find("roster").oninput = () => { clear(); status("Roster changed. Load a new standings preview."); };
  async function request(path, body) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 30000);
    try { return await api(path, { method: "POST", body: JSON.stringify(body), signal: controller.signal }); }
    finally { clearTimeout(timeout); }
  }
  async function load(cursor) {
    if (busy || denied) return;
    clear();
    const version = generation;
    buttons(true);
    find("edition").disabled = true;
    find("roster").disabled = true;
    find("submit").disabled = true;
    status("Loading editions…");
    try {
      const reply = await request("/api/admin/arena/editions-preview", { after: cursor });
      if (!present() || version !== generation) return;
      if (!Array.isArray(reply.editions) || reply.editions.length > 20 || reply.execution_enabled !== false
          || reply.consistency !== "per-page" || !arenaInteger(reply.unreadable, 20)
          || reply.editions.length + reply.unreadable > 20 || reply.editions.some(e => typeof e.id !== "string" || !/^[a-z0-9][a-z0-9_-]{0,127}$/.test(e.id))) throw new Error("Invalid editions");
      editions = reply.editions;
      after = reply.next;
      find("edition").innerHTML = '<option value="">Choose an edition</option>' + editions.map(e => `<option value="${esc(e.id)}">${esc(e.id)} (${esc(e.state)})</option>`).join("");
      find("policy").replaceChildren();
      find("next").hidden = after == null;
      status((editions.length ? `Loaded ${editions.length} editions on this page.` : "No readable editions on this page.")
        + (reply.unreadable ? ` ${reply.unreadable} unreadable edition records were omitted; use Next page if available.` : ""));
    } catch (error) { if (present() && (version === generation || [401, 403].includes(error?.status))) failure(error); }
    finally {
      if (present()) {
        buttons(false);
        find("edition").disabled = denied || !editions.length;
        find("roster").disabled = denied;
        find("submit").disabled = denied || !arenaPolicyReady(selected());
      }
    }
  }
  find("load").onclick = () => load(null);
  find("next").onclick = () => load(after);
  find("form").onsubmit = async event => {
    event.preventDefault();
    if (busy || denied || !arenaPolicyReady(selected())) return;
    clear();
    const edition = selected(), entrants = find("roster").value.split(/\r?\n/).map(x => x.trim()).filter(Boolean);
    if (!entrants.length || entrants.length > 64 || new Set(entrants).size !== entrants.length
        || entrants.some(x => !/^[A-Za-z0-9_-]{1,128}$/.test(x)) || entrants.length * edition.policy.task_versions.length > 128) {
      status("Enter 1–64 unique entrant IDs using letters, digits, underscores or hyphens, within 128 entrant/task cells.");
      find("roster").focus();
      return;
    }
    const version = generation;
    buttons(true);
    status("Loading standings preview…");
    try {
      const reply = await request(`/api/admin/arena/editions/${encodeURIComponent(edition.id)}/standings-preview`, { entrant_ids: entrants });
      if (!present() || version !== generation) return;
      const html = arenaReport(reply.preview, edition, entrants);
      find("results").innerHTML = html;
      status(`Loaded ${entrants.length} entrant results.`);
      find("result-heading").focus();
    } catch (error) { if (present() && (version === generation || [401, 403].includes(error?.status))) failure(error); }
    finally { if (present()) buttons(false); }
  };
}
