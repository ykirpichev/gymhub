"use strict";

// Separate from public comments. Never inspect a selection, editor, chat or route.
const learnerReports = (() => {
  const categories = {unclear: "Confusing explanation", solution: "Incorrect solution",
    grader: "Grader problem", too_easy: "Too easy", too_hard: "Too hard"};
  const button = document.createElement("button");
  button.className = "content-comment-launch";
  button.textContent = "Report";
  button.title = "Report a problem or view private reports";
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

  function show(rows, admin = false) {
    find("main").innerHTML = rows.map(row => `<article>
      <p>${esc(row.status)} · #${esc(row.id.slice(0, 10))} · ${new Date(row.created_at * 1000).toLocaleDateString()}</p>
      ${summary(row)}${row.resolution ? `<p>Resolution: ${esc(row.resolution)}</p>` : ""}
      ${admin ? `<form data-key="${esc(row.id)}"><label>Resolution for the learner
        <textarea maxlength="1000" required></textarea></label>
        <button>Resolve privately</button><span role="status"></span></form>` : ""}
    </article>`).join("") || "<p>No reports here yet.</p>";
    for (const form of dialog.querySelectorAll("[data-key]")) {
      form.onsubmit = async event => {
        event.preventDefault();
        const submit = form.querySelector("button");
        submit.disabled = true;
        try {
          await post(queue + "/" + form.dataset.key, {resolution: form.querySelector("textarea").value});
          form.textContent = "Resolved";
        } catch (error) {
          form.querySelector("span").textContent = error.message;
          submit.disabled = false;
        }
      };
    }
  }

  async function list(admin) {
    find("main").innerHTML = "<p>Loading…</p>";
    const loading = find("main p");
    try {
      const rows = await api(admin ? queue : mine);
      if (loading.isConnected) show(rows, admin);
    } catch (error) { loading.textContent = error.message; }
  }

  function compose(ref, draft = {}) {
    find("main").innerHTML = `<form><label>Report a problem
      <select>${Object.entries(categories).map(([k, label]) => `<option value="${k}">${label}</option>`).join("")}</select></label>
      <label>Details (optional)<textarea rows="4" maxlength="2000"></textarea></label>
      <button class="primary">Preview private report</button></form>`;
    find("select").value = draft.category || "unclear";
    find("textarea").value = draft.note || "";
    find("form").onsubmit = event => {
      event.preventDefault();
      const report = {...ref, category: find("select").value, note: find("textarea").value.trim()};
      find("main").innerHTML = `<article>${summary(report)}
        <p class="small">Only the details above and your account ID go to the board. Leave out personal information.</p>
        <button data-edit>Edit</button> <button class="primary" data-submit>Send privately</button>
        <p role="status"></p></article>`;
      find("[data-edit]").onclick = () => compose(ref, report);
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

  button.onclick = () => {
    const ref = reference();
    dialog.innerHTML = `<header><strong>Private reports</strong><button aria-label="Close">×</button></header>
      <p class="small muted">Visible to you and board admins only. Private reports stay off GitHub.</p>
      <main></main><footer><button data-mine>My reports</button>
      ${ref ? "<button data-new>New report</button>" : ""}
      ${state.me.user.is_admin ? "<button data-inbox>Admin inbox</button>" : ""}</footer>`;
    find("header button").onclick = () => dialog.close();
    find("[data-mine]").onclick = () => list(false);
    if (find("[data-inbox]")) find("[data-inbox]").onclick = () => list(true);
    if (ref) {
      find("[data-new]").onclick = () => compose(ref);
      compose(ref);
    } else list(false);
    dialog.showModal();
  };
  dialog.onclose = () => dialog.replaceChildren();
  window.addEventListener("hashchange", () => dialog.close());
  return {button};
})();
