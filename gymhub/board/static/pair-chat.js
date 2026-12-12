"use strict";

// The private tutor sees the published brief and explicit messages only.
// A workspace agent uses its own attempt-scoped channel and MCP permissions.
const pairWorkspace = (() => {
  const paths = {
    chat: 'M20 14a4 4 0 0 1-4 4h-6l-6 3v-5a4 4 0 0 1-1-3V7a4 4 0 0 1 4-4h9a4 4 0 0 1 4 4z M8 9h8M8 13h5',
    brief: 'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6M8 12h8M8 16h6',
    hint: 'M9 17h6c0-4 4-4 4-9a7 7 0 0 0-14 0c0 5 4 5 4 9z M10 21h4',
    code: 'm7 7-5 5 5 5M17 7l5 5-5 5M14 4l-4 16',
    patch: 'm14 5 5 5M4 16 17 3q1-1 2 0l2 2q1 1 0 2L8 20l-6 2z',
    send: 'M12 20V4m-7 7 7-7 7 7',
    reset: 'M3 4v6h6M3 10a9 9 0 1 1 1 7',
    arrow: 'M5 12h14m-6-6 6 6-6 6',
    terminal: 'm4 5 7 7-7 7m10-1h7',
    spark: 'M10 3c1 6 2 8 8 9-6 1-7 3-8 9-1-6-2-8-8-9 6-1 7-3 8-9zm9-2v6m-3-3h6',
  };
  const icon = id => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[id]}"/></svg>`;
  const prompts = [
    ["brief", "Clarify the task", "Explain the task in plain language. What would a correct solution do?"],
    ["hint", "Give me a hint", "Give me one hint about where to start. Don’t reveal the solution."],
    ["code", "Explain code", "Walk me through this code and explain which edge cases matter.\n\n"],
    ["patch", "Implement a fix", "Implement the smallest fix and add a regression test. Show me the changes for review. Don’t submit."],
  ];

  function setup(launch) {
    if (!launch) return;
    const title = launch.querySelector("h2");
    title.innerHTML = icon("terminal") + "Workspace";
    const rules = document.createElement("details");
    rules.className = "pair-rules";
    rules.innerHTML = "<summary>Timing, rules & limits</summary>";
    for (const item of [...launch.children]) {
      if (item.id === "env-attempt-policy" || item.matches("details, p") && !item.querySelector("select") && !item.textContent.includes("Your last workspace ended")) rules.append(item);
    }
    const mode = launch.querySelector("#env-attempt-mode");
    const top = document.createElement("div");
    top.className = "pair-setup-head";
    launch.prepend(top);
    top.append(title);
    if (mode) {
      mode.setAttribute("aria-label", "Attempt type");
      const line = mode.closest("p");
      top.append(mode);
      line.remove();
    }
    top.after(rules);
    const form = launch.querySelector('form[data-quick="task"]');
    if (!form) return;
    const solo = launch.querySelector(".task-solo");
    const roles = form.querySelector(".task-roles");
    const choices = document.createElement("div");
    choices.className = "pair-modes";
    choices.innerHTML = '<button type="button">Human + agent</button><button type="button">Agent only</button><button type="button">Solo / team</button>';
    if (form.dataset.single !== "1") choices.children[1].textContent = "Agents only";
    form.before(choices);
    const choose = i => {
      [...choices.children].forEach((b,j) => b.setAttribute("aria-pressed", i === j));
      form.hidden = i === 2;
      solo.hidden = i !== 2;
      if (!form.hidden) {
        roles.querySelectorAll("input")[i].checked = true;
        form.dispatchEvent(new Event("change", {bubbles: true}));
      }
    };
    [...choices.children].forEach((b,i) => b.onclick = () => choose(i));
    choose(0);
    roles.querySelectorAll("label").forEach(label => label.hidden = true);
    const options = document.createElement("details");
    options.className = "pair-agents";
    options.innerHTML = "<summary></summary>";
    const list = form.querySelector(".env-quick-agents");
    list.before(options);
    options.append(list);
    const names = () => {
      const selected = [...list.querySelectorAll('input[name="agent"]:checked')].map(input =>
        input.closest("label").querySelector("span").textContent.replace(/ \(open source\)$/, ""));
      options.firstChild.textContent = selected.join(", ") || "Choose an agent";
    };
    list.onchange = names;
    names();
    if (roles.nextElementSibling?.matches("h3")) roles.nextElementSibling.remove();
    const advanced = form.querySelector("details.fold");
    if (advanced) options.append(advanced);
    const footer = form.querySelector("button.primary").parentElement;
    footer.classList.add("pair-start");
    const reminder = footer.querySelector("span");
    if (reminder) options.append(reminder);
    if (launch.querySelector(".hosted-quick")) {
      const other = document.createElement("details");
      other.className = "pair-other";
      other.innerHTML = "<summary>Bring your own agent or use a saved team</summary>";
      choices.before(other);
      other.append(choices, form, solo);
    }
  }

  function mount({data, gym, slug, current, statement}) {
    const page = view.querySelector(".repo-page");
    const work = page.querySelector("#env-work");
    const brief = page.querySelector(".repo-brief");
    const heading = page.querySelector(".repo-heading");
    const active = current && ENV_ACTIVE.includes(current.state);
    const agent = active && current.where === "remote" && current.entrant?.humans === 1 && current.agents?.length === 1
      && !current.submit_requested_at && !current.team ? current.agents[0] : null;
    const task = data.task;
    const tutor = Boolean(state.me?.plan_agent && task.modes?.includes("practice"));
    page.classList.add("pair-page");
    heading.querySelector(".jump-setup")?.remove();
    const taskTitle = brief.querySelector(":scope > h2");
    if (taskTitle) taskTitle.innerHTML = icon("brief") + "Task brief";
    setup(work.querySelector(".task-launch"));
    if (page.classList.contains("repo-setup") && work.querySelector(".hosted-quick")) {
      brief.before(work);
    }
    if (active && current.team) {
      page.classList.add("pair-team");
      const toggle = document.createElement("details");
      toggle.innerHTML = '<summary>View task brief</summary>';
      brief.before(toggle);
      toggle.append(brief);
      return;
    }
    const left = page.querySelector(".pair-left");
    if (active) {
      const fold = document.createElement("details");
      fold.innerHTML = "<summary>View task brief</summary>";
      left.prepend(fold);
      fold.append(brief);
    }
    const panel = document.createElement("aside");
    panel.className = "pair-chat";
    panel.setAttribute("aria-label","Agent chat");
    left.after(panel);
    const tabs = document.createElement("div");
    tabs.className = "pair-tabs";
    tabs.innerHTML = `<button aria-pressed="true">${icon("brief")} Task</button><button aria-pressed="false">${icon("chat")} Agent chat</button>`;
    const switchTab = chat => {
      page.classList.toggle("chat-open", chat);
      tabs.children[0].setAttribute("aria-pressed", !chat);
      tabs.children[1].setAttribute("aria-pressed", chat);
    };
    tabs.children[0].onclick = () => switchTab(false);
    tabs.children[1].onclick = () => switchTab(true);
    heading.append(tabs);
    const key = "gymhub:pair:" + JSON.stringify([state.me.user.uid, gym, slug, task.id, tutor]);
    let saved = {};
    try { saved = JSON.parse(sessionStorage.getItem(key)) || {}; } catch {}
    let history = Array.isArray(saved.history) ? saved.history : [];
    let direct = Boolean(agent);
    let messages = current?.pair_messages || [];
    let pending = false;
    const controller = new AbortController();
    state.disposers.push(() => controller.abort());
    const previous = state.pairChat;
    if (previous?.key === key && previous.mobile && !previous.signal.aborted) switchTab(true);
    previous?.cancel();
    state.pairChat = {key, signal:controller.signal, cancel:() => controller.abort(),
      get mobile() { return page.classList.contains("chat-open"); }};
    panel.innerHTML = `
      <div class="pair-chat-head"><span class="pair-avatar">${icon("spark")}</span>
        <div><h2>Agent chat</h2><span class="pair-sub"></span></div>
        ${agent ? '<button class="pair-refresh" title="Refresh agent messages" aria-label="Refresh agent messages">' + icon("reset") + '</button>' : ""}
        <button class="pair-clear" title="Clear private chat" aria-label="Clear private chat">${icon("reset")}</button></div>
      ${agent && tutor ? '<div class="pair-switch"><button>Workspace agent</button><button>Private tutor</button></div>' : ""}
      ${agent ? '<button type="button" class="pair-connect">View connection setup →</button>' : ""}
      <div class="pair-log" role="log" aria-label="Conversation"></div>
      <div class="pair-starters">${prompts.map(([id, label],i)=>`<button type="button" data-intent="${i}">${icon(id)}${label}${icon("arrow")}</button>`).join("")}</div>
      <form class="pair-composer">
        <textarea rows="3" aria-label="Message" placeholder="Ask about the task or paste code…" required></textarea>
        <div><span>${icon("brief")} Task brief</span>
        <button type="button" class="pair-file">${icon("code")} Add code</button>
        <input type="file" hidden accept="text/*,.py,.js,.ts,.go,.cpp,.rs,.c,.java,.sql,.json,.yaml,.md">
        <button aria-label="Send message" type="submit">${icon("send")}</button></div>
      </form>
      <div class="pair-note"></div><div class="pair-error" role="alert"></div>`;
    const el = selector => panel.querySelector(selector);
    const log = el(".pair-log"), input = el("textarea"), form = el("form");
    const send = el("[type=submit]"), clear = el(".pair-clear"), error = el(".pair-error");
    const starters = el(".pair-starters");
    const buttons = [...panel.querySelectorAll(".pair-switch button")];
    const draftKey = () => direct ? "agent-" + current.session_id : tutor ? "tutor" : "external";
    const save = () => {
      saved[draftKey()] = input.value;
      saved.history = history.slice(-12);
      try { sessionStorage.setItem(key, JSON.stringify(saved)); } catch {}
    };
    function bubble(label, text, self = false) {
      const row = document.createElement("div");
      row.className = "pair-turn" + (self ? " mine" : "");
      row.innerHTML = `<b>${esc(label)}</b><div></div>`;
      const content = row.lastChild;
      content.textContent = text;
      log.append(row);
      return content;
    }
    function answer(label,text) {
      const content = bubble(label,"");
      // Do not render arbitrary model HTML, images, links or commands.
      text.split(/^```[^\n]*\n([\s\S]*?)^```[ \t]*$/gm).forEach((chunk,i) => {
        if (i%2 === 0) return content.append(chunk);
        const pre = document.createElement("pre");
        pre.textContent = chunk;
        const copy = document.createElement("button");
        copy.textContent = "Copy code";
        copy.onclick = async () => {
          try { await navigator.clipboard.writeText(chunk); copy.textContent = "Copied"; }
          catch { copy.textContent = "Select the code to copy"; }
        };
        content.append(pre,copy);
      });
    }
    if (agent) el(".pair-connect").onclick = () => {
      switchTab(false);
      const connect = work.querySelector("#env-solo-agents");
      connect?.scrollIntoView({block:"center"});
      connect?.querySelector("[data-solo-join], [data-client]")?.focus({preventScroll:true});
    };
    function refreshControls() {
      input.readOnly = pending;
      el(".pair-file").disabled = pending;
      if (agent) {
        el(".pair-refresh").hidden = !direct;
        el(".pair-connect").hidden = !direct || Boolean(agent.heard_at);
      }
      buttons.forEach(b => b.disabled = pending);
      send.disabled = pending || !input.value.trim() || input.value.length > input.maxLength;
      clear.disabled = pending;
      clear.hidden = direct || (!history.length && !input.value);
      input.style.height = "auto";
      input.style.height = Math.min(164,input.scrollHeight + 3) + "px";
    }
    function render() {
      const external = !direct && !tutor;
      const turns = direct ? messages.length : history.length;
      panel.classList.toggle("has-thread", Boolean(turns));
      el(".pair-sub").textContent = direct ? (agent.name || agent.harness) + (agent.heard_at ? " · Shared workspace" : " · Awaiting connection")
        : tutor ? "DeepSeek · Private tutor" : "Bring your own agent";
      el(".pair-note").textContent = direct ? "Your agent sees messages on its next tool call. If idle, ask it to check chat in your client."
        : tutor ? "Shares the brief and your messages. The tutor can draft code, but can’t edit your workspace."
        : data.remote?.available ? "Copy the prompt to your own agent, or start a Human + agent workspace to chat here."
        : "Copy the prompt into your coding agent. Live chat requires a shared browser workspace.";
      buttons.forEach((b,i) => b.setAttribute("aria-pressed", i === Number(!direct)));
      input.maxLength = direct ? 4000 : 2000;
      send.innerHTML = external ? "Copy prompt" : icon("send");
      send.setAttribute("aria-label",external ? "Copy prompt" : "Send message");
      input.placeholder = external ? "Write a request for your agent…" : "Ask a question or paste code…";
      log.replaceChildren();
      if (!turns) {
        log.innerHTML = `<div class="pair-welcome"><h3>${direct ? "What should we work on?" : "Where would you like to start?"}</h3>
          <p>${direct ? "Ask a question or delegate the fix. Your agent can edit files and run tests."
           : tutor ? "I have the task brief. Ask for a nudge, paste code to discuss, or request a full solution."
           : "Choose a starting point or write your own request. The task brief goes with it."}</p></div>`;
      } else if (direct) {
        for (const m of messages) {
          if (m.role === "human") bubble("You",m.text,true);
          else answer(agent.name || "Agent",m.text);
        }
      } else for (const turn of history) {
        bubble("You",turn.question,true);
        answer("Tutor",turn.answer);
      }
      starters.classList.toggle("compact", Boolean(turns));
      log.scrollTop = log.scrollHeight;
      refreshControls();
    }
    input.value = saved[draftKey()] || (direct && !tutor ? saved.external || "" : "");
    const attachment = el('[type="file"]');
    el(".pair-file").onclick = () => attachment.click();
    attachment.onchange = async () => {
      const file = attachment.files[0];
      if (!file) return;
      attachment.value = "";
      const target = draftKey();
      try {
        if (file.size > 16000) throw new Error("File too large. Paste the relevant lines instead.");
        const code = await file.text();
        if (target !== draftKey() || pending) return;
        if (code.includes("\0")) throw new Error("Choose a plain text source file.");
        const draft = input.value.trimEnd() + "\n\n" + file.name + "\n" + code;
        if (draft.length > input.maxLength) throw new Error("Paste a smaller excerpt. This message fits " + input.maxLength + " characters.");
        input.value = draft.trimStart();
        input.oninput(); input.focus();
      } catch (e) { error.textContent = e.message; }
    };
    buttons.forEach((b,i) => b.onclick = () => {
      save(); direct = i === 0; input.value = saved[draftKey()] || ""; error.textContent = ""; render();
    });
    clear.onclick = () => {
      if (history.length && !confirm("Clear this task’s private conversation in this tab?")) return;
      history = []; input.value = ""; error.textContent = ""; save(); render(); input.focus();
    };
    input.oninput = () => { error.textContent = ""; refreshControls(); save(); };
    input.onkeydown = event => {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        if (!send.disabled) form.requestSubmit();
      }
    };
    starters.onclick = event => {
      const button = event.target.closest("button");
      if (!button || pending) return;
      const prompt = prompts[button.dataset.intent][2];
      if (!input.value || prompts.some(p => p[2] === input.value)) input.value = prompt;
      else if (!input.value.includes(prompt)) input.value = prompt + "\n" + input.value;
      input.oninput(); input.focus();
      if (input.value.length > input.maxLength) error.textContent = "Shorten your message to " + input.maxLength + " characters.";
    };
    panel.receive = session => {
      if (!agent || session.session_id !== current.session_id) return;
      agent.heard_at = session.agents?.[0]?.heard_at;
      el(".pair-connect").hidden = !direct || Boolean(agent.heard_at);
      const latest = session.pair_messages || [];
      if ((latest.at(-1)?.seq || 0) > (messages.at(-1)?.seq || 0)) {
        messages = latest;
        if (direct && !pending) render();
      } else if (direct && agent.heard_at) el(".pair-sub").textContent = (agent.name || agent.harness) + " · Shared workspace";
    };
    if (agent) el(".pair-refresh").onclick = async event => {
      const btn = event.currentTarget;
      btn.disabled = true;
      try {
        const result = await api("/api/env/sessions/" + encodeURIComponent(current.session_id));
        panel.receive(result.session);
        error.textContent = "";
      } catch (e) { error.textContent = e.message; }
      finally { btn.disabled = false; }
    };
    form.onsubmit = async event => {
      event.preventDefault();
      const question = input.value.trim();
      if (!question || pending || question.length > input.maxLength) return;
      error.textContent = "";
      if (!direct && !tutor) {
        const prompt = task.title + "\n\n" + statement + "\n\n" + question;
        try { await navigator.clipboard.writeText(prompt); el(".pair-note").textContent = "Copied with the task brief. Paste it into your coding agent."; }
        catch {
          const copy = document.createElement("textarea");
          copy.readOnly = true;
          copy.value = prompt;
          copy.setAttribute("aria-label","Prompt to copy");
          error.textContent = "Copy the selected prompt manually.";
          error.append(copy);
          copy.select();
        }
        return;
      }
      pending = true;
      refreshControls();
      panel.classList.add("has-thread");
      starters.classList.add("compact");
      el(".pair-welcome")?.remove();
      bubble("You", question, true);
      const progress = bubble(direct ? "Chat" : "Tutor",direct ? "Sending…" : "Thinking…");
      log.scrollTop = log.scrollHeight;
      try {
        if (direct) {
          const result = await api("/api/env/sessions/" + encodeURIComponent(current.session_id) + "/chat",
            {method:"POST",body:JSON.stringify({text:question})});
          if (result.messages.at(-1).seq > (messages.at(-1)?.seq || 0)) messages = result.messages;
        } else {
          const text = await studyPlans.tutorReply({practice_task:task.id,context:"Repository practice",
            question, history:history.slice(-4).map(t => ({question:t.question,answer:t.answer.slice(0,4000)}))},
            partial => {
              const near = log.scrollHeight - log.scrollTop - log.clientHeight < 60;
              progress.textContent = partial;
              if (near) log.scrollTop = log.scrollHeight;
            }, controller.signal);
          if (!text?.trim()) throw new Error("No reply received. Please try again.");
          history.push({question,answer:text});
        }
        input.value = "";
        if (direct && !tutor) delete saved.external;
        if (!controller.signal.aborted) save();
      } catch (e) { error.textContent = e.message; }
      finally { pending = false; render(); }
    };
    render();
  }
  return {mount,update:session => view.querySelector(".pair-chat")?.receive?.(session)};
})();
