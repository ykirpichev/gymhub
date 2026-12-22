"use strict";

// The paper and notebook stay in this browser. Only the board can schedule
// the new coding check. The optional learning pilot has its own clock.
const flashJourney = (() => {
  const cpu = "#/gym/flash-attention/shard_merge";
  const check = "#/review/flash-attention/shard_merge/week";
  const matches = (gym, slug) => gym === "flash-attention" && slug === "shard_merge";
  // A guest can run the examples in the browser. Only the hidden tests need an account.
  const link = guest => guest ? "/gyms/flash-attention/shard_merge" : cpu;
  const label = guest => guest ? "Code the merge in your browser →" : "Code the merge on CPU →";

  function message(week) {
    if (!week && state.guest) return "Sign in and pass the hidden tests to unlock a new coding problem seven days later.";
    if (!week) return "Pass the CPU tests to unlock a new coding problem seven days later.";
    if (week.passed_at) return "Seven-day check passed " + (week.first_ok ? "on the first submission." : "after a retry.");
    if (week.ready) return week.first_ok === false ? "Your seven-day check is ready to retry." : "Your seven-day check is ready.";
    const due = new Date(week.due_at * 1000).toLocaleString(undefined, {dateStyle:"medium", timeStyle:"short"});
    return "Your seven-day check opens " + due + ".";
  }

  function status(week) {
    return esc(message(week)) + (week?.ready && state.me?.can_run
      ? ' <a href="' + check + '">' + (week.first_ok === false ? "Retry" : "Start") + ' without hints →</a>' : "");
  }

  function home(week) {
    if (!week || week.passed_at) return "";
    return `<section class="panel flash-week"><div><b>FlashAttention · CPU merge passed</b>
      <p>${status(week)}</p></div></section>`;
  }

  function exercise(host, week) {
    host.querySelector(".flash-course-link")?.remove();
    host.insertAdjacentHTML("afterbegin", `<p class="flash-course-link small">
      <a href="${esc(paperStudy.resume("flash-attention"))}">← FlashAttention paper</a> · Python · 12 min<br>
      ${status(week)}</p>`);
  }
  return {check, matches, link, label, message, status, home, exercise};
})();
