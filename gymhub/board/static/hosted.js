"use strict";
// A team attempt owns the budget and deadline. The browser only selects a sponsored seat
// and asks the board to preview, launch or stop. No run credentials reach this page.
const hostedActive = (run) => ["queued", "starting", "running"].includes(run?.state);
const hostedUSD = (nano) => nano > 0 && nano < 100000 ? "<$0.0001"
  : "$" + (nano / 1e9).toFixed(nano % 1e7 ? 4 : 2);
const hostedClock = (seconds) => new Date(seconds * 1000).toLocaleTimeString([], {hour: "numeric", minute: "2-digit"});
const hostedIcon = `<svg class="hosted-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
  <path d="M7 18a5 5 0 0 1-1-9.9 6.5 6.5 0 0 1 12.4 1A4.5 4.5 0 0 1 18 18H7Z"/><path d="m9 11 2 2-2 2m4 0h2"/></svg>`;

function hostedQuick(gym, slug, remote) {
  if (!remote || !state.me?.hosted_agents?.launch_available) return "";
  return `<div class="hosted hosted-quick"><div class="hosted-heading">${hostedIcon}
    <div><strong>Run OpenCode on GymHub</strong>
    <div class="small muted">You lead. Open a browser workspace, then choose a model, budget and review settings. No API key needed.</div></div></div>
    <button type="button" data-hosted-quick data-gym="${esc(gym)}" data-slug-hosted="${esc(slug)}">Set up hosted agent</button>
    <span role="alert" class="error-text small"></span></div>`;
}

function hostedQuickWire(root, start, prepare = () => undefined) {
  root.querySelectorAll("[data-hosted-quick]").forEach(button => {
    button.onclick = async () => {
      const {gym, slugHosted: slug} = button.dataset;
      const output = button.nextElementSibling;
      button.disabled = true;
      output.textContent = "";
      try {
        const mode = prepare();
        const {entrant} = await api("/api/env/entrants/quick", {method: "POST",
          body: JSON.stringify({agents: [{kind: "opencode"}], include_me: true})});
        if (!button.isConnected) return;
        await start(gym, slug, entrant.entrant_id, mode);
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
  const merge = (team.merges || []).findLast(m => m.author === run.seat && m.created_at >= run.created_at &&
    (!run.finished_at || m.created_at <= run.finished_at));
  if (merge) return `Merge #${merge.seq} · ${merge.state.replaceAll("_", " ")}`;
  if (run.state === "completed") return "Worker finished";
  const note = board.now?.[run.seat];
  if (note?.text && note.at >= run.created_at) return note.text;
  const card = (board.cards || []).find(c => c.owner === run.seat && ["claimed", "review"].includes(c.state));
  if (card) return (card.state === "review" ? "In review · " : "Working on · ") + card.title;
  if (run.reserved_nano) return "Waiting for model output";
  return team.directed ? "Send instructions in the team chat" : "Checking the task inbox";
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
      <span>Compute is outside the inference cap</span></div>
    ${envUsage(doc.usage, true)}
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
      <div data-runs></div><div data-review-policy class="small"></div><div data-setup></div>
      <div class="small error-text" role="alert" data-error></div>`;
    box.prepend(this.root);
    this.root.addEventListener("click", e => {
      const stop = e.target.closest("[data-hosted-stop]");
      if (stop) this.stop(stop);
    });
  }

  el(selector) { return this.root.querySelector(selector); }
  model(id) { return this.catalog.models.find(m => m.id === id); }

  async update(board, team, me, status) {
    const generation = this.generation = (this.generation || 0) + 1;
    let doc;
    try {
      doc = status ?? await api(this.base + "/runs", {cache: "no-store"});
    } catch {
      if (generation !== this.generation) return;
      this.el("[data-update]").textContent = "Status unavailable · retrying";
      this.el("[data-setup]").inert = true;
      this.root.hidden = false;
      return true;
    }
    if (!this.root.isConnected || generation !== this.generation) return true;
    this.doc = doc;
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
      row.firstElementChild.innerHTML = `<b>${esc(label)}</b> · ${esc(this.model(run.model)?.name || run.model)}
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
    const key = JSON.stringify([offer, seats, reason, doc.budget_nano, doc.deadline, doc.max_parallel]);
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
    if (reviewers.length) {
      policy.textContent = "Merge review required · " + reviewers.map(id => team.names?.[id] || id).join(", ");
      return;
    }
    const canAssign = me.roles.includes("lead") && !team.merges.length &&
      ["ready", "running"].includes(this.session.state);
    const notice = "This team merges changes automatically after checks unless a regression blocks them.";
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
    const models = catalog.models.map(m => `<option value="${esc(m.id)}" ${m.default ? "selected" : ""}>${esc(m.name)}</option>`).join("");
    form.innerHTML = `<div class="hosted-fields">
      <label>Agent seat<select name="seat">${names}</select></label>
      <label>Model<select name="model">${models}</select></label>
      ${locked ? "" : `<label>Inference budget ($)<input name="budget" type="number" min="0.01" max="25" required step="0.01" value="${defaults.inference_budget_usd}"></label>
        <label>Runtime (min)<input name="minutes" type="number" min="1" max="${maxMinutes}" required step="1" value="${Math.min(maxMinutes, defaults.runtime_minutes)}"></label>
        ${slots > 1 ? `<label>Max parallel agents<input name="parallel" type="number" min="1" max="${slots}" required step="1" value="${Math.min(slots, defaults.max_parallel)}"></label>` : ""}`}
      <button class="primary" type="submit">Review launch</button></div>
      <div class="muted small" data-rates></div>`;
    const review = document.createElement("div");
    review.hidden = true;
    this.el("[data-setup]").append(form, review);
    const f = form.elements;
    const budget = () => locked ? doc.budget_nano / 1e9 : f.budget.valueAsNumber;
    const submit = form.querySelector("button");
    review.insertAdjacentHTML("afterend", '<div class="small error-text" role="status" data-warning></div>');
    const warning = review.nextElementSibling;
    this.validate = () => {
      if (!form.isConnected) return;
      const model = this.model(f.model.value);
      const rates = model.usd_per_million_tokens;
      const min = (Math.ceil(model.reservation_nano / 1e7) / 100).toFixed(2);
      const available = locked ? this.doc.budget_nano - this.doc.spent_nano - this.doc.reserved_nano : Math.round(budget() * 1e9);
      const enough = available >= model.reservation_nano;
      form.querySelector("[data-rates]").textContent = `Per million tokens · $${rates.input} input · $${rates.cached_input} cached · $${rates.output} output. GymHub pays for inference. Compute is separate.`;
      warning.textContent = enough || !form.checkValidity() ? "" : `This model needs at least $${min} available for a request. Unused funds are released after each response.`;
      submit.disabled = !enough || this.busy;
      const confirm = review.querySelector("[data-confirm]");
      if (confirm) confirm.disabled = !enough || this.busy;
    };
    form.oninput = () => this.validate();
    form.onsubmit = async event => {
      event.preventDefault();
      if (this.busy || submit.disabled) return;
      const body = {agents: [{seat: f.seat.value, model: f.model.value}], limits: {
        inference_budget_usd: budget(), runtime_minutes: locked ? Math.max(1, Math.ceil((doc.deadline-Date.now()/1000)/60)) : f.minutes.valueAsNumber,
        max_parallel: doc.max_parallel || f.parallel?.valueAsNumber || 1}};
      this.busy = true;
      form.inert = true;
      this.el("[data-error]").textContent = "";
      try {
        const {plan} = await api(this.base + "/preview", {method:"POST", body:JSON.stringify(body)});
        if (!form.isConnected) return;
        if (!plan.launch_available) throw new Error("Hosted launches are currently unavailable.");
        const agent = plan.agents[0];
        const key = crypto.randomUUID();
        const until = locked ? "until " + hostedClock(doc.deadline) : `for up to ${plan.limits.runtime_minutes} min`;
        review.innerHTML = `<div class="hosted-line"><strong>Run ${esc(agent.model.name)} in the ${esc(agent.name)} seat?</strong>
          <div><button type="button">Edit</button> <button type="button" class="primary" data-confirm>Start agent</button></div></div>
          <div class="small muted">OpenCode runs ${esc(until)} and stops when its change merges or the attempt ends. The shared $${plan.limits.inference_budget_usd.toFixed(2)} inference cap and deadline stay fixed across restarts.
          ${plan.limits.max_parallel > 1 ? `Start one agent now, with up to ${plan.limits.max_parallel} active at once.` : ""}
          Compute is separate. Closing this tab keeps the agent running.</div>
          ${team.directed ? '<div class="small">Give the agent instructions in the team chat.</div>' : ""}`;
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

async function hostedTeam(box, session, board, team, me, refresh, status) {
  if (!state.me?.hosted_agents || session.where !== "remote" || !Object.keys(board.agents || {}).length) return false;
  box.hostedPanel ??= new HostedPanel(box, session, refresh);
  return box.hostedPanel.update(board, team, me, status);
}
