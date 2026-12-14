// Use only validated numbers for SVG geometry. Names and values on the
// worker message port are untrusted, like text pasted into the editor.
const sample = `import torch
w = torch.tensor([1., 2.], requires_grad=True)
for i in range(2):
    square = w * w
    loss = square.sum()
    loss.backward()
    w.grad`;

const example = [1,2].map(pass => ({pass, nodes:[
  {op:"Input", name:"w", parents:[], shape:[2], dtype:"float32", value:"[1, 2]", tracked:true,
    before:pass === 1 ? null : "[2, 4]", after:pass === 1 ? "[2, 4]" : "[4, 8]"},
  {op:"mul", name:"square", parents:[0,0], shape:[2], dtype:"float32", value:"[1, 4]", tracked:true, after:"[1, 1]"},
  {op:"sum", name:"loss", parents:[1], shape:[], dtype:"float32", value:"5", tracked:true, after:"1"},
]}));

function valid(graph) {
  return Array.isArray(graph?.nodes) && graph.nodes.length > 0 && graph.nodes.length <= 24 &&
    graph.nodes.every((x,i) => typeof x?.op === "string" && typeof x.name === "string" &&
      typeof x.dtype === "string" && typeof x.value === "string" &&
      (x.after == null || typeof x.after === "string") && (x.before == null || typeof x.before === "string") &&
      Array.isArray(x.shape) && x.shape.length <= 64 && x.shape.every(Number.isSafeInteger) &&
      Array.isArray(x.parents) && x.parents.length <= 24 &&
      x.parents.every(p => Number.isInteger(p) && p >= 0 && p < i));
}

function contribution(before, after) {
  if (!before) return after;
  function subtract(a,b) {
    if (Array.isArray(a) && Array.isArray(b) && a.length === b.length) return a.map((v,i) => subtract(v,b[i]));
    if (!Number.isFinite(a) || !Number.isFinite(b)) throw Error();
    return +(a-b).toPrecision(6);
  }
  try { return JSON.stringify(subtract(JSON.parse(after), JSON.parse(before))); }
  catch { return null; }
}

const name = (node,i) => node.name || "t" + (i+1);
const shape = dims => "(" + dims.join(", ") + (dims.length === 1 ? "," : "") + ")";

export function mountGraph(panel, insert, debug, editor, title) {
  const host = panel.lastElementChild;
  let graphs, index, selected, backward, current, count;
  const torchLesson = /\b(pytorch|torch|autograd)\b/i.test(title);
  let hasTensors = false;
  function visibility() {
    panel.hidden = graphs === example && !hasTensors && !torchLesson &&
      !/\b(import\s+torch\b|from\s+torch\b|torch\.)/.test(editor.getValue());
    if (panel.hidden) panel.open = false;
  }
  editor.onDidChangeModelContent(visibility);
  function draw() {
    const graph = graphs[index], nodes = graph.nodes;
    const real = graphs !== example;
    const layers = [], depth = [];
    nodes.forEach((node,i) => {
      const level = Math.max(-1,...node.parents.map(p => depth[p])) + 1;
      depth.push(level);
      (layers[level] ||= []).push(i);
    });
    const width = Math.max(300,...layers.map(row => row.length*154)), height = layers.length*100-26;
    const pos = nodes.map((_,i) => {
      const row = layers[depth[i]];
      return [width/2 + (row.indexOf(i)-(row.length-1)/2)*154, 37+depth[i]*100];
    });
    const paths = [];
    nodes.forEach((node,i) => node.parents.forEach((p,j) => {
      if (backward && !nodes[p].tracked) return;
      const [x,y] = pos[p], [u,v] = pos[i];
      const shift = (j-(node.parents.length-1)/2)*Math.min(24,100/node.parents.length);
      const from = [x+shift,y+32], to = [u+shift,v-32];
      const [a,b] = backward ? to : from, [c,d] = backward ? from : to;
      const hot = i === selected || p === selected;
      const mid = (b+d)/2;
      paths.push(`<path class="${hot ? "active" : ""}" d="M${a},${b} C${a},${mid} ${c},${mid} ${c},${d}" marker-end="url(#flow-arrow)"/>`);
    }));
    const picked = nodes[selected];
    const inputs = picked.parents.map(p => name(nodes[p],p)).join(", ");
    const delta = contribution(picked.before, picked.after);
    const scroll = host.querySelector(".tape-scroll");
    const left = scroll?.scrollLeft || 0, top = scroll?.scrollTop || 0;
    host.innerHTML = `<div class="viz-controls"><b>${real ? "Your tensors" : "Example · squared loss"}</b>
      <label>Pass <select aria-label="Backward pass">${graphs.map((g,i) =>
        `<option ${i === index ? "selected" : ""}>${g.pass ? "Backward " + (i+1) : "Forward only"}</option>`).join("")}</select></label></div>
      <div class="viz-controls"><button type="button" aria-pressed="${!backward}">Forward ↓</button>
      <button type="button" aria-pressed="${backward}" ${!graph.pass ? "disabled" : ""}>Gradients ↑</button>
      <button type="button" data-step="-1">Previous</button><button type="button" data-step="1">Next node</button></div>
      <div class="tape-scroll"><div class="tape" style="width:${width}px;height:${height}px">
      <svg viewBox="0 0 ${width} ${height}" aria-hidden="true"><defs><marker id="flow-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M0 0L8 4L0 8Z" fill="currentColor"/></marker></defs>${paths.join("")}</svg>
      ${nodes.map((node,i) => `<button type="button" data-node="${i}" aria-pressed="${selected === i}"
        style="left:${pos[i][0]-70}px;top:${pos[i][1]-32}px"><b>${esc(name(node,i))} · ${esc(node.op)}</b>
        <span>${esc(backward ? "grad " + (node.after ?? "None") : node.value)}</span></button>`).join("")}</div></div>
      <div class="tape-info" aria-live="polite">
        <b>${esc(name(picked,selected))} · ${esc(picked.op)}${inputs ? "("+esc(inputs)+")" : ""}</b>
        <p>${esc(picked.dtype)} ${shape(picked.shape)} · value ${esc(picked.value)}</p>
        ${!picked.tracked ? "Constant · no gradient requested" : !graph.pass ? "Run backward() on a loss to see gradient flow." :
          `<p>Gradient before ${esc(picked.before ?? "None")}<br>${delta ? "Added this pass " + esc(delta) + "<br>" : ""}Gradient after ${esc(picked.after ?? "None")}</p>`}
        ${new Set(picked.parents).size < picked.parents.length ? "<p>Repeated inputs contribute along each path. Their gradients add.</p>" : ""}
      </div>
      ${graph.clipped || count > 4 ? '<p class="muted">Showing up to 24 tensors and the first 4 backward passes.</p>' : ""}
      <p class="muted">${real ? "Browser torch preview. Select a tensor to inspect it." : "Run tracked torch code to replace this example with your own graph."}</p>
      <div class="viz-controls"><button type="button" data-example>Copy torch demo</button><button type="button" data-debug>Debug demo</button>
      <a href="#/plans/practice/autograd">Practice gradients</a></div>`;
    const pane = host.querySelector(".tape-scroll");
    pane.scrollLeft = left;
    pane.scrollTop = top;
    const chosen = pane.querySelector('[aria-pressed="true"]');
    if (chosen.offsetTop < top || chosen.offsetTop+64 > top+pane.clientHeight) pane.scrollTop = chosen.offsetTop-pane.clientHeight/2+32;
    if (chosen.offsetLeft < left || chosen.offsetLeft+140 > left+pane.clientWidth) pane.scrollLeft = chosen.offsetLeft-pane.clientWidth/2+70;
    host.querySelector("select").onchange = e => {
      index = e.target.selectedIndex;
      selected = Math.min(selected, graphs[index].nodes.length-1);
      draw();
    };
    const [fwd,grad,prev,next] = host.querySelectorAll("button");
    fwd.onclick = () => { backward = false; selected = 0; draw(); };
    grad.onclick = () => { backward = true; selected = nodes.length-1; draw(); };
    for (const button of [prev,next]) {
      const dest = selected + Number(button.dataset.step)*(backward ? -1 : 1);
      button.disabled = !nodes[dest];
      button.onclick = () => { selected = dest; draw(); };
    }
    for (const button of host.querySelectorAll("[data-node]")) button.onclick = () => {
      selected = +button.dataset.node;
      draw();
      host.querySelector(".tape [aria-pressed=true]").focus({preventScroll:true});
    };
    host.querySelector("[data-example]").onclick = () => insert(sample);
    host.querySelector("[data-debug]").onclick = () => debug(sample);
  }
  function update(preview) {
    const live = (Array.isArray(preview?.graphs) ? preview.graphs : []).slice(0,4).filter(valid);
    graphs = live.length ? live : example;
    hasTensors = Array.isArray(preview?.tensors) && preview.tensors.length > 0;
    visibility();
    count = preview?.passes || 0;
    index = live.length ? live.length-1 : 0;
    selected = 0;
    backward = false;
    current = live.length ? " · " + graphs[index].nodes.length + " tensors" : " · Example";
    panel.querySelector("summary").textContent = "PyTorch computation graph" + current;
    if (panel.open) draw();
  }
  panel.ontoggle = () => { if (panel.open) draw(); };
  update();
  return {update};
}
