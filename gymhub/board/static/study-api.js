// Compact call patterns and small, deterministic examples for the browser
// runtime. The search field is never interpolated into executable code.
const topics = [
  ["np.reshape", "a, shape, order='C'", "Read the elements in order and group them into a new shape.",
    "Only one dimension can be inferred with -1. The element count must stay the same.",
    "x = np.arange(6)\ny = np.reshape(x, (2, -1))\ny", "(6,) → (2, 3)", "reshape"],
  ["np.ndarray.strides", null, "Read the byte offset for one step along each axis.",
    "Transposing and slicing can change strides while sharing the same memory.",
    "a = np.arange(12, dtype=np.float32).reshape(3, 4)\na.strides\na.T.strides\na[:, 1].strides\na[::2].strides",
    "(16, 4) → transpose (4, 16) → step by two rows of the original (32, 4)"],
  ["np.transpose", "a, axes=None", "Reorder axes. In 2D each row becomes a column.",
    "Changing the shape with reshape alone does not transpose the data.",
    "x = np.arange(6).reshape(2, 3)\ny = np.transpose(x)\ny", "(2, 3) → (3, 2)", "transpose"],
  ["np.einsum", "subscripts, *operands", "Here ij,jk->ik multiplies a row by a column and sums over j.",
    "The two j axes must have compatible sizes. Include the output labels to specify their order.",
    "x = np.array([[1, 2], [3, 4]])\ny = np.array([[5, 6], [7, 8]])\nnp.einsum('ij,jk->ik', x, y)", "(2, 2) × (2, 2) → (2, 2)", "product"],
  ["np.arange", "start, stop, step=1, dtype=None", "Create evenly spaced numbers up to the exclusive stop.",
    "With one argument it means stop. For a fixed count of fractional values, try linspace.",
    "x = np.arange(1, 9, 2)\nx", "1 → 3 → 5 → 7"],
  ["np.zeros", "shape, dtype=float, order='C'", "Allocate a new array filled with zeros.",
    "Pass a tuple as the shape. The second argument specifies dtype.",
    "x = np.zeros((5, 7), dtype=np.float64)\nx.strides\nx.T.strides", "(5, 7) → (7, 5)"],
  ["np.broadcast_to", "array, shape", "Repeat a length-one dimension by sharing the same values.",
    "The returned view is read-only. Copy it before editing.",
    "x = np.array([1, 2, 3])\ny = np.broadcast_to(x, (2, 3))\ny\ny.strides", "(3,) → (2, 3)"],
  ["np.stack", "arrays, axis=0", "Insert a new axis to group matching shapes.",
    "Every input needs the same shape. Use concatenate to extend an existing axis.",
    "x = np.arange(3)\nnp.stack([x, x+3], axis=0)", "2 × (3,) → (2, 3)"],
  ["np.concatenate", "arrays, axis=0", "Join arrays along one existing axis.",
    "The other axes must match. A vector has no axis 1.",
    "x = np.arange(3)\nnp.concatenate([x, x+3])", "2 × (3,) → (6,)"],
  ["np.sum", "a, axis=None, dtype=None, keepdims=False", "Reduce the specified axis to a sum.",
    "axis=0 adds down rows. To keep one total per row, use axis=1.",
    "x = np.arange(6).reshape(2, 3)\nnp.sum(x, axis=1, keepdims=True)", "(2, 3) → (2, 1)"],
  ["np.where", "condition, x, y", "Pick from x where the mask is true and from y elsewhere.",
    "Both choices are evaluated before the call, so a division by zero can still warn.",
    "x = np.arange(4)\nnp.where(x % 2 == 0, x, -1)", "[0, 1, 2, 3] → [0, -1, 2, -1]"],
  ["np.shares_memory", "a, b", "Check whether arrays overlap in memory.",
    "Equal values do not imply shared memory. Compare a view with a copy.",
    "x = np.arange(6).reshape(2, 3)\nnp.shares_memory(x, x.T)\nnp.shares_memory(x, x.copy())", "view → True · copy → False"],
  ["torch.gather", "input, dim, index", "For dim=1, each index selects a column in the same row. The output follows the index shape.",
    "Use integer indices of the same rank as input. Indices must fit the selected dimension.",
    "x = torch.tensor([[10., 11., 12.], [20., 21., 22.]])\nidx = torch.tensor([[2, 0], [1, 1]], dtype=torch.long)\ntorch.gather(x, 1, idx)", "(2, 3) → (2, 2)", "gather"],
  ["torch.reshape", "input, shape", "Group the same number of elements into a different shape.",
    "Do not rely on storage sharing. The browser preview materializes reshapes.",
    "x = torch.arange(6)\ntorch.reshape(x, (2, 3))", "(6,) → (2, 3)", "reshape"],
  ["torch.transpose", "input, dim0, dim1", "Swap two axes. The browser preview produces a packed copy.",
    "Native dense PyTorch typically returns a view. Check the inspector for browser behavior.",
    "x = torch.arange(6).reshape(2, 3)\ntorch.transpose(x, 0, 1)", "(2, 3) → (3, 2)", "transpose"],
  ["torch.einsum", "equation, *operands", "Use matching labels to contract dimensions. Here j is summed out.",
    "The browser preview implements a subset of equations. Start with matrix multiplication.",
    "x = torch.tensor([[1., 2.], [3., 4.]])\ny = torch.tensor([[5., 6.], [7., 8.]])\ntorch.einsum('ij,jk->ik', x, y)", "(2, 2) × (2, 2) → (2, 2)", "product"],
  ["torch.softmax", "input, dim", "Turn scores into probabilities that sum to one along dim.",
    "For batch by class scores, normalize across classes, usually dim=1.",
    "x = torch.tensor([[0., 0.], [1., 2.]])\ntorch.softmax(x, 1)", "(2, 2) → two probability rows"],
  ["torch.tensor", "data, dtype=None, requires_grad=False", "Make a tensor from data. Enable gradient tracking to differentiate a loss.",
    "Use floating-point values for gradients. Backward accumulates gradients.",
    "w = torch.tensor([1., 2.], requires_grad=True)\nloss = (w * w).sum()\nloss.backward()\nw.grad", "w → sum(w²) → grad = 2w"],
  ["range", "start, stop, step=1", "Iterate over integers up to the exclusive stop.",
    "A descending range needs a negative step.", "list(range(5, 0, -2))", "5 → 3 → 1"],
  ["enumerate", "iterable, start=0", "Pair each item with its position.",
    "Changing start changes the labels, without skipping items.", "list(enumerate(['a', 'b'], start=1))", "a, b → (1, a), (2, b)"],
  ["zip", "*iterables, strict=False", "Pair items at the same position.",
    "By default zip stops at the shortest input.", "list(zip([1, 2, 3], ['a', 'b']))", "3 items + 2 items → 2 pairs"],
];

function diagram(el, type) {
  const product = type === "product", gather = type === "gather";
  const x = product ? [[1,2],[3,4]] : gather ? [[10,11,12],[20,21,22]] : type === "reshape" ? [[0,1,2,3,4,5]] : [[0,1,2],[3,4,5]];
  const y = product ? [[5,6],[7,8]] : [[2,0],[1,1]];
  const out = product ? [[19,22],[43,50]] : gather ? [[12,10],[21,21]] :
    type === "reshape" ? [[0,1,2],[3,4,5]] : [[0,3],[1,4],[2,5]];
  function grid(name, rows, active) {
    return `<div class="viz-grid"><b>${name}</b><table><tbody>${rows.map((row,i) =>
      `<tr>${row.map((v,j) => `<td>${active ? `<button type="button" data-i="${i}" data-j="${j}">${v}</button>` :
        `<span>${v}</span>`}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  }
  el.innerHTML = `<div class="viz-pair">${grid("x",x)}${product || gather ? grid(product ? "y" : "idx",y) : ""}
    ${grid("Result",out,true)}</div><output></output>`;
  const tables = el.querySelectorAll("table");
  function pick(button) {
    const i = +button.dataset.i, j = +button.dataset.j;
    el.querySelectorAll(".is-hot").forEach(e => e.classList.remove("is-hot"));
    button.classList.add("is-hot");
    const mark = (k,r,c) => tables[k].rows[r].cells[c].firstChild.classList.add("is-hot");
    let math;
    if (product) {
      math = x[i].map((v,k) => { mark(0,i,k); mark(1,k,j); return v + " × " + y[k][j]; }).join(" + ");
    } else if (gather) {
      mark(0,i,y[i][j]); mark(1,i,j);
      math = `x[${i}, idx[${i}, ${j}]] = x[${i}, ${y[i][j]}]`;
    } else if (type === "reshape") {
      mark(0,0,out[i][j]); math = `x[${out[i][j]}]`;
    } else {
      mark(0,j,i); math = `x[${j}, ${i}]`;
    }
    el.querySelector("output").textContent = `[${i}, ${j}] → ${math} = ${out[i][j]}`;
  }
  for (const button of el.querySelectorAll("button")) button.onfocus = button.onclick = button.onpointerenter = () => pick(button);
  pick(el.querySelector("button"));
}

export function mountExplorer(panel, {runExample, insert, predict, lookup}) {
  const host = panel.lastElementChild;
  host.innerHTML = `<input type="search" aria-label="Find a Python API" placeholder="np.reshape, torch.gather, np.einsum…" autocomplete="off" spellcheck="false">
    <div class="viz-controls"></div><section></section>`;
  const search = host.querySelector("input"), choices = host.children[1], card = host.lastElementChild;
  let request = 0;
  function show(topic) {
    const [name, args, explanation, warning, example, flow, diagramType] = topic;
    const code = (name.startsWith("torch.") ? "import torch\n" : "") + example;
    const signature = args === null ? name : name + "(" + args + ")";
    card.innerHTML = `<code>${esc(signature)}</code><p>${esc(explanation)}</p>
      <div class="api-flow">${esc(flow)}</div><div class="api-diagram"></div>
      <p><b>Watch for</b> · ${esc(warning)}</p><pre>${esc(code)}</pre>
      <div class="viz-controls"><button type="button" class="primary">Run example</button>
      <button type="button">Copy to scratchpad</button><button type="button">Predict</button></div>`;
    if (diagramType) diagram(card.querySelector(".api-diagram"), diagramType);
    const [run,copy,guess] = card.lastElementChild.children;
    run.onclick = () => runExample(code);
    copy.onclick = () => insert(code);
    guess.onclick = () => predict(code);
    for (const b of choices.children) b.setAttribute("aria-pressed",b.textContent === name);
  }
  function filter() {
    const id = ++request;
    const query = search.value.trim().replace(/^numpy\./,"np.").replace(/\(\)$/,"");
    const matches = topics.filter(([name]) => name.includes(query.toLowerCase()));
    choices.replaceChildren();
    for (const topic of matches) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = topic[0];
      button.onclick = () => show(topic);
      choices.append(button);
    }
    if (matches.length) return show(matches.find(([name]) => name === query) || matches[0]);
    card.textContent = "Search by name. For other public functions, enter a full name like np.linalg.norm.";
    if (!/^[a-zA-Z]\w*(?:\.[a-zA-Z]\w*){0,3}$/.test(query)) return;
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Look up in Python";
    choices.append(button);
    button.onclick = async () => {
      button.disabled = true;
      card.textContent = "Reading documentation from the browser runtime…";
      try {
        const doc = await lookup(query);
        if (id === request) {
          card.innerHTML = "<pre></pre>";
          card.firstChild.textContent = doc;
        }
      } catch (error) {
        if (id === request) card.textContent = error.message;
      } finally { button.disabled = false; }
    };
  }
  search.oninput = filter;
  search.onkeydown = event => {
    if (event.key === "Enter") { event.preventDefault(); choices.firstElementChild?.click(); }
  };
  panel.ontoggle = () => { if (panel.open) search.focus(); };
  filter();
}
