"use strict";

// Use the board's Markdown parser, with a smaller vocabulary for model replies.
// Escape raw HTML and suppress images before parsing the result into a DOM.
// Math in model answers: $$…$$ and \[…\] on their own, $…$ and \(…\) inline. Some models (DeepSeek) also
// lose the backslash before the brackets, so "[ \frac{…}{…} ]" on one line, or a "[" line, TeX lines and a "]"
// line, count as display math when the inside has a TeX command. Math is cut out before Markdown sees it,
// so \[ is not unescaped to [, \\ stays a line break, "=" lines are not headings and _ stays math, then put
// back as KaTeX's own output. Code keeps its text.
const ANSWER_MATH = new RegExp([
  /(```[\s\S]*?```|`[^`\n]*`)/.source,                                  // 1 code
  /\$\$([\s\S]+?)\$\$/.source,                                          // 2 $$…$$
  /\\\[([\s\S]+?)\\\]/.source,                                          // 3 \[…\]
  /^[ \t]*\[[ \t]*\n((?:[^\n]*\S[^\n]*\n)+?)[ \t]*\][ \t]*[.,;:]?[ \t]*$/.source, // 4 "[" lines "]"
  /^[ \t]*\[[ \t]+([^\n]*?)[ \t]+\][ \t]*$/.source,                    // 5 [ … ] on one line
  /\\\(([\s\S]+?)\\\)/.source,                                          // 6 \(…\)
  /\$(?![\s\d])([^$\n]+?)(?<!\s)\$/.source,                             // 7 $…$
].join("|"), "gm");
const TEX_COMMAND = /\\[a-zA-Z]+|[_^]\{/;
// An opener whose closer has not streamed in yet (not inside code, even a fence still streaming).
const OPEN_MATH = /(```[\s\S]*?(?:```|$)|`[^`\n]*`)|\\\[|\$\$/g;

function cutAnswerMath(text, complete = true) {
  const formulas = [];
  let source = String(text || "").replace(ANSWER_MATH, (whole, code, dollars, brackets, bareBlock, bareLine, parens, inline) => {
    if (code) return code;
    const bare = bareBlock ?? bareLine;
    if (bare != null && !TEX_COMMAND.test(bare)) return whole;  // [a, b] and other plain text
    const display = dollars ?? brackets ?? bare;
    formulas.push({tex: (display ?? parens ?? inline).trim(), display: display != null});
    return display != null ? `\n\n@@MATH${formulas.length - 1}@@\n\n` : `@@MATH${formulas.length - 1}@@`;
  });
  if (!complete) {
    // Show a formula that is still streaming as its source in a block, instead of letting Markdown mangle it.
    let start = -1;
    for (const match of source.matchAll(OPEN_MATH)) if (!match[1]) { start = match.index; break; }
    if (start >= 0) {
      formulas.push({tex: source.slice(start), display: true, pending: true});
      source = source.slice(0, start) + `\n\n@@MATH${formulas.length - 1}@@\n\n`;
    }
  }
  return {source, formulas};
}

function putAnswerMath(html, formulas) {
  return html.replace(/@@MATH(\d+)@@/g, (whole, index) => {
    const formula = formulas[Number(index)];
    if (!formula) return whole;
    if (formula.pending) return `<pre class="math-pending"><code>${esc(formula.tex)}</code></pre>`;
    if (!window.katex) return `<code>${esc(formula.tex)}</code>`;  // KaTeX did not load: show the source
    return katex.renderToString(formula.tex, {displayMode: formula.display, throwOnError: false, output: "htmlAndMathml"});
  });
}

function renderSelectionAnswer(host, text, complete) {
  if (!window.marked || !window.DOMPurify) {
    host.textContent = text;
    return;
  }
  const renderer = new marked.Renderer();
  renderer.html = token => esc(token.text);
  renderer.image = token => esc(token.text);
  const {source, formulas} = cutAnswerMath(text, complete);
  // KaTeX output goes in after sanitizing: it is built from the formula text, never from model HTML.
  host.innerHTML = putAnswerMath(DOMPurify.sanitize(marked.parse(source, {renderer}), {
    ALLOWED_TAGS:["p","br","em","strong","del","ul","ol","li","h1","h2","h3","h4","h5","h6",
      "pre","code","blockquote","table","thead","tbody","tr","th","td","hr"],
    ALLOWED_ATTR:["class","start"], ALLOW_DATA_ATTR:false, ALLOW_ARIA_ATTR:false
  }), formulas);
  host.classList.add("markdown");
  for (const code of host.querySelectorAll("pre:not(.math-pending) > code")) {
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

// Work in the visible workspace's coordinates. CSS also clamps the saved
// position when the viewport shrinks or the virtual keyboard opens.
function wireTutorWindow(panel) {
  const workspace = panel.parentElement;
  const header = panel.querySelector("header");
  const grip = panel.querySelector(".excerpt-resize");
  const key = "gymhub:selection-size";
  let drag;

  function size(width, height) {
    panel.classList.add("sized");
    panel.style.width = width + "px";
    panel.style.height = height + "px";
  }
  function save() {
    try { sessionStorage.setItem(key, JSON.stringify([panel.offsetWidth, panel.offsetHeight])); } catch {}
  }
  try {
    const saved = JSON.parse(sessionStorage.getItem(key));
    if (Array.isArray(saved) && saved.length === 2 && saved.every(Number.isFinite)) size(...saved);
  } catch {}

  function geometry() {
    const area = workspace.getBoundingClientRect();
    const rect = panel.getBoundingClientRect();
    const style = getComputedStyle(panel);
    return {
      left:rect.left - area.left, right:rect.right - area.left,
      top:rect.top - area.top, bottom:rect.bottom - area.top,
      width:area.width, height:area.height,
      minWidth:parseFloat(style.minWidth), minHeight:parseFloat(style.minHeight)
    };
  }
  function adjust(start, edge, dx, dy) {
    const clamp = (n, min, max) => Math.max(min, Math.min(n, max));
    const {width, height, minWidth, minHeight} = start;
    let {left, right, top, bottom} = start;
    if (edge) {
      // Keep the opposite edge fixed, even after moving away from the dock.
      if (edge.includes("w")) left = clamp(left + dx, 0, right - minWidth);
      if (edge.includes("e")) right = clamp(right + dx, left + minWidth, width);
      if (edge.includes("n")) top = clamp(top + dy, 0, bottom - minHeight);
      if (edge.includes("s")) bottom = clamp(bottom + dy, top + minHeight, height);
      size(right - left, bottom - top);
    } else {
      left = clamp(left + dx, 0, width - (right - left));
      top = clamp(top + dy, 0, height - (bottom - top));
    }
    panel.style.setProperty("--x", left + "px");
    panel.style.setProperty("--y", top + "px");
  }
  function gripEdge() {
    const rect = panel.getBoundingClientRect(), corner = grip.getBoundingClientRect();
    return (corner.top < rect.top + rect.height / 2 ? "n" : "s") +
      (corner.left < rect.left + rect.width / 2 ? "w" : "e");
  }
  function bind(target, edge) {
    target.onpointerdown = event => {
      if (drag || !event.isPrimary || event.button !== 0 || (target === header && event.target.closest("button"))) return;
      target.setPointerCapture(event.pointerId);
      drag = {id:event.pointerId, x:event.clientX, y:event.clientY, start:geometry(),
        edge:target === grip ? gripEdge() : edge};
    };
    target.onpointermove = event => {
      if (drag?.id !== event.pointerId) return;
      drag.moved = true;
      adjust(drag.start, drag.edge, event.clientX - drag.x, event.clientY - drag.y);
    };
    target.onlostpointercapture = event => {
      if (drag?.id !== event.pointerId) return;
      if (drag.moved && drag.edge) save();
      drag = null;
    };
  }
  bind(header, "");
  bind(grip);
  for (const edge of ["n","e","s","w","ne","se","sw","nw"]) {
    const hit = document.createElement("span");
    hit.className = "excerpt-edge";
    hit.dataset.edge = edge;
    panel.append(hit);
    bind(hit, edge);
  }
  grip.onkeydown = event => {
    const arrows = {ArrowLeft:[-24,0], ArrowRight:[24,0], ArrowUp:[0,-24], ArrowDown:[0,24]};
    if (!arrows[event.key]) return;
    event.preventDefault();
    adjust(geometry(), event.shiftKey ? "" : gripEdge(), ...arrows[event.key]);
    if (!event.shiftKey) save();
  };
  grip.onclick = event => {
    if (event.detail === 1) return;
    panel.classList.remove("sized");
    panel.style.width = panel.style.height = "";
    try { sessionStorage.removeItem(key); } catch {}
  };
}

// The tutor only receives the excerpt shown in the preview. Never snapshot the
// page, look inside workspace frames, or include agent connection instructions.
function mountSelectionTutor(gym, tutorReply, addExamples) {
  const excluded = ".editor-chat, .pair-chat, .study-chat, .ps-dialog, [data-agent-cmd], [data-setup-out], .env-swarm, input[type=password], iframe";
  const lifetime = new AbortController();
  const {signal} = lifetime;
  const root = document.createElement("div");
  root.className = "excerpt-tools";
  root.innerHTML = `
    <button class="selection-tutor" hidden>Ask about selection</button>
    <div class="excerpt-picker" hidden>
      <div>Tap a label or drag over text <button>Cancel</button></div><i hidden></i>
    </div>
    <dialog class="excerpt-history" aria-label="Tutor history">
      <header><strong>Tutor history</strong><button aria-label="Close history">×</button></header>
      <button class="excerpt-new">+ New selection</button>
      <section>
        <div class="excerpt-open" aria-label="Open tutors"></div>
        <label>Saved branches<input type="search" placeholder="Find a selection or question"></label>
        <div class="excerpt-tree"></div>
      </section>
      <div><span>Saved in this tab</span><button class="excerpt-clear">Clear history</button></div>
    </dialog>
    <div class="excerpt-windows"></div>
    <template><aside class="excerpt-panel" aria-label="Selection tutor">
      <header>
        <strong title="Drag to move this tutor">Selection tutor</strong>
        <button title="Move to other side" aria-label="Move to other side">⇄</button>
        <button title="Minimize" aria-label="Minimize tutor">−</button>
        <button title="Close tutor" aria-label="Close tutor">×</button>
      </header>
      <button class="excerpt-resize" aria-label="Resize tutor" title="Drag any edge or corner to resize. Arrow keys resize, Shift + arrows move. Double-click or Enter resets the size.">
        <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M3 13 13 3M9 13l4-4"/></svg>
      </button>
      <div class="excerpt-nav">
        <button aria-haspopup="dialog"><svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
          <circle cx="5" cy="4" r="2"/><circle cx="5" cy="16" r="2"/><circle cx="15" cy="5" r="2"/><path d="M5 6v8m0-1c0-4 10 0 10-6"/></svg><span>History</span></button>
        <button>+ New selection</button>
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
        <small>Sending shares this selection, your question and up to four exchanges on this branch with the model you pick. History stays in this tab.</small>
      </form>
    </aside></template>`;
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
  const cancel = picker.querySelector("button");
  const template = root.querySelector("template");
  const windows = root.querySelector(".excerpt-windows");
  const history = root.querySelector(".excerpt-history");
  const opened = history.querySelector(".excerpt-open");
  const tree = history.querySelector(".excerpt-tree");
  const search = history.querySelector("input");
  const clear = history.querySelector(".excerpt-clear");

  // Append-only tree. A root contains the selected text once. Each completed
  // exchange points to a preceding node. Unsent previews stay out of storage.
  const key = "gymhub:selections:v1:" + JSON.stringify([state.me.user.uid, gym]);
  let nodes = [];
  try {
    const saved = JSON.parse(sessionStorage.getItem(key));
    if (Array.isArray(saved) && saved.every((node, i) => (node.parent === undefined && typeof node.context === "string") ||
        (Number.isInteger(node.parent) && node.parent >= 0 && node.parent < i &&
         typeof node.question === "string" && typeof node.answer === "string"))) nodes = saved;
  } catch {}
  let candidate, origin;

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
      history.querySelector("div:last-child > span").textContent = "Changes only available on this page";
    }
  }
  // The last visible topic is frontmost. Keep DOM order stable so focusing
  // or dragging a window never resets a draft, selection or scroll position.
  const topics = [];
  const front = () => topics.findLast(topic => !topic.panel.hidden);
  function stack() {
    const top = front();
    if (top) top.unread = false;
    topics.forEach(({panel}, index) => {
      panel.style.zIndex = index + 1;
      panel.classList.toggle("front", panel === top?.panel);
    });
  }
  function raise(topic) {
    if (topic === front()) return;
    topic.panel.hidden = false;
    topics.splice(topics.indexOf(topic), 1);
    topics.push(topic);
    stack();
  }
  function show(topic) {
    history.close();
    raise(topic);
    topic.unread = false;
    refresh();
    if (matchMedia("(pointer:fine)").matches) topic.input.focus({preventScroll:true});
  }
  function refresh() {
    const ready = topics.some(topic => topic.unread);
    const count = topics.length;
    const text = count ? `Tutors (${count})` : nodes.length || studySelect ? "Tutor history" : "Select area";
    launcher.title = launcher.ariaLabel = ready ? "Reply ready" : text;
    launcher.lastElementChild.textContent = ready ? "Reply ready" : text;
    launcher.classList.toggle("resume", !!count || !!nodes.length || !!studySelect);
    launcher.classList.toggle("ready", ready);
    clear.disabled = !nodes.length || topics.some(topic => topic.request);
    if (history.open) drawTree();
  }

  function drawTree() {
    opened.replaceChildren();
    opened.hidden = !topics.length;
    for (const topic of [...topics].reverse()) {
      const item = document.createElement("button");
      const title = document.createElement("span");
      title.textContent = topic.title.textContent;
      if (topic.active >= 0) {
        const excerpt = document.createElement("span");
        excerpt.textContent = topic.context.slice(0, 160);
        title.append(excerpt);
      }
      const state = document.createElement("small");
      state.textContent = topic.request ? "Replying…" : topic.unread ? "Reply ready" :
        topic.panel.hidden ? "Minimized" : topic === front() ? "Active" : "Open";
      item.append(title, state);
      if (topic === front()) item.setAttribute("aria-current", "true");
      item.onclick = () => show(topic);
      opened.append(item);
    }
    const children = nodes.map(() => []), roots = [];
    const query = search.value.trim().toLowerCase();
    const matches = new Set();
    nodes.forEach((node, id) => {
      (children[node.parent] || roots).push(id);
      if (query && (node.context ?? node.question).toLowerCase().includes(query)) {
        for (const ancestor of path(id)) matches.add(ancestor);
      }
    });
    tree.replaceChildren();
    function row(id, depth) {
      if (query && !matches.has(id)) return;
      const node = nodes[id];
      const item = document.createElement("button");
      item.style.setProperty("--depth", Math.min(depth, 6));
      item.className = depth ? "child" : "selection";
      item.title = item.textContent = (node.context ?? node.question).trim().slice(0, 200);
      if (id === front()?.active) item.setAttribute("aria-current", "true");
      item.onclick = () => revisit(id);
      tree.append(item);
      for (const child of children[id]) row(child, depth + 1);
    }
    for (const id of roots.reverse()) row(id, 0);
    if (!tree.childElementCount) tree.textContent = query ? "No matching questions or selections." :
      "Your selections and questions will appear here after the first reply.";
  }
  function browse() {
    search.value = "";
    drawTree();
    history.showModal();
    const current = tree.querySelector("[aria-current]");
    if (current) current.scrollIntoView({block:"nearest"});
  }
  search.oninput = drawTree;
  history.onclose = () => {
    if (history.open) return;
    opened.replaceChildren();
    tree.replaceChildren();
    search.value = "";
  };
  history.querySelector("header button").onclick = () => history.close();
  history.querySelector(".excerpt-new").onclick = startPick;
  const studySelect = view.querySelector(".study-nav .study-select");
  if (studySelect) {
    studySelect.hidden = false;
    studySelect.addEventListener("click", startPick, {signal});
  }
  clear.onclick = () => {
    if (!confirm("Clear all saved branches and close their tutor windows?")) return;
    history.close();
    for (const topic of [...topics]) if (topic.active >= 0) topic.close();
    nodes = [];
    save();
    refresh();
  };
  function revisit(id) {
    const existing = topics.find(topic => topic.active === id);
    if (existing) show(existing);
    else createTopic(id, nodes[path(id)[0]].context);
  }
  function ask(prompt, excerpt, rect = document.activeElement.getBoundingClientRect()) {
    if (!excerpt.trim() || signal.aborted) return;
    createTopic(-1, excerpt.trim(), prompt, rect);
  }
  function createTopic(id, context, prompt = "", rect) {
    button.hidden = true;
    const panel = template.content.firstElementChild.cloneNode(true);
    const previous = front();
    const lower = rect && rect.top + rect.height / 2 > innerHeight / 2;
    const left = previous ? !previous.panel.classList.contains("opposite") :
      innerWidth < 760 ? lower : rect && rect.left + rect.width / 2 > innerWidth / 2;
    panel.classList.toggle("opposite", !!left);
    panel.classList.toggle("above", !!lower);
    const onSide = topics.filter(t => !t.panel.hidden && t.panel.classList.contains("opposite") === !!left);
    panel.style.setProperty("--offset", (onSide.length % 6) * 32 + "px");
    windows.append(panel);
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
    wireTutorWindow(panel);
    const title = panel.querySelector("header strong");
    const picker = aiPicker.mount(form.querySelector(".excerpt-input"), "chat", {before:send});
    const topic = {panel, input, title, context, active:id, request:null, unread:false, close:() => {
      picker.forget();
      topic.request?.abort();
      panel.remove();
      topics.splice(topics.indexOf(topic), 1);
      stack();
      refresh();
    }};
    topics.push(topic);
    stack();
    function updateControls() {
      send.disabled = !!topic.request || context.length > 16000;
      send.textContent = nodes[topic.active]?.question ? "Follow up" : "Send";
      presets.hidden = input.readOnly || !!nodes[topic.active]?.question;
      input.placeholder = nodes.some(n => n.parent === topic.active) ? "Ask on a new branch…" :
        presets.hidden ? "Ask a follow-up…" : "Ask about this selection…";
      title.textContent = (nodes[topic.active]?.question || context).slice(0, 160);
      panel.ariaLabel = "Selection tutor · " + title.textContent;
      refresh();
    }
    panel.onpointerdown = panel.onfocusin = () => raise(topic);
    toggle.onclick = browse;
    pick.onclick = startPick;
    move.onclick = () => {
      panel.style.removeProperty("--x");
      panel.style.removeProperty("--y");
      panel.style.removeProperty("--offset");
      panel.classList.toggle("opposite");
    };
    close.onclick = () => {
      topic.close();
      (front()?.input || launcher).focus({preventScroll:true});
    };
    minimize.onclick = () => {
      panel.hidden = true;
      stack();
      refresh();
      launcher.focus({preventScroll:true});
    };
    topic.minimize = () => minimize.click();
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
      branch.hidden = id === topic.active;
      branch.onclick = () => revisit(id);
    }
    quote.textContent = context;
    for (const i of path(id).slice(1)) finish(turn(nodes[i].question), i);
    if (context.length > 16000) status.textContent = "Select a shorter excerpt (up to 16,000 characters).";
    input.value = prompt;
    updateControls();
    show(topic);
    scroll.scrollTop = log.lastElementChild?.offsetTop || 0;
    const prompts = ["Explain this in simple terms.", "Walk me through this in more detail.", "Show me a small example."];
    if (state.selectionScope?.coding) {
      const simplify = document.createElement("button");
      simplify.type = "button";
      simplify.textContent = "Simplify";
      presets.append(simplify);
      prompts.push("How can I simplify this code? Show a concrete replacement and explain the tradeoffs.");
    }
    prompts.forEach((prompt, i) => {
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
      const current = topic.request = new AbortController();
      const parent = topic.active;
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
        }, current.signal, left => {
          if (!current.signal.aborted) status.textContent = left ? `Sending in ${left} s…` : "Thinking…";
        });
        if (current.signal.aborted) return;
        aiPicker.answered("chat");
        if (parent < 0) nodes.push({context});
        const id = nodes.length;
        nodes.push({parent:parent < 0 ? id - 1 : parent, question, answer:text});
        save();
        topic.active = id;
        renderFollowing(() => {
          const previous = pending.previousElementSibling;
          if (previous) previous.querySelector(".excerpt-branch").hidden = false;
          finish(pending, id);
        });
        status.textContent = "";
        topic.unread = panel.hidden || !panel.getClientRects().length;
      } catch (error) {
        if (current.signal.aborted) return;
        status.textContent = error.message;
        pending.remove();
        input.value = question;
      } finally {
        cancelAnimationFrame(frame);
        if (!current.signal.aborted) {
          topic.request = null;
          input.readOnly = false;
          updateControls();
        }
      }
    };
  }
  refresh();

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
      // The scratchpad already offers this action directly below the editor.
      if (active.id === "scratch-code" && view.querySelector("#scratch-ask:not([hidden])")) return;
      return offer(active.value.slice(active.selectionStart, active.selectionEnd), active.getBoundingClientRect());
    }
    const selection = window.getSelection();
    if (!selection?.rangeCount || selection.isCollapsed || !view.contains(selection.anchorNode) || !view.contains(selection.focusNode)) return;
    const range = selection.getRangeAt(0);
    if (selection.anchorNode.parentElement?.closest("[data-paper-selection],.ps-text")) return;
    if ([...view.querySelectorAll(excluded)].some(el => range.intersectsNode(el))) return;
    offer(selection.toString(), range.getBoundingClientRect());
  }
  document.addEventListener("selectionchange", selected, {signal});
  document.addEventListener("select", selected, {signal});
  const cursor = state.editor?.onDidChangeCursorSelection?.(selected);
  // Keep the input above the virtual keyboard without scrolling the lesson.
  function fitViewport() {
    const viewport = window.visualViewport;
    root.style.setProperty("--viewport-top", viewport.offsetTop + "px");
    root.style.setProperty("--viewport", viewport.height + "px");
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
    // KaTeX splits one expression into many positioned symbols. Quote the
    // original TeX once, even when the user taps a single exponent or fraction.
    const formulaSource = el => el?.querySelector('.katex-mathml annotation[encoding="application/x-tex"]')?.textContent;
    const tappedFormula = tap && formulaSource(target.closest(".katex"));
    if (tappedFormula) return tappedFormula;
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
    const formulas = new Set();
    for (let node; (node = walker.nextNode());) {
      const parent = node.parentElement;
      if (tap && parent !== target && !target.matches("button, label, p, th, td, pre, code, a")) continue;
      if (!node.data.trim() || parent.closest(excluded + ", script, style, textarea, select, .katex-mathml, .scratch-highlight, .scratch-lines")) continue;
      const formula = parent.closest(".katex");
      if (formula) {
        if (formulas.has(formula)) continue;
        const source = formulaSource(formula);
        if (source) {
          formulas.add(formula);
          const bounds = formula.getBoundingClientRect();
          if (intersects(bounds)) {
            const x = (Math.max(bounds.left, rect.left) + Math.min(bounds.right, rect.right)) / 2;
            const y = (Math.max(bounds.top, rect.top) + Math.min(bounds.bottom, rect.bottom)) / 2;
            if (formula.contains(document.elementFromPoint(x, y))) parts.push(source);
          }
          continue;
        }
      }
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
    windows.hidden = false;
    launcher.style.visibility = "";
  }
  function startPick() {
    history.close();
    windows.hidden = true;
    button.hidden = true;
    launcher.style.visibility = "hidden";
    picker.firstElementChild.firstChild.textContent = "Tap a formula or label, or drag over text ";
    picker.hidden = false;
    cancel.focus({preventScroll:true});
  }
  launcher.onclick = () => {
    const ready = topics.filter(t => t.unread);
    if (ready.length === 1) show(ready[0]);
    else if (topics.length || nodes.length || studySelect) browse();
    else startPick();
  };
  cancel.onclick = cancelPick;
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
    if (text.trim()) {
      cancelPick();
      ask("", text, rect);
    } else {
      picker.firstElementChild.firstChild.textContent = "No text found. Drag over visible words or labels. ";
      picker.hidden = false;
    }
  };
  document.addEventListener("keydown", event => {
    if (history.open || event.key !== "Escape" || event.defaultPrevented) return;
    if (!picker.hidden) cancelPick();
    else if (!button.hidden) button.hidden = true;
    else if (front()?.panel.contains(event.target) || event.target === document.body) front()?.minimize();
  }, {signal});
  state.disposers.push(() => {
    lifetime.abort();
    cursor?.dispose();
    for (const topic of topics) topic.request?.abort();
    launcher.remove();
    root.remove();
  });
  return ask;
}
