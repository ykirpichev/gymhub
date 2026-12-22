import {complete} from "./completions.js";

let sequence = 0;

// Measure the caret with the textarea's own font and tab stops. The list lives
// outside scrolling panels so the editor's edges never clip the options.
function caretRect(area) {
  const box = area.getBoundingClientRect();
  const style = getComputedStyle(area);
  const mirror = document.createElement("div");
  Object.assign(mirror.style, {
    position:"fixed", visibility:"hidden", whiteSpace:"pre", font:style.font,
    lineHeight:style.lineHeight, letterSpacing:style.letterSpacing, tabSize:style.tabSize,
    fontVariantLigatures:style.fontVariantLigatures, padding:style.padding,
    left:(box.left - area.scrollLeft) + "px", top:(box.top - area.scrollTop) + "px",
  });
  const caret = document.createElement("span");
  caret.textContent = "\u200b";
  mirror.append(area.value.slice(0, area.selectionStart), caret);
  document.body.append(mirror);
  const rect = caret.getBoundingClientRect();
  mirror.remove();
  return rect;
}

export function mountSuggestions(area, language, insert, runtime) {
  const popup = document.createElement("div");
  popup.className = "code-suggestions";
  popup.id = "code-options-" + ++sequence;
  popup.setAttribute("role", "listbox");
  popup.setAttribute("aria-label", "Code suggestions");
  area.setAttribute("aria-autocomplete", "list");
  const controller = new AbortController();
  const {signal} = controller;
  let choices = [], selected, start, end, anchor;

  function close() {
    popup.remove();
    area.removeAttribute("aria-activedescendant");
    area.removeAttribute("aria-controls");
    choices = [];
  }
  function select(index) {
    selected = (index + choices.length) % choices.length;
    if (selected >= popup.childElementCount) appendOptions(selected + 40);
    const option = popup.children[selected];
    popup.querySelector('[aria-selected="true"]')?.setAttribute("aria-selected", "false");
    option.setAttribute("aria-selected", "true");
    area.setAttribute("aria-activedescendant", option.id);
    option.scrollIntoView({block:"nearest"});
  }
  function accept() {
    const label = choices[selected].label;
    close();
    area.setSelectionRange(start, end);
    insert(label);
    close();
  }
  function appendOptions(limit) {
    for (let i = popup.childElementCount; i < Math.min(limit, choices.length); i++) {
      const {label, detail} = choices[i];
      const row = document.createElement("div");
      row.setAttribute("role", "option");
      row.id = popup.id + "-" + i;
      const hint = document.createElement("small");
      hint.textContent = detail;
      row.title = detail;
      row.append(label, hint);
      row.onmousedown = event => event.preventDefault();
      row.onclick = () => { selected = i; accept(); };
      popup.append(row);
    }
  }
  popup.onscroll = () => {
    if (popup.scrollTop + popup.clientHeight >= popup.scrollHeight - 100) appendOptions(popup.childElementCount + 40);
  };
  function show(manual) {
    close();
    if (area.readOnly || area.selectionStart !== area.selectionEnd || area.value.length > 100000) return;
    const pos = area.selectionStart;
    const before = area.value.slice(0, pos);
    if (!manual && !/(?:(?:\.|::|->)\w?|\b[a-zA-Z_]\w+|\\\w*)$/.test(before)) return;
    const {prefix, items} = complete(language(), before, runtime);
    choices = items.filter(item => !item.snippet && item.label !== prefix);
    if (!choices.length) return;
    start = pos - prefix.length;
    end = pos + area.value.slice(pos).match(/^\w*/)[0].length;
    popup.replaceChildren();
    appendOptions(40);
    const caret = caretRect(area);
    anchor = caret;
    document.body.append(popup);
    area.setAttribute("aria-controls", popup.id);
    const top = caret.bottom + 5;
    popup.style.left = Math.max(6, Math.min(caret.left, innerWidth - popup.offsetWidth - 6)) + "px";
    popup.style.top = (top + popup.offsetHeight < innerHeight ? top : Math.max(4, caret.top - popup.offsetHeight - 5)) + "px";
    select(0);
  }
  area.addEventListener("input", event => {
    if (event.isComposing || event.inputType !== "insertText") return close();
    show(false);
  }, {signal});
  area.addEventListener("keydown", event => {
    if (event.isComposing || event.keyCode === 229) return;
    if (event.ctrlKey && event.code === "Space") show(true);
    else if (!choices.length) return;
    else if (event.metaKey || event.altKey || event.ctrlKey || event.shiftKey) return close();
    else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      select(selected + (event.key === "ArrowDown" ? 1 : -1));
    } else if (event.key === "Enter" || event.key === "Tab") accept();
    else if (event.key === "Escape") close();
    else return close();
    event.preventDefault();
    event.stopImmediatePropagation();
  }, {signal, capture:true});
  for (const type of ["blur","pointerdown","compositionstart"]) area.addEventListener(type, close, {signal});
  window.addEventListener("resize", close, {signal});
  document.addEventListener("scroll", event => {
    if (!choices.length || event.target === popup) return;
    // Focusing a scrolled editor can deliver a queued scroll event after
    // the popup has already been positioned at the new caret location.
    const caret = caretRect(area);
    if (caret.x !== anchor.x || caret.y !== anchor.y) close();
  }, {signal,capture:true});
  return () => { close(); controller.abort(); };
}
