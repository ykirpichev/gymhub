"use strict";

// Rank only public catalog entries. A prediction is evidence of interest, not
// completion. Reading history and reminders stay in this browser.
const paperQueue = (() => {
  const key = () => state.guest || !state.me?.user?.uid ? "gymhub:guest:v1:paper-reminders"
    : "gymhub:paper-reminders:v1:" + encodeURIComponent(state.me.user.uid);
  const href = id => (state.guest ? "/guest" : "") + "#/papers/" + id;
  const day = date => [date.getFullYear(), date.getMonth()+1, date.getDate()]
    .map(n => String(n).padStart(2,"0")).join("");
  function tomorrow() {
    const date = new Date();
    date.setHours(0,0,0,0);
    date.setDate(date.getDate()+1);
    return date;
  }
  function reminders() {
    try {
      const data = JSON.parse(localStorage.getItem(key()));
      return Object.fromEntries(Object.entries(data).filter(([id,date]) =>
        /^[a-z0-9-]+$/.test(id) && typeof date === "string" && /^\d{8}$/.test(date)));
    } catch { return {}; }
  }
  // A reader can spend the night on another page. Update the navigation
  // without polling, even if Home and Papers are both unmounted.
  let timer;
  function badge() {
    clearTimeout(timer);
    const link = document.getElementById("nav-papers");
    if (!link) return;
    const dates = Object.values(reminders());
    const today = day(new Date());
    const due = dates.some(date => date <= today);
    link.toggleAttribute("data-reminder", due);
    if (due) link.setAttribute("aria-label", "Papers · Reading reminder due");
    else link.removeAttribute("aria-label");
    if (dates.some(date => date > today)) timer = setTimeout(refresh, tomorrow().getTime()-Date.now()+50);
  }
  function refresh() {
    badge();
    window.dispatchEvent(new Event("paperreminders"));
  }
  window.addEventListener("storage", event => {
    if (event.key === key() || event.key === null) refresh();
  });
  function schedule(id, date) {
    const data = reminders();
    if (date) data[id] = date;
    else delete data[id];
    try {
      if (Object.keys(data).length) localStorage.setItem(key(), JSON.stringify(data));
      else localStorage.removeItem(key());
      refresh();
      return true;
    } catch { return false; }
  }
  function opened(id) {
    if (Object.hasOwn(reminders(),id)) schedule(id, null);
  }

  // Use a floating local time, so an imported event stays at 9 am. The
  // invitation contains a public paper link and no account or notebook data.
  function calendar({card, date, minutes}) {
    const url = new URL(href(card.id), location.origin).href;
    const title = card.title.replace(/[\r\n]+/g," ").replace(/[\\,;]/g, c => "\\" + c);
    const stamp = new Date().toISOString().replace(/[-:]/g,"").split(".")[0]+"Z";
    const lines = ["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//GymHub//Paper reading//EN",
      "BEGIN:VEVENT","UID:"+card.id+"-"+date+"@"+location.hostname,"DTSTAMP:"+stamp,
      "DTSTART:"+date+"T090000","DURATION:PT"+(Number.isInteger(minutes) && minutes > 0 ? minutes : 15)+"M","SUMMARY:Read "+title,
      "DESCRIPTION:Open in GymHub "+url,"URL:"+url,"BEGIN:VALARM","ACTION:DISPLAY",
      "TRIGGER:PT0M","DESCRIPTION:Read "+title,"END:VALARM","END:VEVENT","END:VCALENDAR",""];
    return "data:text/calendar;charset=utf-8," + encodeURIComponent(lines.join("\r\n"));
  }

  // Prefer a specific follow-up over a broad topic match when available.
  const followUps = new Map([
    ["flash-attention", "stridekv"],
    ["stridekv", "loopserve"],
    ["loopserve", "omegaloop"],
    ["rsi-compass", "rsi-drift"],
    ["rsi-drift", "rsi-token-efficiency"]
  ]);

  function rank(entries, current, dates) {
    const history = research.read();
    const topics = new Map();
    const seen = new Set();
    let latest;
    const rows = entries.map(entry => {
      const {card, progress, finishedAt} = entry;
      const {saved, time} = paperStudy.activity(card.id);
      const result = history["papers/"+card.id];
      const attempt = result?.arxiv === card.arxiv ? result : null;
      const missed = attempt?.ok === false;
      const finished = progress === "done" || card.id === current?.id;
      if (finished) seen.add(card.arxiv);
      const at = finishedAt || time || attempt?.at || 0;
      if (finished && (!latest || at > latest.at)) latest = {card, at};
      const weight = card.id === current?.id ? 6 : finished ? 4 : missed ? 3 : saved ? 2 : at ? 1 : 0;
      if (weight) for (const topic of entry.topics) {
        const prior = topics.get(topic);
        if (!prior || weight > prior.weight || (weight === prior.weight && at > prior.at))
          topics.set(topic, {weight, at, title:card.title, missed:missed && !finished});
      }
      return {...entry, saved, at};
    });
    if (current) seen.add(current.arxiv);
    const previous = current || latest?.card;
    const today = day(new Date());
    const candidates = [];
    for (const row of rows) {
      const {card, saved, progress} = row;
      if (!/^[a-z0-9-]+$/.test(card.id) || seen.has(card.arxiv) || (card.status && card.status !== "published")) continue;
      seen.add(card.arxiv);
      const date = Object.hasOwn(dates,card.id) ? dates[card.id] : null;
      const due = date && date <= today;
      const source = row.topics.map(t => topics.get(t)).filter(s => s && s.title !== card.title)
        .sort((a,b) => b.weight-a.weight || b.at-a.at)[0];
      const resume = progress === "started";
      const follows = followUps.get(previous?.id) === card.id;
      const reason = due ? "Reading reminder" : saved ? "Saved for later" : resume ? "Continue reading" :
        follows ? "Related to " + previous.title :
        source ? (source.missed ? "Practice a concept from " : "Related to ") + source.title :
        "Explore " + paperPaths.topicLabel(row.topics[0]);
      // Home already features FlashAttention. Leave room for other topics on a first visit.
      const fallback = card.flash && view.querySelector(".goal-home .paper-feature") ? -1 : 0;
      const score = due ? 10 : current && follows ? 9 : saved ? 8 : resume ? 7 :
        follows ? 5 : source?.weight || fallback;
      candidates.push({...row, reason, date, due, resume, score, recent: saved || resume ? row.at : source?.at || 0});
    }
    return candidates.sort((a,b) => b.score-a.score || b.recent-a.recent);
  }

  async function mount(root, current = null, entries = null) {
    if (!root || root.dataset.mounted) return;
    root.dataset.mounted = "1";
    const scope = key();
    entries ??= await paperPaths.entries();
    if (!root.isConnected || scope !== key()) return;
    root.innerHTML = `<section class="paper-queue" aria-label="Up next">
      <div class="pq-week"></div><div class="pq-content"></div>
    </section>`;
    const content = root.querySelector(".pq-content");
    const updateGoal = paperGoal.mount(root.querySelector(".pq-week"), entries);
    function draw() {
      if (!root.isConnected || scope !== key()) return;
      const rows = rank(entries, current, reminders());
      const picks = rows.slice(0, current ? 1 : 3);
      const pending = current ? [] : rows.filter(row => row.date && row !== picks[0]);
      const first = picks[0];
      updateGoal(first?.card);
      if (!first) {
        content.innerHTML = current ? '<p class="small">You’re caught up. <a href="#/papers">Browse papers →</a></p>' : "";
        return;
      }
      const {card, reason, minutes, resume, due} = first;
      function action(row) {
        const {card, date, due} = row;
        if (!date) return '<button type="button" data-remind="'+card.id+'">Remind me tomorrow</button>';
        return (due ? "" : `<span>Tomorrow in GymHub · This browser</span>
          <a download="gymhub-${card.id}.ics" href="${esc(calendar(row))}">Add to calendar · 9 AM</a>`) +
          `<button type="button" data-cancel="${card.id}">${due ? "Dismiss" : "Cancel reminder"}</button>`;
      }
      content.innerHTML = `<div class="pq-main">
          <h2>${studioIcon(due ? "calendar" : "book")} Up next</h2>
          <div class="pq-meta">${esc(reason)}${minutes ? " · "+esc(minutes)+" min" : ""}</div>
          <h3>${esc(card.title)}</h3>
          ${card.blurb ? `<p>${esc(card.blurb)}</p>` : ""}
          <div class="pq-actions">
            <a class="button primary" href="${href(card.id)}">${resume ? "Continue" : "Start reading"} →</a>
            ${action(first)}
          </div>
        </div>
        ${picks.length > 1 ? `<div class="pq-more"><b>Also recommended</b>
          ${picks.slice(1).map(row => `<a href="${href(row.card.id)}">
            <strong>${esc(row.card.title)} →</strong>
            <small>${esc(row.reason)}${row.minutes ? " · "+esc(row.minutes)+" min" : ""}</small>
          </a>`).join("")}</div>` : ""}
        ${pending.length ? `<div class="pq-pending"><b>Reading reminders</b>
          ${pending.map(row => `<div class="pq-actions"><a href="${href(row.card.id)}">${esc(row.card.title)}</a>
            ${row.due ? "Due now" : ""}${action(row)}</div>`).join("")}</div>` : ""}
        <div class="pq-status" role="status"></div>`;
    }
    root.onclick = event => {
      const button = event.target.closest("[data-remind],[data-cancel]");
      if (!button || key() !== scope) return;
      const {remind, cancel} = button.dataset;
      if (!schedule(remind || cancel, remind ? day(tomorrow()) : null)) {
        content.querySelector("[role=status]").textContent = "Couldn’t save the change. Check your browser storage.";
        return;
      }
      const status = content.querySelector("[role=status]");
      status.textContent = remind ? "Reminder set for tomorrow." : "Reminder removed.";
      root.querySelector(remind ? "[data-cancel]" : ".button")?.focus({preventScroll:true});
    };
    window.addEventListener("paperreminders", draw);
    state.disposers.push(() => window.removeEventListener("paperreminders", draw));
    draw();
  }

  return {mount, opened, badge};
})();
