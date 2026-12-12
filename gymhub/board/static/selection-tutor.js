"use strict";

// Use the board's Markdown parser, with a smaller vocabulary for model replies.
// Escape raw HTML and suppress images before parsing the result into a DOM.
function renderSelectionAnswer(host, text, complete) {
  if (!window.marked || !window.DOMPurify) {
    host.textContent = text;
    return;
  }
  const renderer = new marked.Renderer();
  renderer.html = token => esc(token.text);
  renderer.image = token => esc(token.text);
  host.innerHTML = DOMPurify.sanitize(marked.parse(text, {renderer}), {
    ALLOWED_TAGS:["p","br","em","strong","del","ul","ol","li","h1","h2","h3","h4","h5","h6",
      "pre","code","blockquote","table","thead","tbody","tr","th","td","hr"],
    ALLOWED_ATTR:["class","start"], ALLOW_DATA_ATTR:false, ALLOW_ARIA_ATTR:false
  });
  host.classList.add("markdown");
  for (const code of host.querySelectorAll("pre > code")) {
    const language = code.className.replace(/^language-/, "").toLowerCase();
    // Avoid dispatching generated code to the board's diagram renderer.
    code.className = /^[a-z0-9_+#.-]+$/.test(language) && language !== "mermaid" ? "language-" + language : "";
    const bar = document.createElement("div");
    bar.className = "excerpt-code";
    bar.textContent = language || "code";
    code.parentElement.before(bar);
    if (!complete) continue;
    const copy = document.createElement("button");
    copy.textContent = "Copy code";
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(code.textContent.replace(/\n$/, ""));
        copy.textContent = "Copied";
      } catch { copy.textContent = "Select and copy manually"; }
      setTimeout(() => copy.textContent = "Copy code", 2000);
    };
    bar.append(copy);
  }
}

// Resize from the free corner, keeping the panel's docked edges stationary.
function resizeSelectionTutor(panel) {
  const handle = panel.querySelector(".excerpt-resize");
  const key = "gymhub:selection-size";
  let drag;
  function size(width, height) {
    panel.style.setProperty("--limit", "100dvh");
    panel.style.width = Math.max(0, width) + "px";
    panel.style.height = Math.max(0, height) + "px";
  }
  function save() {
    try { sessionStorage.setItem(key, JSON.stringify([panel.offsetWidth, panel.offsetHeight])); } catch {}
  }
  try {
    const saved = JSON.parse(sessionStorage.getItem(key));
    if (Array.isArray(saved) && saved.length === 2 && saved.every(Number.isFinite)) size(...saved);
  } catch {}
  function direction() {
    const style = getComputedStyle(panel);
    return {x:Number(style.getPropertyValue("--dx")), y:Number(style.getPropertyValue("--dy"))};
  }
  handle.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0) return;
    handle.setPointerCapture(event.pointerId);
    drag = {...direction(), left:event.clientX, top:event.clientY, width:panel.offsetWidth, height:panel.offsetHeight};
  };
  handle.onpointermove = event => {
    if (!drag || !event.isPrimary) return;
    drag.moved = true;
    size(drag.width + drag.x * (event.clientX - drag.left), drag.height + drag.y * (event.clientY - drag.top));
  };
  handle.onlostpointercapture = () => {
    if (drag?.moved) {
      size(panel.offsetWidth, panel.offsetHeight);
      save();
    }
    drag = null;
  };
  handle.onkeydown = event => {
    const {x, y} = direction();
    const arrows = {ArrowLeft:[-x,0], ArrowRight:[x,0], ArrowUp:[0,-y], ArrowDown:[0,y]};
    if (!arrows[event.key]) return;
    event.preventDefault();
    const [dx, dy] = arrows[event.key];
    size(panel.offsetWidth + dx * 24, panel.offsetHeight + dy * 24);
    save();
  };
  handle.onclick = event => {
    if (event.detail === 1) return;
    panel.style.removeProperty("--limit");
    panel.style.width = panel.style.height = "";
    try { sessionStorage.removeItem(key); } catch {}
  };
}

// The tutor only receives the excerpt shown in the preview. Never snapshot the
// page, look inside workspace frames, or include agent connection instructions.
function mountSelectionTutor(gym, tutorReply, addExamples) {
  const excluded = ".editor-chat, .pair-chat, .study-chat, [data-agent-cmd], [data-setup-out], .env-swarm, input[type=password], iframe";
  const lifetime = new AbortController();
  const {signal} = lifetime;
  const root = document.createElement("div");
  root.className = "excerpt-tools";
  root.innerHTML = `
    <button class="selection-tutor" hidden>Ask about selection</button>
    <div class="excerpt-picker" hidden>
      <div>Tap a label or drag over text <button>Cancel</button><button hidden>History</button></div><i hidden></i>
    </div>
    <aside class="excerpt-panel" aria-label="Selection tutor" hidden>
      <header>
        <strong>Selection tutor</strong>
        <button title="Move to other side" aria-label="Move to other side">⇄</button>
        <button title="Minimize" aria-label="Minimize tutor">−</button>
        <button title="Close tutor" aria-label="Close tutor">×</button>
      </header>
      <button class="excerpt-resize" aria-label="Resize tutor" title="Drag or use arrow keys to resize. Double-click or press Enter to reset.">
        <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M3 13 13 3M9 13l4-4"/></svg>
      </button>
      <div class="excerpt-nav">
        <button aria-expanded="false"><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
          <circle cx="5" cy="4" r="2"/><circle cx="5" cy="16" r="2"/><circle cx="15" cy="5" r="2"/><path d="M5 6v8m0-1c0-4 10 0 10-6"/></svg><span>History</span></button>
        <button>+ New selection</button>
      </div>
      <div class="excerpt-history" hidden>
        <p>Choose a selection or question to continue from there.</p>
        <div class="excerpt-tree"></div>
        <div><span>Saved in this tab</span><button>Clear history</button></div>
      </div>
      <div class="excerpt-scroll" tabindex="0">
        <blockquote tabindex="0"></blockquote>
        <div class="excerpt-log" role="log" aria-label="Selection conversation"></div>
      </div>
      <form>
        <div class="excerpt-prompts">
          <button type="button">Clarify</button><button type="button">Elaborate</button><button type="button">Show example</button>
        </div>
        <div class="excerpt-input">
          <textarea required rows="2" maxlength="2000" aria-label="Question about selection" placeholder="Ask about this selection…"></textarea>
          <button class="primary" type="submit">Send</button>
        </div>
        <div role="status"></div>
        <small>Send shares this selection, your question and up to four exchanges on this branch with DeepSeek · Paid inference · History stays in this tab</small>
      </form>
    </aside>`;
  document.body.append(root);
  const launcher = document.createElement("button");
  launcher.className = "excerpt-launch";
  launcher.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M8 3H5a2 2 0 0 0-2 2v3m0 4v1m0 4v1a2 2 0 0 0 2 2h3M12 3h1m4 0h1a2 2 0 0 1 2 2v3M11 11l3 10 2-5 5-2z"/>
    <path d="M4 3h16a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H9l-6 4V5a2 2 0 0 1 1-2ZM8 9h9M8 13h6"/></svg><span aria-live="polite"></span>`;
  (document.body.classList.contains("ide-mode") ? root : document.querySelector(".app-header")).append(launcher);
  const button = root.querySelector(".selection-tutor");
  const picker = root.querySelector(".excerpt-picker");
  const box = picker.querySelector("i");
  const panel = root.querySelector("aside");
  const [move, minimize, close] = panel.querySelectorAll("header button");
  const scroll = panel.querySelector(".excerpt-scroll");
  const quote = panel.querySelector("blockquote");
  const log = panel.querySelector(".excerpt-log");
  const form = panel.querySelector("form");
  const input = form.querySelector("textarea");
  const status = form.querySelector("[role=status]");
  const send = form.querySelector("[type=submit]");
  const presets = form.querySelector(".excerpt-prompts");
  const [toggle, pick] = panel.querySelectorAll(".excerpt-nav button");
  const [cancel, browse] = picker.querySelectorAll("button");
  const history = panel.querySelector(".excerpt-history");
  const tree = history.querySelector(".excerpt-tree");
  const clear = history.querySelector("button");
  resizeSelectionTutor(panel);

  // Append-only tree. A root contains the selected text once. Each completed
  // exchange points to a preceding node. Unsent previews stay out of storage.
  const key = "gymhub:selections:v1:" + JSON.stringify([state.me.user.uid, gym]);
  let nodes = [], active = -1;
  try {
    const saved = JSON.parse(sessionStorage.getItem(key));
    if (Array.isArray(saved) && saved.every((node, i) => (node.parent === undefined && typeof node.context === "string") ||
        (Number.isInteger(node.parent) && node.parent >= 0 && node.parent < i &&
         typeof node.question === "string" && typeof node.answer === "string"))) nodes = saved;
  } catch {}
  let candidate, request, origin;

  function path(index) {
    const result = [];
    for (; index >= 0; index = nodes[index].parent) result.push(index);
    return result.reverse();
  }
  function save() {
    try {
      if (nodes.length) sessionStorage.setItem(key, JSON.stringify(nodes));
      else sessionStorage.removeItem(key);
    } catch {
      history.querySelector("span").textContent = "Changes only available on this page";
    }
  }
  function label(text, ready = false) {
    launcher.title = launcher.ariaLabel = text;
    launcher.lastElementChild.textContent = text;
    launcher.classList.toggle("resume", !!quote.textContent);
    launcher.classList.toggle("ready", ready);
  }
  function updateControls() {
    browse.hidden = toggle.disabled = !nodes.length;
    clear.disabled = !!request;
    send.disabled = !!request || quote.textContent.length > 16000;
    presets.hidden = input.readOnly || !!nodes[active]?.question;
    input.placeholder = nodes.some(n => n.parent === active) ? "Ask on a new branch…" :
      presets.hidden ? "Ask a follow-up…" : "Ask about this selection…";
    if (!quote.textContent) label(nodes.length ? "Select or view history" : "Select area");
  }
  updateControls();

  function drawTree() {
    const children = nodes.map(() => []), roots = [];
    nodes.forEach((node, id) => (children[node.parent] || roots).push(id));
    tree.replaceChildren();
    function row(id, depth) {
      const node = nodes[id];
      const item = document.createElement("button");
      item.style.setProperty("--depth", Math.min(depth, 6));
      item.className = depth ? "child" : "selection";
      item.title = item.textContent = (node.context || node.question).trim().slice(0, 200);
      if (id === active) item.setAttribute("aria-current", "true");
      item.onclick = () => resume(id);
      tree.append(item);
      for (const child of children[id]) row(child, depth + 1);
    }
    for (const id of roots.reverse()) row(id, 0);
  }
  function historyView(open) {
    history.hidden = !open;
    scroll.hidden = form.hidden = open;
    toggle.setAttribute("aria-expanded", String(open));
    toggle.querySelector("span").textContent = open ? "Back to chat" : "History";
    if (open) {
      drawTree();
      const current = tree.querySelector("[aria-current]");
      if (current) tree.scrollTop = current.offsetTop - tree.clientHeight / 2;
    } else tree.replaceChildren();
  }
  toggle.onclick = () => historyView(history.hidden);
  clear.onclick = () => {
    if (!confirm("Clear all selections and branches in this history?")) return;
    nodes = [];
    save();
    close.click();
  };

  function dismiss() {
    request?.abort();
    request = null;
    active = -1;
    log.replaceChildren();
    quote.textContent = input.value = status.textContent = "";
    panel.hidden = true;
    historyView(false);
    launcher.style.visibility = "";
    updateControls();
  }
  function show() {
    launcher.style.visibility = "hidden";
    panel.hidden = false;
    if (matchMedia("(pointer:fine)").matches && history.hidden) input.focus({preventScroll:true});
  }
  function turn(question) {
    const row = document.createElement("div");
    row.innerHTML = '<p></p><div class="chat-message"></div><button class="excerpt-branch" hidden>Branch from here</button>';
    row.firstElementChild.textContent = question;
    log.append(row);
    return row;
  }
  function finish(row, id) {
    const host = row.querySelector(".chat-message");
    renderSelectionAnswer(host, nodes[id].answer, true);
    addExamples?.(host);
    const branch = row.querySelector(".excerpt-branch");
    branch.hidden = id === active;
    branch.onclick = () => resume(id);
  }
  function resume(id, excerpt = "", prompt = "") {
    active = id;
    const [root, ...turns] = path(id);
    quote.textContent = nodes[root]?.context ?? excerpt;
    log.replaceChildren();
    for (const i of turns) finish(turn(nodes[i].question), i);
    status.textContent = quote.textContent.length > 16000 ? "Select a shorter excerpt (up to 16,000 characters)." :
      request ? "Finishing the previous reply…" : "";
    input.readOnly = false;
    input.value = prompt;
    historyView(false);
    updateControls();
    show();
    quote.scrollTop = 0;
    scroll.scrollTop = log.lastElementChild?.offsetTop || 0;
  }
  function ask(prompt, excerpt, rect = document.activeElement.getBoundingClientRect()) {
    if (!excerpt.trim() || signal.aborted) return;
    button.hidden = true;
    const lower = rect.top + rect.height / 2 > innerHeight / 2;
    panel.classList.toggle("above", lower);
    panel.classList.toggle("opposite", innerWidth < 760 ? lower : rect.left + rect.width / 2 > innerWidth / 2);
    resume(-1, excerpt.trim(), prompt);
  }
  move.onclick = () => panel.classList.toggle("opposite");
  close.onclick = () => { dismiss(); launcher.focus({preventScroll:true}); };
  minimize.onclick = () => {
    panel.hidden = true;
    label(request ? "Replying…" : "Resume chat");
    launcher.style.visibility = "";
    launcher.focus({preventScroll:true});
  };
  ["Explain this in simple terms.", "Walk me through this in more detail.", "Show me a small example."].forEach((prompt, i) => {
    presets.children[i].onclick = () => {
      input.value = prompt;
      input.focus({preventScroll:true});
    };
  });
  input.onkeydown = event => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      if (!send.disabled) form.requestSubmit();
    }
  };
  form.onsubmit = async event => {
    event.preventDefault();
    const question = input.value.trim();
    if (!question || send.disabled) return;
    const current = request = new AbortController();
    const parent = active, context = quote.textContent;
    const exchanges = path(parent).slice(1).slice(-4).map(id => ({
      question:nodes[id].question, answer:nodes[id].answer.slice(0, 4000)
    }));
    const pending = turn(question);
    const answer = pending.querySelector(".chat-message");
    input.value = "";
    input.readOnly = true;
    updateControls();
    status.textContent = "Thinking…";
    scroll.scrollTop = pending.offsetTop;
    // Reveal the start of this answer, but don't scroll past it as code streams in.
    function renderFollowing(render) {
      const follow = scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 32;
      render();
      if (follow) scroll.scrollTop = pending.offsetTop;
    }
    let frame;
    try {
      const text = await tutorReply({gym, selection:true, context, question, history:exchanges}, partial => {
        if (current.signal.aborted || !pending.isConnected) return;
        status.textContent = "Replying…";
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(() => renderFollowing(() => renderSelectionAnswer(answer, partial, false)));
      }, current.signal);
      if (current.signal.aborted) return;
      if (parent < 0) nodes.push({context});
      const id = nodes.length;
      nodes.push({parent:parent < 0 ? id - 1 : parent, question, answer:text});
      save();
      // A new selection can be opened while the old answer is streaming.
      if (pending.isConnected) {
        active = id;
        renderFollowing(() => {
          const previous = pending.previousElementSibling;
          if (previous) previous.querySelector(".excerpt-branch").hidden = false;
          finish(pending, id);
        });
        status.textContent = "";
        if (panel.hidden) label("Reply ready", true);
      } else if (quote.textContent.length <= 16000) status.textContent = "Previous reply saved in History.";
      if (!history.hidden) drawTree();
    } catch (error) {
      if (current.signal.aborted) return;
      status.textContent = error.message;
      if (pending.isConnected) {
        pending.remove();
        input.value = question;
        if (panel.hidden) label("Retry question", true);
      }
    } finally {
      cancelAnimationFrame(frame);
      if (request === current) {
        request = null;
        input.readOnly = false;
        updateControls();
      }
    }
  };

  // Use the native selection where possible, including the editor model rather
  // than Monaco's hidden accessibility textarea.
  function offer(text, rect) {
    if (!text?.trim() || !rect) return;
    candidate = {text, rect};
    button.hidden = false;
    const x = rect.left + (rect.width - button.offsetWidth) / 2;
    const y = rect.bottom + 8 + button.offsetHeight < innerHeight ? rect.bottom + 8 : rect.top - button.offsetHeight - 8;
    button.style.left = Math.max(6, Math.min(innerWidth - button.offsetWidth - 6, x)) + "px";
    button.style.top = Math.max(6, Math.min(innerHeight - button.offsetHeight - 6, y)) + "px";
  }
  function selected() {
    if (!picker.hidden || document.activeElement === button) return;
    button.hidden = true;
    const active = document.activeElement;
    if (active.closest(excluded) || root.contains(active)) return;
    const editor = state.editor;
    if (editor?.hasTextFocus?.()) {
      const range = editor.getSelection();
      if (!range || range.isEmpty()) return;
      const pos = editor.getScrolledVisiblePosition(range.getEndPosition());
      const rect = editor.getDomNode().getBoundingClientRect();
      if (pos) offer(editor.getModel().getValueInRange(range), new DOMRect(rect.x + pos.left, rect.y + pos.top, 0, pos.height));
      return;
    }
    if (view.contains(active) && active.matches("textarea, input") && active.selectionEnd > active.selectionStart) {
      return offer(active.value.slice(active.selectionStart, active.selectionEnd), active.getBoundingClientRect());
    }
    const selection = window.getSelection();
    if (!selection?.rangeCount || selection.isCollapsed || !view.contains(selection.anchorNode) || !view.contains(selection.focusNode)) return;
    const range = selection.getRangeAt(0);
    if ([...view.querySelectorAll(excluded)].some(el => range.intersectsNode(el))) return;
    offer(selection.toString(), range.getBoundingClientRect());
  }
  document.addEventListener("selectionchange", selected, {signal});
  document.addEventListener("select", selected, {signal});
  const cursor = state.editor?.onDidChangeCursorSelection?.(selected);
  // Keep the input above the virtual keyboard without scrolling the lesson.
  function fitViewport() {
    const viewport = window.visualViewport;
    panel.style.setProperty("--keyboard", Math.max(0, innerHeight - viewport.height - viewport.offsetTop) + "px");
    panel.style.setProperty("--viewport", viewport.height + "px");
  }
  if (window.visualViewport) {
    fitViewport();
    visualViewport.addEventListener("resize", fitViewport, {signal});
    visualViewport.addEventListener("scroll", fitViewport, {signal});
  }
  document.addEventListener("scroll", () => {
    if (button.hidden) return;
    selected();
    if (candidate.rect.bottom < 0 || candidate.rect.top > innerHeight) button.hidden = true;
  }, {capture:true, signal});
  button.onmousedown = event => event.preventDefault();
  button.onclick = () => ask("", candidate.text, candidate.rect);

  // Drag a rectangle across visible text, even when the labels are buttons
  // or separate SVG nodes. Hit-test character centers to exclude clipped text.
  function areaText(rect) {
    const tap = rect.width < 8 && rect.height < 8;
    const target = tap ? document.elementFromPoint(rect.x, rect.y) : view;
    if (!view.contains(target) || target.closest(excluded)) return "";
    if (tap && target.matches("img[alt]")) return target.alt;
    if (tap) rect = target.getBoundingClientRect();
    const walker = document.createTreeWalker(target, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    const parts = [];
    const intersects = r => r.width && r.right >= rect.left && r.left <= rect.right &&
      r.bottom >= rect.top && r.top <= rect.bottom;

    function readText(node, parent) {
      let text = "";
      // Skip offscreen chunks of long logs before measuring individual characters.
      function read(start, end) {
        range.setStart(node, start);
        range.setEnd(node, end);
        if (!intersects(range.getBoundingClientRect())) {
          if (text && !text.endsWith("\n")) text += "\n";
          return;
        }
        if (end - start > 128) {
          let mid = Math.floor((start + end) / 2);
          if (node.data.codePointAt(mid - 1) > 65535) mid++;
          read(start, mid);
          read(mid, end);
          return;
        }
        for (let i = start; i < end;) {
          range.setStart(node, i);
          i += node.data.codePointAt(i) > 65535 ? 2 : 1;
          range.setEnd(node, i);
          const r = range.getBoundingClientRect();
          const x = r.x + r.width / 2, y = r.y + r.height / 2;
          if (x >= rect.left && x <= rect.right && y >= rect.top && y <= rect.bottom &&
              parent.contains(document.elementFromPoint(x, y))) text += range.toString();
          else if (text && !text.endsWith("\n")) text += "\n";
        }
      }
      read(0, node.length);
      if (text.trim()) parts.push(text.trim());
    }
    for (let node; (node = walker.nextNode());) {
      const parent = node.parentElement;
      if (tap && parent !== target && !target.matches("button, label, p, th, td, pre, code, a")) continue;
      if (!node.data.trim() || parent.closest(excluded + ", script, style, textarea, select, .katex-mathml")) continue;
      readText(node, parent);
    }
    // Plain editors keep their value outside the text tree. Measure it in an
    // invisible copy with the same monospace metrics and scroll offset.
    if (!tap) for (const editor of view.querySelectorAll("textarea.plain-editor")) {
      const bounds = editor.getBoundingClientRect();
      if (!editor.value || editor.closest(excluded) || !intersects(bounds)) continue;
      const mirror = document.createElement("pre");
      mirror.className = "plain-editor";
      mirror.textContent = editor.value;
      Object.assign(mirror.style, {position:"fixed", visibility:"hidden", pointerEvents:"none",
        left:bounds.x+"px", top:bounds.y+"px", width:bounds.width+"px", height:bounds.height+"px"});
      root.append(mirror);
      mirror.scrollLeft = editor.scrollLeft;
      mirror.scrollTop = editor.scrollTop;
      try { readText(mirror.firstChild, editor); } finally { mirror.remove(); }
    }
    return parts.join("\n");
  }
  function cancelPick() {
    picker.hidden = box.hidden = true;
    origin = null;
    if (quote.textContent) show();
    else launcher.style.visibility = "";
  }
  function startPick() {
    panel.hidden = true;
    button.hidden = true;
    launcher.style.visibility = "hidden";
    picker.firstElementChild.firstChild.textContent = "Tap a label or drag over text ";
    picker.hidden = false;
    cancel.focus({preventScroll:true});
  }
  launcher.onclick = () => quote.textContent ? show() : startPick();
  pick.onclick = startPick;
  cancel.onclick = cancelPick;
  browse.onclick = () => {
    cancelPick();
    if (!quote.textContent) resume(nodes.length - 1);
    historyView(true);
    toggle.focus({preventScroll:true});
  };
  picker.onpointerdown = event => {
    if (event.target !== picker || event.button !== 0 || !event.isPrimary) return;
    picker.setPointerCapture(event.pointerId);
    origin = {x:event.clientX, y:event.clientY};
  };
  picker.onpointermove = event => {
    if (!origin || !event.isPrimary) return;
    box.hidden = false;
    Object.assign(box.style, {
      left:Math.min(origin.x, event.clientX)+"px", top:Math.min(origin.y, event.clientY)+"px",
      width:Math.abs(origin.x-event.clientX)+"px", height:Math.abs(origin.y-event.clientY)+"px"
    });
  };
  picker.onpointercancel = cancelPick;
  picker.onpointerup = event => {
    if (!origin || !event.isPrimary) return;
    picker.onpointermove(event);
    const rect = box.getBoundingClientRect();
    picker.hidden = box.hidden = true;
    origin = null;
    const text = areaText(rect);
    if (text.trim()) ask("", text, rect);
    else {
      picker.firstElementChild.firstChild.textContent = "No text found. Drag over visible words or labels. ";
      picker.hidden = false;
      panel.hidden = true;
      launcher.style.visibility = "hidden";
    }
  };
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.defaultPrevented) return;
    if (!picker.hidden) cancelPick();
    else if (!button.hidden) button.hidden = true;
    else if (!panel.hidden && (panel.contains(event.target) || event.target === document.body)) minimize.click();
  }, {signal});
  state.disposers.push(() => {
    lifetime.abort();
    cursor?.dispose();
    request?.abort();
    launcher.remove();
    root.remove();
  });
  return ask;
}
