"use strict";

// Used by both the exercise drawer and examples/tensor-refresher.html.
// A classic script keeps the local example usable directly from file://.
const sheetStyles = new URL("tensor-refresher.css", document.currentScript?.src || location.origin + "/static/");

// Each example is independent. A null PyTorch cell uses the same expression as NumPy.
const topics = [
  ["Essentials", "Read shapes from the right. Dimensions match when they’re equal or one is 1. A column (2, 1) plus a vector (2,) makes a (2, 2) grid.", [
    ["Inspect shape","x.shape",null,"(2, 3) · rows × columns","dimensions size"],
    ["Reshape","x.reshape(3, -1)",null,"(3, 2) · infer one size","view flatten"],
    ["Take a column","x[:, 0]",null,"(2,) · [1, 4]","slice indexing vector"],
    ["Keep it 2D","x[:, :1]",null,"(2, 1) · [[1], [4]]","slice indexing column"],
    ["Mean per row","x.mean(axis=1, keepdims=True)","x.mean(dim=1, keepdim=True)","(2, 1) · [[2], [5]]","reduce average row mean broadcast"],
    ["Sum per column","x.sum(axis=0)","x.sum(dim=0)","(3,) · [5, 7, 9]","reduce column sum"],
    ["Scale each row","x * x[:, :1]",null,"(2, 3) · last row [16, 20, 24]","broadcast elementwise multiply"],
    ["Row dot products","x @ x.T",null,"(2, 2) · [[14, 32], [32, 77]]","matmul matrix multiply transpose pairwise distances"]
  ]],
  ["Create & reshape", "Reshape preserves the element count. Use transpose to move axes. A basic slice shares storage, so copy it before independent edits.", [
    ["Convert a list","np.asarray([1., 2.])","torch.as_tensor([1., 2.])","(2,) · [1, 2]","array tensor create"],
    ["Make indices","np.arange(3)","torch.arange(3)","[0, 1, 2] · stop excluded","range"],
    ["Fill with zeros","np.zeros_like(x)","torch.zeros_like(x)","Same shape and dtype as x","allocate"],
    ["Cast to float32","x.astype(np.float32)","x.to(torch.float32)","(2, 3) · 32 bits per value","dtype float cast precision"],
    ["Count elements","x.size","x.numel()","6","shape"],
    ["Inspect strides","x.strides","x.stride()","With setup below, (24, 8) bytes vs (3, 1) elements","layout memory view contiguous"],
    ["Swap last axes","x.swapaxes(-1, -2)","x.transpose(-1, -2)","(3, 2) · first row [1, 4]","transpose attention"],
    ["Flatten","x.ravel()","x.flatten()","(6,) · [1, 2, 3, 4, 5, 6]","reshape"],
    ["Add an axis","x[:, None, :]","x[:, None, :]\n# or\nx.unsqueeze(1)","(2, 1, 3) · both forms insert axis 1","broadcast expand_dims newaxis"],
    ["Remove one axis","x[:, :1].squeeze(axis=1)","x[:, :1].squeeze(dim=1)","(2,) · preserves batch axis","singleton"],
    ["Join existing axis","np.concatenate([x, x], axis=0)","torch.cat([x, x], dim=0)","(4, 3)","concat combine"],
    ["Stack on new axis","np.stack([x, x], axis=0)","torch.stack([x, x], dim=0)","(2, 2, 3)","combine"],
    ["Copy data","x.copy()","x.clone()","Independent storage","view alias"],
    ["Two-point moving average",
      "from numpy.lib.stride_tricks import sliding_window_view\nw = sliding_window_view(x, 2, axis=1)\nw.mean(axis=-1)",
      "w = x.unfold(1, 2, 1)\nw.mean(dim=-1)",
      "Average neighboring pairs along each row.\n[[1.5, 2.5], [4.5, 5.5]]",
      "sliding window stride rolling mean overlap"]
  ]],
  ["Reduce & broadcast", "For a matrix, axis or dim 0 collapses rows and 1 collapses columns. Keeping the reduced axis lets the result line up with the original input.", [
    ["Broadcast shapes","x[:, :1] + x[0]",null,"(2, 1) + (3,) → (2, 3)\n[[2, 3, 4], [5, 6, 7]]","shape alignment expand singleton"],
    ["Average all entries","x.mean()",null,"Scalar · 3.5","reduce"],
    ["Sum per row","x.sum(axis=-1)","x.sum(dim=-1)","(2,) · [6, 15]","row sum reduce"],
    ["Mean per column","x.mean(axis=0)","x.mean(dim=0)","(3,) · [2.5, 3.5, 4.5]","column mean average"],
    ["Sum over two axes","x.sum(axis=(0, 1))","x.sum(dim=(0, 1))",
      "Scalar · 21. Both axes disappear because x is 2D.",
      "multiple axes multiple axis multi-axis tuple dimensions reduce"],
    ["Mean per feature across two batches",
      "a = np.stack([x, x + 6])\na.mean(axis=(0, 1))",
      "a = torch.stack([x, x + 6])\na.mean(dim=(0, 1))",
      "(2, 2, 3) → (3,)\n[5.5, 6.5, 7.5]\nAverage over batches and rows. The first feature averages 1, 4, 7, 10.",
      "multiple axes multiple axis multi-axis tuple dimensions reduce features channels"],
    ["Keep both axes for broadcasting",
      "a = np.stack([x, x + 6])\na.mean(axis=(0, 1), keepdims=True)",
      "a = torch.stack([x, x + 6])\na.mean(dim=(0, 1), keepdim=True)",
      "(2, 2, 3) → (1, 1, 3)\n[[[5.5, 6.5, 7.5]]]\nEach reduced axis now has length 1.",
      "multiple axes multiple axis multi-axis tuple dimensions reduce features channels"],
    ["Center each row","x - x.mean(1, keepdims=True)","x - x.mean(1, keepdim=True)","(2, 3) · both rows [−1, 0, 1]","normalize row mean average"],
    ["Add a row to all rows","x + x[0]",null,"(2, 3) · last row [5, 7, 9]","elementwise"],
    ["Pair all rows","x[:, None, :] - x[None, :, :]",null,"(2, 2, 3) · one vector per pair","pairwise distances"],
    ["Max per row","x.max(axis=1)","x.amax(dim=1)","[3, 6] · values","maximum reduce"],
    ["Index of row max","x.argmax(axis=1)","x.argmax(dim=1)","[2, 2] · zero-based","maximum prediction"],
    ["Population variance","x.var(axis=1)","x.var(dim=1, correction=0)","[⅔, ⅔] · divide by 3","std standard deviation ddof"]
  ]],
  ["Select & rank", "For repeated destinations, accumulate explicitly. For tied scores, a stable descending sort preserves the original order.", [
    ["Filter by mask","x[x > 3]",null,"(3,) · [4, 5, 6]","boolean indexing"],
    ["Replace by mask","np.where(x > 3, x, 0)","torch.where(x > 3, x, 0)","(2, 3) · first row zeroed","boolean condition masking"],
    ["Pick one per row","x[np.arange(2), [2, 0]]","x[torch.arange(2), [2, 0]]","(2,) · [3, 4]","indexing gather labels targets"],
    ["Gather by column","i = np.array([[2], [0]])\nnp.take_along_axis(x, i, axis=1)","i = torch.tensor([[2], [0]])\nx.gather(1, i)","(2, 1) · follows index shape","indexing labels"],
    ["Top two indices","np.argsort(-x, axis=1, kind='stable')[:, :2]","x.argsort(dim=1, descending=True, stable=True)[:, :2]","(2, 2) · both rows [2, 1]","topk top-k rank sort"],
    ["Count each ID","np.bincount([1, 0, 1])","torch.bincount(torch.tensor([1, 0, 1]))","[1, 2] · counts of 0 and 1","histogram frequency"],
    ["Add repeated rows","y = np.zeros_like(x)\nnp.add.at(y, [0, 0], x)\ny","y = torch.zeros_like(x)\ny.index_add_(0, torch.tensor([0, 0]), x)","(2, 3) · first row [5, 7, 9]","scatter segment sum accumulate indexing"]
  ]],
  ["Math & numerics", "For finite logits, subtract the row maximum before exponentiating. This keeps the largest exponential at 1. Handle fully masked rows separately.", [
    ["Read einsum labels","np.einsum('ij->j', x)","torch.einsum('ij->j', x)","(3,) · [5, 7, 9]\nKeep j, sum over i.","contraction labels notation"],
    ["Square each value","x ** 2",null,"(2, 3) · first row [1, 4, 9]","elementwise multiply"],
    ["Square root","np.sqrt(x)","torch.sqrt(x)","(2, 3) · first value 1","sqrt"],
    ["Row lengths","np.linalg.norm(x, axis=1)","torch.linalg.vector_norm(x, dim=1)","[√14, √77]","euclidean distance l2"],
    ["Dot within rows","np.einsum('ij,ij->i', x, x)","torch.einsum('ij,ij->i', x, x)","[14, 77] · sum over j","contraction dot product"],
    ["Clamp values","np.clip(x, 2, 5)","x.clamp(2, 5)","(2, 3) · range [2, 5]","min max relu"],
    ["Row probabilities","e = np.exp(x - x.max(1, keepdims=True))\ne / e.sum(1, keepdims=True)","x.softmax(dim=1)","Each row ≈ [0.09, 0.24, 0.67]","softmax normalize attention"],
    ["Log of summed exp","np.logaddexp.reduce(x, axis=1)","torch.logsumexp(x, dim=1)","≈ [3.408, 6.408]","logsumexp stable"],
    ["Log probabilities","x - np.logaddexp.reduce(x, axis=1, keepdims=True)","x.log_softmax(dim=1)","Each row ≈ [−2.41, −1.41, −0.41]","log_softmax cross entropy"],
    ["Check all values","np.isfinite(x).all()","torch.isfinite(x).all()","True · no NaN or infinity","debug"],
    ["Compare with tolerance","np.allclose(x, x + 1e-6)","torch.allclose(x, x + 1e-6)","True","testing approximate equality"]
  ]],
  ["Idioms", "Start with the output shape. Give each group its own bins, keep the axes you need, and check what happens when two inputs share an output cell.", [
    ["Count IDs per row",
      "a = np.array([[2, 0, 2], [1, 1, 0]])\nk = 4\ni = a + np.arange(len(a))[:, None] * k\nnp.bincount(i.ravel(), minlength=len(a)*k).reshape(len(a), k)",
      "a = torch.tensor([[2, 0, 2], [1, 1, 0]])\nk = 4\nout = a.new_zeros((len(a), k))\nout.scatter_add_(1, a, torch.ones_like(a))",
      "[[1, 0, 2, 0], [1, 2, 0, 0]]\nRequire 0 ≤ ID < k before adding offsets.",
      "offset trick flatten with offsets batched counting histogram bincount frequency"],
    ["Compress sparse IDs",
      "ids = np.array([90, 8, 90])\nkeys, i = np.unique(ids, return_inverse=True)\ni",
      "ids = torch.tensor([90, 8, 90])\nkeys, i = torch.unique(ids, sorted=True, return_inverse=True)\ni",
      "[1, 0, 1] · keys[i] reconstructs the IDs", "coordinate compression groupby segment"],
    ["Invert a permutation",
      "p = np.array([2, 0, 1])\nr = np.empty_like(p)\nr[p] = np.arange(len(p))\nr",
      "p = torch.tensor([2, 0, 1])\nr = torch.empty_like(p)\nr[p] = torch.arange(len(p), device=p.device)\nr",
      "[1, 2, 0] · r[p] is [0, 1, 2]", "argsort rank inverse scatter"],
    ["Assign bins",
      "np.searchsorted([10, 20], [5, 10, 20], side='right')",
      "torch.bucketize(torch.tensor([5, 10, 20]), torch.tensor([10, 20]), right=True)",
      "[0, 1, 2] · equality goes to the higher bin", "bucketize thresholds boundaries"],
    ["Sum adjacent pairs",
      "p = np.r_[0., x[0].cumsum()]\np[2:] - p[:-2]",
      "p = torch.cat([x.new_zeros(1), x[0].cumsum(0)])\np[2:] - p[:-2]",
      "[3, 5] · two prefix reads per interval", "prefix sum rolling range scan"],
    ["Expand lengths to row IDs",
      "np.repeat(np.arange(3), [2, 0, 3])",
      "torch.arange(3).repeat_interleave(torch.tensor([2, 0, 3]))",
      "[0, 0, 2, 2, 2] · the empty row has no entries", "ragged packed batches segments"],
    ["Pairwise squared distances",
      "((x[:, None] - x[None, :]) ** 2).sum(-1)",
      "torch.cdist(x, x).square()",
      "≈ [[0, 27], [27, 0]] · reduce features", "all pairs euclidean distance"],
    ["Average valid entries",
      "m = x > 3\ns = np.where(m, x, 0).sum(1)\ns / np.maximum(m.sum(1), 1)",
      "m = x > 3\ns = x.masked_fill(~m, 0).sum(1)\ns / m.sum(1).clamp_min(1)",
      "[0, 5] · return zero for an empty row", "masked mean padding"],
    ["Differentiate per row",
      "2 * x",
      "def loss(row):\n    return row.square().sum()\ntorch.func.vmap(torch.func.grad(loss))(x)",
      "[[2, 4, 6], [8, 10, 12]] · analytic derivative in NumPy", "per example gradients autograd batch"]
  ]],
  ["Gradients", "For a typical training step, clear old gradients, compute the loss, call backward(), then update the weights. For inference, combine model.eval() with torch.no_grad().", [
    ["Differentiate a sum of squares","2 * x","w = x.clone().requires_grad_()\n(w ** 2).sum().backward()\nw.grad","Gradient 2x · NumPy uses the formula","autograd derivative backward"],
    ["Stop tracking a value","", "w = x.clone().requires_grad_()\nw.detach()","Shares storage with w","autograd detach graph"],
    ["Read a scalar","x.mean().item()",null,"Python float · 3.5","loss log"],
    ["Train a linear layer","", "model = torch.nn.Linear(3, 1)\nopt = torch.optim.SGD(model.parameters(), lr=0.01)\nopt.zero_grad()\nloss = model(x).square().mean()\nloss.backward()\nopt.step()","One update toward zero predictions. Reuse model and opt for later steps.","training optimizer accumulation gradients autograd"],
    ["Evaluate a model","", "model = torch.nn.Linear(3, 1)\nmodel.eval()\nwith torch.no_grad():\n    y = model(x)","y has shape (2, 1). eval() changes dropout and batch norm behavior.","evaluation inference autograd"],
    ["Convert to NumPy","", "x.detach().cpu().numpy()","CPU array · may share storage","device convert autograd"]
  ]]
];
// Two consecutive patches from the same 4 × 5 input used in the NumPy lab.
function windowPreview(lab) {
  const matrix = start => {
    const cells = Array.from({length:20}, (_,i) => {
      const inside = i < 10 && i%5 >= start && i%5 < start+2;
      return inside ? `<b>${i+1}</b>` : `<span>${i+1}</span>`;
    });
    return `<figure><figcaption>out[0, ${start}]</figcaption><div>${cells.join("")}</div></figure>`;
  };
  return `<section class="window-preview" aria-label="Sliding windows" hidden>
    <div>
      <h2>Slide a 2 × 2 window one column right</h2>
      <div class="window-pair">${matrix(0)}<span aria-hidden="true">→</span>${matrix(1)}</div>
    </div>
    <div>
      <strong>NumPy</strong><code>sliding_window_view(x, (2, 2))</code>
      <strong>PyTorch</strong><code>x.unfold(0, 2, 1).unfold(1, 2, 1)</code>
      <p><code>(4, 5) → (<b>3, 4</b>, 2, 2)</code>At step 1, count starts with <b>length − window size + 1</b>. Each of the 3 × 4 positions holds a 2 × 2 patch.</p>
      <a href="${lab}" target="_blank" rel="noopener">Explore in the NumPy lab ↗</a>
    </div>
  </section>`;
}

customElements.define("tensor-refresher", class extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    const root = this.attachShadow({mode:"open"});
    const dialog = this.closest("dialog");
    root.innerHTML = `<link rel="stylesheet" href="${sheetStyles}">
<main>
  <header>
    <div><small>GymHub / Quick refresher</small><h1>NumPy &amp; PyTorch</h1></div>
    <button type="button" aria-label="Close quick refresher" hidden>Close ×</button>
    <input type="search" aria-label="Search all topics" placeholder="Search all topics, e.g. gather, row mean" autocomplete="off" spellcheck="false">
  </header>
  <nav aria-label="Topics"></nav>
  ${windowPreview(dialog ? quickRefresher.href("#/plans/numpy/sliding-windows") : "numpy-windows.html")}
  <div class="course-notes"></div>
  <div class="reference">
  <div class="tools">
    <span>Start each row with <code>x = [[1., 2., 3.], [4., 5., 6.]]</code> as a float array or tensor.</span>
    <label><input type="checkbox"> Hide results</label>
  </div>
  <table aria-label="Operations compared">
    <thead><tr><th>Goal</th><th>NumPy</th><th>PyTorch</th><th>Result</th></tr></thead>
    <tbody></tbody>
  </table>
  <p role="status"></p>
  <p><strong>Setup</strong> &nbsp; <code>import numpy as np</code> &nbsp; · &nbsp; <code>import torch</code><br>
  Use <code>x = np.arange(1., 7.).reshape(2, 3)</code> or <code>x = torch.arange(1., 7.).reshape(2, 3)</code>.</p>
  </div>
</main>`;
    if (dialog) {
      const close = root.querySelector("header button");
      close.hidden = false;
      close.onclick = () => dialog.close();
      if (this.backToCourse) {
        const back = document.createElement("button");
        back.type = "button";
        back.textContent = "← " + this.courseTitle;
        back.onclick = this.backToCourse;
        close.before(back);
      }
      root.addEventListener("keydown", event => {
        event.stopPropagation();
        if (event.key === "Escape") {
          event.preventDefault();
          dialog.close();
        }
      });
    }
    const nav = root.querySelector("nav"), body = root.querySelector("tbody");
    const search = root.querySelector("input[type=search]"), hide = root.querySelector("input[type=checkbox]");
    const preview = root.querySelector(".window-preview");
    const windows = topics.length;
    const cards = this.library?.sections.flatMap(section =>
      Object.entries(section.cards).map(([id,card]) => ({...card, id, group:section.title}))) || [];
    const topic = this.library?.assignment(this.slug).topic;
    const exercise = cards.find(card => card.id === topic);
    const rows = exercise ? topics.flatMap(([, , rows]) => rows.filter(row => row[0] === exercise.goal)) : [];
    const focused = exercise && ["This exercise", "", rows];
    const notes = root.querySelector(".course-notes");
    function note(card, collapsed) {
      const box = document.createElement(collapsed ? "details" : "section");
      box.className = "exercise-note";
      const heading = collapsed ? "summary" : "h2";
      for (const [tag, value] of [[heading, card.title], ["p", card.rule], ["pre", card.trace], ["p", card.pitfall]]) {
        box.appendChild(document.createElement(tag)).textContent = value;
      }
      const lesson = box.appendChild(document.createElement("a"));
      lesson.href = quickRefresher.href("#/gym/pytorch-numpy/" + card.lesson);
      lesson.target = "_blank";
      lesson.rel = "noopener";
      lesson.textContent = card.group + " lesson ↗";
      return box;
    }
    let active = focused ? -1 : !dialog && location.hash === "#sliding-windows" ? windows : 0;
    const render = () => {
      if (dialog) dialog.scrollTop = 0;
      const query = search.value.trim().toLowerCase();
      [...nav.children].forEach(button => button.setAttribute("aria-pressed", !query && Number(button.dataset.index) === active));
      const selected = active === -1 ? focused : topics[active];
      const showWindows = query ? ["window", "windows", "sliding", "sliding window", "sliding windows",
        "sliding_window_view", "np.lib.stride_tricks.sliding_window_view", "unfold", "x.unfold", "blur"].includes(query)
        : active === windows;
      preview.hidden = !showWindows;
      const reference = root.querySelector(".reference");
      reference.hidden = showWindows;
      notes.replaceChildren();
      body.replaceChildren();
      if (showWindows) return;
      for (const [topic, , rows] of query ? topics : [selected]) {
        for (const [goal, np, torch, result, tags] of rows) {
          const keywords = [topic,goal,np,torch,tags].join(" ").toLowerCase();
          if (query && !query.split(/\s+/).every(word => keywords.includes(word) || keywords.replaceAll(" ", "").includes(word))) continue;
          const row = body.insertRow();
          row.insertCell().textContent = goal;
          for (const [name, code] of [["NumPy", np], ["PyTorch", torch ?? np]]) {
            const cell = row.insertCell();
            cell.dataset.label = name;
            if (code) cell.appendChild(document.createElement("code")).textContent = code;
            else cell.textContent = "—";
          }
          const out = row.insertCell();
          out.dataset.label = "Result";
          if (!hide.checked) out.textContent = result;
          else {
            const show = out.appendChild(document.createElement("button"));
            show.textContent = "Reveal";
            show.setAttribute("aria-label", "Reveal result for " + goal);
            show.onclick = () => {out.textContent = result; out.tabIndex = -1; out.focus({preventScroll:true})};
          }
        }
      }
      if (!query && active === -1) {
        notes.append(note(exercise, false));
        reference.hidden = !rows.length;
      } else if (query) {
        const words = query.split(/\s+/);
        for (const card of cards) {
          const text = [card.title, card.group, card.rule, card.trace, card.aliases].join(" ").toLowerCase().replaceAll("_"," ");
          if (words.every(word => text.includes(word))) notes.append(note(card, true));
        }
        reference.hidden = !body.rows.length && notes.childElementCount > 0;
      }
      root.querySelector("[role=status]").textContent = !query ? selected[1] :
        body.rows.length ? body.rows.length + (body.rows.length === 1 ? " match" : " matches") + " across all topics." :
        "No matches. Try “shape”, “mask” or “gradient”, or choose a topic above.";
    };
    const titles = [...topics.map(([title]) => title), "Sliding windows"];
    if (focused) titles.unshift(focused[0]);
    titles.forEach((title,index) => {
      const i = focused ? index - 1 : index;
      const button = nav.appendChild(document.createElement("button"));
      button.dataset.index = i;
      button.textContent = title;
      if (i === windows) button.className = "window-tab";
      button.onclick = () => {active = i; search.value = ""; render()};
    });
    search.oninput = hide.onchange = render;
    render();
  }
});
