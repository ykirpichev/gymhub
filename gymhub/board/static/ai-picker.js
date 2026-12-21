"use strict";

// The assistant's model and effort picker, shared by the selection tutor, the study chat, the exercise coach
// and the practice-task tutor. It lists only models available to the signed-in account (GET /api/ai/models), each
// with its effort levels (Fast / Balanced / Deep, mapped onto each provider's own reasoning control on the
// server) and a rough cost of one answer. The choice is kept in this browser and sent with every request.
// A surface is "chat" (/api/plans/chat) or "tutor" (the exercise tutor endpoint): some models serve only one.
const aiPicker = (() => {
  const KEY = "gymhub:ai-choice:v1";
  const pickers = new Set();
  let info = null, loading = null;

  // Sign-out and the next sign-in can happen without reloading the page.
  function reset() {
    info = loading = null;
    for (const picker of pickers) picker.forget();
  }
  function load(fresh = false) {
    if (!state.me || state.guest) return Promise.resolve(null);
    if (loading && !fresh) return loading;
    const pending = api("/api/ai/models").then(found => {
      if (pending !== loading) return null;
      info = found;
      redraw();
      return found;
    }).catch(() => {
      if (pending === loading) loading = null;
      return null;
    });
    loading = pending;
    return pending;
  }
  function saved() {
    try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; }
  }
  function models(surface) {
    return (info?.models || []).filter(m => m.surfaces.includes(surface));
  }
  function efforts(model) {
    return model.efforts.length ? model.efforts : ["fast"];
  }
  function current(surface) {
    const list = models(surface), want = saved();
    const model = list.find(m => m.id === want.provider) || list.find(m => m.id === info?.defaults?.[surface]) || list[0];
    if (!model) return null;
    const levels = efforts(model);
    return {model, effort: levels.includes(want.effort) ? want.effort : levels.includes("fast") ? "fast" : levels[0]};
  }
  // What a request sends: nothing until the list has loaded, so the board's own default answers.
  function choice(surface) {
    const picked = current(surface);
    return picked ? {provider: picked.model.id, effort: picked.effort} : {};
  }
  function label(surface) {
    return current(surface)?.model.label || "";
  }
  function choose(provider, effort) {
    try { localStorage.setItem(KEY, JSON.stringify({provider, effort})); } catch {}
    redraw();
  }
  function effortName(id) {
    return info?.efforts?.find(e => e.id === id)?.label || id;
  }
  function price(model, effort) {
    const usd = model.usd_per_answer?.[effort];
    const cost = usd == null ? "" : usd < 0.001 ? "< $0.001 an answer" : `~$${usd < 0.01 ? usd.toFixed(3) : usd.toFixed(2)} an answer`;
    return model.included ? (cost ? cost + " · included" : "Included") : cost;
  }
  function budget() {
    if (!info || info.budget == null) return "";
    const free = info.models.some(m => m.id === "planner") ? " DeepSeek on the study chat is included." : "";
    return `$${info.usage.usd.toFixed(2)} of your $${info.budget.toFixed(2)} monthly AI budget used.${free}`;
  }
  // After an answer from a paid model, show the member's budget as it now stands.
  function answered(surface) {
    const picked = current(surface);
    if (info?.budget != null && !picked?.model.included && picked?.model.usd_per_answer?.[picked.effort] != null) load(true);
  }

  function redraw() {
    for (const picker of pickers) {
      picker.draw();  // cheap, and a coach panel that is out of the page now comes back later
    }
  }

  function mount(host, surface, {before = null} = {}) {
    const root = document.createElement("div");
    root.className = "ai-picker";
    root.hidden = true;
    root.innerHTML = `<button type="button" class="ai-pick" aria-haspopup="dialog" aria-expanded="false" title="Choose the model and how hard it thinks"></button>`;
    // The menu lives on <body>: tutor windows are transformed and scroll, which would carry a fixed menu along.
    const menu = document.createElement("div");
    menu.className = "ai-menu";
    menu.hidden = true;
    menu.setAttribute("role", "dialog");
    menu.setAttribute("aria-label", "Model and effort");
    menu.innerHTML = `<div class="ai-head">Model</div><div class="ai-models" role="radiogroup" aria-label="Model"></div>
        <div class="ai-head">Effort</div><div class="ai-efforts" role="radiogroup" aria-label="Effort"></div>
        <p class="ai-hint"></p><p class="ai-budget"></p>`;
    host.insertBefore(root, before);
    document.body.append(menu);
    const button = root.querySelector(".ai-pick");
    const list = menu.querySelector(".ai-models"), levels = menu.querySelector(".ai-efforts");
    function place() {
      const box = button.getBoundingClientRect(), width = Math.min(320, innerWidth - 16);
      menu.style.width = width + "px";
      menu.style.left = Math.max(8, Math.min(box.left, innerWidth - width - 8)) + "px";
      const above = box.top > innerHeight - box.bottom;
      menu.style.top = above ? "" : box.bottom + 6 + "px";
      menu.style.bottom = above ? innerHeight - box.top + 6 + "px" : "";
      menu.style.maxHeight = (above ? box.top : innerHeight - box.bottom) - 20 + "px";
    }
    function open(on) {
      menu.hidden = !on;
      button.setAttribute("aria-expanded", String(on));
      if (on) {
        place();
        (list.querySelector("[aria-checked=true]") || list.firstElementChild)?.focus({preventScroll:true});
      }
    }
    const picker = {root, menu, draw() {
      const picked = current(surface);
      root.hidden = !picked;
      if (!picked) return open(false);
      const {model, effort} = picked;
      button.innerHTML = `<span>${esc(model.label)}</span><span class="ai-effort">${esc(effortName(effort))}</span><svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M2 4l3 3 3-3" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>`;
      button.setAttribute("aria-label", `Model: ${model.label}, effort: ${effortName(effort)}. Change`);
      list.innerHTML = models(surface).map(m => {
        const level = efforts(m).includes(effort) ? effort : efforts(m)[0];
        return `<button type="button" role="radio" aria-checked="${m.id === model.id}" data-id="${esc(m.id)}">
          <b>${esc(m.label)}</b><small>${esc(price(m, level))}</small></button>`;
      }).join("");
      levels.innerHTML = (info.efforts || []).map(e => {
        const offered = efforts(model).includes(e.id);
        return `<button type="button" role="radio" aria-checked="${e.id === effort}" data-effort="${e.id}"${offered ? "" : " disabled"}
          title="${esc(offered ? e.hint : model.label + " has no " + e.label + " setting")}">${esc(e.label)}</button>`;
      }).join("");
      const hint = info.efforts?.find(e => e.id === effort)?.hint || "";
      const thinks = model.efforts.length > 1 && effort !== "fast";
      menu.querySelector(".ai-hint").textContent = hint + (thinks ? ". The first words come later." : ".");
      menu.querySelector(".ai-budget").textContent = budget();
      menu.querySelector(".ai-budget").hidden = !budget();
    }};
    button.onclick = () => open(menu.hidden);
    list.onclick = event => {
      const item = event.target.closest("[data-id]");
      if (!item) return;
      const model = models(surface).find(m => m.id === item.dataset.id);
      const effort = current(surface).effort;
      choose(model.id, efforts(model).includes(effort) ? effort : efforts(model)[0]);
      list.querySelector(`[data-id="${CSS.escape(model.id)}"]`)?.focus({preventScroll:true});
    };
    levels.onclick = event => {
      const item = event.target.closest("[data-effort]");
      if (!item || item.disabled) return;
      choose(current(surface).model.id, item.dataset.effort);
      open(false);
      button.focus({preventScroll:true});
    };
    menu.onkeydown = event => {
      if (event.key === "Escape") {
        event.stopPropagation();
        open(false);
        button.focus({preventScroll:true});
      }
      if (["ArrowDown", "ArrowUp"].includes(event.key) && event.target.closest(".ai-models")) {
        event.preventDefault();
        const items = [...list.children], at = items.indexOf(event.target.closest("button"));
        items[(at + (event.key === "ArrowDown" ? 1 : items.length - 1)) % items.length]?.focus();
      }
    };
    picker.forget = () => { pickers.delete(picker); menu.remove(); root.remove(); };
    picker.close = target => { if (!menu.hidden && !root.contains(target) && !menu.contains(target)) open(false); };
    picker.place = () => {
      if (menu.hidden) return;
      if (!button.getClientRects().length) open(false);  // its window closed or was minimized
      else place();
    };
    pickers.add(picker);
    if (info) picker.draw();
    else load();
    return picker;
  }

  addEventListener("storage", event => { if (event.key === KEY) redraw(); });
  document.addEventListener("pointerdown", event => pickers.forEach(p => p.close(event.target)), true);
  addEventListener("resize", () => pickers.forEach(p => p.place()));
  addEventListener("scroll", () => pickers.forEach(p => p.place()), true);
  return {mount, choice, label, load, answered, reset};
})();
