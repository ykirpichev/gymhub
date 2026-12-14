"use strict";
// A team attempt owns the budget and deadline. The browser only selects a sponsored seat
// and asks the board to preview, launch or stop. No run credentials reach this page.
const hostedActive = (run) => ["queued", "starting", "running"].includes(run?.state);
const hostedUSD = (nano) => nano > 0 && nano < 100000 ? "<$0.0001"
  : "$" + (nano / 1e9).toFixed(nano % 1e7 ? 4 : 2);
const hostedClock = (seconds) => new Date(seconds * 1000).toLocaleTimeString([], {hour: "numeric", minute: "2-digit"});
const hostedIcon = `<svg class="hosted-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
  <path d="M7 18a5 5 0 0 1-1-9.9 6.5 6.5 0 0 1 12.4 1A4.5 4.5 0 0 1 18 18H7Z"/><path d="m9 11 2 2-2 2m4 0h2"/></svg>`;

function hostedModels(catalog, selected) {
  const chosen = catalog.models.find(m => m.id === selected) || catalog.models.find(m => m.default);
  return catalog.models.map(m => `<option value="${esc(m.id)}" ${m === chosen ? "selected" : ""}>${esc(m.name)}</option>`).join("");
}

// Carry a preference into the new attempt only. The launch form still requires explicit approval.
function hostedPreference(sessionId, model) {
  const key = "gymhub:hosted-model:" + sessionId;
  try {
    if (model) sessionStorage.setItem(key, model);
    else return sessionStorage.getItem(key);
  } catch { /* Storage can be disabled. Model selection remains available before launch. */ }
}

function hostedQuick(gym, slug, remote, practice = true) {
  if (!remote || !state.me?.hosted_agents?.launch_available) return "";
  const catalog = state.me.hosted_agents;
  return `<div class="hosted hosted-quick"><div class="hosted-heading">${hostedIcon}
    <div><strong>OpenCode on Modal</strong>
    <div class="small muted">Work together in team chat. Set your budget and review changes in the workspace.</div></div></div>
    ${practice ? `<label class="hosted-choice">Team setup<select data-hosted-seats>
      <option value="1">One agent</option><option value="2">Team lead · two agents</option></select></label>` : ""}
    <label class="hosted-choice">Modal model<select data-hosted-model>${hostedModels(catalog)}</select></label>
    <button type="button" data-hosted-quick data-gym="${esc(gym)}" data-slug-hosted="${esc(slug)}">Set up hosted agent</button>
    <span role="alert" class="error-text small"></span>
    <span class="small muted">Opens a timed workspace. Inference starts only after you confirm. Compute costs are separate.</span></div>`;
}

function hostedQuickWire(root, start, prepare = () => undefined) {
  root.querySelectorAll("[data-hosted-quick]").forEach(button => {
    const count = button.closest(".hosted-quick").querySelector("[data-hosted-seats]");
    if (count) count.onchange = () => {
      button.textContent = count.value==="2" ? "Set up two agents" : "Set up hosted agent";
    };
    button.onclick = async () => {
      const {gym, slugHosted: slug} = button.dataset;
      const output = button.nextElementSibling;
      button.disabled = true;
      output.textContent = "";
      try {
        const mode = prepare();
        const pair = count?.value === "2";
        if (pair && mode === "challenge") throw new Error("Choose Practice to lead two hosted agents.");
        const model = button.closest(".hosted-quick")?.querySelector("[data-hosted-model]")?.value;
        const {entrant} = await api("/api/env/entrants/quick", {method: "POST",
          body: JSON.stringify({agents: [pair ? {kind:"opencode", seats:2} : {kind:"opencode"}], include_me: true})});
        if (!button.isConnected) return;
        const result = await start(gym, slug, entrant.entrant_id, mode);
        if (model && result?.session?.session_id) hostedPreference(result.session.session_id, model);
        if (!button.isConnected) return;
        const target = `#/task/${encodeURIComponent(gym)}/${encodeURIComponent(slug)}`;
        if (location.hash === target) window.dispatchEvent(new HashChangeEvent("hashchange"));
        else location.hash = target;
      } catch (error) {
        output.textContent = error.message;
        button.disabled = false;
      }
    };
  });
}

function hostedProgress(run, board, team) {
  if (run.billing_state === "usage_unknown") return "Usage unconfirmed. The reservation stays on hold for review.";
  if (run.reason === "merged") return run.state === "completed"
    ? "Merged into main. Start another run for the next card." : "Merged into main. Settling the final call…";
  if (run.reason === "authority_expired") return "Access or the worker lease expired.";
  if (run.state === "failed") return "The worker exited early. Check the remaining budget and attempt time.";
  if (run.state === "stopped") return "Stopped. Work already sent may still be billed.";
  if (run.state === "queued") return "Waiting for a worker";
  if (run.state === "starting") return "Preparing the sandbox";
  const merge = hostedPatch(team, run);
  if (merge) return `Merge #${merge.seq} · ${merge.state.replaceAll("_", " ")}`;
  if (run.state === "completed") return "Worker finished";
  const note = board.now?.[run.seat];
  if (note?.text && note.at >= run.created_at) return note.text;
  const card = (board.cards || []).find(c => c.owner === run.seat && ["claimed", "review"].includes(c.state));
  if (card) return (card.state === "review" ? "In review · " : "Working on · ") + card.title;
  if (run.reserved_nano) return "Waiting for model output";
  return team.directed ? "Send instructions in the team chat" : "Checking the task inbox";
}

function hostedPatch(team, run) {
  return team.merges?.findLast(m => m.author === run.seat && m.hosted_run_id === run.id);
}

function hostedMeter(doc) {
  if (!doc.budget_nano) return "";
  const {spent_nano: spent, reserved_nano: held, budget_nano: cap} = doc;
  const pct = n => Math.min(100, 100 * n / cap);
  return `<div class="hosted-meter">
    <div class="hosted-line"><span><strong>${esc(hostedUSD(spent))}</strong> spent of ${esc(hostedUSD(cap))}</span>
      <span class="small muted">Shared inference budget · ends ${esc(hostedClock(doc.deadline))}</span></div>
    <div class="hosted-track" aria-hidden="true"><i style="width:${pct(spent)}%"></i><i style="width:${pct(held)}%"></i></div>
    <div class="hosted-line small muted"><span>${esc(hostedUSD(held))} reserved · ${esc(hostedUSD(Math.max(0, cap - held - spent)))} available</span>
      <span>Compute billed separately</span></div>
    ${held ? '<div class="small muted">Reserved funds cover pending calls. Only reported usage counts as spent.</div>' : ""}</div>`;
}

// Keep the editable form separate from the live results. A poll must never discard a draft,
// move focus out of a control, or replace the idempotency key of a pending confirmation.
class HostedPanel {
  constructor(box, session, refresh) {
    this.session = session;
    this.refresh = refresh;
    this.base = `/api/env/sessions/${encodeURIComponent(session.session_id)}/hosted-agents`;
    this.catalog = state.me.hosted_agents;
    this.root = document.createElement("section");
    this.root.className = "hosted";
    this.root.hidden = true;
    this.root.setAttribute("aria-label", "Hosted agents");
    this.root.innerHTML = `<div class="hosted-line"><div class="hosted-heading">${hostedIcon}<strong>Hosted OpenCode</strong></div>
      <span class="muted small" data-update></span></div>
      <div data-meter></div><div aria-live="polite" class="visually-hidden" data-summary></div>
      <div data-runs></div><button type="button" data-jump hidden>Go to VS Code and OpenCode ↓</button><div data-review-policy class="small"></div><div data-setup></div>
      <div class="small error-text" role="alert" data-error></div>`;
    box.prepend(this.root);
    this.root.addEventListener("click", e => {
      const stop = e.target.closest("[data-hosted-stop]");
      if (stop) this.stop(stop);
    });
  }

  el(selector) { return this.root.querySelector(selector); }
  model(id) { return this.catalog.models.find(m => m.id === id); }

  async update(board, team, me, snapshot) {
    const generation = this.generation = (this.generation || 0) + 1;
    let doc;
    try {
      doc = snapshot ?? await api(this.base + "/runs", {cache: "no-store"});
    } catch {
      if (generation !== this.generation) return;
      this.root.closest("#env-work")?.querySelectorAll(".env-terminal").forEach(frame => frame.chat?.([], null));
      this.el("[data-update]").textContent = "Status unavailable · retrying";
      this.el("[data-setup]").inert = true;
      this.root.hidden = false;
      return true;
    }
    if (!this.root.isConnected || generation !== this.generation) return true;
    this.doc = doc;
    const jump = this.el("[data-jump]");
    jump.hidden = true;
    for (const selector of ["#env-attempt-files", "#env-ws-box"]) {
      const root = this.root.closest("#env-work")?.querySelector(selector);
      const tabs = root?.querySelector(".env-ws-tabs");
      if (!tabs) continue;
      if (this.catalog.launch_available) {
        const suffix = selector === "#env-attempt-files" ? "/attempt" : "";
        tabs.querySelector("a").href = "#/workspace/" + encodeURIComponent(this.session.session_id) + suffix;
      }
      hostedEditor(root, this.session.session_id, doc, board, team, me, this.refresh);
      if (!root.querySelector(".editor-chat") || !doc.runs.some(r => r.sponsor === me.uid && hostedActive(r))) continue;
      jump.hidden = false;
      jump.onclick = () => {
        if (root.matches("details")) root.open = true;
        tabs.querySelector('[data-pane="ide"]').click();
        tabs.querySelector('[aria-expanded="false"]')?.click();
        tabs.scrollIntoView({block:"center"});
        root.querySelector(".editor-chat textarea").focus({preventScroll:true});
      };
    }
    this.board = board;
    this.team = team;
    this.me = me;
    this.el("[data-setup]").inert = false;
    const runs = doc.runs.sort((a, b) => b.created_at - a.created_at);
    const active = runs.filter(hostedActive);
    // Share the current run with the room and connection guide instead of showing a stale BYO status.
    for (const run of runs) {
      const agent = board.agents[run.seat];
      const heard = Math.max(board.heard?.[run.seat] || 0, board.now?.[run.seat]?.at || 0);
      if (agent && !agent.hosted && (hostedActive(run) || heard <= run.finished_at))
        agent.hosted = {...run, name: this.model(run.model)?.name || run.model};
    }
    const humanLead = Object.keys(team.roles).some(k => !board.agents[k] && team.roles[k].includes("lead"));
    const seats = Object.entries(board.agents).filter(([id, agent]) =>
      agent.sponsor === me.uid && !hostedActive(agent.hosted) && !team.roles[id]?.includes("lead") &&
      team.roles[id]?.some(role => ["worker", "reviewer"].includes(role))).map(([id]) => id);
    const offer = this.catalog.launch_available && humanLead && seats.length > 0;
    this.root.hidden = !offer && !runs.length;
    this.reviewPolicy();
    this.el("[data-update]").textContent = active.length ? `${active.length} active · updated ${new Date().toLocaleTimeString()}` : "";
    this.el("[data-meter]").innerHTML = hostedMeter(doc);
    const summary = runs.map(r => `${team.names?.[r.seat] || r.seat} ${r.state}`).join(", ");
    if (this.el("[data-summary]").textContent !== summary) this.el("[data-summary]").textContent = summary;
    const list = this.el("[data-runs]");
    for (const [index, run] of runs.entries()) {
      let row = list.querySelector(`[data-run="${CSS.escape(run.id)}"]`);
      if (!row) {
        row = document.createElement("div");
        row.className = "hosted-row";
        row.dataset.run = run.id;
        row.innerHTML = `<div></div><div class="hosted-usage small"></div><button type="button" data-hosted-stop="${esc(run.id)}">Stop</button>`;
        list.insertBefore(row, list.children[index] || null);
      }
      const label = team.names?.[run.seat] || run.seat;
      const color = {running:"run", completed:"good", failed:"bad", queued:"wait", starting:"wait"}[run.state] || "";
      row.firstElementChild.innerHTML = `<b>${esc(label)}</b> · ${esc(this.model(run.model)?.name || run.model)}${run.review_by ? " · Team lead" : ""}
        <span class="badge ${color}">${esc(run.state)}</span><div class="small muted">${esc(hostedProgress(run, board, team))}</div>`;
      row.children[1].innerHTML = `<b>${esc(hostedUSD(run.spent_nano))}</b><div class="muted">${run.calls} ${run.calls === 1 ? "call" : "calls"} · ${run.tokens.toLocaleString()} tokens</div>`;
      const button = row.lastElementChild;
      button.hidden = !hostedActive(run) || !(run.sponsor === me.uid || me.roles.includes("lead"));
      button.setAttribute("aria-label", "Stop " + label);
    }
    const reason = doc.blocked ? "Billing needs operator review before another launch."
      : doc.deadline <= Date.now() / 1000 ? "The hosted time limit has ended."
      : doc.max_parallel <= active.length ? "All worker slots are in use."
      : !["running","ready"].includes(this.session.state) ? "Waiting for the team workspace…" : "";
    const key = JSON.stringify([offer, seats, reason, doc.budget_nano, doc.deadline, doc.max_parallel, team.directed, team.roles]);
    if (key !== this.key) {
      this.key = key;
      this.validate = null;
      this.el("[data-setup]").innerHTML = "";
      if (offer && !reason) this.setup(seats);
      else if (offer || doc.blocked) this.el("[data-setup]").textContent = reason;
    }
    this.validate?.();
    return active.length > 0 || runs.some(run => run.reserved_nano && !run.billing_state);
  }

  reviewPolicy() {
    const {team, me} = this;
    const policy = this.el("[data-review-policy]");
    const reviewers = Object.keys(team.roles).filter(id => team.roles[id].includes("reviewer"));
    const canAssign = me.roles.includes("lead") && !reviewers.includes(me.member) && !team.merges.length &&
      ["ready", "running"].includes(this.session.state);
    const notice = reviewers.length ? "Merge review required · " + reviewers.map(id => team.names?.[id] || id).join(", ")
      : "This team merges changes automatically after checks unless a regression blocks them.";
    if (!canAssign) {
      policy.textContent = notice;
      return;
    }
    if (policy.querySelector("button")) return;
    policy.textContent = notice + " ";
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Require my review";
    policy.append(button);
    button.onclick = async () => {
      button.disabled = true;
      this.el("[data-error]").textContent = "";
      try {
        await api(`/api/env/sessions/${encodeURIComponent(this.session.session_id)}/team/roles`, {
          method: "POST", body: JSON.stringify({roles: {[me.member]: [...me.roles, "reviewer"]}})});
        if (this.root.isConnected) this.refresh();
      } catch (error) {
        button.disabled = false;
        this.el("[data-error]").textContent = error.message;
      }
    };
  }

  setup(seats) {
    const {catalog, doc, team} = this;
    const locked = Boolean(doc.budget_nano);
    const defaults = catalog.defaults;
    const maxMinutes = Math.min(60, Math.max(1, Math.ceil(((this.session.deadline || Infinity) - Date.now()/1000)/60)));
    const form = document.createElement("form");
    const names = seats.map(id => `<option value="${esc(id)}">${esc(team.names?.[id] || id)}</option>`).join("");
    const slots = Math.min(seats.length, catalog.max_agents);
    const models = hostedModels(catalog, hostedPreference(this.session.session_id));
    const workers = seats.filter(id => team.roles[id].length === 1 && team.roles[id][0] === "worker");
    const pairAvailable = workers.length >= 2 && this.me.roles.includes("lead") && !this.session.competition_id &&
      (!locked || doc.max_parallel - doc.runs.filter(hostedActive).length >= 2);
    const paired = !locked && workers.length === 2 && workers.every(id=>/^OpenCode [12]$/.test(team.names?.[id]));
    form.innerHTML = `${pairAvailable ? `<label><input type="checkbox" name="duo" ${paired?"checked":""}> Team lead · launch two workers together</label>` : ""}
      <div class="hosted-fields">
      <label>Agent seat<select name="seat">${names}</select></label>
      <label>Model<select name="model">${models}</select></label>
      ${pairAvailable ? `<label hidden>Second seat<select name="peer">${names}</select></label>
        <label hidden>Second model<select name="peerModel">${models}</select></label>` : ""}
      ${locked ? "" : `<label>Inference budget ($)<input name="budget" type="number" min="0.01" max="25" required step="0.01" value="${defaults.inference_budget_usd}"></label>
        <label>Runtime (min)<input name="minutes" type="number" min="1" max="${maxMinutes}" required step="1" value="${Math.min(maxMinutes, defaults.runtime_minutes)}"></label>
        ${slots > 1 ? `<label>Max parallel agents<input name="parallel" type="number" min="1" max="${slots}" required step="1" value="${Math.min(slots, defaults.max_parallel)}"></label>` : ""}`}
      <button class="primary" type="submit">Review launch</button></div>
      <div class="muted small" data-rates></div>`;
    const review = document.createElement("div");
    review.hidden = true;
    this.el("[data-setup]").append(form, review);
    const f = form.elements;
    if (pairAvailable) f.peer.value = workers.find(id=>id!==f.seat.value);
    const agents = () => [{seat:f.seat.value, model:f.model.value},
      ...(f.duo?.checked ? [{seat:f.peer.value, model:f.peerModel.value}] : [])];
    const budget = () => locked ? doc.budget_nano / 1e9 : f.budget.valueAsNumber;
    const submit = form.querySelector("button");
    review.insertAdjacentHTML("afterend", '<div class="small error-text" role="status" data-warning></div>');
    const warning = review.nextElementSibling;
    this.validate = () => {
      if (!form.isConnected) return;
      const duo = f.duo?.checked;
      if (pairAvailable) {
        f.peer.parentElement.hidden = f.peerModel.parentElement.hidden = !duo;
        for (const select of [f.seat,f.peer]) {
          for (const opt of select.options) opt.disabled = duo && !workers.includes(opt.value);
        }
        if (duo && !workers.includes(f.seat.value)) f.seat.value = workers[0];
        if (duo && f.peer.value === f.seat.value) f.peer.value = workers.find(id=>id!==f.seat.value);
      }
      const selected = agents().map(a=>this.model(a.model));
      const reservation = selected.reduce((n,m)=>n+m.reservation_nano,0);
      const min = (Math.ceil(reservation / 1e7) / 100).toFixed(2);
      const available = locked ? this.doc.budget_nano - this.doc.spent_nano - this.doc.reserved_nano : Math.round(budget() * 1e9);
      form.querySelector("[data-rates]").textContent = [...new Set(selected)].map(m=>{
        const rates = m.usd_per_million_tokens;
        return `${m.name} per million tokens · $${rates.input} input · $${rates.cached_input} cached · $${rates.output} output.`;
      }).join(" ") + " GymHub pays for inference. Compute is separate.";
      warning.textContent = duo && !team.directed ? "Turn on directed mode to send separate instructions."
        : duo && !this.me.roles.includes("reviewer") ? "Choose Require my review before starting both agents."
        : duo && f.parallel?.valueAsNumber < 2 ? "Allow at least two parallel agents."
        : available < reservation && form.checkValidity() ? `${duo?"Both models together need":"This model needs"} at least $${min} available for a request. Unused funds are released after each response.` : "";
      submit.disabled = Boolean(warning.textContent) || this.busy;
      const confirm = review.querySelector("[data-confirm]");
      if (confirm) confirm.disabled = submit.disabled;
    };
    form.oninput = () => this.validate();
    form.onsubmit = async event => {
      event.preventDefault();
      if (this.busy || submit.disabled) return;
      const duo = f.duo?.checked;
      const body = {agents:agents(), ...(duo ? {mode:"team_lead"} : {}), limits: {
        inference_budget_usd: budget(), runtime_minutes: locked ? Math.max(1, Math.ceil((doc.deadline-Date.now()/1000)/60)) : f.minutes.valueAsNumber,
        max_parallel: doc.max_parallel || f.parallel?.valueAsNumber || 1}};
      this.busy = true;
      form.inert = true;
      this.el("[data-error]").textContent = "";
      try {
        const {plan} = await api(this.base + "/preview", {method:"POST", body:JSON.stringify(body)});
        if (!form.isConnected) return;
        if (!plan.launch_available) throw new Error("Hosted launches are currently unavailable.");
        const roster = plan.agents.map(a=>esc(a.model.name)+" in the "+esc(a.name)+" seat").join(" and ");
        const key = crypto.randomUUID();
        const until = locked ? "until " + hostedClock(doc.deadline) : `for up to ${plan.limits.runtime_minutes} min`;
        review.innerHTML = `<div class="hosted-line"><strong>Run ${roster}?</strong>
          <div><button type="button">Edit</button> <button type="button" class="primary" data-confirm>${duo?"Start both agents":"Start agent"}</button></div></div>
          <div class="small muted">OpenCode runs ${esc(until)} and stops when its change merges or the attempt ends. The shared $${plan.limits.inference_budget_usd.toFixed(2)} inference cap and deadline stay fixed across restarts.
          ${duo ? "Both start together. Direct each worker separately. Only you can approve their changes and submit." : plan.limits.max_parallel > 1 ? `Start one agent now, with up to ${plan.limits.max_parallel} active at once.` : ""}
          Compute is separate. Closing this tab keeps the agent running.</div>
          ${team.directed ? '<div class="small">Direct this model from team chat or the OpenCode panel beside your VS Code workspace.</div>' : ""}`;
        form.hidden = true;
        review.hidden = false;
        review.querySelector("button").onclick = () => {
          review.hidden = true;
          form.hidden = false;
          this.el("[data-error]").textContent = "";
          f.model.focus();
        };
        const confirm = review.querySelector("[data-confirm]");
        confirm.onclick = () => this.start(review, body, key);
        confirm.focus();
      } catch (error) {
        this.el("[data-error]").textContent = error.message;
      } finally {
        form.inert = false;
        this.busy = false;
        this.validate?.();
      }
    };
  }

  async start(review, body, key) {
    if (this.busy) return;
    this.busy = true;
    review.inert = true;
    this.el("[data-error]").textContent = "";
    try {
      await api(this.base + "/runs", {method:"POST", body:JSON.stringify(body), headers:{"Idempotency-Key":key}});
      this.key = null;
      review.textContent = "Launch accepted. Refreshing status…";
    } catch (error) {
      this.el("[data-error]").textContent = error.message;
    } finally {
      review.inert = false;
      this.busy = false;
      if (this.root.isConnected) this.refresh();
    }
  }

  async stop(button) {
    button.disabled = true;
    this.el("[data-error]").textContent = "";
    try {
      await api(this.base + "/runs/" + encodeURIComponent(button.dataset.hostedStop) + "/stop", {method:"POST", body:"{}"});
      button.textContent = "Stopping…";
    } catch (error) {
      this.el("[data-error]").textContent = error.message;
      button.disabled = false;
    } finally {
      if (this.root.isConnected) this.refresh();
    }
  }
}

async function hostedTeam(box, session, board, team, me, refresh, snapshot) {
  if (!state.me?.hosted_agents || session.where !== "remote" || !Object.keys(board.agents || {}).length) return false;
  box.hostedPanel ??= new HostedPanel(box, session, refresh);
  return box.hostedPanel.update(board, team, me, snapshot);
}

// Keep the editor frame mounted across model changes. Only the board can send
// instructions. The offline sandbox never gets board cookies or run credentials.
function hostedEditor(root, sid, doc, board, team, me, refresh) {
  const frame = root?.querySelector(".env-terminal");
  if (!frame) return;
  const runs = doc?.runs.filter(r => r.sponsor === me.uid && hostedActive(r) && r.reason !== "merged") || [];
  if (!runs.length && !frame.chat) return;
  if (!frame.chat) {
    const panel = document.createElement("aside");
    panel.className = "editor-chat";
    panel.setAttribute("aria-label", "OpenCode in VS Code");
    panel.innerHTML = `<div class="hosted-line"><div class="hosted-heading">${hostedIcon}<strong>OpenCode</strong></div>
        <button type="button" class="small-button" data-stop>Stop</button></div>
      <select aria-label="Hosted agent and model"></select>
      <div class="small muted" data-status></div>
      <div data-patch hidden><div data-checks></div>
        <button class="small-button" aria-haspopup="dialog" type="button" data-review></button></div>
      <div role="log" aria-label="Direct messages"></div>
      <div class="editor-prompts"><button type="button" data-prompt="Explain the failing test and the evidence for your diagnosis. Do not edit files.">Explain</button>
        <button type="button" data-prompt="Give me one hint about the next step without a solution or file changes.">Hint</button>
        <button type="button" data-prompt="Propose the smallest patch, run focused tests and request review. Do not submit.">Draft a fix</button></div>
      <select data-delegate hidden aria-label="Draft a card assignment"></select>
      <form><textarea rows="4" required aria-label="Message OpenCode"
        placeholder="Ask a question or paste a snippet…"></textarea>
        <div class="hosted-line"><span class="small muted" data-count></span><button class="primary">Send</button></div>
      </form><div role="alert" class="small error-text"></div>
      <div class="small muted">Direct message · Your lead can see this. OpenCode works on a separate copy of main. It cannot see your unsaved edits. Uses the shared budget.</div>`;
    frame.append(panel);
    const tabs = root.querySelector(".env-ws-tabs");
    const toggle = document.createElement("button");
    toggle.className = "small-button";
    toggle.textContent = "OpenCode";
    toggle.setAttribute("aria-expanded", "true");
    toggle.onclick = () => {
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded", String(!panel.hidden));
      frame.classList.toggle("with-editor-chat", !panel.hidden);
    };
    if (tabs) tabs.querySelector('[data-pane="term"]').after(toggle);
    frame.classList.add("with-editor-chat");
    const el = selector => panel.querySelector(selector);
    const form = el("form"), select = el("select"), input = el("textarea"), log = el("[role=log]");
    const error = el("[role=alert]"), status = el("[data-status]");
    const drafts = new Map();
    const delegate = el("[data-delegate]");
    const stop = el("[data-stop]"), review = el("[data-review]"), send = form.querySelector("button");
    const base = `/api/env/sessions/${encodeURIComponent(sid)}/hosted-agents/runs/`;
    let current, selectedId, pending = false, stopping = false;
    const prompts = panel.querySelectorAll("[data-prompt]");
    for (const button of prompts) button.onclick = () => {
      if (!current || input.value || button.disabled) return;
      input.value = button.dataset.prompt;
      input.oninput();
      input.focus();
    };
    const controls = () => {
      const ready = current?.state === "running" && current.deadline > Date.now()/1000;
      input.disabled = !current;
      input.readOnly = pending || stopping;
      for (const button of prompts) button.disabled = !ready || pending || stopping || Boolean(input.value);
      delegate.disabled = !ready || pending || stopping || Boolean(input.value);
      select.disabled = pending || stopping || select.options.length <= 1;
      stop.disabled = !current || stopping;
      send.disabled = pending || stopping || !ready || !input.value.trim() || input.value.length > 500;
      el("[data-count]").textContent = input.value.length + " / 500";
      el("[data-count]").classList.toggle("error-text", input.value.length > 500);
    };
    stop.onclick = async () => {
      if (!current || stopping) return;
      const id = current.id;
      stopping = true;
      controls();
      error.textContent = "";
      try {
        await api(base + encodeURIComponent(id) + "/stop", {method:"POST", body:"{}"});
        if (current?.id === id) {
          current = null;
          status.textContent = "Stopping…";
        }
      } catch (e) {
        if (current?.id === id) error.textContent = e.message;
      } finally {
        stopping = false;
        controls();
        if (frame.isConnected) refresh();
      }
    };
    input.oninput = () => { if (current) drafts.set(current.id, input.value); controls(); };
    delegate.onchange = () => {
      if (!current || delegate.disabled || !delegate.value) return;
      input.value = `Take the ${delegate.value} card only. Reproduce the failure, propose a minimal fix and report the tests you ran. Request my review before merging.`;
      delegate.value = "";
      input.oninput();
      input.focus();
    };
    form.onsubmit = async event => {
      event.preventDefault();
      if (send.disabled || !current || current.deadline <= Date.now()/1000) return;
      const id = current.id;
      pending = true;
      controls();
      error.textContent = "";
      try {
        await api(base + encodeURIComponent(id) + "/messages",
          {method:"POST", body:JSON.stringify({text:input.value})});
        drafts.delete(id);
        if (current?.id === id) input.value = "";
      } catch (e) {
        if (current?.id === id) error.textContent = e.message;
      } finally {
        pending = false;
        controls();
        if (frame.isConnected) refresh();
      }
    };
    frame.chat = (runs, doc, board, team, actor = me) => {
      const open = frame.querySelector(".patch-review");
      const canReview = m => m?.state === "awaiting_review" && actor.roles?.includes("reviewer") &&
        m.author !== actor.member && (!m.review_by || m.review_by===actor.member);
      if (open && team) {
        const latest = team.merges?.find(m => m.merge_id === open.dataset.merge);
        open.syncReview(latest, canReview(latest), board.lanes?.[open.dataset.merge]);
      }
      const options = runs.map(r => {
        const model = state.me.hosted_agents.models.find(m => m.id === r.model);
        return `<option value="${esc(r.id)}">${esc(model?.name || r.model)} · ${esc(team.names?.[r.seat] || r.seat)}</option>`;
      }).join("");
      if (select.dataset.options !== options) {
        select.dataset.options = options;
        // A worker can finish while the user is typing. Never fall through
        // to a different run, even a replacement in the very same seat.
        select.innerHTML = '<option value="" disabled>' + (options ? "Choose an agent" : "No active model") + '</option>' + options;
        selectedId ??= runs[0]?.id;
        select.value = runs.some(r => r.id === selectedId) ? selectedId : "";
      }
      select.onchange = () => {
        const next = runs.find(r => r.id === select.value);
        if (next) selectedId = next.id;
        if (!next || next.id !== current?.id) {
          input.value = drafts.get(next?.id) || "";
          error.textContent = "";
        }
        current = next;
        const cards = current?.review_by ? (board.cards || []).filter(card =>
          card.state === "open" && card.kind !== "judgment" &&
          (card.depends_on || []).every(id=>board.cards.some(c=>c.id===id && c.state==="done"))) : [];
        delegate.hidden = !cards.length;
        const choices = cards.map(c=>`<option value="${esc(c.id)}">${esc(c.title || c.id)}</option>`).join("");
        if (delegate.dataset.choices !== choices) {
          delegate.dataset.choices = choices;
          delegate.innerHTML = '<option value="">Draft a card assignment…</option>'+choices;
        }
        controls();
        const patch = current && hostedPatch(team, current);
        el("[data-patch]").hidden = !patch;
        if (patch) {
          el("[data-checks]").innerHTML = envReviewChecks(team, patch);
          review.textContent = (canReview(patch) ? "Review patch #" : "View patch #") + patch.seq;
          review.onclick = () => {
            if (!frame.querySelector(".patch-review")) envReviewPatch(frame, sid, patch, team,
              canReview(patch), board.lanes?.[patch.merge_id], refresh);
          };
        }
        if (!current) {
          log.replaceChildren();
          delete log.dataset.html;
          status.textContent = !doc ? "Checking connection…" : runs.length ? "Run ended. Choose another agent."
            : "Run ended. Launch another agent from the task page.";
          return;
        }
        stop.setAttribute("aria-label", "Stop " + (team.names?.[current.seat] || current.seat));
        status.textContent = current.state + " · " + hostedProgress(current, board, team) +
          " · Ends " + hostedClock(current.deadline) + " · " + hostedUSD(doc.spent_nano) + " spent of " +
          hostedUSD(doc.budget_nano) + " · " + hostedUSD(doc.reserved_nano) + " reserved";
        const chat = (board.chat || []).filter(m => m.at >= current.created_at &&
          (!m.hosted_run_id || m.hosted_run_id === current.id) &&
          ((m.by === me.member && m.to === current.seat) || (m.by === current.seat && m.to === me.member)));
        const html = chat.map(m => `<p><b>${m.by === me.member ? "You" : "OpenCode"}</b>${esc(m.text)}</p>`).join("");
        if (html !== log.dataset.html) {
          log.dataset.html = html;
          log.innerHTML = html || '<span class="small muted">Ask for a plan, a patch or the test that proves it works.</span>';
          log.scrollTop = log.scrollHeight;
        }
      };
      select.onchange();
    };
  }
  frame.chat(runs, doc, board, team, me);
}

// Re-fetch the authenticated user's workspace. Never put a tunnel secret in the board URL.
async function renderHostedWorkspace(sid, attempt) {
  const here = location.hash;
  const base = "/api/env/sessions/" + encodeURIComponent(sid);
  const {session} = await api(base);
  if (location.hash !== here) return;
  const task = "#/task/" + encodeURIComponent(session.gym) + "/" + encodeURIComponent(session.slug);
  setCrumbs([["Practice", "#/tasks"], [session.slug, task], ["Workspace", null]]);
  view.innerHTML = `<section class="hosted-workspace"><a href="${esc(task)}">← Return to task and run controls</a>
    <div data-sync></div><div data-workspace></div><div role="status"></div></section>`;
  const root = view.querySelector("[data-workspace]");
  const sync = view.querySelector("[data-sync]");
  let timer, generation = 0, syncing = false;
  sync.onclick = async event => {
    const button = event.target.closest("#env-ws-sync");
    if (attempt || !button || syncing) return;
    button.disabled = syncing = true;
    try {
      await api(base + "/team/workspace/sync", {method:"POST", body:"{}"});
      if (root.isConnected) await poll();
    } catch (e) {
      button.disabled = false;
      root.nextElementSibling.textContent = e.message;
    } finally {
      syncing = false;
    }
  };
  state.disposers.push(() => clearTimeout(timer));
  async function poll() {
    clearTimeout(timer);
    const id = ++generation;
    let delay = 4000;
    try {
      const [{team, me}, {board}, doc] = await Promise.all([api(base + "/team"), api(base + "/team/board"),
        api(base + "/hosted-agents/runs", {cache:"no-store"})]);
      if (!root.isConnected || generation !== id) return;
      const ws = attempt ? session : me.workspace;
      if (!["ready", "running"].includes(ws?.state) || !ws.ide_url) {
        sync.replaceChildren();
        root.textContent = "Your editor is closed. Return to the task to start a workspace.";
        return;
      }
      if (root.ide !== ws.ide_url) {
        root.ide = ws.ide_url;
        root.innerHTML = envWorkspaceFrames(ws.terminal_url, ws.ide_url, 680, "env-ws-tabs-full");
        root.querySelector("a").remove();
      }
      if (!attempt) {
        const html = envWorkspaceSync(team, ws);
        if (sync.dataset.html !== html) {
          sync.innerHTML = html;
          sync.dataset.html = html;
        }
        sync.inert = false;
      }
      if (!attempt) workspaceChecks(root, session);
      hostedEditor(root, sid, doc, board, team, {...me, uid:state.me.user.uid}, poll);
      root.nextElementSibling.textContent = "";
      if (!ws.syncing && !doc.runs.some(hostedActive)) delay = 20000;
    } catch {
      if (!root.isConnected || generation !== id) return;
      sync.inert = true;
      root.querySelector(".env-terminal")?.chat?.([], null);
      root.nextElementSibling.textContent = "Workspace status unavailable. Retrying…";
      const check = root.querySelector("[data-public-check]");
      if (check) check.disabled = true;
    }
    timer = setTimeout(poll, delay);
  }
  await poll();
}

// Keep output in the same DOM node while polling, separate from board verification.
function workspaceChecks(root, session) {
  const tabs = root.querySelector(".env-ws-tabs");
  if (!tabs || session.gym !== "teams" || session.slug !== "prefix_cache_serving" || session.mode !== "practice") return;
  const existing = root.querySelector("[data-public-check]");
  if (existing) {
    existing.disabled = existing.dataset.busy === "yes" || session.deadline <= Date.now()/1000;
    return;
  }
  const button = document.createElement("button");
  button.className = "small-button primary";
  button.dataset.publicCheck = "";
  button.disabled = session.deadline <= Date.now()/1000;
  button.textContent = "Run public tests";
  button.title = "Runs python3 /app/check.py on your saved files in this workspace";
  tabs.after(button);
  const result = document.createElement("details");
  result.className = "workspace-result";
  result.innerHTML = '<summary>Test output · your saved files</summary><pre tabindex="0"></pre>';
  result.hidden = true;
  button.after(result);
  button.onclick = async () => {
    if (button.disabled) return;
    button.disabled = true;
    button.dataset.busy = "yes";
    result.open = true;
    result.hidden = false;
    const output = result.querySelector("pre");
    const heading = result.querySelector("summary");
    heading.textContent = "Running public tests on your saved files…";
    output.textContent = "";
    try {
      const answer = await api("/api/env/sessions/"+encodeURIComponent(session.session_id)+"/team/workspace/check",
        {method:"POST",body:"{}"});
      const label = answer.exit === 0 ? "Passed" : answer.exit === -1 ? "Timed out" : "Failed";
      heading.textContent = label+" · your saved files · "+new Date().toLocaleTimeString();
      output.textContent = answer.output || "No output.";
    } catch (error) {
      heading.textContent = "Tests unavailable";
      output.textContent = error.message;
    } finally {
      delete button.dataset.busy;
      button.disabled = session.deadline <= Date.now()/1000;
    }
  };
}
