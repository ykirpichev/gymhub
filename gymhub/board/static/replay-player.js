"use strict";
// A learner's player for the redacted team replay (#291, on gymhub/envtasks/team_replay.py from #132).
// Play, pause, scrub and jump between instructions, change requests, review decisions and problems. The state
// panel is rebuilt from the events up to the cursor only, so seeking never shows anything that happened later.
// It makes no request of its own: it never starts a worker, calls a model, edits code or changes a score.
// Uses esc from app.js. Loaded before envtasks.js.

const REPLAY_GROUPS = {
  instructions: {label: "Instructions and questions", kinds: ["decision", "finding", "handoff", "ask", "answered", "overturned", "directed", "autonomous", "message"]},
  changes: {label: "Change requests", kinds: ["review_needed"]},
  reviews: {label: "Review decisions", kinds: ["rejected", "merged"]},
  problems: {label: "Problems", kinds: ["conflict", "regressed", "lease_expired"]},
};

function replayActor(event) {
  const ref = event?.actor?.ref;
  return ref === "you" ? "You" : ref === "board" ? "GymHub" : typeof ref === "string" && ref ? ref : "Unknown actor";
}

// The team's state after events[0..cursor] (inclusive; cursor -1 is before the first event). Pure.
function replayState(events, cursor) {
  const cards = new Map(), merges = new Map(), asks = new Map();
  let mode = null, records = 0;
  const last = Math.min(cursor, events.length - 1);
  for (let i = 0; i <= last; i++) {
    const e = events[i] || {};
    const refs = e.refs || {};
    const card = typeof refs.card === "string" ? refs.card : "";
    const who = replayActor(e);
    if (card && !cards.has(card)) cards.set(card, {state: "open", owner: "", history: []});
    const c = card ? cards.get(card) : null;
    switch (e.kind) {
      case "claimed": c && Object.assign(c, {state: "claimed", owner: who}); break;
      case "released": case "lease_expired": c && Object.assign(c, {state: "open", owner: ""}); break;
      case "handed": c && Object.assign(c, {state: "handed", owner: ""}); break;
      case "card_done": c && Object.assign(c, {state: "done"}); break;
      case "directed": mode = "directed"; break;
      case "autonomous": mode = "autonomous"; break;
      case "decision": case "finding": case "handoff": records++; break;
      case "ask": refs.ask && asks.set(refs.ask, "open"); break;
      case "answered": refs.ask && asks.set(refs.ask, "answered"); break;
      case "overturned": refs.ask && asks.set(refs.ask, "answered differently from the default"); break;
      default: break;
    }
    if (["review_needed", "conflict", "rejected", "regressed", "merged"].includes(e.kind) && typeof refs.merge === "string") {
      const state = {review_needed: "waiting for review", conflict: "conflict", rejected: "sent back", regressed: "regressed checks", merged: "merged"}[e.kind];
      merges.set(refs.merge, {card, state, by: e.kind === "review_needed" ? who : merges.get(refs.merge)?.by || ""});
      if (c && (e.kind === "rejected" || e.kind === "merged")) c.history.push({merge: refs.merge, state});
    }
  }
  return {cards, merges, asks, mode, records, shown: last + 1};
}

function replayFind(events, cursor, group, step) {
  const kinds = REPLAY_GROUPS[group]?.kinds || [];
  for (let i = cursor + step; i >= 0 && i < events.length; i += step) if (kinds.includes(events[i]?.kind)) return i;
  return cursor;
}

function replayStateHtml(events, cursor) {
  const s = replayState(events, cursor);
  if (cursor < 0) return `<p class="muted small">Before the first recorded event. Press Play or move the slider.</p>`;
  const e = events[cursor];
  const elapsed = typeof e.elapsed_s === "number" && Number.isFinite(e.elapsed_s) ? `${e.elapsed_s} s` : "time unavailable";
  const kindLabel = (typeof envReplayKind === "function" ? envReplayKind(e.kind) : e.kind) || "Other recorded event";
  const cards = [...s.cards].map(([ref, c]) => `<li><b>${esc(ref)}</b> · ${esc(c.state)}${c.owner ? ` by ${esc(c.owner)}` : ""}
      ${c.history.length ? `<div class="small">${c.history.map(h => `${esc(h.merge)} ${esc(h.state)}`).join(" → ")}</div>` : ""}</li>`).join("");
  const open = [...s.merges].filter(([, m]) => m.state === "waiting for review").map(([ref, m]) =>
    `<li>${esc(ref)}${m.card ? ` on ${esc(m.card)}` : ""}${m.by ? `, from ${esc(m.by)}` : ""}</li>`).join("");
  const waiting = [...s.asks.values()].filter(v => v === "open").length;
  return `<p><b>Event ${cursor + 1} of ${events.length}:</b> ${esc(kindLabel)} · ${esc(replayActor(e))}
      <span class="muted small">(${esc(elapsed)})</span></p>
    <div class="replay-state">
      <div><h5>Cards so far</h5>${cards ? `<ul class="small">${cards}</ul>` : '<p class="muted small">None yet.</p>'}</div>
      <div><h5>Waiting for review</h5>${open ? `<ul class="small">${open}</ul>` : '<p class="muted small">Nothing.</p>'}
        <p class="small">${waiting} open question${waiting === 1 ? "" : "s"} · ${s.records} recorded decision${s.records === 1 ? "" : "s"} and finding${s.records === 1 ? "" : "s"}${s.mode ? ` · ${esc(s.mode)} mode` : ""}</p></div>
    </div>`;
}

function replayPlayerHtml(events) {
  const groups = Object.entries(REPLAY_GROUPS).map(([key, g]) =>
    `<div class="replay-jump" role="group" aria-label="${esc(g.label)}"><span class="small">${esc(g.label)}</span>
      <button type="button" class="small-button" data-jump="${key}" data-step="-1" aria-label="Previous: ${esc(g.label)}">←</button>
      <button type="button" class="small-button" data-jump="${key}" data-step="1" aria-label="Next: ${esc(g.label)}">→</button></div>`).join("");
  return `<div class="replay-player" data-cursor="-1">
    <div class="replay-controls">
      <button type="button" data-play aria-pressed="false">Play</button>
      <label class="replay-scrub"><span class="small">Position</span>
        <input type="range" min="0" max="${events.length}" value="0" step="1" data-scrub aria-valuetext="Before the first event"></label>
    </div>
    <div class="replay-jumps">${groups}</div>
    <div aria-live="polite" data-replay-state></div>
    <p class="muted small">Spending updates and code are not in the retained events, so the player shows neither.
      Seeking shows only what had happened by that point.</p></div>`;
}

function replayWire(root, events) {
  const player = root.querySelector(".replay-player");
  if (!player) return;
  const scrub = player.querySelector("[data-scrub]");
  const play = player.querySelector("[data-play]");
  const out = player.querySelector("[data-replay-state]");
  let timer = null;
  const show = (cursor) => {
    cursor = Math.max(-1, Math.min(events.length - 1, cursor));
    player.dataset.cursor = String(cursor);
    scrub.value = String(cursor + 1);
    scrub.setAttribute("aria-valuetext", cursor < 0 ? "Before the first event" : `Event ${cursor + 1} of ${events.length}`);
    out.innerHTML = replayStateHtml(events, cursor);
  };
  const stop = () => {
    clearInterval(timer);
    timer = null;
    play.textContent = "Play";
    play.setAttribute("aria-pressed", "false");
  };
  play.addEventListener("click", () => {
    if (timer) return stop();
    if (Number(player.dataset.cursor) >= events.length - 1) show(-1);
    play.textContent = "Pause";
    play.setAttribute("aria-pressed", "true");
    timer = setInterval(() => {
      if (!player.isConnected) return stop();
      const next = Number(player.dataset.cursor) + 1;
      show(next);
      if (next >= events.length - 1) stop();
    }, 900);
  });
  scrub.addEventListener("input", () => { stop(); show(Number(scrub.value) - 1); });
  player.querySelectorAll("[data-jump]").forEach(button => button.addEventListener("click", () => {
    stop();
    show(replayFind(events, Number(player.dataset.cursor), button.dataset.jump, Number(button.dataset.step)));
  }));
  show(-1);
}

// Sharing a sanitized copy by consent (gymhub/envtasks/replay_share.py). Private until the person previews the
// exact copy others would see, ticks consent and makes a link; "Stop sharing" erases the copy.
function replaySharedHtml(copy) {
  const c = copy.coverage || {};
  const notes = [c.history === "prefix_dropped" ? "Older records were no longer kept." : "",
    c.contiguous === false ? "There are gaps in the retained records." : "",
    c.not_shown ? `${Number(c.not_shown)} record${c.not_shown === 1 ? " was" : "s were"} not shown.` : ""].filter(Boolean).join(" ");
  return `<p class="small">${esc(copy.notice || "")}</p>
    <p class="small">${copy.events.length} event${copy.events.length === 1 ? "" : "s"}. "sharer" is the person who shared it; other labels are local pseudonyms. ${esc(notes)}</p>
    ${copy.events.length ? replayPlayerHtml(copy.events) : '<p class="muted">No events in this copy.</p>'}
    <details class="fold"><summary>Limitations</summary><ul class="small">${(copy.limitations || []).map(l => `<li>${esc(l)}</li>`).join("")}</ul></details>`;
}

function replayShareLink(shared) {
  const origin = location.origin && location.origin !== "null" ? `${location.origin}${location.pathname}` : "";
  return `${origin}${shared.url}`;
}

function replayShareWire(root, sessionId) {
  const box = document.createElement("details");
  box.className = "fold replay-share";
  box.innerHTML = `<summary>Share a sanitized copy</summary>
    <p class="small">Your replay is private. You can share a frozen copy without names, messages, code, tests, scores or spending.
      Preview exactly what others would see first.</p>
    <button type="button" data-share-preview>Preview the shared copy</button>
    <p class="small" role="status" data-share-status></p><div data-share-body></div>`;
  root.appendChild(box);
  const url = `/api/env/sessions/${encodeURIComponent(sessionId)}/team/replay/share`;
  const status = box.querySelector("[data-share-status]");
  const body = box.querySelector("[data-share-body]");
  const sharedHtml = (shared) => `<p><label class="small">Link for signed-in people on this board
      <input type="text" readonly value="${esc(replayShareLink(shared))}" data-share-link></label></p>
    <button type="button" data-share-revoke>Stop sharing</button>`;
  const wireRevoke = (shared) => body.querySelector("[data-share-revoke]")?.addEventListener("click", async () => {
    status.textContent = "Stopping…";
    try {
      await api(`/api/env/replay-shares/${encodeURIComponent(shared.share_id)}`, {method: "DELETE"});
      body.innerHTML = "";
      status.textContent = "No longer shared. The link stopped working and the copy was erased.";
    } catch (error) {
      status.textContent = error.message || "Could not stop sharing. Try again.";
    }
  });
  box.querySelector("[data-share-preview]").addEventListener("click", async () => {
    status.textContent = "Building the preview…";
    body.innerHTML = "";
    try {
      const data = await api(url);
      if (!box.isConnected) return;
      body.innerHTML = `<div class="panel replay-share-preview" aria-label="Preview of the shared copy">${replaySharedHtml(data.preview)}</div>
        ${data.shared ? sharedHtml(data.shared) : `<p><label class="small"><input type="checkbox" data-share-consent>
          I agree to share this exact copy with ${esc((data.audience || "").toLowerCase())}. I can stop sharing at any time.</label></p>
          <button type="button" class="primary" data-share-make disabled>Make a link</button>`}`;
      if (data.preview.events.length) replayWire(body.querySelector(".replay-share-preview"), data.preview.events);
      status.textContent = data.shared ? "Already shared. This is the copy others see." : "This is everything others would see.";
      if (data.shared) return wireRevoke(data.shared);
      const consent = body.querySelector("[data-share-consent]");
      const make = body.querySelector("[data-share-make]");
      consent.addEventListener("change", () => { make.disabled = !consent.checked; });
      make.addEventListener("click", async () => {
        if (!consent.checked) return;
        make.disabled = true;
        status.textContent = "Making the link…";
        try {
          const made = await api(url, {method: "POST", body: JSON.stringify({consent: true, digest: data.digest})});
          consent.closest("p").remove();
          make.replaceWith(Object.assign(document.createElement("div"), {innerHTML: sharedHtml(made.shared)}));
          wireRevoke(made.shared);
          status.textContent = "Shared. Anyone signed in to this board with the link can watch this copy.";
        } catch (error) {
          make.disabled = false;
          status.textContent = error.status === 409 ? "The replay changed since your preview. Preview it again." : (error.message || "Could not share. Try again.");
        }
      });
    } catch (error) {
      if (!box.isConnected) return;
      status.textContent = error.message || "Could not build the preview.";
    }
  });
}

async function renderSharedReplay(shareId) {
  const here = location.hash;
  setCrumbs([["Practice", "#/tasks"], ["Shared replay", null]]);
  try {
    const data = await api(`/api/env/replay-shares/${encodeURIComponent(shareId)}`);
    if (location.hash !== here) return;
    const copy = data.replay;
    const task = copy.task || {};
    const title = task.title || task.slug || "a team task";
    view.innerHTML = `<section class="panel"><h2>Shared replay: ${esc(title)}</h2>
      ${task.gym && task.slug ? `<p><a href="#/task/${encodeURIComponent(task.gym)}/${encodeURIComponent(task.slug)}">Open the task</a></p>` : ""}
      ${data.yours ? '<p class="small">You shared this. Stop sharing from the attempt\'s coordination replay.</p>' : ""}
      <div data-shared-replay>${replaySharedHtml(copy)}</div></section>`;
    if (copy.events.length) replayWire(view.querySelector("[data-shared-replay]"), copy.events);
  } catch (error) {
    if (location.hash !== here) return;
    view.innerHTML = `<section class="panel"><h2>Shared replay</h2><p>${error.status === 410
      ? "This replay is no longer shared." : "There is no shared replay at this link."}</p></section>`;
  }
}
