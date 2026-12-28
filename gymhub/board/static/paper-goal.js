"use strict";

// Count unique papers by local calendar week. Calendar arithmetic also handles
// the shorter and longer weeks around daylight saving changes.
const paperGoal = (() => {
  const key = () => state.guest || !state.me?.user?.uid ? "gymhub:guest:v1:paper-goal"
    : "gymhub:paper-goal:v1:" + encodeURIComponent(state.me.user.uid);
  const label = date => date.toLocaleDateString(undefined, {month:"short", day:"numeric"});
  const count = n => n + (n === 1 ? " paper" : " papers");

  function week(today, offset) {
    const start = new Date(today);
    start.setHours(0,0,0,0);
    start.setDate(start.getDate() - (start.getDay()+6)%7 + offset*7);
    return start;
  }

  function mount(root, entries) {
    const scope = key();
    const prefix = paperPaths.progressPrefix();
    const options = Array.from({length:7}, (_,i) => `<option value="${i+1}">${count(i+1)}</option>`);
    root.innerHTML = `<div class="pq-week-line">
        <strong>${studioIcon("target")} Weekly reading goal</strong>
        <select aria-label="Weekly reading goal">${options.join("")}<option value="0">No goal</option></select>
      </div>
      <div class="pq-week-track">
        <div role="progressbar" aria-label="Papers finished this week" aria-valuemin="0"></div>
        <b></b>
      </div>
      <div class="pq-week-line">
        <span role="status"></span>
        <details><summary>Reading history</summary><div></div></details>
      </div>
      <span class="pq-week-error" role="alert"></span>
      <div data-reading-email></div>`;
    const select = root.querySelector("select");
    const bar = root.querySelector("[role=progressbar]");
    const total = root.querySelector(".pq-week-track b");
    const status = root.querySelector("[role=status]");
    const detail = root.querySelector("details").querySelector("div");
    const error = root.querySelector("[role=alert]");
    const updateEmail = readingEmail.mount(root.querySelector("[data-reading-email]"));
    let timer, next;

    function render() {
      clearTimeout(timer);
      if (!root.isConnected || scope !== key()) return;
      const today = new Date();
      const monday = week(today,1);
      timer = setTimeout(render, monday - today + 50);
      const {history, temporary} = paperPaths.readingHistory(entries);
      let target = 3;
      try {
        const stored = localStorage.getItem(scope);
        if (/^[0-7]$/.test(stored)) target = Number(stored);
      } catch { /* Progress can still be tracked until reload. */ }
      if (temporary) error.textContent = "Storage unavailable. New reading progress lasts until reload.";
      select.value = String(target);
      const weeks = Array.from({length:4}, (_,i) => ({start:week(today,-i), papers:new Map()}));
      for (const record of history) {
        const bucket = weeks.find(w => record.at >= w.start);
        if (bucket && !bucket.papers.has(record.id)) bucket.papers.set(record.id,record);
      }
      const current = weeks[0].papers;
      const n = current.size;
      const remaining = target-n;
      const met = target > 0 && remaining <= 0;
      root.classList.toggle("pq-met", met);
      total.textContent = target ? n+" of "+count(target) : count(n)+" this week";
      bar.hidden = !target;
      if (target) {
        bar.setAttribute("aria-valuemax",target);
        bar.setAttribute("aria-valuenow",Math.min(n,target));
        bar.setAttribute("aria-valuetext",total.textContent);
        bar.innerHTML = Array.from({length:target}, (_,i) => `<i class="${i<n ? "filled" : ""}"></i>`).join("");
      }
      status.textContent = !target ? "Choose a target any time." :
        met ? "✓ Goal met" + (n > target ? " · "+count(n-target)+" beyond your goal" : " for this week!") :
        remaining === 1 && next && !current.has(next.arxiv || next.id) ? "Finish "+next.title+" to reach your goal." :
        n ? count(remaining)+" to go this week." : "Finish your first paper this week.";
      detail.innerHTML = `<ol>${weeks.map(({start,papers},i) => {
        const end = new Date(start);
        end.setDate(start.getDate()+6);
        return `<li><div><b>${i ? "" : "This week · "}${esc(label(start))} – ${esc(label(end))}</b>
          <span>${count(papers.size)}</span></div>
          ${[...papers.values()].map(({title,at}) => `<div><span>${esc(title)}</span><time>${esc(label(new Date(at)))}</time></div>`).join("")}</li>`;
      }).join("")}</ol>
      <small>Each paper counts once per week, Monday through Sunday. Finish a guide or choose Finish reading in the companion. Your reading history stays in this browser.</small>`;
      const start = weeks[0].start;
      const pad = value => String(value).padStart(2,"0");
      updateEmail({
        week: [start.getFullYear(),pad(start.getMonth()+1),pad(start.getDate())].join("-"),
        goal: target, completed: n,
        paper: next && !current.has(next.arxiv || next.id) ? next.id : null
      });
    }
    select.onchange = () => {
      if (scope !== key()) return;
      try {
        localStorage.setItem(scope, select.value);
        error.textContent = "";
      } catch {
        error.textContent = "Couldn’t save your goal. Check your browser storage.";
      }
      window.dispatchEvent(new Event("paperprogress"));
    };
    const sync = e => {
      if (e.key === null || e.key === scope || e.key.startsWith(prefix)) render();
    };
    window.addEventListener("storage",sync);
    window.addEventListener("paperprogress",render);
    state.disposers.push(() => {
      clearTimeout(timer);
      window.removeEventListener("storage",sync);
      window.removeEventListener("paperprogress",render);
    });
    return card => { next = card; render(); };
  }

  return {mount};
})();
