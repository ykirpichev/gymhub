"use strict";

// Split the space shared by two panes. Toolbars, notices and custom cases take
// their own space, so a saved proportion still fits when those change.
function bindPaneGrip(grip, pane, label, min, reserve, above = null) {
  const other = above || grip.nextElementSibling;
  bindResizeGrip(grip, pane, label, {
    horizontal: !!above, reverse: !!above, min, other,
    total: size => size(pane) + size(other),
    limit: space => Math.max(min, space - reserve),
    apply: value => { pane.style.flexBasis = value; },
  });
}

// Standalone editors can use the viewport as their available space.
function bindResizeGrip(grip, pane, label, {horizontal, reverse, min, other, total, limit, apply}) {
  const dimension = horizontal ? "height" : "width";
  const coordinate = horizontal ? "clientY" : "clientX";
  const direction = reverse ? -1 : 1;
  const key = "gymhub:split:" + pane.id;
  const size = node => node.getBoundingClientRect()[dimension];
  const clamp = (px, space) => Math.max(min, Math.min(px, limit(space)));
  let ratio = null;
  try {
    const saved = Number(localStorage.getItem(key));
    if (saved > 0 && saved < 1) ratio = saved;
  } catch {}

  grip.classList.add("pane-grip");
  grip.tabIndex = 0;
  grip.title = "Drag or use arrow keys to resize. Double-click or press Enter to reset.";
  grip.setAttribute("role", "separator");
  grip.setAttribute("aria-label", "Resize " + label);
  grip.setAttribute("aria-controls", pane.id);
  grip.setAttribute("aria-orientation", horizontal ? "horizontal" : "vertical");
  grip.setAttribute("aria-valuemin", min);

  function layout() {
    if (!grip.getClientRects().length) return;
    const space = total(size);
    const px = ratio === null ? size(pane) : clamp(space * ratio, space);
    apply(ratio === null ? "" : Math.round(px) + "px");
    grip.setAttribute("aria-valuemax", Math.round(Math.max(px, limit(space))));
    grip.setAttribute("aria-valuenow", Math.round(px));
    grip.setAttribute("aria-valuetext", Math.round(px) + " pixels");
  }
  function resize(px) {
    const space = total(size);
    ratio = px === null ? null : clamp(px, space) / space;
    layout();
  }
  function save() {
    try {
      if (ratio === null) localStorage.removeItem(key);
      else localStorage.setItem(key, ratio);
    } catch {}
  }

  let start;
  grip.onpointerdown = event => {
    if (event.button !== 0 || !event.isPrimary) return;
    event.preventDefault();
    grip.setPointerCapture(event.pointerId);
    grip.classList.add("dragging");
    start = size(pane) - direction * event[coordinate];
  };
  grip.onpointermove = event => {
    if (grip.hasPointerCapture(event.pointerId)) resize(start + direction * event[coordinate]);
  };
  grip.onlostpointercapture = () => {
    grip.classList.remove("dragging");
    save();
  };
  grip.ondblclick = () => { resize(null); save(); };
  grip.onkeydown = event => {
    const arrows = horizontal ? ["ArrowUp", "ArrowDown"] : ["ArrowLeft", "ArrowRight"];
    if (arrows.includes(event.key)) {
      const step = event.shiftKey ? 64 : 16;
      resize(size(pane) + direction * (event.key === arrows[0] ? -step : step));
    } else if (event.key === "Enter") resize(null);
    else if (event.key === "Home") resize(min);
    else if (event.key === "End") resize(limit(total(size)));
    else return;
    event.preventDefault();
    save();
  };
  // A change to one pane can resize the other. Write outside observer delivery.
  let frame;
  const observer = new ResizeObserver(() => {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(layout);
  });
  observer.observe(pane);
  observer.observe(grip);
  if (other) observer.observe(other);
  else window.addEventListener("resize", layout);
  state.disposers.push(() => {
    observer.disconnect();
    window.removeEventListener("resize", layout);
    cancelAnimationFrame(frame);
  });
  layout();
}

const vimMenuButton = '<button id="btn-vim" aria-pressed="false" title="Remembered in this browser">Vim keybindings</button>';
let vimModule;
function loadVim() {
  // The UMD adapter imports Monaco by its ESM name. Use the already loaded
  // editor API so the adapter shares this page's Monaco models and commands.
  if (!vimModule) {
    define("monaco-editor/esm/vs/editor/editor.api", [], () => window.monaco);
    require.config({ paths: { "monaco-vim": "https://cdn.jsdelivr.net/npm/monaco-vim@0.4.4/dist/monaco-vim.umd" } });
    vimModule = new Promise((resolve, reject) => require(["monaco-vim"], resolve, reject));
  }
  return vimModule;
}

function mountVim(editor, save) {
  const button = document.getElementById("btn-vim");
  const status = document.createElement("div");
  status.className = "vim-status";
  editor.getContainerDomNode().after(status);
  let vim, adapter;
  // A pending command (e.g. the first d of dd) belongs to just one file.
  // Reattach when the IDE replaces its model or the exercise switches language.
  function attach() {
    adapter?.dispose();
    adapter = null;
    status.replaceChildren();
    if (vim && editor.getModel()) {
      adapter = vim.initVimMode(editor, status);
      adapter.save = save;
    }
  }
  const modelChange = editor.onDidChangeModel(attach);
  const languageChange = editor.onDidChangeModelLanguage(attach);
  async function toggle(enabled, userAction) {
    if (enabled) {
      button.disabled = true;
      status.textContent = "Loading Vim…";
      try {
        const module = await loadVim();
        if (!status.isConnected || state.editor !== editor) return;
        vim = module;
        attach();
      } catch {
        vim = null;
        status.style.display = "";
        status.textContent = "Vim could not load. Using standard keys. Reload to retry.";
        return;
      } finally {
        button.disabled = false;
      }
    } else {
      vim = null;
      attach();
    }
    button.setAttribute("aria-pressed", String(enabled));
    button.textContent = enabled ? "✓ Vim keybindings" : "Vim keybindings";
    if (userAction) {
      try { localStorage.setItem("gymhub:vim", enabled ? "1" : "0"); } catch {}
      editor.focus();
    }
  }
  button.onclick = () => toggle(!vim, true);
  state.disposers.push(() => {
    modelChange.dispose();
    languageChange.dispose();
    adapter?.dispose();
  });
  try { if (localStorage.getItem("gymhub:vim") === "1") toggle(true, false); } catch {}
}

// Focus temporarily closes the surrounding panes. Reuse their existing controls
// so the editor, draft, undo history and resize preferences stay in place.
function mountEditorLayout(editor, monaco, anchor, {problem, output, extras = []}) {
  const root = anchor.closest(".workspace, .ide");
  const controls = document.createElement("div");
  controls.className = "editor-layout";
  controls.setAttribute("role", "group");
  controls.setAttribute("aria-label", "Editor layout");
  const inMenu = anchor.matches("#more-menu");
  if (inMenu) anchor.querySelector("hr").after(controls);
  else anchor.before(controls);
  const visible = pane => !pane.node.classList.contains("hidden");
  const wide = matchMedia("(min-width: 901px)");
  const panes = [problem, output, ...extras];
  const icon = path => `<svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor"
    stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
  function button(name, label, path, action) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.dataset.layout = name;
    btn.setAttribute("aria-label", label);
    btn.title = label;
    btn.innerHTML = icon(path) + (inMenu ? label : "");
    btn.onclick = () => { action(); editor.focus(); };
    controls.append(btn);
    return btn;
  }
  const frame = "M3 3H17V17H3Z";
  const left = button("problem", "Toggle problem pane", frame + "M8 3V17", () => problem.set(!visible(problem)));
  const bottom = button("output", "Toggle output panel", frame + "M3 12H17", () => output.set(!visible(output)));
  left.setAttribute("aria-controls", problem.node.id);
  bottom.setAttribute("aria-controls", output.node.id);
  function sync() {
    left.setAttribute("aria-expanded", String(visible(problem)));
    bottom.setAttribute("aria-expanded", String(visible(output)));
  }
  const observer = new MutationObserver(sync);
  for (const pane of [problem, output]) observer.observe(pane.node, {attributes:true, attributeFilter:["class"]});
  sync();

  let previous = null;
  const expand = "M3 8V3H8M12 3H17V8M17 12V17H12M8 17H3V12";
  const shrink = "M3 8H8V3M12 3V8H17M17 12H12V17M8 17V12H3";
  const focus = button("focus", "Focus editor", expand, toggleFocus);
  const shortcut = "Ctrl/Cmd+Alt+Enter";
  focus.title = "Focus editor (" + shortcut + ")";
  function toggleFocus() {
    if (!wide.matches && !previous) return;
    const entering = !previous;
    if (entering) previous = panes.map(visible);
    for (const [i, pane] of panes.entries()) {
      const show = !entering && previous[i];
      if (visible(pane) !== show) pane.set(show);
    }
    if (!entering) previous = null;
    root.classList.toggle("editor-focus", entering);
    const label = entering ? "Exit focus" : "Focus editor";
    focus.innerHTML = icon(entering ? shrink : expand) + (inMenu || entering ? label : "");
    focus.setAttribute("aria-label", label);
    focus.title = label + " (" + shortcut + ")";
  }
  const command = editor.addAction({
    id: "gymhub.toggleFocus", label: "Toggle editor focus mode",
    keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyMod.Alt | monaco.KeyCode.Enter],
    run: toggleFocus,
  });
  function onWidthChange() {
    if (wide.matches) return;
    if (previous) toggleFocus();
    // The simple mobile view stacks both panes and has no layout toolbar.
    if (root.classList.contains("workspace")) {
      problem.set(true);
      output.set(true);
    }
  }
  wide.addEventListener("change", onWidthChange);
  state.disposers.push(() => {
    command.dispose();
    observer.disconnect();
    wide.removeEventListener("change", onWidthChange);
  });
}

// Only register practice activities here. The content is loaded on first use.
// A second topic is a method to reveal explicitly, never a search prefill.
const quickRefresher = (() => {
  const courses = new Set([
    "algo", "ml-coding", "ml-fundamentals",
    "slo", "consensus", "memory-systems", "terminal", "terminal-bench", "teams",
    "python", "rust", "rattle", "cpp", "golang",
    "chip-design", "computer-architecture", "digital-design", "quantum-computing",
    "llm", "llm-fundamentals", "ml-system-design", "usaaio-round-1", "usaaio-round-2",
    "gpu", "cuda", "triton", "gpu-interview", "distributed-gpu", "flash-attention", "flash-kernels",
  ]);
  const selector = "[data-quick-refresher]";
  function resolve(key) {
    const [gym, slug] = key.split("/");
    let enabled = true;
    try { enabled = localStorage.getItem("gymhub:refresher-pilot") !== "off"; } catch {}
    if (enabled && slug && courses.has(gym)) return {gym, slug};
    if (gym === "pytorch-numpy" || gym === "ml-coding") {
      return {gym, tensor:true, slug: enabled ? slug : null};
    }
  }

  function button(key, lang = "") {
    if (!key || !resolve(key)) return "";
    return `<button type="button" data-quick-refresher="${esc(key)}" data-language="${esc(lang)}"
      class="small-button ide-switch" aria-haspopup="dialog" aria-label="Quick refresher"
      title="Quick refresher (Alt+Shift+R)" aria-keyshortcuts="Alt+Shift+R">${studioIcon("book")}<span>Quick refresher</span></button>`;
  }

  // Some browsers cache rejected imports. Retry only failed URLs so successful
  // modules (including the tensor custom element) are never initialized twice.
  const retries = new Map();
  async function loadModule(path) {
    const attempt = retries.get(path) || 0;
    try {
      return await import(attempt ? path + "?retry=" + attempt : path);
    } catch (error) {
      retries.set(path, attempt + 1);
      throw error;
    }
  }

  async function load(panel, trigger, context) {
    panel.innerHTML = '<p role="status">Loading quick refresher…</p><button type="button" aria-label="Close quick refresher">Close ×</button>';
    panel.querySelector("button").onclick = () => panel.close();
    try {
      if (context.tensor) {
        const [, course] = await Promise.all([
          loadModule("./tensor-refresher.js"),
          context.slug && loadModule("./refresher-pytorch-numpy.js"),
        ]);
        if (!panel.isConnected) return;
        const sheet = document.createElement("tensor-refresher");
        sheet.setAttribute("embedded", "");
        if (course) {
          sheet.library = course.default;
          sheet.slug = context.slug;
        }
        panel.replaceChildren(sheet);
      } else {
        const [{mount}, module] = await Promise.all([
          loadModule("./refresher-cards.js"),
          loadModule(`./refresher-${context.gym}.js`),
        ]);
        if (!panel.isConnected) return;
        const library = module.default || module;
        const assignment = library.assignment?.(context.slug);
        panel.updateLanguage = mount(panel, library, {...context, ...assignment}, trigger.dataset.language);
      }
      if (panel.open && panel.contains(document.activeElement) && !smallScreen()) {
        const input = panel.firstElementChild.shadowRoot.querySelector("input");
        input.focus({preventScroll:true});
        input.select();
      }
    } catch (error) {
      if (!panel.isConnected) return;
      console.warn("Quick refresher unavailable", error);
      const tip = context.tensor ? "Align shapes from the right. Equal sizes or a size of 1 can broadcast."
        : context.gym === "algo" ? "Trace a tiny input. Write down what each stored value represents and which operation changes it."
        : context.gym === "ml-coding" ? "Trace one small input. Label the axes, check intermediate shapes and compare against a hand calculation."
        : "Identify the quantity being estimated, its units and the assumptions behind it.";
      panel.innerHTML = `<section class="panel"><button type="button" aria-label="Close quick refresher">Close ×</button>
        <h3>Course basics</h3><p>${tip}</p><p role="alert">The full reference couldn’t load.</p>
        <button type="button" data-retry>Retry</button></section>`;
      panel.querySelector("button").onclick = () => panel.close();
      panel.querySelector("[data-retry]").onclick = () => load(panel, trigger, context);
    }
  }

  function toggle(trigger, returnTo = trigger) {
    let panel = view.querySelector(".refresher-panel");
    if (panel?.open) return panel.close();
    const context = resolve(trigger.dataset.quickRefresher);
    if (!context) return;
    const fresh = !panel;
    if (fresh) {
      panel = document.createElement("dialog");
      panel.className = "refresher-panel";
      panel.setAttribute("aria-label", "Quick refresher");
      panel.tabIndex = -1;
      view.append(panel);
    }
    panel.onclose = () => {
      if (!panel.isConnected || panel.open) return;
      if (state.editor) state.editor.focus();
      else (returnTo?.isConnected ? returnTo : trigger).focus({preventScroll:true});
    };
    const editor = view.querySelector("#editor, #ide-editor, #guest-editor, .study-grid #scratch");
    const width = editor?.getBoundingClientRect().left || 0;
    panel.classList.toggle("over-problem", width >= 320);
    panel.style.setProperty("--pane-width", width + "px");
    if (matchMedia("(max-width: 900px)").matches) panel.showModal();
    else panel.show();
    if (fresh) load(panel, trigger, context);
    else if (!smallScreen()) {
      const input = panel.firstElementChild.shadowRoot?.querySelector("input");
      input?.focus({preventScroll:true});
      input?.select();
    }
  }

  // Keep a reference tied to the editor model, even when the IDE previews another problem.
  function language(lang) {
    const trigger = view.querySelector(selector);
    if (!trigger || trigger.dataset.language === lang) return;
    trigger.dataset.language = lang;
    view.querySelector(".refresher-panel")?.updateLanguage?.(lang);
  }
  function activate(slot, key, lang) {
    if (!slot?.isConnected) return;
    if (slot.firstElementChild?.dataset.quickRefresher === key && key) return language(lang);
    const panel = view.querySelector(".refresher-panel");
    const open = panel?.open;
    panel?.remove();
    slot.innerHTML = button(key, lang);
    if (open && slot.firstElementChild) toggle(slot.firstElementChild);
  }

  document.addEventListener("click", event => {
    const trigger = event.target.closest(selector);
    if (trigger) toggle(trigger);
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && view.querySelector(".refresher-panel[open]")) {
      event.preventDefault();
      event.stopPropagation();
      view.querySelector(".refresher-panel").close();
      return;
    }
    if (!event.altKey || !event.shiftKey || event.ctrlKey || event.metaKey || event.code !== "KeyR") return;
    const trigger = view.querySelector(selector);
    if (!trigger || event.repeat) return;
    event.preventDefault();
    toggle(trigger, document.activeElement);
  }, true);
  // Public library links are rewritten in the page, but its observer cannot see into shadow roots.
  function href(hash) {
    return state.guest ? publicLibrary.href(hash) : hash;
  }
  return {button, language, activate, href};
})();
