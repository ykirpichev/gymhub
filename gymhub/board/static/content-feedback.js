"use strict";

// "Comment on this page": select text (optional), say what is wrong or unclear, and the board files a GitHub
// issue for the agents that improve the content (gymhub/board/feedback.py). Admins' comments are filed at
// once; learners' comments are checked first. Uses app.js's api(), esc() and state.
(function contentFeedback() {
  if (state.guest) return;
  const choice = document.createElement("dialog");
  choice.className = "content-comment feedback-choice";
  choice.setAttribute("aria-label", "Feedback");
  choice.innerHTML = `<form method="dialog">
    <header><strong>Feedback</strong><button aria-label="Close">×</button></header>
    <button type="button" data-comment aria-describedby="comment-note"></button>
    <p class="muted small" id="comment-note">Suggest a change to the content. Your comment and any selected text may appear in a public GitHub issue.</p>
    <button type="button" data-report aria-describedby="report-note">Report a problem</button>
    <p class="muted small" id="report-note">Send a private report or review past reports. Only you and board admins can see them.</p>
  </form>`;
  const dialog = document.createElement("dialog");
  dialog.className = "content-comment";
  dialog.setAttribute("aria-label", "Comment on this page");
  dialog.innerHTML = `<form method="dialog">
      <header><strong>Comment on this page</strong><button type="button" data-close aria-label="Close">×</button></header>
      <p class="muted small" data-where></p>
      <label>Selected text <span class="muted small">(optional; select text on the page before opening this)</span>
        <textarea name="quote" rows="3" maxlength="2000"></textarea></label>
      <label>What is wrong or unclear, and what would be better?
        <textarea name="comment" rows="4" maxlength="2000" required minlength="3"
          placeholder="This step skips why we rescale by exp(m_old - m_new)…"></textarea></label>
      <p class="muted small" data-note></p>
      <div class="content-comment-actions"><span role="status" data-status></span>
        <button type="button" class="ghost" data-close>Cancel</button><button class="primary" data-send>Send</button></div>
    </form>`;
  document.body.append(choice, dialog);
  const form = dialog.querySelector("form");
  const status = dialog.querySelector("[data-status]");
  const send = dialog.querySelector("[data-send]");

  function selectedText() {
    const selection = window.getSelection();
    if (!selection || selection.isCollapsed) return "";
    const node = selection.anchorNode?.nodeType === 1 ? selection.anchorNode : selection.anchorNode?.parentElement;
    if (!node || node.closest(".content-comment, input, textarea, .editor-chat, .pair-chat, .study-chat")) return "";
    return selection.toString().trim().slice(0, 2000);
  }
  function heading() {
    const h = document.querySelector("#view h1, #view h2, .ide-title, h1");
    return (h?.textContent || document.title || "").trim().slice(0, 200);
  }
  // Opening the account menu on a phone can collapse the selection.
  const launcher = ".app-header [data-open-feedback], .ide-status [data-open-feedback]";
  let quote = "";
  document.addEventListener("pointerdown", event => {
    if (event.target.closest(".user-menu") || event.target.closest(launcher)) {
      if (!event.target.closest(".user-menu[open]")) quote = selectedText();
    } else if (!choice.open) quote = "";
  });
  document.addEventListener("click", event => {
    const button = event.target.closest(launcher);
    if (!button || !state.me) return;
    quote = selectedText() || quote;
    const menu = button.closest(".user-menu");
    if (menu) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
    choice.querySelector("[data-comment]").textContent = quote ? "Comment on selection" : "Comment on content";
    choice.showModal();
  });
  window.addEventListener("hashchange", () => {
    quote = "";
    choice.close();
    dialog.close();
  });
  choice.querySelector("[data-report]").onclick = () => {
    choice.close();
    quote = "";
    learnerReports.open();
  };
  choice.querySelector("[data-comment]").onclick = () => {
    choice.close();
    form.quote.value = quote;
    form.comment.value = "";
    status.textContent = "";
    send.disabled = false;
    const admin = state.me?.user?.is_admin;
    dialog.querySelector("[data-where]").textContent = `${heading() || "This page"} · ${location.hash || "#/"}`;
    dialog.querySelector("[data-note]").textContent = admin
      ? "Becomes a public GitHub issue right away (no name or email), for the agents that fix content."
      : "We check it, then it becomes a public GitHub issue for the people and agents who fix content. Your name and email are not included.";
    dialog.showModal();
    form.comment.focus();
  };
  dialog.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", () => dialog.close()));
  choice.addEventListener("close", () => { quote = ""; });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (form.comment.value.trim().length < 3) { status.textContent = "Say what is wrong or unclear."; return; }
    send.disabled = true;
    status.textContent = "Sending…";
    try {
      const result = await api("/api/content-feedback", { method: "POST", body: JSON.stringify({
        page: location.hash || "#/", quote: form.quote.value, comment: form.comment.value, title: heading() }) });
      status.innerHTML = esc(result.message || "Sent.") + (result.issue_url
        ? ` <a href="${esc(result.issue_url)}" target="_blank" rel="noopener">Issue #${esc(String(result.issue))}</a>` : "");
      send.textContent = "Sent";
    } catch (error) {
      status.textContent = error.message || "Could not send. Your text is still here; try again.";
      send.disabled = false;
    }
  });
  dialog.addEventListener("close", () => { send.textContent = "Send"; });
})();
