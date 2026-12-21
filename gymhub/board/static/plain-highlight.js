// Keep the native textarea in charge of editing. The mirror and line numbers
// only follow its text and scroll offset, and stay hidden from screen readers.
function highlightEditor(editor, paint) {
  const area = editor.textarea;
  const source = document.createElement("div");
  source.className = "scratch-source";
  const clip = document.createElement("div");
  clip.className = "scratch-highlight";
  clip.setAttribute("aria-hidden", "true");
  const layer = document.createElement("div");
  layer.className = "plain-editor";
  clip.append(layer);
  area.before(source);
  source.append(clip, area);

  function scroll() {
    layer.style.transform = "translate(" + -area.scrollLeft + "px," + -area.scrollTop + "px)";
  }
  function update() {
    // Avoid rebuilding thousands of spans for large pastes. Plain editing still works.
    clip.hidden = area.value.length > 100000;
    if (clip.hidden) return layer.replaceChildren();
    paint(layer, area.value);
    scroll();
  }
  editor.onDidChangeModelContent(update);
  area.addEventListener("scroll", scroll);
  update();
}

export function decorateEditor(editor, paint, toggle = null) {
  const area = editor.textarea;
  const gutter = document.createElement("div");
  gutter.className = "scratch-lines";
  gutter.setAttribute("aria-hidden", "true");
  const lines = document.createElement("span");
  gutter.append(lines);
  area.before(gutter);
  highlightEditor(editor, paint);
  let count = 0;
  function scroll() {
    lines.style.transform = `translateY(${-area.scrollTop}px)`;
  }
  function update() {
    gutter.hidden = toggle ? !toggle.checked : false;
    if (gutter.hidden) return;
    const next = area.value.split("\n").length;
    if (next !== count) {
      count = next;
      gutter.style.width = Math.max(2, String(count).length) + "ch";
      lines.textContent = Array.from({length:count}, (_, i) => i + 1).join("\n");
    }
    scroll();
  }
  area.addEventListener("scroll", scroll);
  editor.onDidChangeModelContent(update);
  update();
  return update;
}
