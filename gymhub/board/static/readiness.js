"use strict";

// Activity dates use UTC. Weekly checks use the same placement prompts for comparability.
const readiness = (() => {
  const day = ms => Math.floor(ms / 86400000);
  const week = () => Math.floor((day(Date.now()) + 3) / 7);
  function storage(gym, version) { return roundReview.key(gym) + ":weekly:" + version; }
  function history(gym, version) {
    try {
      const data = JSON.parse(localStorage.getItem(storage(gym, version)));
      if (Array.isArray(data)) return data.filter(x => Number.isInteger(x?.week) && Number.isInteger(x.right));
    } catch {}
    return [];
  }
  function weekly(gym, version, right) {
    const rows = history(gym, version);
    if (rows.some(x => x.week === week())) return "This week’s first score is already recorded.";
    try {
      localStorage.setItem(storage(gym, version), JSON.stringify([...rows, {week:week(),right}].slice(-52)));
      return "Weekly result saved.";
    } catch { return "Storage unavailable. This score is only visible now."; }
  }
  function stats(rows) {
    const initial = new Map(), corrected = new Set(), wins = new Set();
    let assisted = 0, later = 0;
    for (const r of rows) {
      if (r.assisted) { assisted++; continue; }
      if (!initial.has(r.slug)) initial.set(r.slug, r.ok);
      if (r.ok) {
        wins.add(r.slug);
        if (!initial.get(r.slug)) corrected.add(r.slug);
        if (r.delayed) later++;
      }
    }
    return {checked:initial.size, first:[...initial.values()].filter(Boolean).length,
      corrected:corrected.size, wins:wins.size, assisted, later};
  }
  function streak(rows) {
    const days = new Set(rows.map(r => day(r.at)));
    let d = day(Date.now());
    if (!days.has(d)) d--;
    let count = 0;
    while (days.has(d--)) count++;
    return count;
  }
  function render(gym, course, form) {
    const rows = roundReview.read(gym);
    const today = day(Date.now());
    const base = "#/gym/" + encodeURIComponent(gym);
    const weeklyRows = history(gym, form.version);
    const latest = weeklyRows.find(r => r.week === week());
    const best = Math.max(0, ...weeklyRows.map(r => r.right));
    const checked = course.problems.filter(p => ["answer","choice","code"].includes(p.kind));
    const drills = checked.filter(p => p.kind !== "code" && p.difficulty === "easy");
    const daily = drills[today % drills.length];
    const key = roundReview.key(gym) + ":streak";
    let optIn = false;
    try { optIn = localStorage.getItem(key) === "on"; } catch {}
    const link = p => `<a href="${base}/${encodeURIComponent(p.slug)}">${esc(p.title)} →</a>`;
    setCrumbs([["Learn","#/gyms"], [course.gym.title,base], ["Readiness",null]]);
    view.innerHTML = `<div class="question-page diagnostic">
      <a href="${base}">← Course</a>
      <section class="panel"><h1>Practice readiness</h1>
        ${course.diagnostic?.mock ? `<p><a href="${mockPlan.url(gym)}">My mock study plan →</a></p>` : ""}
        <p>${new Set(rows.filter(r => today-day(r.at)<7).map(r => day(r.at))).size} active days in the past week · ${mistakeBook.link()}</p>
        <label><input id="show-streak" type="checkbox" ${optIn?"checked":""}> Show daily streak</label>
        <span id="streak" ${optIn?"":"hidden"}>${streak(rows)} days</span>
        ${daily ? `<p>${rows.some(x=>x.slug===daily.slug && x.ok && day(x.at)===today)?"Daily drill complete":"Daily drill"} · ${link(daily)}</p>` : ""}
        <h2>Weekly challenge</h2>
        <p>One question per topic from the diagnostic. Same set each week. Only your first score each Monday–Sunday counts. Dates use UTC.</p>
        <p>${latest ? "This week · "+latest.right+" / "+form.topics.length : `<a class="button primary" href="${base}/diagnostic/weekly">Try this week’s check →</a>`}
        ${weeklyRows.length ? " · Personal best "+best+" / "+form.topics.length : ""}</p>
        <details><summary>How to read these results</summary><p>This browser keeps up to 500 recent graded exercise attempts for your account. Diagnostic results are separate. First tries and corrections use attempts without recorded help. A delayed success is a correct retry on or after its review date.</p>
        <p>Hints, revealed answers and tutor requests on the current page count as assistance. Outside help is unknown. Earn a topic badge by solving two different activities without recorded help. Counts describe practice, not qualification.</p></details>
        <p role="status"></p>
      </section>
      ${course.gym.tracks.map(t => {
        const pool = checked.filter(p => p.track === t.name);
        const ids = new Set(pool.map(p=>p.slug));
        const attempts = rows.filter(r => ids.has(r.slug));
        const s = stats(attempts);
        const last = attempts.at(-1);
        const transfer = course.problems.find(p => p.track === t.name && p.slug.startsWith("transfer_")
          && !exerciseState(course.progress, course.tests_changed, p).solved);
        const still = new Set();
        for (const r of attempts) {
          if (!r.ok) still.add(r.slug);
          else if (!r.assisted) still.delete(r.slug);
        }
        const done = new Set(attempts.filter(r=>r.ok && !r.assisted).map(r=>r.slug));
        const next = pool.find(p=>still.has(p.slug)) || pool.find(p=>!done.has(p.slug) && p !== transfer) || pool[0];
        return `<section class="panel readiness-topic">
          <h2>${esc(t.name)} ${s.wins>=2?'<span class="badge good">Two solves ✓</span>':""}</h2>
          ${last ? `<p>First tries · ${s.first} / ${s.checked} correct · ${s.corrected} corrected</p>
            <p>${s.assisted} assisted attempt${s.assisted === 1 ? "" : "s"} · ${s.later} delayed success${s.later === 1 ? "" : "es"}</p>
            <p class="small muted">Last attempt · ${new Date(last.at).toISOString().slice(0,10)} · ${last.ok?"Correct":"Missed"}${last.assisted?" with help":""}</p>`
            : "<p>No checked attempts in this browser yet.</p>"}
          ${next ? link(next) : ""}
          ${s.corrected && transfer ? `<p>Try a fresh challenge · ${link(transfer)}</p>` : ""}
        </section>`;
      }).join("")}</div>`;
    view.querySelector("#show-streak").onchange = event => {
      const enabled = event.target.checked;
      view.querySelector("#streak").hidden = !enabled;
      try { localStorage.setItem(key, enabled ? "on" : "off"); }
      catch {view.querySelector("[role=status]").textContent = "Storage unavailable. This preference applies only here.";}
    };
  }
  return {render, weekly, stats, streak};
})();
