"use strict";

// Separate from public comments. Never inspect a selection, editor, chat or route.
const learnerReports = (() => {
  const categories = {unclear: "Confusing explanation", solution: "Incorrect solution",
    grader: "Grader problem", too_easy: "Too easy", too_hard: "Too hard"};
  const dialog = document.createElement("dialog");
  dialog.className = "content-comment learner-reports";
  dialog.setAttribute("aria-label", "Private reports");
  document.body.append(dialog);
  const mine = "/api/learner-reports";
  const queue = "/api/admin/learner-reports";
  const post = (path, body) => api(path, {method: "POST", body: JSON.stringify(body)});
  const find = selector => dialog.querySelector(selector);

  function reference() {
    const scope = state.selectionScope;
    if (scope?.report) return scope.report;
    const problem = scope?.reading;
    if (scope?.gym && problem?.slug && problem.report_version) {
      return {activity: "gym/" + scope.gym + "/" + problem.slug, version: problem.report_version};
    }
  }

  function summary(row) {
    return `<strong>${esc(categories[row.category])}</strong>
      <p class="small muted">${esc(row.activity)} · revision ${esc(row.version)}</p>
      <p>${esc(row.note)}</p>`;
  }

  function reviewControls(row) {
    if (row.status === "open") return "";
    let check = "";
    if (row.status === "verified") {
      check = `<p>You confirmed this fix on revision ${esc(row.checked_version)}.</p>`;
    } else {
      const steps = state.selectionScope?.reportOptions?.();
      const current = steps ? steps.options[steps.index] : reference();
      if (current?.activity === row.activity) {
        const change = current.version === row.version ? "Same revision as reported." : "Revision changed since your report.";
        check = `<p>${change} Check the activity before confirming.</p>
          <form data-action="verify" data-version="${esc(current.version)}">
            <button>Confirm fix on revision ${esc(current.version)}</button>
          </form>`;
      } else {
        const [kind, id, part, step] = row.activity.split("/");
        const href = kind === "gym" ? courseHref(id, part) : kind === "paper"
          ? `#/papers/${id}/${part === "quick" ? "quick" : "master"}/${step}` : "";
        check = `<p>${href ? `<a href="${esc(href)}">Open reported activity</a>` : "Open the reported step in your local plan"}.
          After checking it, return to My reports there to confirm the fix.</p>`;
      }
    }
    return `${check}<details><summary>Still having trouble?</summary>
      <form data-action="reopen"><label>What still needs attention? (optional)
        <textarea maxlength="1000" rows="2"></textarea></label>
        <button>Reopen privately</button></form></details>`;
  }

  function renderReceipt(article, row, admin) {
    const status = row.status === "resolved" ? "Resolved" : row.status;
    article.innerHTML = `
      <p><span>${esc(status)}</span> · #${esc(row.id.slice(0, 10))} · ${new Date(row.created_at * 1000).toLocaleDateString()}</p>
      ${summary(row)}
      ${row.resolution ? `<p>${row.status === "open" ? "Previous resolution" : "Resolution"}: ${esc(row.resolution)}</p>` : ""}
      ${row.reopen_count ? `<p>Reopened ${row.reopen_count}×${row.reopen_note ? " · " + esc(row.reopen_note) : ""}</p>` : ""}
      ${admin && row.status === "open" ? `<form data-action="resolve"><label>Resolution for the learner
        <textarea maxlength="1000" required></textarea></label>
        <button>Resolve privately</button></form>` : admin ? "" : reviewControls(row)}
      <span role="status"></span>`;
    for (const form of article.querySelectorAll("form")) {
      form.onsubmit = async event => {
        event.preventDefault();
        const buttons = article.querySelectorAll("button");
        for (const button of buttons) button.disabled = true;
        const action = form.dataset.action;
        const body = {receipt_revision: row.receipt_revision ?? 0};
        if (admin) body.resolution = form.querySelector("textarea").value;
        else if (action === "verify") Object.assign(body, {action, checked_version: form.dataset.version});
        else Object.assign(body, {action, note: form.querySelector("textarea").value.trim()});
        try {
          const updated = await post((admin ? queue : mine) + "/" + row.id, body);
          if (!article.isConnected) return;
          renderReceipt(article, updated, admin);
          article.focus({preventScroll:true});
          const panel = find("[data-outcomes][open] p");
          if (panel) outcomes(panel);
        } catch (error) {
          article.querySelector("[role=status]").textContent = error.message;
          for (const button of buttons) button.disabled = false;
        }
      };
    }
  }

  function show(rows, admin = false) {
    const main = find("main");
    main.replaceChildren();
    if (!rows.length) main.innerHTML = "<p>No reports here yet.</p>";
    for (const row of rows) {
      const article = document.createElement("article");
      article.tabIndex = -1;
      renderReceipt(article, row, admin);
      main.append(article);
    }
  }

  async function outcomes(panel) {
    panel.textContent = "Loading…";
    try {
      const data = await api(queue + "/outcomes");
      if (!data.ever_resolved) {
        panel.textContent = `No resolutions yet among the latest ${data.reports} reports.`;
        return;
      }
      const rate = (100 * data.reopen_rate).toFixed(1);
      const seconds = data.median_seconds_to_first_verification;
      const duration = seconds < 60 ? Math.round(seconds) + " s" : seconds < 3600
        ? Math.round(seconds / 60) + " min" : (seconds / 3600).toFixed(1) + " h";
      const time = seconds === null ? "No confirmations yet." :
        `Median time to first confirmation · ${duration} (${data.ever_verified} confirmed at least once)`;
      panel.textContent = `Latest reports across the board · ${data.reports}\n` +
        `Resolved at least once · ${data.ever_resolved}\nCurrently verified · ${data.currently_verified}\n` +
        `Reopened at least once · ${data.reopened} of ${data.ever_resolved} (${rate}%)\n${time}`;
    } catch (error) { panel.textContent = error.message; }
  }

  async function list(admin) {
    find("main").innerHTML = "<p>Loading…</p>";
    const loading = find("main p");
    try {
      const rows = await api(admin ? queue : mine);
      if (!loading.isConnected) return;
      show(rows, admin);
      if (admin) {
        find("main").insertAdjacentHTML("afterbegin", `<details data-outcomes>
          <summary>Recent report outcomes</summary><p role="status"></p></details>`);
        const details = find("[data-outcomes]");
        details.ontoggle = () => { if (details.open) outcomes(details.querySelector("p")); };
      }
    } catch (error) { loading.textContent = error.message; }
  }

  function compose(ref, draft = {}, steps) {
    find("main").innerHTML = `<form><label>Report a problem
      <select name="category">${Object.entries(categories).map(([k, label]) => `<option value="${k}">${label}</option>`).join("")}</select></label>
      ${steps ? `<label>Paper step<select name="step" required>
        <option value="">Choose a step</option>
        ${steps.options.map((step, i) => `<option value="${i}">${esc(step.title)}</option>`).join("")}
      </select></label>` : ""}
      <label>Details (optional)<textarea rows="4" maxlength="2000"></textarea></label>
      <button class="primary">Preview private report</button></form>`;
    find("[name=category]").value = draft.category || "unclear";
    if (steps) find("[name=step]").selectedIndex = steps.index + 1;
    find("textarea").value = draft.note || "";
    find("form").onsubmit = event => {
      event.preventDefault();
      if (steps) steps.index = find("[name=step]").selectedIndex - 1;
      const {activity, version} = steps ? steps.options[steps.index] : ref;
      const report = {activity, version, category: find("[name=category]").value, note: find("textarea").value.trim()};
      find("main").innerHTML = `<article>${summary(report)}
        <p class="small">Only the details above and your account ID go to the board. Leave out personal information.</p>
        <button data-edit>Edit</button> <button class="primary" data-submit>Send privately</button>
        <p role="status"></p></article>`;
      find("[data-edit]").onclick = () => compose(ref, report, steps);
      const send = find("[data-submit]");
      send.onclick = async () => {
        send.disabled = true;
        try {
          const receipt = await post(mine, report);
          if (send.isConnected) show([receipt]);
        } catch (error) {
          if (!send.isConnected) return;
          find("[role=status]").textContent = error.message || "Could not send. Your draft is still here.";
          send.textContent = "Retry";
          send.disabled = false;
        }
      };
    };
  }

  function open() {
    const ref = reference();
    const steps = state.selectionScope?.reportOptions?.();
    dialog.innerHTML = `<header><strong>Private reports</strong><button aria-label="Close">×</button></header>
      <p class="small muted">Visible to you and board admins only. Private reports stay off GitHub.</p>
      <main></main><footer><button data-mine>My reports</button>
      ${ref || steps ? "<button data-new>New report</button>" : ""}
      ${state.me.user.is_admin ? "<button data-inbox>Admin inbox</button>" : ""}</footer>`;
    find("header button").onclick = () => dialog.close();
    find("[data-mine]").onclick = () => list(false);
    if (find("[data-inbox]")) find("[data-inbox]").onclick = () => list(true);
    if (ref || steps) {
      find("[data-new]").onclick = () => compose(ref, {}, steps);
      compose(ref, {}, steps);
    } else list(false);
    dialog.showModal();
  }
  dialog.onclose = () => dialog.replaceChildren();
  window.addEventListener("hashchange", () => dialog.close());
  return {open};
})();
