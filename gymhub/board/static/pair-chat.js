"use strict";

// The private tutor sees the published brief and explicit messages only.
// A workspace agent uses its own attempt-scoped channel and MCP permissions.
const pairWorkspace = (() => {
  const paths = {
    external: 'M14 3h7v7M21 3 10 14M10 4H4v16h16v-6',
    close: 'M6 6l12 12M18 6 6 18',
    expand: 'M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5',
    restore: 'M4 9h5V4m6 0v5h5M4 15h5v5m6 0v-5h5',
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

  // Keep the iframe in place. Even moving it into another parent reconnects code-server.
  function workspaceBar(page, work, brief, heading, panel, current, signal) {
    const terminal = work.querySelector(".env-terminal");
    const bar = document.createElement("div");
    bar.className = "pair-bar";
    terminal.before(bar);
    const panes = work.querySelector(".env-ws-tabs, .env-terminal + p");
    const popout = panes.querySelector("a");
    popout.title = popout.textContent;
    popout.setAttribute("aria-label", popout.title);
    popout.innerHTML = icon("external");
    const help = panes.querySelector("span");
    if (!current.ide_url) panes.prepend("Terminal");
    else panes.querySelector('[data-pane="term"]').textContent = "Terminal";
    const setup = work.querySelector("#env-solo-agents");
    bar.innerHTML = `
      <button class="pair-task">${icon("brief")} Task</button>
      <span class="pair-clock"></span>
      <div class="pair-tools">
        ${setup ? '<button class="pair-setup"></button>' : ""}
        <button class="pair-toggle" aria-controls="workspace-chat" aria-expanded="false">${icon("spark")} Agent chat</button>
        <button class="pair-focus"></button>
        <button class="primary pair-finish">${current.submit_error ? "Retry submit" : "Submit"}</button>
      </div>`;
    bar.prepend(panes);
    const clock = bar.querySelector(".pair-clock");
    const tick = () => clock.textContent = envMinutesLeft(current);
    tick();
    const timer = setInterval(tick, 30000);
    signal.addEventListener("abort", () => clearInterval(timer));
    function dialog(button, title, content, existing) {
      const box = existing || document.createElement("dialog");
      if (!existing) work.append(box);
      box.setAttribute("aria-label", title);
      const top = document.createElement("div");
      top.className = "pair-dialog-head";
      top.innerHTML = `<h2>${title}</h2><button aria-label="Close" autofocus>${icon("close")}</button>`;
      top.querySelector("button").onclick = () => box.close();
      box.prepend(top);
      for (const child of content) if (child) box.append(child);
      button.onclick = () => box.showModal();
      return box;
    }
    const task = bar.querySelector(".pair-task");
    task.title = heading.querySelector("h1").textContent;
    dialog(task, "Task & session", [heading, work.querySelector("h3"), brief, help, work.querySelector(".pair-info"),
      work.querySelector(":scope > .fold"), page.querySelector(".repo-history"), view.querySelector(".practice-next"),
      work.querySelector("#env-cancel").parentElement]);
    dialog(bar.querySelector(".pair-finish"), "Submit workspace", [], work.querySelector(".pair-submit"));
    const connect = bar.querySelector(".pair-setup");
    if (setup) dialog(connect, "Agent connection", [setup]);
    function status(heard) {
      if (!connect) return;
      connect.textContent = heard ? "Agent setup" : "Connect agent";
      connect.classList.toggle("connected", Date.now() / 1000 - Number(heard) < 150);
    }
    status(current.agents?.[0]?.heard_at);
    const focus = bar.querySelector(".pair-focus");
    function setFocus(on) {
      page.classList.toggle("pair-focused", on);
      focus.title = on ? "Exit focus mode" : "Focus mode";
      focus.setAttribute("aria-label", focus.title);
      focus.innerHTML = icon(on ? "restore" : "expand");
    }
    focus.onclick = () => setFocus(!page.classList.contains("pair-focused"));
    setFocus(false);
    const toggle = bar.querySelector(".pair-toggle");
    panel.id = "workspace-chat";
    work.append(panel);
    const handle = document.createElement("div");
    handle.className = "pair-divider";
    handle.setAttribute("role", "separator");
    handle.setAttribute("aria-label", "Chat width");
    handle.setAttribute("aria-orientation", "vertical");
    handle.tabIndex = 0;
    panel.before(handle);
    const resize = width => {
      const max = Math.floor(work.clientWidth * .48);
      const size = Math.round(Math.min(max, Math.max(320, width)));
      work.style.setProperty("--chat-width", size + "px");
      handle.setAttribute("aria-valuemin", 320);
      handle.setAttribute("aria-valuemax", max);
      handle.setAttribute("aria-valuenow", size);
    };
    handle.onpointerdown = e => handle.setPointerCapture(e.pointerId);
    handle.onpointermove = e => {
      if (handle.hasPointerCapture(e.pointerId)) resize(work.getBoundingClientRect().right - e.clientX);
    };
    handle.onkeydown = e => {
      if (!["ArrowLeft","ArrowRight"].includes(e.key)) return;
      e.preventDefault();
      resize(panel.offsetWidth + (e.key === "ArrowLeft" ? 24 : -24));
    };
    const close = document.createElement("button");
    close.className = "pair-close";
    close.setAttribute("aria-label", "Close agent chat");
    close.innerHTML = icon("close");
    panel.querySelector(".pair-chat-head").append(close);
    function show(open, focusInput = true) {
      const unread = toggle.classList.contains("unread");
      page.classList.toggle("chat-open", open);
      toggle.setAttribute("aria-expanded", open);
      if (open) {
        toggle.classList.remove("unread");
        toggle.removeAttribute("aria-label");
        panel.onReveal?.(unread);
        if (innerWidth > 940) resize(panel.offsetWidth);
        if (focusInput) panel.querySelector("textarea").focus({preventScroll:true});
      } else toggle.focus({preventScroll:true});
    }
    toggle.onclick = () => show(!page.classList.contains("chat-open"));
    close.onclick = () => show(false);
    panel.addEventListener("keydown", e => {
      if (e.key === "Escape") show(false);
    });
    return {show, status, connect, notify() {
      if (!page.classList.contains("chat-open")) {
        toggle.classList.add("unread");
        toggle.setAttribute("aria-label","Agent chat, new reply");
      }
    }};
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
    const actions = prompts.slice();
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
    const live = page.classList.contains("pair-live");
    if (live) actions[0] = ["brief", "Explain structure",
      "Explain the project structure, likely entry points and how the files fit together. Flag any guesses and suggest what to read first. Don’t edit or submit."];
    if (active && !live) {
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
    if (!live) {
      heading.append(tabs);
      const collapse = document.createElement("button");
      collapse.className = "pair-collapse";
      collapse.innerHTML = icon("chat") + " Agent chat";
      collapse.setAttribute("aria-expanded", "true");
      collapse.onclick = () => {
        const hidden = page.classList.toggle("pair-collapsed");
        collapse.setAttribute("aria-expanded", !hidden);
        if (!hidden) panel.onReveal(false);
      };
      heading.prepend(collapse);
    }
    const key = "gymhub:pair:" + JSON.stringify([state.me.user.uid, gym, slug, task.id, tutor]);
    let saved = {};
    try { saved = JSON.parse(sessionStorage.getItem(key)) || {}; } catch {}
    let history = Array.isArray(saved.history) ? saved.history : [];
    let direct = Boolean(agent && (!live || agent.heard_at || !tutor));
    let messages = current?.pair_messages || [];
    let pending = false;
    const controller = new AbortController();
    state.disposers.push(() => controller.abort());
    const previous = state.pairChat;
    if (previous?.key === key && previous.open && !previous.signal.aborted && previous.live === live) switchTab(true);
    previous?.cancel();
    state.pairChat = {key, signal:controller.signal, cancel:() => controller.abort(),
      live, get open() { return page.classList.contains("chat-open"); }};
    panel.innerHTML = `
      <div class="pair-chat-head"><span class="pair-avatar">${icon("spark")}</span>
        <div><h2>Agent chat</h2><span class="pair-sub"></span></div>
        ${agent ? '<button class="pair-refresh" title="Refresh agent messages" aria-label="Refresh agent messages">' + icon("reset") + '</button>' : ""}
        <button class="pair-clear" title="Clear private chat" aria-label="Clear private chat">${icon("reset")}</button></div>
      ${agent && tutor ? '<div class="pair-switch"><button>Workspace agent</button><button>Private tutor</button></div>' : ""}
      ${agent ? '<button type="button" class="pair-connect">View connection setup →</button>' : ""}
      <div class="pair-log" role="log" aria-label="Conversation"></div>
      <div class="pair-starters">${actions.map(([id, label],i)=>`<button type="button" data-intent="${i}">${icon(id)}${label}${icon("arrow")}</button>`).join("")}</div>
      <div class="pair-preview" hidden>
        <b></b><pre></pre>
        <button type="button">Add to question</button><button type="button">Dismiss</button>
      </div>
      <form class="pair-composer">
        <textarea rows="3" aria-label="Message" placeholder="Ask about the task or paste code…" required></textarea>
        <div><span>${icon("brief")} Task brief</span>
        <button type="button" class="pair-file">${icon("code")} Add code</button>
        <input type="file" hidden accept="text/*,.py,.js,.ts,.go,.cpp,.rs,.c,.java,.sql,.json,.yaml,.md">
        <button aria-label="Send message" type="submit">${icon("send")}</button></div>
      </form>
      <div class="pair-note"></div><div class="pair-error" role="alert"></div>`;
    const desk = live ? workspaceBar(page, work, brief, heading, panel, current, controller.signal) : null;
    const el = selector => panel.querySelector(selector);
    const log = el(".pair-log"), input = el("textarea"), form = el("form");
    const send = el("[type=submit]"), clear = el(".pair-clear"), error = el(".pair-error");
    const starters = el(".pair-starters");
    const picker = tutor ? aiPicker.mount(el(".pair-composer > div"), "chat", {before:send}) : null;
    const preview = el(".pair-preview");
    const add = preview.querySelector("button");
    preview.lastElementChild.onclick = () => { preview.hidden = true; };
    let editorHelp = false;
    function showHelp(ready) {
      editorHelp = ready;
      const welcome = el(".pair-welcome p");
      if (welcome && live && current.ide_url) welcome.textContent = ready
        ? "Right-click in VS Code to explain a selection, a file, or the project structure. Review the excerpt here before sending."
        : "Paste code or add a file to discuss it. A connected workspace agent can also inspect the project.";
    }
    if (desk && current.ide_url && window.EventSource) {
      // Only show a preview. An untrusted workspace must never type into a draft,
      // steal focus or send a message on the participant’s behalf.
      const events = new EventSource(new URL("gymhub/help", current.ide_url));
      controller.signal.addEventListener("abort", () => events.close());
      events.onopen = () => showHelp(true);
      events.onerror = () => showHelp(false);
      events.onmessage = event => {
        if (controller.signal.aborted || event.data.length > 48000) return;
        let item;
        try { item = JSON.parse(event.data); } catch { return; }
        if (!["structure", "code"].includes(item?.kind) || typeof item.text !== "string" || !item.text.trim() || item.text.length > 3700) return;
        const structure = item.kind === "structure";
        preview.querySelector("b").textContent = structure ? "Project structure from VS Code" : "Code from VS Code";
        preview.querySelector("pre").textContent = item.text;
        preview.hidden = false;
        desk.show(true, false);
        preview.scrollIntoView({block:"nearest"});
        add.onclick = () => {
          const start = (input.value.trim() || actions[structure ? 0 : 2][2].trim()) + "\n\n";
          const room = input.maxLength - start.length;
          if (room < 80) {
            error.textContent = "Shorten your draft to make room for the excerpt.";
            return;
          }
          const clipped = item.text.length > room;
          input.value = start + (clipped ? item.text.slice(0, room - 2) + "\n…" : item.text);
          preview.hidden = true;
          input.oninput();
          if (clipped) error.textContent = "Only the first part fits. Review the excerpt before sending.";
          input.focus();
        };
      };
    }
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
      if (desk) return desk.connect.click();
      switchTab(false);
      const connect = work.querySelector("#env-solo-agents");
      connect?.scrollIntoView({block:"center"});
      connect?.querySelector("[data-solo-join], [data-client]")?.focus({preventScroll:true});
    };
    function refreshControls() {
      input.readOnly = pending;
      add.disabled = pending;
      el(".pair-file").disabled = pending;
      if (agent) {
        el(".pair-refresh").hidden = !direct;
        el(".pair-connect").hidden = !direct || Boolean(agent.heard_at);
      }
      buttons.forEach(b => b.disabled = pending);
      send.disabled = pending || !input.value.trim() || input.value.length > input.maxLength;
      clear.disabled = pending;
      clear.hidden = direct || (!history.length && !input.value);
      if (picker) picker.root.classList.toggle("off", direct);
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
      if (live && current.ide_url && !turns) {
        el(".pair-welcome h3").textContent = "Ask about this project";
        showHelp(editorHelp);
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
      b.classList.remove("unread");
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
      const prompt = actions[button.dataset.intent][2];
      if (!input.value || actions.some(p => p[2] === input.value)) input.value = prompt;
      else if (!input.value.includes(prompt)) input.value = prompt + "\n" + input.value;
      input.oninput(); input.focus();
      if (live && !direct && ["0","2"].includes(button.dataset.intent)) {
        el(".pair-note").textContent = editorHelp
          ? "Use the GymHub commands in VS Code’s right-click menu to add context, or paste it here."
          : "Paste your file list or relevant code here. Only the brief and your messages are shared.";
      }
      if (input.value.length > input.maxLength) error.textContent = "Shorten your message to " + input.maxLength + " characters.";
    };
    panel.receive = session => {
      if (session.session_id !== current?.session_id) return;
      desk?.status(session.agents?.[0]?.heard_at);
      if (!agent) return;
      agent.heard_at = session.agents?.[0]?.heard_at;
      el(".pair-connect").hidden = !direct || Boolean(agent.heard_at);
      const latest = session.pair_messages || [];
      if ((latest.at(-1)?.seq || 0) > (messages.at(-1)?.seq || 0)) {
        messages = latest;
        if (latest.at(-1).role !== "human") {
          desk?.notify();
          if (!direct) buttons[0]?.classList.add("unread");
        }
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
          aiPicker.answered("chat");
          history.push({question,answer:text});
          desk?.notify();
        }
        input.value = "";
        if (direct && !tutor) delete saved.external;
        if (!controller.signal.aborted) save();
      } catch (e) { error.textContent = e.message; }
      finally { pending = false; render(); }
    };
    panel.onReveal = unread => {
      refreshControls();
      if (unread || !log.scrollTop) log.scrollTop = log.scrollHeight;
    };
    render();
    if (desk && page.classList.contains("chat-open")) desk.show(true, false);
  }
  return {mount,update:session => view.querySelector(".pair-chat")?.receive?.(session)};
})();
