"use strict";

// "Comment on this page": select text (optional), say what is wrong or unclear, and the board files a GitHub
// issue for the agents that improve the content (gymhub/board/feedback.py). Admins' comments are filed at
// once; learners' comments are checked first. Uses app.js's api(), esc() and state.
(function contentFeedback() {
  if (state.guest) return;
  let lastQuote = "";
  const button = document.createElement("button");
  button.className = "content-comment-launch";
  button.type = "button";
  button.hidden = true;
  button.title = "Comment on this page: what is wrong or unclear becomes an issue to improve it";
  button.innerHTML = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
    stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>
    <span>Comment</span>`;
  const dialog = document.createElement("dialog");
  dialog.className = "content-comment";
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
  const launch = document.createElement("div");
  launch.className = "feedback-launch";
  launch.append(button, learnerReports.button);
  document.body.append(launch, dialog);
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
  function refresh() {
    launch.hidden = !(typeof state !== "undefined" && state.me) || dialog.open;
    button.hidden = launch.hidden;
  }
  document.addEventListener("selectionchange", () => {
    const text = selectedText();
    if (text) lastQuote = text;
    button.classList.toggle("has-selection", !!text);
    button.querySelector("span").textContent = text ? "Comment on selection" : "Comment";
  });
  window.addEventListener("hashchange", () => { lastQuote = ""; refresh(); });
  setInterval(refresh, 1500);  // the signed-in state arrives after boot
  // Keep the page's selection when the button is pressed.
  button.addEventListener("mousedown", (event) => event.preventDefault());
  button.addEventListener("click", () => {
    const quote = selectedText() || lastQuote;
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
    refresh();
    form.comment.focus();
  });
  dialog.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", () => dialog.close()));
  dialog.addEventListener("close", refresh);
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
      lastQuote = "";
    } catch (error) {
      status.textContent = error.message || "Could not send. Your text is still here; try again.";
      send.disabled = false;
    }
  });
  dialog.addEventListener("close", () => { send.textContent = "Send"; });
})();
