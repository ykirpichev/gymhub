"use strict";

// Guest work and member study data are browser-local. Never turn local examples
// into server grades, submit code, or claim another person's work on page load.
const guestTransfer = (() => {
  const prefix = "gymhub:guest:v1:";
  const browserKey = uid => "gymhub:browser:v1:" + uid + ":";
  function destination(uid, key) {
    if (/^(plans|skills|numpy|today|focus|mistakes|debug)$/.test(key) ||
        /^plans:(focus|[\w-]+:\d+)$/.test(key) || /^numpy:draft:[\w-]+$/.test(key) ||
        /^skills:(pending|retention|shown:7|shown:30|flash-pilot)$/.test(key)) {
      const [name, ...rest] = key.split(":");
      return ["gymhub", name, "v1", uid, ...rest].join(":");
    }
    if (/^(last|scratch)$|^(done|checks|draft):[\w-]+\/[\w-]+$/.test(key)) return browserKey(uid) + key;
    if (/^drill:[\w-]+$/.test(key)) return "gymhub:agent-drill:" + uid + ":" + key.slice(6);
    return null;
  }

  function list(raw) {
    const rows = JSON.parse(raw ?? "[]");
    if (!Array.isArray(rows)) throw new Error("Invalid study history");
    return rows;
  }

  // Keep both curricula, including independently created copies with different
  // notes. Stable plan IDs also identify each step's scratchpad and review log.
  function plans(member, guest) {
    const saved = list(member);
    const added = [];
    for (const record of list(guest)) {
      if (typeof record?.id !== "string" || !/^[\w-]+$/.test(record.id) || !Array.isArray(record.done) ||
          !Array.isArray(record.doc?.days) || !record.doc.days.every(day => Array.isArray(day?.steps))) {
        throw new Error("Invalid guest plan");
      }
      const existing = saved.find(r => r.id === record.id);
      if (!existing) added.push(record);
      else {
        if (JSON.stringify(existing.doc) !== JSON.stringify(record.doc)) throw new Error("Conflicting plan");
        existing.done = [...new Set([...existing.done, ...record.done])];
        existing.recall ??= record.recall;
      }
    }
    return JSON.stringify([...added, ...saved]);
  }

  function combine(key, member, guest) {
    if (key === "plans") return plans(member, guest);
    if (member === null || member === guest) return guest;
    if (key === "last" || key === "plans:focus") return guest;
    if (key === "skills" || key === "skills:pending" || key === "mistakes") {
      const rows = list(member);
      const seen = new Set(rows.map(x => JSON.stringify(x)));
      const extra = list(guest).filter(x => !seen.has(JSON.stringify(x)));
      if (key === "mistakes") return JSON.stringify([...rows, ...extra]);
      return JSON.stringify([...rows, ...extra].sort((a,b) => (a.lastAt || 0) - (b.lastAt || 0)));
    }
    if (key === "debug" || key === "numpy") {
      const data = JSON.parse(member);
      for (const [id, value] of Object.entries(JSON.parse(guest))) {
        if (id === "__proto__") continue;
        if (!Object.hasOwn(data,id) || (key === "debug" ? value.step > data[id].step : value.done && !data[id].done)) {
          data[id] = value;
        }
      }
      return JSON.stringify(data);
    }
    if (key.startsWith("drill:")) return String(Math.max(Number(member),Number(guest)));
    if (key.startsWith("checks:")) return JSON.stringify([...new Set([...list(member), ...list(guest)])]);
    // Never overwrite a different draft, daily session or saved preference.
    return null;
  }

  function snapshot(uid) {
    const rows = [];
    for (const source of Object.keys(localStorage)) {
      if (!source.startsWith(prefix)) continue;
      const key = source.slice(prefix.length);
      const target = destination(uid, key);
      if (target) rows.push({source, key, target, guest:localStorage.getItem(source)});
    }
    return rows;
  }

  function move(rows) {
    const changes = rows.map(row => {
      if (localStorage.getItem(row.source) !== row.guest) throw new Error("Guest data changed");
      const member = localStorage.getItem(row.target);
      return {...row, member, value:combine(row.key, member, row.guest)};
    });
    // An isolated note is unusable without its plan. Leave the guest library
    // available if a note with the same ID already has different contents.
    if (changes.some(row => row.key.startsWith("plans:") && row.value === null)) {
      for (const row of changes) if (row.key === "plans" || row.key.startsWith("plans:")) row.value = null;
    }
    const written = [];
    try {
      for (const row of changes) {
        if (row.value === null || row.value === row.member) continue;
        localStorage.setItem(row.target, row.value);
        written.push(row);
      }
    } catch (error) {
      for (const row of written.reverse()) {
        if (row.member === null) localStorage.removeItem(row.target);
        else localStorage.setItem(row.target, row.member);
      }
      throw error;
    }
    // Only retire the exact guest values shown to the learner. Another tab
    // may have continued working while they chose an account.
    let remaining = false;
    for (const row of changes) {
      if (row.value !== null && localStorage.getItem(row.source) === row.guest &&
          localStorage.getItem(row.target) === row.value) localStorage.removeItem(row.source);
      else remaining = true;
    }
    return remaining;
  }

  async function offer(user) {
    if (!user?.uid) return;
    let rows;
    try { rows = snapshot(user.uid); } catch { return; }
    if (!rows.some(row => !["last","focus","plans:focus"].includes(row.key))) return;
    const dialog = document.createElement("dialog");
    dialog.className = "guest-transfer";
    dialog.setAttribute("aria-labelledby","guest-transfer-title");
    dialog.innerHTML = '<h2 id="guest-transfer-title">Keep your guest work?</h2>' +
      '<p>Add your study plans, progress and drafts to <strong></strong> in this browser. Your existing plans stay intact.</p>' +
      '<p class="muted small">Only move your own work. It stays on this device. Practice stays ungraded and simulations stay in guest mode.</p>' +
      '<p role="status" hidden></p><form method="dialog"><button value="skip">Leave separate</button>' +
      '<button type="button" class="primary">Keep my work</button></form>';
    dialog.querySelector("strong").textContent = user.email || user.name || user.uid;
    document.body.append(dialog);
    const closed = new Promise(resolve => dialog.onclose = resolve);
    const keep = dialog.querySelector(".primary");
    keep.onclick = () => {
      const status = dialog.querySelector("[role=status]");
      try {
        if (!move(rows)) return dialog.close();
        status.textContent = "Some work already exists in this account. You can still open the separate versions in guest mode.";
        keep.hidden = true;
        dialog.querySelector("button").textContent = "Continue";
      } catch {
        status.textContent = "Couldn’t move your work. Your guest data is still here. Check your browser storage or leave it separate.";
      }
      status.hidden = false;
    };
    dialog.showModal();
    await closed;
    dialog.remove();
  }
  return {offer, browserKey};
})();
