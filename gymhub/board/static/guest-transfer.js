"use strict";

// Guest work and member study data are browser-local. Never turn local examples
// into server grades, submit code, or claim another person's work on page load.
const guestTransfer = (() => {
  const prefix = "gymhub:guest:v1:";
  const browserKey = uid => "gymhub:browser:v1:" + uid + ":";
  function destination(uid, key) {
    if (/^(plans|skills|numpy|today|focus|mistakes|debug|research|ml100)$/.test(key) ||
        /^plans:(focus|[\w-]+:\d+)$/.test(key) || /^numpy:draft:[\w-]+$/.test(key) ||
        /^skills:(pending|retention|shown:7|shown:30|flash-pilot)$/.test(key)) {
      const [name, ...rest] = key.split(":");
      return ["gymhub", name, "v1", uid, ...rest].join(":");
    }
    if (key === "paper-goal") return "gymhub:paper-goal:v1:" + encodeURIComponent(uid);
    if (key === "paper-reminders") return "gymhub:paper-reminders:v1:" + encodeURIComponent(uid);
    if (key === "prep") return "gymhub:prep:" + uid;
    if (/^transformer:[\w-]+$/.test(key)) return "gymhub:transformer:" + uid + ":" + key.slice(12);
    if (/^papers:[\w-]+$/.test(key)) return "gymhub:papers:v2:" + encodeURIComponent(uid) + ":" + key.slice(7);
    if (/^paper-study:[\w-]+$/.test(key)) return "gymhub:paper-study:v1:" + JSON.stringify([uid,key.slice(12)]);
    const draft = /^draft:([\w-]+)\/([\w-]+)(?::([\w-]+))?$/.exec(key);
    if (draft) return draftKey(draft[1], draft[2], draft[3] || "python", uid);
    if (/^lang:[\w-]+$/.test(key)) return "gymhub:lang:" + uid + ":" + key.slice(5);
    if (/^(last|resume|scratch)$|^(done|checks|progress|answer):[\w-]+\/[\w-]+$/.test(key)) return browserKey(uid) + key;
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
        if (JSON.stringify(existing.doc) !== JSON.stringify(record.doc)) return null;
        existing.done = [...new Set([...existing.done, ...record.done])];
        existing.recall ??= record.recall;
      }
    }
    return JSON.stringify([...added, ...saved]);
  }

  const union = (a = [], b = []) => [...new Set([...a, ...b])];

  function mergeHistory(key, member, guest) {
    const items = list(member);
    for (const entry of list(guest)) {
      const i = items.findIndex(x => x.id === entry.id && x.plan === entry.plan);
      if (i < 0) items.push(entry);
      else if (key === "skills:pending") {
        items[i].hint ||= entry.hint;
        items[i].output ||= entry.output;
      } else if (key === "skills") {
        const prior = items[i];
        const latest = entry.lastAt > prior.lastAt ? entry : prior;
        const first = entry.firstAt < prior.firstAt ? entry : prior;
        items[i] = {...first, ok:latest.ok, lastAt:latest.lastAt,
          count:first.firstAt == null ? null : (prior.count || 0) + (entry.count || 0)};
      } else if (entry.count > items[i].count) items[i] = entry;
    }
    if (key === "skills") items.sort((a,b) => (a.lastAt || 0) - (b.lastAt || 0));
    return JSON.stringify(items);
  }

  function combine(key, member, guest) {
    if (key.startsWith("draft:")) {
      if (member === null) return JSON.stringify({code:guest, base:"", guest:true});
      return JSON.parse(member)?.code === guest ? member : null;
    }
    if (key === "plans") return plans(member, guest);
    if (member === null || member === guest) return guest;
    if (key === "last" || key === "resume" || key === "plans:focus" || key.startsWith("lang:")) return guest;
    if (["skills","skills:pending","mistakes"].includes(key)) return mergeHistory(key, member, guest);
    if (key === "paper-goal") return member;
    if (key === "paper-reminders") return JSON.stringify({...JSON.parse(guest), ...JSON.parse(member)});
    if (key.startsWith("papers:")) {
      const a = JSON.parse(member), b = JSON.parse(guest);
      const done = union(a.done, b.done);
      const previousFinishes = union(a.previousFinishes,b.previousFinishes);
      if (a.finishedAt && b.finishedAt && a.finishedAt !== b.finishedAt)
        previousFinishes.push(Math.min(a.finishedAt,b.finishedAt));
      // A member's first prediction and first recall outcome stay frozen.
      return JSON.stringify({...b,...a,done,previousFinishes,finishedAt:Math.max(a.finishedAt || 0,b.finishedAt || 0) || undefined,
        skipped:union(a.skipped,b.skipped).filter(id=>!done.includes(id)),
        predictions:{...b.predictions,...a.predictions}, recall:a.recall ?? b.recall});
    }
    if (key.startsWith("paper-study:")) {
      const a = JSON.parse(member), b = JSON.parse(guest);
      const notes = [...a.notes];
      for (const note of b.notes) {
        const prior = notes.find(n => n.id === note.id);
        if (!prior) notes.push(note);
        else if (JSON.stringify(prior) !== JSON.stringify(note)) return null;
      }
      // Guest reading positions must not replace the member's conversations.
      const recent = a.time > b.time ? a : b;
      const workspace = recent.workspace || a.workspace || b.workspace;
      if (a.workspace && b.workspace) {
        if (a.workspace.version !== b.workspace.version) return null;
        const threads = [...(a.workspace.threads || [])];
        for (const thread of b.workspace.threads || []) {
          const prior = threads.find(t=>t.id===thread.id);
          if (!prior) threads.push(thread);
          else if (JSON.stringify(prior)!==JSON.stringify(thread)) return null;
        }
        // Keep conflicting explanations separate, just as for notebook edits.
        const left = a.workspace, right = b.workspace;
        if (left.explanation && right.explanation && left.explanation!==right.explanation) return null;
        const draft = workspace.explanation ? workspace : left.explanation ? left : right;
        if (draft.explanation) {
          workspace.explanation = draft.explanation;
          workspace.checked = draft.checked;
        }
        const ratings = {...left.ratings};
        for (const [term,rating] of Object.entries(right.ratings || {})) {
          if (term!=="__proto__" && (!ratings[term] || rating.time>ratings[term].time)) ratings[term]=rating;
        }
        if (Object.keys(ratings).length) workspace.ratings=ratings;
        workspace.threads = threads;
      }
      return JSON.stringify({...recent, saved:a.saved || b.saved, notes, workspace});
    }
    if (["debug","numpy","research"].includes(key)) {
      const data = JSON.parse(member);
      for (const [id, value] of Object.entries(JSON.parse(guest))) {
        if (id === "__proto__") continue;
        if (!Object.hasOwn(data,id) || (key === "research" ? value.at > data[id].at :
            key === "debug" ? value.step > data[id].step : value.done && !data[id].done)) data[id] = value;
      }
      return JSON.stringify(data);
    }
    if (key.startsWith("drill:")) return String(Math.max(Number(member),Number(guest)));
    if (key.startsWith("checks:")) return JSON.stringify(union(list(member),list(guest)));
    if (key.startsWith("progress:")) {
      const a = JSON.parse(member), b = JSON.parse(guest);
      const langs = {...a.langs};
      for (const [lang, row] of Object.entries(b.langs)) {
        const old = langs[lang] || {};
        langs[lang] = {...old,...row, attempts:Math.max(old.attempts || 0,row.attempts || 0),
          first_solved:old.first_solved || row.first_solved};
      }
      return JSON.stringify({langs,hints_seen:Math.max(a.hints_seen || 0,b.hints_seen || 0)});
    }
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
    if (changes.some(row => (row.key === "plans" || row.key.startsWith("plans:")) && row.value === null)) {
      for (const row of changes) if (row.key === "plans" || row.key.startsWith("plans:")) row.value = null;
    }
    // Keep the guest resume link usable when a draft could not move.
    const last = changes.find(row => row.key === "last")?.guest;
    if (last && changes.some(row => row.value === null &&
        (row.key === "answer:" + last || row.key === "draft:" + last || row.key.startsWith("draft:" + last + ":")))) {
      for (const row of changes) if (row.key === "last" || row.key === "resume") row.value = null;
    }
    const written = [];
    try {
      for (const row of changes) {
        if (row.value === null || row.value === row.member) continue;
        if (localStorage.getItem(row.target) !== row.member) throw new Error("Member data changed");
        localStorage.setItem(row.target, row.value);
        written.push(row);
      }
    } catch (error) {
      for (const row of written.reverse()) {
        if (localStorage.getItem(row.target) !== row.value) continue;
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

  function available(uid) {
    try {
      return Object.keys(localStorage).some(source => {
        if (!source.startsWith(prefix)) return false;
        const key = source.slice(prefix.length);
        return !["last","resume","focus","plans:focus"].includes(key) &&
          !key.startsWith("lang:") && destination(uid,key);
      });
    } catch { return false; }
  }

  function local(key) {
    try { return localStorage.getItem(browserKey(state.me.user.uid) + key); } catch { return null; }
  }

  // Keep example runs and checklist history separate from the graded course data.
  function question(gym, slug) {
    const id = gym + "/" + slug;
    try {
      return {answer:JSON.parse(local("answer:" + id)), checks:JSON.parse(local("checks:" + id))};
    } catch { return {}; }
  }

  function summary() {
    try {
      const prefix = browserKey(state.me.user.uid);
      const ids = new Set();
      for (const name of Object.keys(localStorage)) {
        if (!name.startsWith(prefix)) continue;
        const match = /^(?:progress|checks|done|answer):([\w-]+\/[\w-]+)$/.exec(name.slice(prefix.length));
        if (match) ids.add(match[1]);
      }
      const last = local("last");
      if (/^[\w-]+\/[\w-]+$/.test(last)) ids.add(last);
      const resume = JSON.parse(local("resume"));
      const links = [...ids].map(id => {
        const label = id === resume?.key && resume.title ? resume.title : id;
        const progress = JSON.parse(local("progress:" + id));
        const attempts = Object.values(progress?.langs || {}).reduce((n,x)=>n + Number(x.attempts || 0),0);
        const checked = local("done:" + id) === "1";
        return `<a href="#/gym/${id}">${esc(label)}${checked ? " · Completed in practice" : ""}
          ${attempts ? " · Attempts " + attempts : ""}${progress?.hints_seen ? " · Hints " + Number(progress.hints_seen) : ""}</a>`;
      });
      if (local("scratch") !== null) links.push('<a href="#/plans/scratch">Python scratchpad</a>');
      return links.length ? `<details class="panel guest-history"><summary>Guest practice saved in this browser</summary>
        <p class="muted small">These results are ungraded.</p>${links.join("")}</details>` : "";
    } catch { return ""; }
  }

  async function offer(user) {
    if (!user?.uid || !available(user.uid)) return false;
    let rows, moved = false;
    try { rows = snapshot(user.uid); } catch { return false; }
    if (!rows.length) return false;
    const dialog = document.createElement("dialog");
    dialog.className = "guest-transfer";
    dialog.setAttribute("aria-labelledby","guest-transfer-title");
    dialog.innerHTML = '<h2 id="guest-transfer-title">Keep your guest work?</h2>' +
      '<p>Move your study plans, drafts, paper notes and practice history to <strong></strong> in this browser. Your existing plans stay intact.</p>' +
      '<p class="muted small">Only move your own work. It stays on this device. Practice stays ungraded.</p>' +
      '<p role="status" hidden></p><form method="dialog"><button value="skip">Leave separate</button>' +
      '<button type="button" class="primary">Keep my work</button></form>';
    dialog.querySelector("strong").textContent = user.email || user.name || user.uid;
    document.body.append(dialog);
    const closed = new Promise(resolve => dialog.onclose = resolve);
    const keep = dialog.querySelector(".primary");
    const leave = dialog.querySelector("button");
    dialog.oncancel = event => { if (keep.disabled) event.preventDefault(); };
    keep.onclick = async () => {
      leave.disabled = true;
      keep.disabled = true;
      const status = dialog.querySelector("[role=status]");
      try {
        const remaining = navigator.locks
          ? await navigator.locks.request("gymhub-guest-transfer", () => move(rows))
          : move(rows);
        moved = true;
        if (!remaining) return dialog.close();
        status.textContent = "Some work already exists in this account. You can still open the separate versions in guest mode.";
        keep.hidden = true;
        leave.textContent = "Continue";
      } catch {
        status.textContent = "Couldn’t move your work. Your guest data is still here. Check browser storage or reopen this prompt from the account menu to retry with the latest guest work.";
      }
      leave.disabled = false;
      keep.disabled = false;
      status.hidden = false;
    };
    dialog.showModal();
    await closed;
    dialog.remove();
    return moved;
  }
  return {offer, available, browserKey, question, summary};
})();
