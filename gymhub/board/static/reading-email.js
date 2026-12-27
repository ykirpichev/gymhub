"use strict";

// Only the browser where the reader opted in can replace the last Up next pick.
const readingEmail = (() => {
  const endpoint = "/api/me/reading-email";
  const days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"];
  let pending = Promise.resolve();

  function mount(root, settings = false) {
    if (!root || state.guest || !state.me?.reading_email) return () => {};
    const {uid, email} = state.me.user;
    const key = "gymhub:reading-email:v1:" + encodeURIComponent(uid);
    const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    const zoneLabel = value => esc(value.replaceAll("_"," "));
    const current = () => state.me?.user?.uid === uid && !state.guest && state.me.reading_email;
    const linked = prefs => {
      try { return prefs.enabled && localStorage.getItem(key) === prefs.subscription; }
      catch { return false; }
    };
    let progress;
    root.innerHTML = `<button type="button" class="reading-toggle" aria-expanded="${settings}"></button>
      <div class="reading-controls"></div><div aria-live="polite"></div>`;
    const toggle = root.firstElementChild;
    const panel = root.querySelector(".reading-controls");
    const notice = root.lastElementChild;
    panel.hidden = !settings;
    toggle.onclick = () => {
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded",String(!panel.hidden));
    };

    function draw(prefs) {
      toggle.textContent = "Weekly email reminders · " + (prefs.enabled ? "On" : "Off");
      const active = prefs.enabled;
      const here = linked(prefs);
      panel.innerHTML = `<p>${active
        ? `Every ${days[prefs.weekday]} around 9 AM (${zoneLabel(prefs.zone)}) at ${esc(email)}.`
        : `Get your next recommended paper at ${esc(email)} once a week.`}
        We skip weeks when you’ve met your goal or have no paper left.</p>
        ${active && !here ? "<p>Using the last update from another browser.</p>" : ""}
        ${settings
          ? '<a href="#/papers">Choose your reminder day in Up next →</a>'
          : `<p>For these emails, this browser shares your next paper ID, weekly goal and number of papers finished this week with GymHub.</p>
            <div class="reading-actions">
            <select aria-label="Reading reminder day">${days.map((day,i) =>
              `<option value="${i}" ${i === (prefs.weekday ?? 2) ? "selected" : ""}>${day}</option>`).join("")}</select>
            <span>around 9 AM (${zoneLabel(zone)})</span>
            <button type="button" class="primary" data-enable>${here ? "Save schedule" :
              active ? "Use this browser" : "Turn on weekly emails"}</button></div>`}
        ${active ? '<button type="button" data-disable>Turn off weekly emails</button>' : ""}`;
    }

    panel.onclick = async event => {
      const button = event.target.closest("button");
      if (!button || !current()) return;
      const enable = button.hasAttribute("data-enable");
      const body = enable ? JSON.stringify({uid,zone,weekday:Number(panel.querySelector("select").value),progress}) : undefined;
      for (const el of panel.querySelectorAll("button,select")) el.disabled = true;
      notice.textContent = "Saving…";
      try {
        const prefs = await api(endpoint,{method:enable ? "PUT" : "DELETE", body});
        if (!current()) return;
        state.me.reading_email = prefs;
        notice.textContent = prefs.enabled ? "Weekly email reminders saved." : "Weekly email reminders turned off.";
        try {
          if (prefs.enabled) localStorage.setItem(key,prefs.subscription);
          else localStorage.removeItem(key);
        } catch {
          if (prefs.enabled) notice.textContent = "Emails are on, but storage is unavailable. Progress updates are paused.";
        }
        draw(prefs);
        toggle.focus({preventScroll:true});
        if (prefs.enabled) update(progress);
      } catch (err) {
        notice.textContent = "Couldn’t save email reminders. " + err.message;
      } finally {
        for (const el of panel.querySelectorAll("button,select")) el.disabled = false;
      }
    };

    function update(snapshot) {
      progress = snapshot;
      const prefs = current();
      if (!prefs || !linked(prefs)) return;
      const {subscription} = prefs;
      // Serialize changes across navigation so an earlier pick cannot win a race.
      pending = pending.then(async () => {
        const latest = current();
        if (!latest || latest.subscription !== subscription || !linked(latest)) return;
        if (Object.keys(snapshot).every(k => latest.progress[k] === snapshot[k])) return;
        await api(endpoint,{method:"PATCH",body:JSON.stringify({subscription,progress:snapshot})});
        if (current()?.subscription === subscription) current().progress = snapshot;
      }).catch(err => {
        if (current()?.subscription === subscription)
          notice.textContent = "Couldn’t update your reading email. " + err.message;
      });
    }

    draw(current());
    return update;
  }

  return {mount};
})();
