// Diagrams are local. Worker previews are untrusted and never become runnable code.
const range = n => Array.from({length:n}, (_, i) => i);
const tuple = values => "(" + values.join(", ") + (values.length === 1 ? "," : "") + ")";
const sizes = {float32:4, float64:8, int16:2, int32:4, uint8:1};

function control(name, options) {
  return `<label>${name} <select>${options.map(option => `<option>${esc(option)}</option>`).join("")}</select></label>`;
}

function grid(label, cells) {
  return `<div class="viz-grid"><b>${esc(label)}</b><table><tbody>${cells.map(row =>
    `<tr>${row.map(({key, value, detail}) =>
      `<td><button type="button" data-cell="${key}">${esc(value)}${detail == null ? "" : `<small>${detail}</small>`}</button></td>`
    ).join("")}</tr>`).join("")}</tbody></table></div>`;
}

function linkCells(host, describe) {
  function select(event) {
    const cell = event.target.closest("[data-cell]");
    if (!cell) return;
    const keys = cell.dataset.cell.split(" ");
    for (const other of host.querySelectorAll("[data-cell]")) {
      const parts = other.dataset.cell.split(" ");
      other.classList.toggle("is-hot", parts.length === 2 && keys.length === 2 ? cell === other :
        parts.some(key => keys.includes(key)));
    }
    // Follow the active byte offset even when the ribbon is wider than the panel.
    const ribbon = host.querySelector(":scope > .viz-grid");
    const match = ribbon?.querySelector(".is-hot");
    if (match && !ribbon.contains(cell)) {
      const x = match.getBoundingClientRect().left - ribbon.getBoundingClientRect().left;
      if (x < 0 || x + match.offsetWidth > ribbon.clientWidth) ribbon.scrollLeft += x - ribbon.clientWidth / 2;
    }
    host.querySelector("output").textContent = describe(keys);
  }
  host.onpointerover = host.onfocusin = host.onclick = select;
  select({target:host.querySelector("[data-cell]")});
}

function layout(host, arrays, previous) {
  const views = ["Transpose .T", "Every other row [::2]", "Reverse columns [:, ::-1]", "Column [:, 1]"];
  host.innerHTML = `<div class="viz-controls">${control("Array", [...arrays.map(a => a.name), "Example"])}
    ${control("Type", Object.keys(sizes))} ${control("View", views)}</div><div></div>`;
  const [source, dtype, view] = host.querySelectorAll("select");
  const plot = host.lastElementChild;
  const index = arrays.findIndex(a => a.name === previous.array);
  source.selectedIndex = previous.array === null ? arrays.length : Math.max(index, 0);
  dtype.selectedIndex = previous.dtype || 0;
  view.selectedIndex = previous.view || 0;
  function draw() {
    const live = arrays[source.selectedIndex];
    previous.array = live?.name ?? (arrays.length ? null : undefined);
    previous.dtype = dtype.selectedIndex;
    previous.view = view.selectedIndex;
    dtype.parentElement.hidden = !!live;
    const bytes = sizes[dtype.value];
    const a = live || {name:"a", dtype:dtype.value, size:bytes, shape:[3,4], strides:[4*bytes,bytes],
      values:range(3).map(i => range(4).map(j => i*4+j))};
    const rows = a.values.length, cols = a.values[0].length;
    const [dr, dc] = a.strides.length === 1 ? [0, ...a.strides] : a.strides.slice(-2);
    const original = a.values.map((row, i) => row.map((value, j) => ({value, key:i*dr+j*dc})));
    view.options[3].disabled = cols < 2;
    if (cols < 2 && view.selectedIndex === 3) previous.view = view.selectedIndex = 0;
    const sliced = [
      [".T", [cols, rows], [dc, dr], original[0].map((_, j) => original.map(row => row[j]))],
      ["[::2]", [Math.ceil(rows/2), cols], [dr*2, dc], original.filter((_, i) => i%2 === 0)],
      ["[:, ::-1]", [rows, cols], [dr, -dc], original.map(row => [...row].reverse())],
      ["[:, 1]", [rows], [dr], original.map(row => [row[1]])],
    ];
    const [suffix, shape, strides, matrix] = sliced[view.selectedIndex];
    const offsets = new Map(original.flat().map(cell => [cell.key, cell.value]));
    const memory = [...offsets.keys()].sort((x,y) => x-y).map(key => ({key, detail:key, value:offsets.get(key)}));
    const cropped = a.shape.slice(-2).some(n => n > 8);
    const name = a.shape.length === 2 ? a.name : "m";
    const note = a.shape.length === 1 ? "Showing m = " + a.name + "[None, :]. " :
      a.shape.length > 2 ? "Showing the first 2D plane as m. " : "";
    plot.innerHTML = `<p>${esc(a.name)} ${esc(tuple(a.shape))} · ${esc(a.dtype)} · ${a.size} B per element</p>
      ${note || cropped ? `<p class="muted">${esc(note)}${cropped ? "View operations use the visible top-left sample." : ""}</p>` : ""}
      <div class="viz-pair">${grid(name + " " + tuple([rows,cols]), original)}
        ${grid(name + suffix + " " + tuple(shape), matrix)}</div>
      <p>Byte strides <strong>${tuple([dr,dc])} → ${tuple(strides)}</strong></p>
      ${grid("Shared buffer · byte offsets from the first cell", [memory])}
      <output></output>`;
    linkCells(plot, ([offset]) => {
      const cell = original.flat().find(c => c.key === Number(offset));
      const i = original.findIndex(row => row.includes(cell));
      const j = original[i].indexOf(cell);
      return `${name}[${i}, ${j}] → ${i} × ${dr} + ${j} × ${dc} = ${offset} B`;
    });
  }
  host.onchange = draw;
  draw();
}

// Parse a small subset of NumPy basic indexing. Only normalized integers
// and separators can make it into the generated code.
function sliceAxis(text, length) {
  const parts = text.trim().split(":").map(x => x.trim());
  if (parts.length > 3 || parts.some(x => x && !/^-?\d{1,3}$/.test(x))) {
    throw Error("Use an index or start:stop:step on each axis.");
  }
  const [start, stop, step] = parts.map(x => x === "" ? null : Number(x));
  if (parts.length === 1 && start != null) {
    if (start < -length || start >= length) throw Error("Index outside an axis of length " + length + ".");
    return {code:String(start), indices:[start < 0 ? length+start : start], fixed:true};
  }
  const jump = step ?? 1;
  if (!jump) throw Error("The slice step cannot be zero.");
  const bound = (x, fallback) => x == null ? fallback :
    Math.max(jump > 0 ? 0 : -1, Math.min(jump > 0 ? length : length-1, x < 0 ? length+x : x));
  const begin = bound(start, jump > 0 ? 0 : length-1), end = bound(stop, jump > 0 ? length : -1);
  const indices = [];
  for (let i = begin; jump > 0 ? i < end : i > end; i += jump) indices.push(i);
  if (!indices.length) throw Error("This slice is empty. Adjust the bounds to show at least one cell.");
  return {indices, jump, code:parts.map(x => x === "" ? x : String(Number(x))).join(":") || ":"};
}

function planes(name, shape, read) {
  const rows = shape.at(-2) || 1, cols = shape.at(-1) || 1;
  return range(shape.length === 3 ? shape[0] : 1).map(k => grid(
    (shape.length === 3 ? name + "[" + k + "]" : name) + " " + tuple(shape.slice(-2)),
    range(rows).map(i => range(cols).map(j => read([k,i,j].slice(3-shape.length))))
  )).join("");
}

function playground(host, insert, predict, settings) {
  host.innerHTML = `<div class="viz-controls">${control("Depth", ["2D",1,2,3,4])}
    ${control("Rows", range(8).map(i => i+1))} ${control("Columns", range(8).map(i => i+1))}
    ${control("Dtype", Object.keys(sizes))}</div>
    <div class="viz-controls"><label>Slice <input type="text" maxlength="50" placeholder=":, ::2" spellcheck="false"></label>
    ${control("Transpose axes", [])}</div>
    <p class="muted">Slice first, then reorder the axes. Try <code>::2, ::-1</code> or <code>:, 1</code>.</p>
    <div class="play-plot"></div><pre></pre><div class="viz-controls">
    <button type="button" class="primary">Copy to scratchpad</button>
    <button type="button">Predict</button><button type="button">Reset playground</button></div>`;
  const [depth, rows, cols, type, axes] = host.querySelectorAll("select");
  const slice = host.querySelector("input"), plot = host.querySelector(".play-plot");
  const code = host.querySelector("pre");
  const [copy, guess, reset] = host.querySelectorAll("button");
  function restore() {
    depth.value = settings.depth || "2D";
    rows.value = settings.rows || "3";
    cols.value = settings.cols || "4";
    type.value = settings.type || "float32";
    slice.value = settings.slice || "";
    draw();
  }
  function draw() {
    const shape = [Number(rows.value), Number(cols.value)];
    if (depth.value !== "2D") shape.unshift(Number(depth.value));
    const bytes = sizes[type.value];
    const strides = shape.map((_,i) => bytes * shape.slice(i+1).reduce((p,n) => p*n, 1));
    const count = shape.reduce((p,n) => p*n, 1);
    let slices;
    try {
      const parts = slice.value.split(",");
      if (parts.length > shape.length) throw Error("Use one slice per axis, separated by commas.");
      slices = shape.map((n,i) => sliceAxis(parts[i] || ":", n));
      if (slices.every(s => s.fixed)) throw Error("Keep at least one axis with : to see an array.");
    } catch (error) {
      plot.textContent = error.message;
      code.hidden = true;
      copy.disabled = guess.disabled = true;
      return;
    }
    copy.disabled = guess.disabled = code.hidden = false;
    const kept = range(shape.length).filter(i => !slices[i].fixed);
    const orders = [null, [[0]], [[1,0],[0,1]], [[2,1,0],[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1]]][kept.length];
    if (axes.options.length !== orders.length) {
      axes.replaceChildren(...orders.map(order => new Option(tuple(order))));
      axes.selectedIndex = settings.rank === kept.length ? settings.order : 0;
    }
    const order = orders[axes.selectedIndex], perm = order.map(i => kept[i]);
    const outShape = perm.map(i => slices[i].indices.length);
    const outStrides = perm.map(i => strides[i] * slices[i].jump);
    Object.assign(settings, {rows:rows.value, cols:cols.value, type:type.value, depth:depth.value,
      slice:slice.value, rank:kept.length, order:axes.selectedIndex});
    const offsets = new Map();
    const cell = indices => {
      const key = indices.reduce((sum,n,i) => sum + n*strides[i], 0);
      offsets.set(key, indices);
      return {key, value:key/bytes};
    };
    const result = new Map();
    const original = planes("a", shape, cell);
    const view = planes("b", outShape, indices => {
      const element = cell(slices.map((s,i) => s.indices[s.fixed ? 0 : indices[perm.indexOf(i)]]));
      result.set(element.key, indices);
      return element;
    });
    const memory = range(count).map(i => ({key:i*bytes, detail:i*bytes, value:i}));
    plot.innerHTML = `<p>Shape <b>${tuple(shape)} → ${tuple(outShape)}</b><br>
        Byte strides <b>${tuple(strides)} → ${tuple(outStrides)}</b></p>
        <div class="viz-pair"><div class="play-planes">${original}</div><div class="play-planes">${view}</div></div>
        ${grid("Shared buffer · byte offsets", [memory])}<output></output>`;
    linkCells(plot, ([key]) => {
      const offset = Number(key), dest = result.get(offset);
      return `a[${offsets.get(offset).join(", ")}]${dest ? " = b["+dest.join(", ")+"]" : " (outside slice)"} · ${offset} B`;
    });
    const indexing = slices.map(s => s.code).join(", ");
    code.textContent = `a = np.arange(${count}, dtype=np.${type.value}).reshape(${shape.join(", ")})\nb = a[${indexing}].transpose(${order.join(", ")})\nb\nb.shape\nb.strides`;
    copy.onclick = () => insert(code.textContent);
    guess.onclick = () => predict(code.textContent);
  }
  host.oninput = draw;
  reset.onclick = () => {
    for (const key of Object.keys(settings)) delete settings[key];
    axes.replaceChildren();
    restore();
  };
  restore();
}


function broadcast(host, insert) {
  host.innerHTML = `<div class="viz-controls">${control("Rows", [2,3,4,5])} ${control("Columns", [3,4,5,2])}</div>
    <div></div><button type="button">Copy broadcast example</button>`;
  const [height, width] = host.querySelectorAll("select");
  const plot = host.children[1];
  function draw() {
    const rows = range(Number(height.value)), cols = range(Number(width.value));
    const a = i => (i+1)*10, b = j => j+1;
    plot.innerHTML = `<p>Each row of a pairs with each column of b.</p><div class="viz-pair">
      ${grid(`a (${rows.length}, 1)`, rows.map(i => [{key:"r"+i, value:a(i)}]))}
      ${grid(`b (1, ${cols.length})`, [cols.map(j => ({key:"c"+j, value:b(j)}))])}
      ${grid(`a + b (${rows.length}, ${cols.length})`, rows.map(i =>
        cols.map(j => ({key:`r${i} c${j}`, value:a(i)+b(j)}))))}</div><output></output>`;
    linkCells(plot, ([x,y]) => {
      const i = Number(x[1]);
      if (!y) return x[0] === "r" ? `${a(i)} repeats across row ${i}.` : `${b(i)} repeats down column ${i}.`;
      const j = Number(y[1]);
      return `[${i}, ${j}] → ${a(i)} + ${b(j)} = ${a(i)+b(j)}`;
    });
    host.lastElementChild.onclick = () => insert(`a = 10 * np.arange(1, ${rows.length+1})[:, None]\nb = np.arange(1, ${cols.length+1})[None, :]\na + b`);
  }
  host.onchange = draw;
  draw();
}

function gradients(host, insert) {
  host.innerHTML = `<p>Each backward pass adds 2w to the gradient. Moving a weight resets the total.</p>
    ${[0,1].map(i => `<label class="viz-weight">w[${i}] <input type="range" min="-4" max="4" step="0.5" value="${i+1}"><b></b></label>`).join("")}
    <div class="viz-flow"></div><output></output>
    <div class="viz-controls"><button type="button">Backward</button>
    <button type="button">Zero gradients</button><button type="button">Copy torch example</button></div>`;
  const inputs = [...host.querySelectorAll("input")];
  const [back, zero, copy] = host.querySelectorAll("button");
  let passes = 0;
  function draw() {
    const w = inputs.map(input => Number(input.value));
    inputs.forEach((input, i) => input.nextElementSibling.textContent = w[i]);
    const squares = w.map(x => x*x);
    host.querySelector(".viz-flow").innerHTML = `<b>w · shape (2,)<br>[${w.join(", ")}]</b> → <b>Square<br>[${squares.join(", ")}]</b> → <b>Sum · loss<br>${squares[0]+squares[1]}</b>`;
    host.querySelector("output").textContent = `∂loss/∂w = 2w = [${w.map(x => x*2).join(", ")}]\nTotal after ${passes} backward pass${passes === 1 ? "" : "es"} → [${w.map(x => x*2*passes).join(", ")}]`;
    copy.onclick = () => insert(`import torch\nw = torch.tensor([${w.map(x => x.toFixed(1)).join(", ")}], requires_grad=True)\nloss = (w * w).sum()\nloss.backward()\nloss\nw.grad`);
  }
  back.onclick = () => { passes++; draw(); };
  zero.onclick = host.oninput = () => { passes = 0; draw(); };
  draw();
}

export function mountVisuals(panel, title, insert, predict) {
  const modes = ["Layout", "Playground", "Broadcast", "Gradients"];
  let mode = /grad|backprop/i.test(title) ? 3 : /broadcast/i.test(title) ? 2 : 0;
  let arrays = [];
  const previous = {}, settings = {};
  const host = panel.lastElementChild;
  host.innerHTML = `<div class="viz-controls">${modes.map(name => `<button type="button">${name}</button>`).join("")}</div>
    <div class="viz-tensors"></div><section></section>`;
  const buttons = host.querySelectorAll("button");
  function draw() {
    buttons.forEach((button, i) => button.setAttribute("aria-pressed", mode === i));
    const section = document.createElement("section");
    host.lastElementChild.replaceWith(section);
    if (!mode) layout(section, arrays, previous);
    else if (mode === 1) playground(section, insert, predict, settings);
    else if (mode === 2) broadcast(section, insert);
    else gradients(section, insert);
  }
  buttons.forEach((button, i) => button.onclick = () => { mode = i; draw(); });
  panel.ontoggle = () => {
    if (panel.open) panel.scrollIntoView({block:"nearest"});
  };
  function update({items = []} = {}) {
    arrays = items.filter(a => a.values);
    const tensors = items.filter(t => t.torch);
    host.children[1].textContent = tensors.slice(0,3).map(t => `${t.name} · ${t.dtype} ${tuple(t.shape)}`).join("  /  ");
    panel.querySelector("summary").textContent = "Visualize arrays & gradients · Playground";
    if (!mode || !host.lastElementChild.children.length) draw();
  }
  update();
  function showArray(name) {
    previous.array = name;
    mode = 0;
    draw();
    panel.open = true;
    panel.scrollIntoView({block:"nearest"});
  }
  return {update, showArray};
}
