"use strict";

// The tutor only receives the excerpt shown in the preview. Never snapshot the
// page, look inside workspace frames, or include agent connection instructions.
function mountSelectionTutor(gym, tutorReply, renderAnswer) {
  const excluded = ".study-chat, [data-agent-cmd], [data-setup-out], .env-swarm, input[type=password], iframe";
  const lifetime = new AbortController();
  const {signal} = lifetime;
  const root = document.createElement("div");
  root.className = "excerpt-tools";
  root.innerHTML = `
    <button class="selection-tutor" hidden>Ask about selection</button>
    <div class="excerpt-picker" hidden>
      <div>Tap a label or drag over text <button>Cancel</button></div><i hidden></i>
    </div>
    <aside class="excerpt-panel" aria-label="Selection tutor" hidden>
      <header>
        <strong>Selection tutor</strong>
        <button title="Move to other side" aria-label="Move to other side">⇄</button>
        <button title="Minimize" aria-label="Minimize tutor">−</button>
        <button title="Close and clear" aria-label="Close tutor">×</button>
      </header>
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
        <small>Send shares this selection, your question and up to four exchanges with DeepSeek · Paid inference</small>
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
  let candidate, request, origin, history = [];

  function label(text, ready = false) {
    launcher.title = launcher.ariaLabel = text;
    launcher.lastElementChild.textContent = text;
    launcher.classList.toggle("resume", !!quote.textContent);
    launcher.classList.toggle("ready", ready);
  }
  label("Select area");

  function dismiss() {
    request?.abort();
    request = null;
    history = [];
    log.replaceChildren();
    quote.textContent = input.value = status.textContent = "";
    panel.hidden = true;
    launcher.style.visibility = "";
    label("Select area");
  }
  function show() {
    launcher.style.visibility = "hidden";
    panel.hidden = false;
    if (matchMedia("(pointer:fine)").matches) input.focus({preventScroll:true});
  }
  function ask(prompt, excerpt, rect = document.activeElement.getBoundingClientRect()) {
    if (!excerpt.trim() || signal.aborted) return;
    dismiss();
    button.hidden = true;
    quote.textContent = excerpt.trim();
    const tooLong = quote.textContent.length > 16000;
    if (tooLong) status.textContent = "Select a shorter excerpt (up to 16,000 characters).";
    send.disabled = tooLong;
    input.readOnly = false;
    input.value = prompt;
    input.placeholder = "Ask about this selection…";
    presets.hidden = false;
    const lower = rect.top + rect.height / 2 > innerHeight / 2;
    panel.classList.toggle("above", lower);
    panel.classList.toggle("opposite", innerWidth < 760 ? lower : rect.left + rect.width / 2 > innerWidth / 2);
    show();
    scroll.scrollTop = quote.scrollTop = 0;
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
    const turn = document.createElement("div");
    turn.innerHTML = '<p></p><div class="chat-message"></div>';
    turn.firstElementChild.textContent = question;
    const answer = turn.lastElementChild;
    log.append(turn);
    input.value = "";
    input.readOnly = send.disabled = presets.hidden = true;
    status.textContent = "Thinking…";
    scroll.scrollTop = scroll.scrollHeight;
    try {
      const text = await tutorReply({gym, selection:true, context:quote.textContent, question, history}, partial => {
        if (current.signal.aborted) return;
        status.textContent = "Replying…";
        const follow = scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 32;
        answer.textContent = partial;
        if (follow) scroll.scrollTop = scroll.scrollHeight;
      }, current.signal);
      if (current.signal.aborted) return;
      renderAnswer(answer, text);
      history.push({question, answer:text.slice(0,4000)});
      if (history.length > 4) history.shift();
      input.placeholder = "Ask a follow-up…";
      status.textContent = "";
      if (panel.hidden) label("Reply ready", true);
    } catch (error) {
      if (current.signal.aborted) return;
      turn.remove();
      status.textContent = error.message;
      input.value = question;
      presets.hidden = !!history.length;
      if (panel.hidden) label("Retry question", true);
    } finally {
      if (request === current) {
        request = null;
        input.readOnly = send.disabled = false;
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
    launcher.style.visibility = "";
  }
  launcher.onclick = () => {
    if (quote.textContent) return show();
    button.hidden = true;
    launcher.style.visibility = "hidden";
    picker.firstElementChild.firstChild.textContent = "Tap a label or drag over text ";
    picker.hidden = false;
    picker.querySelector("button").focus({preventScroll:true});
  };
  picker.querySelector("button").onclick = cancelPick;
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
    cancelPick();
    const text = areaText(rect);
    if (text.trim()) ask("", text, rect);
    else {
      picker.firstElementChild.firstChild.textContent = "No text found. Drag over visible words or labels. ";
      picker.hidden = false;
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
