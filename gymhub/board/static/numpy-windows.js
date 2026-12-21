"use strict";

// The lab and its offline example use the same component.
const windowStyles = new URL("numpy-windows.css", document.currentScript?.src || location.origin + "/static/");
customElements.define("numpy-windows", class extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    const root = this.attachShadow({mode:"open"});
    root.innerHTML = `<link rel="stylesheet" href="${windowStyles}">
      <section class="windows" aria-label="Sliding windows"></section>`;
    this.stopPlayback = mountWindowDemo(root.querySelector(".windows"));
  }
  disconnectedCallback() {
    this.stopPlayback?.();
  }
});

// Show the same window in the source, its output slice and both libraries.
// Only complete windows are included. Sliding along axis 1 keeps every input row.
function mountWindowDemo(host) {
  const rows = 4, cols = 5;
  const numbers = (n, start) => Array.from({length:n}, (_, i) =>
    `<option ${i+1 === start ? "selected" : ""}>${i+1}</option>`).join("");
  host.innerHTML = `
    <div class="window-controls">
      <label>Slide over<select name="mode"><option value="both">Both axes</option><option value="row">Columns only</option></select></label>
      <label>Height<select name="height">${numbers(rows, 2)}</select></label>
      <label>Width<select name="width">${numbers(cols, 2)}</select></label>
      <label>Step<select name="step">${numbers(3, 1)}</select></label>
    </div>
    <div class="window-layout">
      <div class="window-stage">
        <div class="window-figures">
          <figure><figcaption>Input · x (${rows}, ${cols})</figcaption>
            <div class="matrix input-grid" style="--cols:${cols}"></div>
          </figure>
          <span aria-hidden="true">→</span>
          <figure><figcaption class="window-index"></figcaption><div class="patch-space">
            <div class="matrix patch-grid"></div></div>
          </figure>
        </div>
        <code class="window-slice"></code>
        <div class="window-playback">
          <button type="button" aria-label="Previous window">←</button>
          <button type="button" class="play">Play</button>
          <button type="button" aria-label="Next window">→</button>
          <input type="range" min="0" aria-label="Window position">
          <span class="window-count"></span>
        </div>
      </div>
      <div class="window-math">
        <h2>Output shape</h2>
        <div class="window-shape"></div>
        <p class="window-axes"></p>
        <code>count = 1 + (length - size) // step</code>
        <div class="window-counts"></div>
        <p>Only full windows fit. Integer division (//) rounds down.</p>
      </div>
    </div>
    <div class="window-examples">
      <div><strong>NumPy</strong><code class="window-numpy"></code></div>
      <div><strong>PyTorch</strong><code class="window-torch"></code></div>
    </div>
    <p>NumPy returns a view with step 1. Slice the starting positions to change the step. PyTorch takes the step directly in <code>unfold</code>.</p>`;
  const get = selector => host.querySelector(selector);
  const [mode, height, width, step] = host.querySelectorAll("select");
  const [prev, play, next] = host.querySelectorAll(".window-playback button");
  const slider = get("input"), input = get(".input-grid"), patch = get(".patch-grid");
  const values = Array.from({length:rows*cols}, (_,i) => i+1);
  input.innerHTML = values.map(v => `<span>${v}</span>`).join("") + '<i aria-hidden="true"></i>';
  const frame = input.lastElementChild;
  let timer, rowStep, stride, h, w, across, total;
  function pause() {
    clearInterval(timer);
    timer = null;
    play.textContent = "Play";
  }
  function select(index) {
    const i = Math.floor(index/across), j = index%across;
    const r = i*rowStep, c = j*stride;
    slider.value = index;
    get(".window-count").textContent = `${index+1} / ${total}`;
    prev.disabled = index === 0;
    next.disabled = index === total-1;
    if (next.disabled) pause();
    frame.style.top = 100*r/rows + "%";
    frame.style.left = 100*c/cols + "%";
    const selected = [];
    values.forEach((v,k) => {
      const y = Math.floor(k/cols), x = k%cols;
      const inside = y >= r && y < r+h && x >= c && x < c+w;
      input.children[k].classList.toggle("inside", inside);
      if (inside) selected.push(v);
    });
    patch.innerHTML = selected.map(v => `<span>${v}</span>`).join("");
    const label = `out[${i}, ${j}]`;
    const slice = `x[${height.disabled ? r : r+":"+(r+h)}, ${c}:${c+w}]`;
    get(".window-index").textContent = label;
    get(".window-slice").textContent = `${label} = ${slice}`;
    slider.setAttribute("aria-valuetext", `Window ${index+1} of ${total}, ${label}, values ${selected.join(", ")}`);
  }
  function configure() {
    pause();
    const both = mode.value === "both";
    height.disabled = !both;
    height.parentElement.hidden = !both;
    h = both ? +height.value : 1;
    w = +width.value;
    stride = +step.value;
    rowStep = both ? stride : 1;
    const down = 1 + Math.floor((rows-h)/rowStep);
    across = 1 + Math.floor((cols-w)/stride);
    total = down*across;
    slider.max = total-1;
    slider.disabled = play.disabled = total === 1;
    frame.style.width = 100*w/cols + "%";
    frame.style.height = 100*h/rows + "%";
    patch.style.setProperty("--cols", w);
    const size = both ? `${h}, ${w}` : String(w);
    get(".window-shape").innerHTML = `(<b>${down}, ${across}</b>, <b>${size}</b>)`;
    get(".window-axes").innerHTML = both
      ? `<b>${down} × ${across} positions</b> · <b>${h} × ${w} values per patch</b>`
      : `<b>${rows} rows × ${across} positions per row</b> · <b>${w} values per window</b>`;
    const rowCount = both ? `1 + (${rows} - ${h}) // ${stride} = ${down}` : `${rows} (unchanged)`;
    get(".window-counts").innerHTML = `Rows <code>${rowCount}</code>Columns <code>1 + (${cols} - ${w}) // ${stride} = ${across}</code>`;
    const args = both ? `(${h}, ${w})` : `${w}, axis=1`;
    const skip = stride === 1 ? "" : `[${both ? "::"+stride : ":"}, ::${stride}]`;
    get(".window-numpy").textContent = `import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
x = np.arange(1, 21).reshape(4, 5)
out = sliding_window_view(x, ${args})${skip}`;
    const first = both ? `.unfold(0, ${h}, ${stride})` : "";
    get(".window-torch").textContent = `import torch
x = torch.arange(1, 21).reshape(4, 5)
out = x${first}.unfold(1, ${w}, ${stride})`;
    select(0);
  }
  get(".window-controls").onchange = configure;
  prev.onclick = () => { pause(); select(+slider.value-1); };
  next.onclick = () => { pause(); select(+slider.value+1); };
  slider.oninput = () => { pause(); select(+slider.value); };
  play.onclick = () => {
    if (timer) return pause();
    if (next.disabled) select(0);
    play.textContent = "Pause";
    timer = setInterval(() => select(+slider.value+1), 1050);
  };
  configure();
  return pause;
}
