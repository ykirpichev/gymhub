// Keep the native textarea responsible for editing, selection, undo and accessibility.
// Only the non-interactive layer underneath it contains styled tokens.
const keywords = new Set((
  "and as assert async await break class continue def del elif else except finally for from " +
  "global if import in is lambda nonlocal not or pass raise return try while with yield"
).split(" "));
const builtins = new Set((
  "abs all any bin bool bytes callable chr complex dict enumerate filter float format frozenset " +
  "getattr hasattr hex id input int isinstance issubclass iter len list map max min next object " +
  "open ord pow print range repr reversed round set slice sorted str sum super tuple type zip"
).split(" "));

// Match string openers separately so unfinished and multiline strings work while typing.
const token = /#[^\n]*|(?:br|rb|fr|rf|[rubf])?("""|'''|"|')|0x[\da-f_]+|0b[01_]+|0o[0-7_]+|(?:\d[\d_]*(?:\.[\d_]*)?|\.\d[\d_]*)(?:e[+-]?\d[\d_]*)?j?|[_\p{ID_Start}][_\p{ID_Continue}]*/giu;

function stringEnd(source, start, quote) {
  for (let i = start; i < source.length; i++) {
    if (source[i] === "\\") i++;
    else if (quote.length === 1 && source[i] === "\n") return i;
    else if (source.startsWith(quote, i)) return i + quote.length;
  }
  return source.length;
}

function paint(layer, source) {
  const fragment = document.createDocumentFragment();
  let offset = 0, match;
  token.lastIndex = 0;
  while ((match = token.exec(source))) {
    const [word, quote] = match;
    let kind;
    if (quote) {
      token.lastIndex = stringEnd(source, token.lastIndex, quote);
      kind = "string";
    } else if (word[0] === "#") kind = "comment";
    else if (/^[.\d]/.test(word) || /^(True|False|None)$/.test(word)) kind = "literal";
    else if (keywords.has(word)) kind = "keyword";
    else if (builtins.has(word) && source[match.index - 1] !== ".") kind = "builtin";
    else if (source[token.lastIndex] === "(") kind = "function";
    else continue;
    if (offset < match.index) fragment.append(source.slice(offset, match.index));
    const span = document.createElement("span");
    span.className = "py-" + kind;
    span.textContent = source.slice(match.index, token.lastIndex);
    fragment.append(span);
    offset = token.lastIndex;
  }
  fragment.append(source.slice(offset));
  layer.replaceChildren(fragment);
}

export function highlightPython(editor) {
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
