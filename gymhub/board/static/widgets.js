// Interactive widgets in lessons, statements, hints and editorials. A gym writes a fenced block
//
//   ```widget
//   occupancy arch=h100 threads=256 regs=64
//   ```
//
// and the board replaces it with the widget: sliders and pickers that recompute a picture as the
// learner moves them. The widgets are part of the board (this file); a gym only names one and sets its
// starting values, so a gym never ships a script. Unknown names and values keep the block as text.
// The names are also listed in gymhub/gymmd.py (WIDGETS), which checks them when a gym is compiled.
"use strict";

const gymWidgets = (() => {
  // ---- tiny DOM helpers ----------------------------------------------------------------------------
  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs)) {
      if (value == null || value === false) continue;
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    }
    for (const child of children.flat()) if (child != null) node.append(child.nodeType ? child : String(child));
    return node;
  }
  const SVGNS = "http://www.w3.org/2000/svg";
  function svg(tag, attrs = {}, text) {
    const node = document.createElementNS(SVGNS, tag);
    for (const [key, value] of Object.entries(attrs)) if (value != null) node.setAttribute(key, value);
    if (text != null) node.textContent = text;
    return node;
  }
  const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
  const fmt = (x, digits = 3) => {
    if (!isFinite(x)) return String(x);
    if (x === 0) return "0";
    const a = Math.abs(x);
    if (a >= 1e5 || a < 1e-3) return x.toExponential(2);
    return Number(x.toPrecision(digits)).toLocaleString("en-US", { maximumFractionDigits: 6 });
  };
  const pct = (x) => `${Math.round(x * 1000) / 10}%`;

  // A labelled control. kind "range": {min, max, step, value, show(v)}; "select": {options: [[value, label]]}.
  function control(spec, onChange) {
    const id = `w${Math.random().toString(36).slice(2, 9)}`;
    let input;
    const out = el("output", { class: "w-value", for: id });
    if (spec.options) {
      input = el("select", { id }, spec.options.map(([value, label]) => el("option", { value, text: label })));
      input.value = String(spec.value);
      if (input.value !== String(spec.value)) input.value = String(spec.options[0][0]);
    } else {
      input = el("input", { id, type: "range", min: spec.min, max: spec.max, step: spec.step || 1 });
      input.value = String(clamp(Number(spec.value), spec.min, spec.max));
    }
    const read = () => (spec.options ? (typeof spec.options[0][0] === "number" ? Number(input.value) : input.value) : Number(input.value));
    const show = () => (out.textContent = spec.options ? "" : (spec.show ? spec.show(read()) : String(read())));
    input.addEventListener("input", () => { show(); onChange(); });
    show();
    const wrap = el("label", { class: "w-control", for: id }, el("span", { class: "w-label", text: spec.label }), input, out);
    return { wrap, read, input, set(v) { input.value = String(v); show(); } };
  }

  // Builds the frame every widget shares: a title, a row of controls, a picture, and a readout.
  function frame(root, title, specs, draw) {
    const controls = {};
    const update = () => {
      const values = Object.fromEntries(Object.entries(controls).map(([key, c]) => [key, c.read()]));
      picture.replaceChildren();
      readout.replaceChildren();
      draw(values, picture, readout, controls);
    };
    const row = el("div", { class: "w-controls" });
    for (const [key, spec] of Object.entries(specs)) {
      controls[key] = control(spec, update);
      row.append(controls[key].wrap);
    }
    const picture = el("div", { class: "w-picture" });
    const readout = el("div", { class: "w-readout" });
    root.append(el("div", { class: "w-title", text: title }), row, picture, readout);
    update();
    return { update, controls };
  }
  const stat = (label, value, tone) => el("div", { class: `w-stat${tone ? ` ${tone}` : ""}` }, el("span", { text: label }), el("b", { text: value }));
  const note = (text) => el("p", { class: "w-note", text });
  const codeLine = (text) => el("pre", { class: "w-code" }, el("code", { text }));
  const num = (params, key, fallback) => (params[key] != null && isFinite(Number(params[key])) ? Number(params[key]) : fallback);

  // A unit circle for the two real amplitudes used in the first lesson.
  function amplitudeCircle([a, b]) {
    const x = 80 + 54*a, y = 80 - 54*b;
    const plot = svg("svg", { viewBox: "0 0 360 160", role: "img",
      "aria-label": `Real amplitudes a = ${fmt(a)}, b = ${fmt(b)} on a unit circle. Squaring gives ${pct(a*a)} and ${pct(b*b)}.` });
    const label = (x, y, text, size = 14, fill = "#c7daef") =>
      svg("text", { x, y, fill, "font-size": size, "text-anchor": "middle" }, text);
    plot.append(svg("circle", { cx: 80, cy: 80, r: 54, stroke: "#5cafca", fill: "#0d3451" }),
      svg("path", { d: "M14 80H146M80 20V143", stroke: "#97b4cb" }),
      label(152, 84, "a"), label(80, 15, "b"),
      svg("path", { d: `M${x} 80V${y}H80`, stroke: "#c8e1ee", fill: "none", "stroke-dasharray": "3 3" }),
      svg("path", { d: `M80 80L${x} ${y}`, stroke: "white", "stroke-width": 2 }),
      svg("circle", { cx: x, cy: y, r: 11, fill: "#5df3d435" }),
      svg("circle", { cx: x, cy: y, r: 5, fill: "#5df3d4", stroke: "#ddfffa" }),
      label(217, 34, "Amplitude"), label(313, 34, "Chance"));
    [a, b].forEach((v, i) => {
      const row = 72 + 46*i;
      const value = Math.abs(v) === Math.SQRT1_2 ? (v < 0 ? "−1/√2" : "1/√2") : fmt(v);
      plot.append(label(217, row, (i ? "b = " : "a = ") + value, 16, v < 0 ? "#ffb57b" : "#72f4d8"),
        label(270, row, "→", 18), label(316, row, pct(v*v), 19, "white"));
    });
    return el("div", { class: "q-circle" }, plot);
  }

  // Resolve the inverse Fourier transform of a phase ramp into M measurement bins.
  function phaseProbabilities(turns, m) {
    return Array.from({ length: m }, (_, y) => {
      const delta = 2 * Math.PI * (turns - y / m);
      let re = 0, im = 0;
      for (let k = 0; k < m; k++) {
        re += Math.cos(k * delta);
        im += Math.sin(k * delta);
      }
      return (re * re + im * im) / (m * m);
    });
  }

  function quantumSpectrum(root, energy) {
    const specs = energy ? {
      weight: { label: "Ground-state weight", min: 0, max: 100, step: 5, value: 25, show: n => n + "%" },
      time: { label: "Evolution time", value: 1, options: [[1, "π/4"], [2, "π/2"], [4, "π"]] },
    } : {
      phase: { label: "Eigenphase (turns)", min: 0, max: 64, value: 24, show: n => n + "/64" },
      bits: { label: "Readout qubits", value: 3, options: [2, 3, 4, 5].map(n => [n, n]) },
    };
    frame(root, energy ? "Energy spectrum · Two levels" : "Phase estimation · Inverse QFT", specs,
      ({ weight, time, phase, bits }, picture, readout) => {
        const m = energy ? 8 : 2 ** bits;
        // Orthogonal energy states contribute probabilities, even when their peaks coincide.
        const components = energy ? [[-time / 8, weight / 100], [-3 * time / 8, 1 - weight / 100]]
          : [[phase / 64, 1]];
        const layers = components.map(([turns, w]) => phaseProbabilities(turns, m).map(v => w * v));
        const probs = layers[0].map((v, y) => v + (layers[1]?.[y] ?? 0));
        const peak = Math.max(...probs);
        const peaks = probs.flatMap((v, y) => Math.abs(v - peak) < 1e-10 ? [y] : []);
        const chart = svg("svg", { viewBox: "0 0 390 192", role: "img",
          "aria-label": "Probability by bin. " + probs.map((v, y) => y + " = " + pct(v)).join(", ") });
        const label = (x, y, value, anchor = "middle", fill = "#c7daef") =>
          svg("text", { x, y, fill, "font-size": 13, "text-anchor": anchor }, value);
        for (const fraction of [0, 0.5, 1]) {
          const y = 140 - fraction * 118;
          chart.append(svg("path", { d: `M48 ${y}H378`, stroke: "#52718c", "stroke-dasharray": "3 4" }),
            label(41, y + 4, pct(fraction), "end"));
        }
        const step = 330 / m, width = Math.min(38, step * 0.73);
        // Coincident levels are indistinguishable in the observed histogram.
        const aliased = energy && time === 4;
        const visible = aliased ? [probs] : layers;
        probs.forEach((v, bin) => {
          const x = 48 + (bin + 0.5) * step;
          let top = 140;
          visible.forEach((layer, i) => {
            const height = 118 * layer[bin];
            top -= height;
            if (height < 1e-9) return;
            const bar = svg("rect", { x: x - width / 2, y: top, width, height,
              fill: aliased ? "#c6b9ff" : i ? "#ffb57b" : "#5df3d4", rx: Math.min(3, height / 4) });
            bar.append(svg("title", {}, `Bin ${bin} · ${pct(v)}`));
            chart.append(bar);
          });
          if (m <= 16 || bin % 4 === 0) chart.append(label(x, 159, bin));
        });
        chart.append(label(210, 182, "Measured integer y"));
        picture.append(el("div", { class: "q-circle" }, chart));
        readout.setAttribute("aria-live", "polite");
        readout.append(stat(peaks.length === 1 ? "Peak bin" : "Tied bins", peaks.join(", ")),
          stat("Chance per peak", pct(peak)));
        if (energy) {
          readout.append(note(aliased ? "Both energies give bin 4. The measurement cannot tell them apart." :
            `Ground state (teal) → bin ${(8 - time) % 8}. Excited state (orange) → bin ${(8 - 3*time) % 8}.`));
        } else {
          readout.append(stat("Grid spacing", "1/" + m), stat("Uses of U by repetition", m - 1),
            note(`The ideal bin coordinate is ${fmt(phase * m / 64, 5)}. Bin ${m} wraps to bin 0.`));
        }
      });
  }

  function bellCertificate(root) {
    frame(root, "Bell fidelity · Finite samples", {
      shots: { label: "Shots per setting", min: 50, max: 2400, step: 50, value: 800 },
      bias: { label: "Bias bound per setting", min: 0, max: 10, step: 0.5, value: 0, show: v => pct(v/100) },
    }, ({ shots, bias }, picture, readout) => {
      // Observed disagreement rates are 0.12 and 0.20. Half the failure budget goes to each tail.
      const lower = n => Math.max(0, 1 - 0.12 - 0.20 - 2 * (Math.sqrt(Math.log(40)/(2*n)) + bias/100));
      const bound = lower(shots);
      const x = n => 44 + (n - 50) * 318 / 2350, y = f => 163 - 192 * f;
      const chart = svg("svg", { viewBox: "0 0 390 208", role: "img",
        "aria-label": `95% lower confidence bound on fidelity is ${pct(bound)} at ${shots} shots per setting. Entanglement threshold is 50%.` });
      const label = (a, b, value, anchor = "middle", fill = "#c7daef") =>
        svg("text", { x: a, y: b, fill, "font-size": 13, "text-anchor": anchor }, value);
      for (const f of [0, 0.25, 0.5, 0.68]) {
        chart.append(svg("path", { d: `M44 ${y(f)}H362`, stroke: f === 0.5 ? "#ffb57b" : "#52718c",
          "stroke-dasharray": "4 3" }), label(38, y(f)+4, pct(f), "end"));
      }
      chart.append(label(44, 20, "95% lower bound", "start", "#5df3d4"),
        label(362, 20, "50% separable limit", "end", "#ffb57b"));
      const points = Array.from({ length: 48 }, (_, i) => 50*(i+1)).map(n => `${x(n)},${y(lower(n))}`);
      chart.append(svg("polyline", { points: points.join(" "), fill: "none", stroke: "#5df3d4", "stroke-width": 2.5 }),
        svg("circle", { cx: x(shots), cy: y(bound), r: 5, fill: "white", stroke: "#0a9993", "stroke-width": 2 }));
      for (const n of [50, 600, 1200, 1800, 2400]) chart.append(label(x(n), 181, n));
      chart.append(label(198, 201, "Shots per setting"));
      picture.append(el("div", { class: "q-circle" }, chart));
      readout.setAttribute("aria-live", "polite");
      readout.append(stat("Disagreements X / Z", `${Math.round(0.12*shots)} / ${Math.round(0.20*shots)}`),
        stat("Fidelity floor", pct(bound)), stat("Entanglement", bound > 0.5 ? "Certified" : "Inconclusive"),
        note("Fixed observed rates of 12% and 20%. Each point is a separate fixed-size experiment."));
    });
  }

  // Real amplitudes in computational basis order, with A as the left bit.
  function quantum(root, p) {
    if (p.mode === "certificate") return bellCertificate(root);
    if (p.mode === "phase" || p.mode === "spectrum") return quantumSpectrum(root, p.mode === "spectrum");
    const s = Math.SQRT1_2;
    const h = ([a, b]) => [(a + b) * s, (a - b) * s];
    const x = ([a, b]) => [b, a];
    const z = ([a, b]) => [a, -b];
    const bothH = ([a, b, c, d]) => {
      const [u, v] = h([a, c]), [w, t] = h([b, d]);
      return [...h([u, w]), ...h([v, t])];
    };
    const labels = ["00", "01", "10", "11"];
    const step = (max, start) => ({ label: "Step", min: 0, max, value: num(p, "step", start) });
    let title, specs, trace;
    if (p.mode === "gates") {
      title = "One qubit · Interference";
      specs = {
        gate: { label: "Middle gate", value: "Z", options: [["Z", "Z"], ["X", "X"], ["I", "No gate"]] },
        step: step(3, 1),
      };
      trace = ({ gate }) => {
        const first = h([1, 0]);
        const middle = gate === "Z" ? z(first) : gate === "X" ? x(first) : first;
        return [["Start", [1, 0]], ["H", first], [gate === "I" ? "Wait" : gate, middle], ["H", h(middle)]];
      };
    } else if (p.mode === "bell") {
      title = "Two qubits · Bell pair";
      specs = {
        error: { label: "Error", value: "I", options: [["I", "None"], ["X", "X on A"], ["Z", "Z on A"], ["XZ", "X then Z on A"]] },
        step: step(4, 2),
      };
      trace = ({ error }) => {
        const pair = [s, 0, 0, s];
        let state = pair;
        if (error.includes("X")) state = [...state.slice(2), ...state.slice(0, 2)];
        if (error.includes("Z")) state = state.map((v, i) => i < 2 ? v : -v);
        return [["Start", [1, 0, 0, 0]], ["H on A", [s, 0, s, 0]], ["CNOT", pair],
          [error === "I" ? "No error" : error + " on A", state], ["H on both", bothH(state)]];
      };
    } else if (p.mode === "search") {
      title = "Grover search · Four candidates";
      specs = {
        target: { label: "Marked string", value: "10", options: labels.map(v => [v, v]) },
        step: step(4, 1),
      };
      trace = ({ target }) => {
        const stages = [["Uniform", [0.5, 0.5, 0.5, 0.5]]];
        for (let i = 1; i <= 2; i++) {
          const marked = stages.at(-1)[1].map((v, j) => labels[j] === target ? -v : v);
          const mean = marked.reduce((sum, v) => sum + v, 0) / 4;
          stages.push(["Mark " + i, marked], ["Reflect " + i, marked.map(v => 2 * mean - v)]);
        }
        return stages;
      };
    } else {
      title = "One qubit · Measurement";
      const states = [[0.6, -0.8], [1, 0], [0, 1], [s, s], [s, -s]];
      specs = { state: { label: "Prepared amplitudes", value: 0, options:
        ["[0.6, −0.8]", "[1, 0]", "[0, 1]", "[1/√2, 1/√2]", "[1/√2, −1/√2]"].map((v, i) => [i, v]) } };
      trace = ({ state }) => [["Prepared", states[state]]];
    }
    frame(root, title, specs, (values, picture, readout, controls) => {
      const stages = trace(values);
      const index = values.step || 0;
      const amplitudes = stages[index][1];
      const probs = amplitudes.map(v => v * v);
      const bits = amplitudes.length === 2 ? ["0", "1"] : labels;
      if (stages.length === 1) {
        picture.append(amplitudeCircle(amplitudes));
      } else {
        const steps = el("div", { class: "q-steps", role: "group", "aria-label": "Circuit steps" });
        stages.forEach(([name, state], i) => {
          const bars = el("div", { class: "q-snapshot", "aria-hidden": "true" }, state.map(v =>
            el("i", { class: v < 0 ? "negative" : null, style: `height:${Math.abs(v)*50}%` })));
          steps.append(el("button", { type: "button", "aria-current": i === index ? "step" : null,
            "aria-label": `Step ${i}, ${name}. Amplitudes ${state.map(v => fmt(v)).join(", ")}`,
            onclick() {
              controls.step.set(i);
              controls.step.input.dispatchEvent(new Event("input"));
              picture.querySelector('[aria-current="step"]').focus({ preventScroll: true });
            } }, el("small", { text: i }), bars, el("span", { text: name })));
        });
        picture.append(steps, el("div", { class: "q-key" },
          el("span", { text: "Above zero (+)" }), el("span", { text: "Below zero (−)" }),
          el("span", { text: bits.join(" · ") })));
      }
      const counts = amplitudes.map(() => el("td", { text: "–" }));
      const rows = amplitudes.map((v, i) => {
        const bar = el("div", { class: "q-axis", "aria-hidden": "true" },
          el("i", { class: v < 0 ? "negative" : null, style: `width:${Math.abs(v)*50}%;${v < 0 ? "right" : "left"}:50%` }));
        return el("tr", { "data-outcome": i }, el("th", { scope: "row" }, el("b", { text: bits[i] })),
          el("td", {}, el("div", { class: "q-amp" }, bar, fmt(v))),
          el("td", {}, el("i", { class: "q-ring", "aria-hidden": "true", style: `--chance:${pct(probs[i])}` }),
            pct(probs[i])), counts[i]);
      });
      picture.append(el("table", { class: "w-table", "aria-label": stages[index][0] + " measurement predictions" },
        el("thead", {}, el("tr", {}, ["Bits", "Amplitude", "Chance", "Count"].map(text => el("th", { scope: "col", text })))),
        el("tbody", {}, rows)));
      const summary = el("span", { class: "w-cap", "aria-live": "polite", text: "Each shot starts fresh." });
      const strip = el("div", { class: "q-results", "aria-hidden": "true" });
      const sample = () => {
        const hits = probs.map(() => 0);
        strip.replaceChildren();
        for (let i = 0; i < 100; i++) {
          let r = Math.random(), j = 0;
          while (j < probs.length - 1 && r >= probs[j]) r -= probs[j++];
          hits[j]++;
          strip.append(el("span", { "data-outcome": j, text: bits[j] }));
        }
        counts.forEach((cell, i) => { cell.textContent = hits[i]; });
        summary.textContent = "Last 100 shots · " + hits.map((n, i) => bits[i] + " × " + n).join(", ");
      };
      readout.append(el("button", { type: "button", text: "Run 100 shots", onclick: sample }), summary, strip);
    });
  }

  // ---- hardware tables (public spec sheets; dense peaks, no sparsity) --------------------------------
  // Occupancy limits per SM from the CUDA programming guide's compute capability table.
  const SM = {
    a100: { label: "A100 (Ampere, sm_80)", warps: 64, blocks: 32, regs: 65536, smem: 164, smemBlock: 163 },
    orin: { label: "Jetson Orin (Ampere, sm_87)", warps: 48, blocks: 16, regs: 65536, smem: 164, smemBlock: 163 },
    rtx4090: { label: "RTX 4090 (Ada, sm_89)", warps: 48, blocks: 24, regs: 65536, smem: 100, smemBlock: 99 },
    h100: { label: "H100 (Hopper, sm_90)", warps: 64, blocks: 32, regs: 65536, smem: 228, smemBlock: 227 },
    b200: { label: "B200 (Blackwell, sm_100)", warps: 64, blocks: 32, regs: 65536, smem: 228, smemBlock: 227 },
  };
  // Memory bandwidth in TB/s and peak dense TFLOP/s per number format.
  const GPU = {
    a100: { label: "A100 SXM 80 GB", bw: 2.04, peaks: { fp32: 19.5, tf32: 156, bf16: 312, int8: 624 } },
    rtx4090: { label: "RTX 4090", bw: 1.01, peaks: { fp32: 82.6, bf16: 165, fp8: 330, int8: 661 } },
    h100: { label: "H100 SXM", bw: 3.35, peaks: { fp32: 67, tf32: 495, bf16: 989, fp8: 1979, int8: 1979 } },
    h200: { label: "H200 SXM", bw: 4.8, peaks: { fp32: 67, tf32: 495, bf16: 989, fp8: 1979, int8: 1979 } },
    b200: { label: "B200", bw: 8.0, peaks: { fp32: 80, tf32: 1100, bf16: 2250, fp8: 4500, fp4: 9000 } },
  };
  const PRECISION = { fp32: "FP32 (CUDA cores)", tf32: "TF32 Tensor Cores", bf16: "BF16 Tensor Cores", fp8: "FP8 Tensor Cores", fp4: "FP4 Tensor Cores", int8: "INT8 Tensor Cores (TOPS)" };

  // ---- thread-index: blockIdx, threadIdx and the global index ---------------------------------------
  function threadIndex(root, p) {
    frame(root, "Which element does each thread take?", {
      blocks: { label: "gridDim.x", min: 1, max: 12, value: num(p, "blocks", 3) },
      threads: { label: "blockDim.x", min: 1, max: 16, value: num(p, "threads", 8) },
      n: { label: "n (elements)", min: 1, max: 96, value: num(p, "n", 20) },
      mode: { label: "Loop", value: p.mode || "single", options: [["single", "one element per thread"], ["stride", "grid-stride loop"]] },
    }, ({ blocks, threads, n, mode }, picture, readout) => {
      const total = blocks * threads;
      const info = el("div", { class: "w-hover", text: "Point at a thread or an element." });
      const tone = (b) => `w-tone${b % 4}`;
      const grid = el("div", { class: "w-blocks" });
      for (let b = 0; b < blocks; b++) {
        const block = el("div", { class: `w-block ${tone(b)}` }, el("div", { class: "w-cap", text: `block ${b}` }));
        const cells = el("div", { class: "w-cells" });
        for (let t = 0; t < threads; t++) {
          const i = b * threads + t;
          const mine = [];
          if (mode === "single") { if (i < n) mine.push(i); } else for (let j = i; j < n; j += total) mine.push(j);
          const cell = el("div", { class: `w-cell${mine.length ? "" : " idle"}`, text: String(t), "data-i": i });
          cell.addEventListener("mouseenter", () => {
            info.textContent = `blockIdx.x = ${b}, threadIdx.x = ${t}: i = ${b} × ${threads} + ${t} = ${i}. ` +
              (mine.length ? `Takes element${mine.length > 1 ? "s" : ""} ${mine.join(", ")}.` : `i ≥ n, so the bounds check sends it home with nothing to do.`);
            picture.querySelectorAll(".w-elem").forEach((e) => e.classList.toggle("hot", mine.includes(Number(e.dataset.j))));
          });
          cells.append(cell);
        }
        block.append(cells);
        grid.append(block);
      }
      const array = el("div", { class: "w-array" });
      for (let j = 0; j < n; j++) {
        const owner = mode === "single" ? j : j % total;
        const ok = mode === "stride" || j < total;
        const e = el("div", { class: `w-elem ${ok ? tone(Math.floor(owner / threads)) : "missed"}`, text: String(j), "data-j": j });
        e.addEventListener("mouseenter", () => {
          info.textContent = ok ? `Element ${j}: thread ${owner % threads} of block ${Math.floor(owner / threads)}` + (mode === "stride" ? `, on pass ${Math.floor(j / total) + 1} of its loop.` : ".")
            : `Element ${j}: no thread reaches it. The grid has only ${total} threads; round the grid up: (n + blockDim.x − 1) / blockDim.x blocks.`;
        });
        array.append(e);
      }
      picture.append(el("div", { class: "w-cap", text: "threads" }), grid, el("div", { class: "w-cap", text: "array x[0 … n−1]" }), array, info);
      const missed = mode === "single" ? Math.max(0, n - total) : 0;
      const idle = mode === "single" ? Math.max(0, total - n) : Math.max(0, total - n);
      readout.append(
        stat("threads launched", String(total)),
        stat("idle threads", String(idle), idle > 0 ? "warn" : ""),
        stat("elements missed", String(missed), missed ? "bad" : "good"),
        ...(mode === "stride" ? [stat("passes of the loop", String(Math.ceil(n / total)))] : []),
        codeLine(mode === "single"
          ? "int i = blockIdx.x * blockDim.x + threadIdx.x;\nif (i < n) y[i] = a * x[i] + y[i];"
          : "for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < n; i += gridDim.x * blockDim.x)\n    y[i] = a * x[i] + y[i];"),
      );
    });
  }

  // ---- coalescing: the 32-byte sectors one warp's load touches ---------------------------------------
  function coalescing(root, p) {
    frame(root, "One warp loads x[offset + lane × stride]", {
      bytes: { label: "Element", value: num(p, "bytes", 4), options: [[1, "char (1 B)"], [2, "half (2 B)"], [4, "float (4 B)"], [8, "double (8 B)"], [16, "float4 (16 B)"]] },
      stride: { label: "stride", min: 0, max: 33, value: num(p, "stride", 1), show: (v) => (v === 0 ? "0 (all lanes, one address)" : String(v)) },
      offset: { label: "offset", min: 0, max: 40, value: num(p, "offset", 0) },
    }, ({ bytes, stride, offset }, picture, readout) => {
      const sectors = new Map(); // sector -> lanes
      for (let lane = 0; lane < 32; lane++) {
        const first = (offset + lane * stride) * bytes;
        for (let s = Math.floor(first / 32); s <= Math.floor((first + bytes - 1) / 32); s++) {
          if (!sectors.has(s)) sectors.set(s, []);
          sectors.get(s).push(lane);
        }
      }
      const keys = [...sectors.keys()].sort((a, b) => a - b);
      const lo = Math.floor(keys[0] / 4) * 4, hi = keys[keys.length - 1];
      const strip = el("div", { class: "w-sectors" });
      const shown = Math.min(hi - lo + 1, 64);
      for (let s = lo; s < lo + shown; s++) {
        const lanes = sectors.get(s);
        strip.append(el("div", { class: `w-sector${lanes ? " hot" : ""}${s % 4 === 0 ? " line" : ""}`,
          title: `bytes ${s * 32}–${s * 32 + 31}${lanes ? `: lanes ${lanes[0]}${lanes.length > 1 ? `–${lanes[lanes.length - 1]}` : ""}` : ": not loaded"}` },
          el("span", { text: lanes ? String(lanes.length) : "" })));
      }
      picture.append(el("div", { class: "w-cap", text: `memory from byte ${lo * 32}, in 32-byte sectors (a thick edge starts a 128-byte line); the number is how many lanes use the sector` }), strip);
      if (hi - lo + 1 > shown) picture.append(note(`… and ${hi - lo + 1 - shown} more sectors to the right (${keys.length} touched in all).`));
      const requested = stride === 0 ? bytes : 32 * bytes;
      const moved = keys.length * 32;
      const lines = new Set(keys.map((s) => Math.floor(s / 4))).size;
      const eff = Math.min(1, requested / moved);
      readout.append(
        stat("bytes the warp uses", String(requested)),
        stat("sectors moved", `${keys.length} (${moved} B)`),
        stat("128-byte lines", String(lines)),
        stat("efficiency", pct(eff), eff >= 0.99 ? "good" : eff >= 0.5 ? "warn" : "bad"),
        note(stride === 1 && offset % (128 / bytes) === 0 ? "Coalesced: consecutive lanes read consecutive addresses, so the warp moves only the bytes it uses."
          : stride === 0 ? "A broadcast: every lane reads the same address, one sector serves all 32."
          : stride === 1 ? "Still coalesced, but misaligned: the warp spills into one more sector or line than it needs."
          : `Strided: each lane skips ${stride - 1} element${stride === 2 ? "" : "s"}, so most of every sector is fetched and thrown away.`),
      );
    });
  }

  // ---- bank-conflicts: shared memory has 32 banks of 4-byte words ---------------------------------------
  function bankConflicts(root, p) {
    frame(root, "32 lanes read shared memory word s[lane × stride + offset]", {
      stride: { label: "stride (words)", min: 0, max: 33, value: num(p, "stride", 1) },
      offset: { label: "offset", min: 0, max: 31, value: num(p, "offset", 0) },
    }, ({ stride, offset }, picture, readout) => {
      const banks = Array.from({ length: 32 }, () => new Map()); // address -> lanes
      for (let lane = 0; lane < 32; lane++) {
        const addr = lane * stride + offset;
        const bank = banks[addr % 32];
        if (!bank.has(addr)) bank.set(addr, []);
        bank.get(addr).push(lane);
      }
      const degree = Math.max(...banks.map((b) => b.size));
      const cols = el("div", { class: "w-banks" });
      banks.forEach((bank, i) => {
        const col = el("div", { class: `w-bank${bank.size === degree && degree > 1 ? " bad" : ""}` }, el("div", { class: "w-cap", text: String(i) }));
        for (const [addr, lanes] of bank) col.append(el("div", { class: "w-chip", title: `word ${addr}: lane${lanes.length > 1 ? "s" : ""} ${lanes.join(", ")}`, text: lanes.length > 1 ? `${lanes.length}×` : String(lanes[0]) }));
        cols.append(col);
      });
      picture.append(el("div", { class: "w-cap", text: "banks 0–31; a chip is one distinct word, labelled by the lane that reads it (n× when n lanes share the word)" }), cols);
      readout.append(
        stat("conflict degree", `${degree}-way`, degree === 1 ? "good" : degree <= 2 ? "warn" : "bad"),
        stat("shared memory cycles", String(degree)),
        note(degree === 1 ? (stride === 0 ? "All lanes read one word: a broadcast, no conflict." : "Every lane hits a different bank: one cycle.")
          : `The busiest bank must serve ${degree} different words, one after another. ` +
            (stride % 2 === 0 ? "An even stride shares a factor with 32; pad the row (stride 33 for a 32-wide tile) so a column spreads over all banks." : "")),
        codeLine("__shared__ float tile[32][32 + 1];   // the +1 makes tile[lane][c] hit bank (lane + c) % 32"),
      );
    });
  }

  // ---- occupancy: what limits the warps resident on one SM ---------------------------------------------
  function occupancy(root, p) {
    frame(root, "How many warps fit on one SM?", {
      arch: { label: "GPU", value: p.arch || "h100", options: Object.entries(SM).map(([id, a]) => [id, a.label]) },
      threads: { label: "threads per block", min: 32, max: 1024, step: 32, value: num(p, "threads", 256) },
      regs: { label: "registers per thread", min: 16, max: 255, value: num(p, "regs", 32) },
      smem: { label: "shared memory per block (KB)", min: 0, max: 227, value: num(p, "smem", 0), show: (v) => `${v} KB` },
    }, ({ arch, threads, regs, smem }, picture, readout) => {
      const a = SM[arch];
      const warpsPerBlock = Math.ceil(threads / 32);
      const regsPerWarp = Math.ceil((regs * 32) / 256) * 256;
      const byWarps = Math.floor(a.warps / warpsPerBlock);
      const byRegs = Math.floor(Math.floor(a.regs / regsPerWarp) / warpsPerBlock);
      const smemBlock = smem > 0 ? Math.ceil((smem * 1024 + 1024) / 128) * 128 : 0; // 1 KB per block reserved by the system
      const bySmem = smem > a.smemBlock ? 0 : smemBlock ? Math.floor((a.smem * 1024) / smemBlock) : Infinity;
      const limits = [
        ["warp slots", byWarps, `${a.warps} warps per SM ÷ ${warpsPerBlock} per block`],
        ["block slots", a.blocks, `at most ${a.blocks} blocks per SM`],
        ["registers", byRegs, `${a.regs.toLocaleString("en-US")} per SM ÷ (${regsPerWarp} per warp × ${warpsPerBlock})`],
        ["shared memory", bySmem, smem ? `${a.smem} KB per SM ÷ ${(smemBlock / 1024).toFixed(1)} KB per block` : "not used"],
      ];
      const blocks = Math.min(...limits.map((l) => l[1]));
      const warps = blocks * warpsPerBlock;
      const bars = el("div", { class: "w-bars" });
      const top = Math.max(...limits.map((l) => (isFinite(l[1]) ? l[1] : 0)), 1);
      for (const [name, value, why] of limits) {
        const limiting = value === blocks;
        bars.append(el("div", { class: `w-barrow${limiting ? " limiting" : ""}` },
          el("span", { class: "w-barname", text: name }),
          el("span", { class: "w-bar" }, el("span", { style: `width:${isFinite(value) ? (100 * value) / top : 100}%` })),
          el("span", { class: "w-barval", text: isFinite(value) ? `${value} blocks` : "no limit" }),
          el("span", { class: "w-barwhy", text: why })));
      }
      const slots = el("div", { class: "w-slots" });
      for (let w = 0; w < a.warps; w++) slots.append(el("div", { class: `w-slot${w < warps ? ` w-tone${Math.floor(w / warpsPerBlock) % 4}` : ""}`, title: w < warps ? `block ${Math.floor(w / warpsPerBlock)}` : "empty warp slot" }));
      picture.append(el("div", { class: "w-cap", text: "blocks per SM allowed by each resource (the smallest wins)" }), bars,
        el("div", { class: "w-cap", text: `the SM's ${a.warps} warp slots, colored by block` }), slots);
      const occ = warps / a.warps;
      readout.append(
        stat("blocks per SM", String(blocks), blocks ? "" : "bad"),
        stat("active warps", `${warps} of ${a.warps}`),
        stat("occupancy", pct(occ), occ >= 0.5 ? "good" : occ >= 0.25 ? "warn" : "bad"),
        note(smem > a.smemBlock ? `This block asks for more than the ${a.smemBlock} KB a block may have on this GPU: the launch fails.`
          : `Limited by ${limits.filter((l) => l[1] === blocks).map((l) => l[0]).join(" and ")}. ` +
            "Occupancy is a means, not the goal: it only has to be high enough to hide memory latency."),
      );
    });
  }

  // ---- roofline: attainable FLOP/s for an arithmetic intensity -----------------------------------------------
  function roofline(root, p) {
    const kernels = {
      vecadd: { label: "vector add, FP32 (2 loads, 1 store)", ai: () => 1 / 12 },
      softmax: { label: "row softmax, BF16 (~5 FLOP per element)", ai: () => 5 / 4 },
      gemv: { label: "matrix-vector, BF16 (decode step)", ai: () => 1 },
      gemm: { label: "square GEMM N×N, chosen format", ai: (n, b) => (2 * n) / (3 * b) },
      attention: { label: "attention prefill, seq 4096, d 128, BF16", ai: () => (4 * 4096 * 4096 * 128) / (4 * 4096 * 128 * 2) },
    };
    frame(root, "Roofline: is the kernel memory-bound or compute-bound?", {
      gpu: { label: "GPU", value: p.gpu || "h100", options: Object.entries(GPU).map(([id, g]) => [id, g.label]) },
      precision: { label: "Math", value: p.precision || "bf16", options: Object.entries(PRECISION) },
      kernel: { label: "Kernel", value: p.kernel || "gemm", options: Object.entries(kernels).map(([id, k]) => [id, k.label]) },
      n: { label: "GEMM size N (log₂)", min: 6, max: 14, value: num(p, "n", 12), show: (v) => String(2 ** v) },
    }, ({ gpu, precision, kernel, n }, picture, readout) => {
      const g = GPU[gpu];
      const peak = g.peaks[precision];
      const bytes = { fp32: 4, tf32: 4, bf16: 2, fp8: 1, fp4: 0.5, int8: 1 }[precision];
      const ai = kernels[kernel].ai(2 ** n, bytes);
      const W = 560, H = 260, L = 52, B = 34, R = 24, T = 14; // R fits half of the last tick label ("10,000")
      const xmin = -2, xmax = 4, ymax = Math.ceil(Math.log10(Math.max(...Object.values(g.peaks)))) + 0.2, ymin = ymax - 5;
      const X = (v) => L + ((Math.log10(v) - xmin) / (xmax - xmin)) * (W - L - R);
      const Y = (v) => T + (1 - (Math.log10(v) - ymin) / (ymax - ymin)) * (H - T - B);
      const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, width: W, role: "img", "aria-label": "roofline chart" });
      for (let e = xmin; e <= xmax; e++) {
        chart.append(svg("line", { x1: X(10 ** e), x2: X(10 ** e), y1: T, y2: H - B, class: "w-grid" }));
        chart.append(svg("text", { x: X(10 ** e), y: H - B + 15, class: "w-axis", "text-anchor": "middle" }, fmt(10 ** e)));
      }
      for (let e = Math.ceil(ymin); e <= ymax; e++) {
        chart.append(svg("line", { x1: L, x2: W - R, y1: Y(10 ** e), y2: Y(10 ** e), class: "w-grid" }));
        chart.append(svg("text", { x: L - 6, y: Y(10 ** e) + 4, class: "w-axis", "text-anchor": "end" }, fmt(10 ** e)));
      }
      chart.append(svg("text", { x: (L + W) / 2, y: H - 4, class: "w-axis", "text-anchor": "middle" }, "arithmetic intensity (FLOP per byte of DRAM traffic)"));
      chart.append(svg("text", { x: 12, y: (T + H - B) / 2, class: "w-axis", "text-anchor": "middle", transform: `rotate(-90 12 ${(T + H - B) / 2})` }, "TFLOP/s"));
      const bwT = g.bw; // TB/s × FLOP/B = TFLOP/s
      const others = new Map(); // peak -> the formats that share it
      for (const [id, value] of Object.entries(g.peaks)) if (value !== peak) others.set(value, [...(others.get(value) || []), id.toUpperCase()]);
      for (const [value, ids] of others) {
        const ridge = value / bwT;
        chart.append(svg("line", { x1: X(Math.max(ridge, 10 ** xmin)), x2: W - R, y1: Y(value), y2: Y(value), class: "w-roof-faint" }));
        chart.append(svg("text", { x: W - R - 2, y: Y(value) - 3, class: "w-axis", "text-anchor": "end" }, ids.join(", ")));
      }
      if (peak) {
        const ridge = peak / bwT;
        const x0 = 10 ** xmin;
        chart.append(svg("polyline", { points: `${X(x0)},${Y(Math.max(bwT * x0, 10 ** ymin))} ${X(ridge)},${Y(peak)} ${W - R},${Y(peak)}`, class: "w-roof" }));
        chart.append(svg("line", { x1: X(ridge), x2: X(ridge), y1: Y(peak), y2: H - B, class: "w-ridge" }));
        const got = Math.min(peak, bwT * ai);
        if (ai >= 10 ** xmin && ai <= 10 ** xmax) {
          chart.append(svg("circle", { cx: X(ai), cy: Y(Math.max(got, 10 ** ymin)), r: 6, class: "w-point" }));
        }
        picture.append(chart);
        const memBound = ai < ridge;
        readout.append(
          stat("intensity", `${fmt(ai)} FLOP/B`),
          stat("ridge point", `${fmt(ridge)} FLOP/B`),
          stat("best case", `${fmt(got)} TFLOP/s`),
          stat("bound by", memBound ? "memory bandwidth" : "math throughput", memBound ? "warn" : "good"),
          note(memBound ? `Below the ridge, a faster ALU does nothing: the kernel waits on ${g.bw} TB/s of DRAM. Raise the intensity (fuse, tile, reuse) or move fewer bytes (lower precision).`
            : `Above the ridge the Tensor Cores are the limit; ${fmt((100 * got) / peak, 2)}% of peak is the ceiling, and real kernels reach 60–80% of it.`),
        );
      } else {
        picture.append(chart);
        readout.append(note(`${g.label} has no ${PRECISION[precision]}. Pick another format.`));
      }
    });
  }

  // ---- divergence: lanes of a warp that branch apart -----------------------------------------------------
  function divergence(root, p) {
    const rand = (i) => ((Math.sin(i * 12.9898) * 43758.5453) % 1 + 1) % 1;
    const conds = {
      even: { label: "if (threadIdx.x % 2 == 0)", f: (t) => t % 2 === 0 },
      half: { label: "if (threadIdx.x < 16)", f: (t) => t < 16 },
      warp: { label: "if ((threadIdx.x / 32) % 2 == 0)", f: (t) => Math.floor(t / 32) % 2 === 0 },
      data: { label: "if (x[i] > 0)   // random data", f: (t) => rand(t + 1) > 0.5 },
      tail: { label: "if (i < n)   // n = 40", f: (t) => t < 40 },
    };
    frame(root, "Branches inside a warp", {
      cond: { label: "Condition", value: p.cond || "even", options: Object.entries(conds).map(([id, c]) => [id, c.label]) },
      thenCost: { label: "cost of the if side", min: 1, max: 10, value: num(p, "then", 4) },
      elseCost: { label: "cost of the else side", min: 0, max: 10, value: num(p, "else", 4) },
    }, ({ cond, thenCost, elseCost }, picture, readout) => {
      const f = conds[cond].f;
      let issued = 0, useful = 0;
      for (let w = 0; w < 2; w++) {
        const lanes = Array.from({ length: 32 }, (_, l) => f(w * 32 + l));
        const on = lanes.filter(Boolean).length;
        const row = (label, mask, cost) => el("div", { class: "w-lanes" }, el("span", { class: "w-lanelabel", text: label }),
          lanes.map((v, l) => el("span", { class: `w-lane${mask(v) ? " on" : ""}`, title: `lane ${l}` })));
        const box = el("div", { class: "w-warp" }, el("div", { class: "w-cap", text: `warp ${w} (threads ${w * 32}–${w * 32 + 31})` }));
        if (on > 0) { box.append(row(`if side: ${thenCost} steps`, (v) => v)); issued += thenCost; useful += on * thenCost; }
        if (on < 32 && elseCost > 0) { box.append(row(`else side: ${elseCost} steps`, (v) => !v)); issued += elseCost; useful += (32 - on) * elseCost; }
        if (on > 0 && on < 32) box.append(note("Diverged: the warp runs both sides one after the other, with the other lanes masked off."));
        else box.append(note("Uniform: every lane takes the same side, so only that side runs."));
        picture.append(box);
      }
      const eff = issued ? useful / (issued * 32) : 1;
      readout.append(stat("steps issued (2 warps)", String(issued)), stat("SIMT efficiency", pct(eff), eff > 0.9 ? "good" : eff > 0.6 ? "warn" : "bad"),
        note("Divergence costs only inside a warp. A condition that is the same for all 32 lanes, like warp-index parity, costs nothing."));
    });
  }

  // ---- reduction: a tree sum in shared memory, step by step ------------------------------------------------
  function reduction(root, p) {
    const n = clamp(num(p, "n", 16), 4, 64);
    frame(root, `Sum ${n} values in a block, one step at a time`, {
      mode: { label: "Addressing", value: p.mode || "sequential", options: [["interleaved", "interleaved: s = 1, 2, 4 …"], ["sequential", "sequential: s = n/2, n/4 …"]] },
      step: { label: "step", min: 0, max: Math.log2(n), value: 0 },
      warp: { label: "warp size (for the picture)", min: 2, max: 32, step: 2, value: num(p, "warp", 4) },
    }, ({ mode, step, warp }, picture, readout) => {
      const values = Array.from({ length: n }, (_, i) => (i * 7 + 3) % 10);
      let state = values.slice();
      const rows = [];
      let activeWarpsTotal = 0;
      for (let k = 0; k <= Math.log2(n); k++) {
        const active = new Set();
        if (k > 0) {
          const s = mode === "interleaved" ? 2 ** (k - 1) : n / 2 ** k;
          const next = state.slice();
          for (let t = 0; t < n; t++) {
            if (mode === "interleaved" ? t % (2 * s) === 0 && t + s < n : t < s) {
              const target = t, source = t + s;
              next[target] = state[target] + state[source];
              active.add(target);
            }
          }
          state = next;
          const warps = new Set([...active].map((t) => Math.floor(t / warp))).size;
          if (k <= step) activeWarpsTotal += warps;
          rows.push({ k, s, state: state.slice(), active, warps });
        } else rows.push({ k, state: state.slice(), active, warps: 0 });
      }
      const box = el("div", { class: "w-steps" });
      for (const r of rows.slice(0, step + 1)) {
        box.append(el("div", { class: "w-steprow" },
          el("span", { class: "w-lanelabel", text: r.k ? `step ${r.k}, s = ${r.s}: ${r.active.size} threads in ${r.warps} warp${r.warps === 1 ? "" : "s"}` : "input in shared memory" }),
          el("div", { class: "w-array" }, r.state.map((v, i) => el("div", {
            class: `w-elem${r.active.has(i) ? " hot" : ""}${Math.floor(i / warp) % 2 ? " alt" : ""}`, text: String(v), title: `s[${i}]` })))));
      }
      picture.append(box);
      readout.append(
        stat("total", String(values.reduce((a, b) => a + b, 0))),
        stat("warp-steps so far", String(activeWarpsTotal)),
        note(mode === "interleaved" ? "Interleaved addressing keeps a few lanes busy in every warp: all warps stay scheduled, and s[t] with stride 2s also causes bank conflicts."
          : "Sequential addressing packs the working threads into the first warps, so whole warps retire early and reads are conflict-free."),
        codeLine(mode === "interleaved"
          ? "for (int s = 1; s < blockDim.x; s *= 2) {\n    if (t % (2 * s) == 0) s_data[t] += s_data[t + s];\n    __syncthreads();\n}"
          : "for (int s = blockDim.x / 2; s > 0; s >>= 1) {\n    if (t < s) s_data[t] += s_data[t + s];\n    __syncthreads();\n}"),
      );
    });
  }

  // ---- tiling: how a tile of C walks along K, and what it saves ------------------------------------------------
  function tiling(root, p) {
    frame(root, "Tiled matrix multiply C = A × B", {
      n: { label: "N (log₂)", min: 8, max: 14, value: num(p, "n", 12), show: (v) => String(2 ** v) },
      tile: { label: "tile T", value: num(p, "tile", 32), options: [[1, "1 (naive)"], [8, "8"], [16, "16"], [32, "32"], [64, "64"], [128, "128"]] },
      bytes: { label: "Element", value: num(p, "bytes", 2), options: [[4, "FP32"], [2, "BF16"], [1, "FP8"]] },
      k: { label: "k step (picture)", min: 0, max: 7, value: 0 },
    }, ({ n, tile, bytes, k }, picture, readout) => {
      const N = 2 ** n;
      const G = 8, S = 22, gap = 34;
      const W = 3 * G * S + 2 * gap + 20, H = G * S + 40;
      const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, width: W, role: "img", "aria-label": "tiled matmul" });
      const bi = 2, bj = 5;
      const draw = (ox, label, cls) => {
        chart.append(svg("text", { x: ox + (G * S) / 2, y: 14, class: "w-axis", "text-anchor": "middle" }, label));
        for (let r = 0; r < G; r++) for (let c = 0; c < G; c++) chart.append(svg("rect", { x: ox + c * S, y: 22 + r * S, width: S - 2, height: S - 2, rx: 2, class: cls(r, c) }));
      };
      draw(10, "A (rows of the tile)", (r, c) => (r === bi && c === k ? "w-t-now" : r === bi && c < k ? "w-t-done" : r === bi ? "w-t-row" : "w-t"));
      draw(10 + G * S + gap, "B (columns of the tile)", (r, c) => (c === bj && r === k ? "w-t-now" : c === bj && r < k ? "w-t-done" : c === bj ? "w-t-row" : "w-t"));
      draw(10 + 2 * (G * S + gap), "C (one block's tile)", (r, c) => (r === bi && c === bj ? "w-t-out" : "w-t"));
      chart.append(svg("text", { x: 10 + G * S + gap / 2, y: 22 + (G * S) / 2, class: "w-axis", "text-anchor": "middle" }, "×"));
      chart.append(svg("text", { x: 10 + 2 * G * S + gap * 1.5, y: 22 + (G * S) / 2, class: "w-axis", "text-anchor": "middle" }, "="));
      picture.append(chart, note(`At step k = ${k} the block copies one tile of A and one tile of B into shared memory, waits at __syncthreads(), and every thread does T multiply-adds from them.`));
      const flops = 2 * N ** 3;
      const traffic = (2 * N ** 3 * bytes) / tile + N * N * bytes; // reads of A and B from DRAM/L2, plus the write of C
      const smem = 2 * tile * tile * bytes;
      readout.append(
        stat("loads per output", `${fmt((2 * N) / tile)} (vs ${2 * N} naive)`),
        stat("traffic", `${fmt(traffic / 1e9)} GB`),
        stat("intensity", `${fmt(flops / traffic)} FLOP/B`),
        stat("shared memory per block", `${fmt(smem / 1024)} KB`, smem > 227 * 1024 ? "bad" : ""),
        note(`Every element of a tile is reused T = ${tile} times, so traffic falls by T. ` +
          (smem > 227 * 1024 ? "This tile pair no longer fits in shared memory." : "Real GEMMs also tile in registers (each thread owns a small C block) and on Hopper/Blackwell let TMA fetch the next tiles while Tensor Cores work.")),
      );
    });
  }

  // ---- streams: overlapping copies and kernels ------------------------------------------------------------
  function streams(root, p) {
    frame(root, "Overlap copies and compute with streams", {
      chunks: { label: "streams (chunks)", min: 1, max: 8, value: num(p, "chunks", 1) },
      engines: { label: "copy engines", value: num(p, "engines", 2), options: [[1, "1 (both directions share it)"], [2, "2 (one per direction)"]] },
      h2d: { label: "copy in (ms, whole array)", min: 1, max: 20, value: num(p, "h2d", 8) },
      kernel: { label: "kernel (ms)", min: 1, max: 20, value: num(p, "kernel", 8) },
      d2h: { label: "copy out (ms)", min: 1, max: 20, value: num(p, "d2h", 8) },
    }, ({ chunks, engines, h2d, kernel, d2h }, picture, readout) => {
      // Each chunk: H2D -> kernel -> D2H in its own stream. Engines run one task at a time, in issue order
      // (all of stream 0, then stream 1, ...), as a breadth-first host loop would issue them.
      const free = { in: 0, out: 0, sm: 0 };
      const lane = (kind) => (kind === "kernel" ? "sm" : engines === 1 ? "in" : kind === "h2d" ? "in" : "out");
      const tasks = [];
      const done = [];
      const order = [];
      for (let c = 0; c < chunks; c++) order.push([c, "h2d"]);
      for (let c = 0; c < chunks; c++) order.push([c, "kernel"]);
      for (let c = 0; c < chunks; c++) order.push([c, "d2h"]);
      const cost = { h2d: h2d / chunks, kernel: kernel / chunks, d2h: d2h / chunks };
      const pendingQ = order.slice();
      while (pendingQ.length) {
        // pick the task that can start earliest (its stream predecessor is done, its engine is free)
        let best = null;
        for (const [c, kind] of pendingQ) {
          const prev = kind === "h2d" ? 0 : (done[c]?.[kind === "kernel" ? "h2d" : "kernel"]);
          if (prev === undefined) continue;
          const start = Math.max(prev, free[lane(kind)]);
          if (!best || start < best.start - 1e-9) best = { c, kind, start };
        }
        const end = best.start + cost[best.kind];
        free[lane(best.kind)] = end;
        (done[best.c] ||= {})[best.kind] = end;
        tasks.push({ ...best, end });
        pendingQ.splice(pendingQ.findIndex(([c, kind]) => c === best.c && kind === best.kind), 1);
      }
      const total = Math.max(...tasks.map((t) => t.end));
      const serial = h2d + kernel + d2h;
      const lanes = engines === 1 ? [["in", "copy engine"], ["sm", "SMs (kernels)"]] : [["in", "copy H→D"], ["sm", "SMs (kernels)"], ["out", "copy D→H"]];
      const W = 560, rowH = 30, L = 110, H = lanes.length * rowH + 30;
      const X = (t) => L + (t / serial) * (W - L - 30);
      const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, width: W, role: "img", "aria-label": "stream timeline" });
      lanes.forEach(([id, label], r) => {
        chart.append(svg("text", { x: L - 8, y: r * rowH + 20, class: "w-axis", "text-anchor": "end" }, label));
        for (const t of tasks.filter((t) => lane(t.kind) === id)) {
          chart.append(svg("rect", { x: X(t.start), y: r * rowH + 4, width: Math.max(1, X(t.end) - X(t.start) - 1), height: rowH - 8, rx: 3, class: `w-task w-tone${t.c % 4}` }));
          if (X(t.end) - X(t.start) > 18) chart.append(svg("text", { x: (X(t.start) + X(t.end)) / 2, y: r * rowH + 20, class: "w-axis", "text-anchor": "middle" }, String(t.c)));
        }
      });
      chart.append(svg("line", { x1: X(total), x2: X(total), y1: 0, y2: lanes.length * rowH, class: "w-ridge" }));
      chart.append(svg("text", { x: X(total), y: lanes.length * rowH + 16, class: "w-axis", "text-anchor": "middle" }, `${fmt(total)} ms`));
      picture.append(chart);
      readout.append(stat("one stream", `${serial} ms`), stat(`${chunks} stream${chunks > 1 ? "s" : ""}`, `${fmt(total)} ms`), stat("speed-up", `${fmt(serial / total)}×`, serial / total > 1.5 ? "good" : ""),
        note(chunks === 1 ? "With one stream nothing overlaps: copy in, compute, copy out. Split the work into chunks, one stream each."
          : `The best you can do is the longest of the three stages (${Math.max(h2d, kernel, d2h)} ms) plus a fill and drain of one chunk each. ` +
            (engines === 1 ? "With one copy engine, copies in and out queue behind each other." : "")),
        codeLine("for (int c = 0; c < chunks; c++) cudaMemcpyAsync(d + off[c], h + off[c], bytes, H2D, s[c]);  // h is pinned\nfor (int c = 0; c < chunks; c++) kernel<<<g, b, 0, s[c]>>>(d + off[c], len);\nfor (int c = 0; c < chunks; c++) cudaMemcpyAsync(h + off[c], d + off[c], bytes, D2H, s[c]);"));
    });
  }

  // ---- number formats: what a value becomes in FP32 … FP4 ----------------------------------------------------
  const FORMATS = [
    { id: "fp32", label: "FP32", e: 8, m: 23, bias: 127, max: 3.4028234663852886e38 },
    { id: "tf32", label: "TF32", e: 8, m: 10, bias: 127, max: 3.4011621342146535e38 },
    { id: "bf16", label: "BF16", e: 8, m: 7, bias: 127, max: 3.3895313892515355e38 },
    { id: "fp16", label: "FP16", e: 5, m: 10, bias: 15, max: 65504 },
    { id: "e4m3", label: "FP8 E4M3", e: 4, m: 3, bias: 7, max: 448 },
    { id: "e5m2", label: "FP8 E5M2", e: 5, m: 2, bias: 15, max: 57344 },
    { id: "e2m1", label: "FP4 E2M1", e: 2, m: 1, bias: 1, max: 6 },
  ];
  function roundEven(x) {
    const r = Math.round(x);
    return Math.abs(x % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r;
  }
  // The nearest value in a format (round to nearest even, saturate at the largest finite value).
  function quantize(x, f) {
    if (x === 0 || !isFinite(x)) return x;
    const sign = Math.sign(x), a = Math.abs(x);
    if (a >= f.max) return sign * f.max;
    const exp = Math.max(Math.floor(Math.log2(a)), 1 - f.bias);
    const step = 2 ** (exp - f.m);
    return sign * Math.min(f.max, roundEven(a / step) * step);
  }
  function formats(root, p) {
    frame(root, "What happens to a number in each format?", {
      value: { label: "value (log₁₀ slider)", min: -60, max: 60, value: Math.round(10 * Math.log10(Math.abs(num(p, "value", 3.14159)))) , show: (v) => fmt(10 ** (v / 10), 4) },
      digits: { label: "or pick", value: "slider", options: [["slider", "the slider's value"], ["pi", "π"], ["third", "1/3"], ["big", "70000"], ["tiny", "0.0001"], ["eps", "1 + 2⁻⁹"]] },
    }, ({ value, digits }, picture, readout) => {
      const x = { slider: 10 ** (value / 10), pi: Math.PI, third: 1 / 3, big: 70000, tiny: 0.0001, eps: 1 + 2 ** -9 }[digits];
      const table = el("table", { class: "w-table" }, el("tr", {}, ["format", "bits: sign · exponent · mantissa", "stored value", "relative error", "largest", "step near 1"].map((h) => el("th", { text: h }))));
      for (const f of FORMATS) {
        const q = quantize(x, f);
        const err = Math.abs(q - x) / Math.abs(x);
        const bits = el("span", { class: "w-bits" }, el("i", { class: "s" }), Array.from({ length: f.e }, () => el("i", { class: "e" })), Array.from({ length: Math.min(f.m, 23) }, () => el("i", { class: "m" })));
        table.append(el("tr", {}, el("td", { text: f.label }), el("td", {}, bits, ` ${1 + f.e + f.m}`), el("td", { text: fmt(q, 7) }),
          el("td", { class: err > 0.05 ? "bad" : err > 0.001 ? "warn" : "", text: err === 0 ? "exact" : pct(err).replace(/^0%$/, "<0.1%") }),
          el("td", { text: fmt(f.max, 6) }), el("td", { text: `2^-${f.m} = ${fmt(2 ** -f.m)}` })));
      }
      picture.append(table);
      readout.append(stat("input", fmt(x, 8)),
        note("Exponent bits buy range, mantissa bits buy precision. BF16 keeps FP32's range with 3 significant digits; FP8 and FP4 need a scale factor per tensor or per block to land values in range (see the block-scale widget)."));
    });
  }

  // ---- block-scale: one scale per tensor vs per block (MXFP4 / NVFP4) ---------------------------------------
  function blockScale(root, p) {
    const fp4 = FORMATS.find((f) => f.id === "e2m1");
    const e4m3 = FORMATS.find((f) => f.id === "e4m3");
    frame(root, "Quantize 32 values to FP4 with different scales", {
      outlier: { label: "outlier size", min: 1, max: 100, value: num(p, "outlier", 20) },
      scheme: { label: "Scale", value: p.scheme || "nvfp4", options: [["tensor", "one FP32 scale for all 32"], ["mxfp4", "MXFP4: power-of-two scale per 32"], ["nvfp4", "NVFP4: FP8 E4M3 scale per 16"]] },
    }, ({ outlier, scheme }, picture, readout) => {
      const xs = Array.from({ length: 32 }, (_, i) => Math.sin(i * 1.7) * 0.6 + Math.cos(i * 0.3) * 0.3);
      xs[5] = outlier * 0.6;
      const blocks = scheme === "nvfp4" ? 16 : 32;
      const ys = [];
      const scales = [];
      for (let b = 0; b < 32; b += blocks) {
        const group = xs.slice(b, b + blocks);
        const amax = Math.max(...group.map(Math.abs));
        let scale = amax / fp4.max;
        if (scheme === "mxfp4") scale = 2 ** Math.ceil(Math.log2(scale)); // E8M0: a power of two
        if (scheme === "nvfp4") scale = quantize(scale, e4m3) || scale;
        scales.push(scale);
        for (const v of group) ys.push(quantize(v / scale, fp4) * scale);
      }
      const W = 560, H = 200, mid = H / 2, top = Math.max(...xs.map(Math.abs)) * 1.1;
      const Y = (v) => mid - (v / top) * (mid - 10);
      const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, width: W, role: "img", "aria-label": "quantized values" });
      chart.append(svg("line", { x1: 0, x2: W, y1: mid, y2: mid, class: "w-grid" }));
      if (blocks === 16) chart.append(svg("line", { x1: W / 2, x2: W / 2, y1: 0, y2: H, class: "w-ridge" }));
      xs.forEach((v, i) => {
        const x = 10 + i * ((W - 20) / 32);
        chart.append(svg("rect", { x, y: Math.min(Y(v), mid), width: 6, height: Math.abs(Y(v) - mid), class: "w-orig" }));
        chart.append(svg("rect", { x: x + 7, y: Math.min(Y(ys[i]), mid), width: 6, height: Math.max(1, Math.abs(Y(ys[i]) - mid)), class: "w-quant" }));
      });
      picture.append(chart, el("div", { class: "w-legend" }, el("span", { class: "w-key orig" }), " original ", el("span", { class: "w-key quant" }), " after FP4"));
      const small = xs.map((v, i) => [v, ys[i]]).filter((_, i) => i !== 5);
      const zeroed = small.filter(([, y]) => y === 0).length;
      const rmse = Math.sqrt(small.reduce((s, [v, y]) => s + (v - y) ** 2, 0) / small.length);
      readout.append(stat("scales", scales.map((s) => fmt(s)).join(", ")), stat("ordinary values crushed to 0", `${zeroed} of 31`, zeroed > 8 ? "bad" : zeroed > 2 ? "warn" : "good"),
        stat("RMS error (ordinary values)", fmt(rmse)),
        note("FP4 E2M1 has only ±{0, 0.5, 1, 1.5, 2, 3, 4, 6}. One big value sets the scale for its whole group, so smaller groups protect more values. Blackwell's Tensor Cores apply these block scales in hardware."));
    });
  }

  function flashMerge(root) {
    root.classList.add("fa-merge");
    frame(root, "Merge the last key", {
      mass: {label:"Last score", options:[[1,"0"],[2,"log(2)"],[4,"log(4)"],[8,"log(8)"]], value:2},
      fix: {label:"Rescale old sums", options:[["both","Both"],["none","Neither"],["z","Only z"],["a","Only a"]], value:"both"},
    }, ({mass, fix}, picture, readout) => {
      // The first two scores are zero. Shift the old state to log(mass).
      const alpha = 1 / mass;
      const z = 2 * (fix === "both" || fix === "z" ? alpha : 1);
      const a = 8 * (fix === "both" || fix === "a" ? alpha : 1);
      const output = (a + 10) / (z + 1);
      const dense = (8 + 10 * mass) / (2 + mass);
      const grid = el("div", {class:"fa-merge-grid"});
      for (const row of [["State","Old","Scaled","+ Key","Total"],["Mass z",2,z,"+1",z+1],["Sum a",8,a,"+10",a+10]]) {
        row.forEach((text, i) => grid.append(el(i ? "span" : "b", {text})));
      }
      picture.append(el("div", {class:"w-cap", text:"Required multiplier α = " + alpha + " · last value = 10"}), grid);
      const feedback = mass === 1 ? "The maximum stays at zero. Multiplying by 1 hides every rescaling bug. Raise the last score to reveal it." :
        fix === "both" ? "Both sums use the same scale. The output matches the full row." :
        fix === "none" ? "The old keys still carry their original weights. Shrink both sums before adding the last key." :
        fix === "z" ? "The denominator shrank while the old numerator stayed at 8. The output gives too much credit to the first two keys." :
        "The numerator shrank while the old mass stayed at 2. The denominator is too large.";
      readout.setAttribute("aria-live", "polite");
      readout.append(stat("Your a / z", output.toFixed(3), output === dense ? "good" : "bad"),
        stat("Dense result", dense.toFixed(3)), stat("Absolute error", Math.abs(output - dense).toFixed(3)), note(feedback));
    });
  }

  // Summarize each worker independently. Only the dense check sees the joined keys.
  function flashShards(root) {
    root.classList.add("fa-merge","fa-shards");
    const sum = xs => xs.reduce((a,b) => a+b, 0);
    function summarize(keys) {
      if (!keys.length) return {logZ:-Infinity, output:0};
      const peak = Math.max(...keys.map(([score]) => score));
      const weights = keys.map(([score]) => Math.exp(score-peak));
      const z = sum(weights);
      return {logZ:peak+Math.log(z), output:sum(keys.map(([,v],i) => v*weights[i]))/z};
    }
    frame(root, "Two shards · one query", {
      example: {label:"Shard inputs", options:[["tie","Equal scores"],["peak","B has 3× weight"],
        ["count","Three keys on B"],["mask","Mask B"],["empty","Mask all"]], value:"tie"},
      method: {label:"Merge rule", options:[["mean","Equal votes"],["size","Key count"],["lse","Log weights"]], value:"mean"},
      shift: {label:"Shift all scores", options:[[0,"None"],[1000,"+1,000"],[-1000,"−1,000"]], value:0},
    }, ({example,method,shift},picture,readout) => {
      const a = example === "empty" ? [] : [[shift,2]];
      const b = example === "mask" || example === "empty" ? [] : example === "count" ?
        [[shift,6],[shift,10],[shift,14]] : [[shift+(example==="peak" ? Math.log(3) : 0),10]];
      const shards = [a,b].map(keys => ({...summarize(keys), count:keys.length}));
      const peak = Math.max(...shards.map(s=>s.logZ));
      const weights = shards.map(s => !s.count ? 0 : method === "size" ? s.count :
        method === "lse" ? Math.exp(s.logZ-peak) : 1);
      const shares = weights.map(w => w/(sum(weights) || 1));
      const merged = sum(shards.map((s,i) => shares[i]*s.output));
      const dense = summarize([...a,...b]).output;
      const ok = Math.abs(merged-dense)<1e-9;
      const grid = el("div", {class:"fa-merge-grid"});
      const row = cells => cells.forEach((text,i) => grid.append(el(i ? "span" : "b",{text})));
      row(["Shard","Keys","Local","LSE","Share"]);
      shards.forEach((s,i)=>row([i?"B":"A",s.count,s.count?s.output:"–",
        s.count?Number(s.logZ.toFixed(2)):"−∞",pct(shares[i])]));
      picture.append(grid);
      const feedback = !a.length ? "Both shards are empty. Return zero without subtracting two infinities." :
        !b.length ? "B has no visible keys. Only A contributes." :
        !ok ? "Both local answers are correct. Which statistic measures how much weight each shard represents?" :
        example === "tie" ? "Equal weights hide the bug. Try giving B three times the weight." :
        method === "size" ? "Key count works for equal scores. Now try B with a higher score." :
        "A contributes 25% and B contributes 75%. A common score shift leaves these proportions unchanged.";
      readout.setAttribute("aria-live","polite");
      readout.append(stat("Your merge",merged.toFixed(3),ok?"good":"bad"),stat("Dense",dense.toFixed(3)),
        stat("Absolute error",Math.abs(merged-dense).toFixed(3)),note(feedback));
    });
  }

  function flashSchedule(root) {
    root.classList.add("fa-schedule");
    const ticks = values => values.map(n => [n, n + " ticks"]);
    frame(root, "FA3 · Find the idle ticks", {
      tiles: {label:"Tiles", options:[1,2,3,4].map(n => [n,n]), value:2},
      qk: {label:"QK", options:ticks([2,4,6]), value:4},
      soft: {label:"Softmax", options:ticks([2,3,4,6]), value:3},
    }, ({tiles, qk, soft}, picture, readout) => {
      const pv = 2;
      const serial = tiles * (qk + soft + pv);
      const starts = [];
      const lane = label => {
        const bar = el("div", {class:"fa-lane"});
        bar.style.gridTemplateColumns = "repeat(" + serial + ", 1fr)";
        picture.append(el("div", {class:"fa-lane-row"}, el("b", {text:label}), bar));
        return (op, i, start, length) => {
          const text = op + i + " · ticks " + start + "–" + (start + length);
          const block = el("span", {class:"fa-op-" + op, title:text, "aria-label":text});
          block.style.gridColumn = (start + 1) + " / span " + length;
          bar.append(block);
        };
      };
      picture.append(el("div", {class:"w-cap", text:"Each PV takes 2 ticks. Gray marks idle time."}));
      const sequential = lane("Serial"), matrix = lane("Matrix"), scalar = lane("Softmax");
      let time = qk;
      matrix("QK", 0, 0, qk);
      for (let i = 0; i < tiles; i++) {
        const base = i * (qk + soft + pv);
        sequential("QK", i, base, qk);
        sequential("S", i, base + qk, soft);
        sequential("PV", i, base + qk + soft, pv);
        scalar("S", i, time, soft);
        const ahead = i + 1 < tiles;
        if (ahead) matrix("QK", i + 1, time, qk);
        time += ahead ? Math.max(soft, qk) : soft;
        starts.push(time);
        matrix("PV", i, time, pv);
        time += pv;
      }
      picture.append(el("div", {class:"fa-key"}, ...[["QK","Scores"],["S","Softmax"],["PV","Values"]].map(
        ([op,text]) => el("span", {}, el("i", {class:"fa-op-" + op}), text))));
      const why = tiles === 1 ? "There is no next score tile. All three operations run in sequence." :
        soft === qk ? "The next scores and the current softmax finish together." :
        soft > qk ? "The matrix unit waits for the current softmax to produce weights." :
        "The weights are ready first. PV waits for the matrix unit to finish the next scores.";
      readout.setAttribute("aria-live", "polite");
      readout.append(stat("Serial", serial), stat("Pipelined", time), stat("Ticks saved", serial-time, "good"),
        note("PV starts at " + starts.join(", ") + ". " + why));
    });
  }

  function flashMemory(root) {
    root.classList.add("fa-memory");
    frame(root, "How much room do scores take?", {
      n: {label:"Tokens", options:[512,1024,2048,4096,8192,16384].map(n => [n, n.toLocaleString("en-US")]), value:4096},
      tile: {label:"Keys per tile", options:[16,32,64,128].map(n => [n, String(n)]), value:64},
      bytes: {label:"Score format", options:[[2,"FP16"],[4,"FP32"]], value:2},
    }, ({n, tile, bytes}, picture, readout) => {
      const mib = elements => (elements * bytes / 2**20) + " MiB";
      picture.append(el("div", {class:"w-cap", text:"One head · storage for a full score matrix"}));
      for (const length of [n/2, n]) {
        const bar = el("div", {class:"fa-meter"});
        bar.style.setProperty("--fill", (100 * (length/n)**2) + "%");
        picture.append(el("div", {class:"fa-memory-row"},
          el("span", {text:length.toLocaleString("en-US")}), bar, el("b", {text:mib(length**2)})));
      }
      readout.append(stat("Full scores", mib(n*n)), stat("One 64 × " + tile + " tile", (64*tile*bytes/1024) + " KiB", "good"),
        stat("Tiles in full matrix", (n*n / (64*tile)).toLocaleString("en-US")),
        note("Doubling the context takes four times as many scores. Each tile still has 64 query rows. This counts score storage alone."));
    });
  }

  function flashRescale(root) {
    root.classList.add("fa-rescale");
    frame(root, "FA4 · When does the shift move?", {
      tau: {label:"Rescale threshold τ", min:0, max:5, step:0.5, value:2},
    }, ({tau}, picture, readout) => {
      // One key per tile. Use the stored shift throughout, even on a skipped update.
      const scores = [6, 8, 9, 9.5, 10, 12], values = [2, 6, 10, 4, -1, 3];
      let shift = scores[0], z = 0, a = 0, changes = 0;
      const shifted = [], actions = [];
      scores.forEach((score, i) => {
        const move = score - shift > tau;
        if (move) {
          const alpha = Math.exp(shift - score);
          a *= alpha;
          z *= alpha;
          shift = score;
          changes++;
        }
        const w = Math.exp(score - shift);
        a += w * values[i];
        z += w;
        shifted.push(shift);
        actions.push(i === 0 ? "Init" : move ? "Move" : "Keep");
      });
      const grid = el("div", {class:"fa-grid fa-shifts"});
      for (const [label, cells] of [["Peak", scores], ["Value", values], ["Shift", shifted], ["Action", actions]]) {
        grid.append(el("b", {text:label}), ...cells.map((text,i) =>
          el("span", {class:actions[i] === "Move" ? "fa-active" : "", text})));
      }
      picture.append(el("div", {class:"w-cap", text:"One key per tile · outlined columns rescale the previous sums"}), grid);
      readout.append(stat("Rescales", changes + " of 5"), stat("Output a / z", (a / z).toFixed(4), "good"),
        stat("Log-sum-exp", (shift + Math.log(z)).toFixed(4)),
        note("The first key initializes the state. Each later peak must beat the stored shift by more than " + tau +
          " to move it. Change τ and check which results stay fixed."));
    });
  }

  // A single row with scalar values. Only the comparison target sees every key at once.
  function flashAttention(root, params) {
    if (params.mode === "shards") return flashShards(root);
    if (params.mode === "merge") return flashMerge(root);
    if (params.mode === "schedule") return flashSchedule(root);
    if (params.mode === "memory") return flashMemory(root);
    if (params.mode === "rescale") return flashRescale(root);
    const backward = params.mode === "backward";
    const keys = [1, -2, 0, 5, 2, -1];
    const values = [2, 6, -2, 4, 8, 1];
    const queries = [-1, 0, 1, -1, 1, 2];
    let step = 0;
    const mask = control({label: "Attention", options: [["full", "Full"], ["causal", "Causal"]], value: "full"}, reset);
    const row = control({label: "Query token", options: queries.map((_, i) => [i, "Q" + i]), value: 4}, reset);
    const width = control({label: "Tile width", options: [1, 2, 3].map(n => [n, n]), value: 2}, reset);
    const picture = el("div", {class: "w-picture fa-grid"});
    const stats = el("div", {class: "w-readout"});
    const caption = el("div", {class: "w-cap"});
    const who = el("p", {class: "fa-who"});
    const story = backward ? null : el("div", {class: "fa-step", "aria-live": "polite"});
    const feedback = el("div", {class: "fa-response", role: "status"});
    const button = (text, onclick) => el("button", {type: "button", text, onclick});
    const previous = button("Previous", () => move(-1));
    const next = button(backward ? "Next key" : "Next tile", () => move(1));
    const choices = backward ? ["Positive", "Negative", "Zero"] : ["Raise max", "Keep max", "Skip tile"];
    const answers = choices.map((label, i) => button(label, () => draw(i)));
    const intro = backward ? null : el("p", {class: "fa-intro",
      text: "Six tokens, numbered 0 to 5. Each token has a query (Q), a key (K) and a value (V), and here each is a single number. " +
        "Pick a query token: the widget computes that token's output, one row of attention. Its score with token j is Q × Kj (already scaled). " +
        "The keys are read one tile at a time, and only three numbers survive between tiles: m, z and a."});
    const legend = backward ? null : el("p", {class: "fa-legend",
      text: "m = largest score read so far. Each key read adds exp(score − m) to z and exp(score − m) × V to a. " +
        "Dense = the answer with every key at once. P = each read key's share of the weight, exp(score − m) ÷ z (· = not read yet)."});
    root.append(el("div", {class: "w-title", text: backward ? "Rebuild a gradient" : "Stream one query row"}), intro,
      el("div", {class: "w-controls"}, mask.wrap, row.wrap, backward ? null : width.wrap),
      who, caption, picture, story, stats, legend,
      note(backward ? "Predict the sign of dS for the outlined key. Use dO = 1." :
        "Predict what the outlined tile will do to m. Raise max: it holds a score above m. Keep max: no score above m. Skip tile: every key in it is masked (×)."),
      el("div", {class: "fa-actions"}, answers), feedback,
      el("div", {class: "fa-actions"}, previous, next, button("Reset", reset)));
    function reset() { step = 0; draw(); }
    function move(delta) { step += delta; draw(); }
    function draw(guess) {
      const q = row.read();
      const s = keys.map((k, j) => mask.read() === "causal" && j > q ? -Infinity : queries[q] * k);
      const peak = Math.max(...s);
      const sum = xs => xs.reduce((a, b) => a + b, 0);
      const lse = peak + Math.log(sum(s.map(x => Math.exp(x - peak))));
      const p = s.map(x => Math.exp(x - lse));
      const target = sum(p.map((w, j) => w * values[j]));
      const size = backward ? 1 : width.read();
      const start = step * size;
      const end = start + size;
      const total = keys.length / size;
      const done = step === total;
      const fixed = x => x.toFixed(3);
      const span = (i, n) => n === 1 ? "K" + i : `K${i}–K${i + n - 1}`;
      previous.disabled = step === 0;
      next.disabled = step >= total - (backward ? 1 : 0);
      answers.forEach(b => { b.disabled = done; });
      let correct, why, weights, shownMax;
      who.textContent = `Q${q} is the query of token ${q}, value ${queries[q]}. Each score is ${queries[q]} × K.` +
        (mask.read() === "causal" ? ` Causal: token ${q} may only look at tokens 0–${q}, so later keys are ×.` : " Full: it looks at all six tokens.");
      caption.textContent = backward ? `Key K${step} of K0–K5 · × is masked` :
        `${step} of ${total} tiles read · outlined = next tile · × = masked by the causal rule`;
      if (backward) {
        weights = p;
        const ds = p.map((w, j) => w * (values[j] - target));
        correct = ds[step] === 0 ? 2 : ds[step] > 0 ? 0 : 1;
        why = s[step] === -Infinity ? "Masked keys get zero probability and zero gradient." :
          `dS = P × (V − O) = ${fixed(p[step])} × (${values[step]} − ${fixed(target)}) = ${fixed(ds[step])}.`;
        stats.replaceChildren(stat("Saved LSE", fixed(lse)), stat("Output O", fixed(target)),
          stat("Σ dS", fixed(Math.abs(sum(ds))), "good"));
      } else {
        let m = -Infinity, z = 0, a = 0, last = null;
        for (let i = 0; i < start; i += size) {
          const tile = s.slice(i, i + size);
          const t = Math.max(m, ...tile);
          const scale = Math.exp(m - t);
          const old = m;
          z *= scale;
          a *= scale;
          let dz = 0, da = 0;
          for (let j = i; j < i + size; j++) {
            const w = Math.exp(s[j] - t);
            dz += w;
            da += w * values[j];
          }
          z += dz;
          a += da;
          m = t;
          last = {i, tile, old, t, scale, dz, da};
        }
        weights = s.map((x, j) => j < start ? Math.exp(x - m) / z : 0);
        shownMax = z ? m : "−∞";
        const t = Math.max(...s.slice(start, end));
        correct = t === -Infinity ? 2 : t > m ? 0 : 1;
        why = correct === 2 ? "Every key in this tile is masked, so m, z and a stay exactly as they are." :
          correct === 1 ? `Its largest score ${t} is not above m = ${m}, so the old sums keep their scale. Just add the new terms.` :
          start === 0 ? `This is the first tile, so m starts at its largest score, ${t}. There is nothing to rescale yet.` :
          `Its largest score ${t} is above m = ${m}. Before adding the tile, multiply old z and a by exp(${m} − ${t}) = ${fixed(Math.exp(m - t))}.`;
        const shown = xs => xs.map(x => x === -Infinity ? "×" : x).join(", ");
        story.textContent = !last ? "Nothing read yet: m = −∞, z = 0, a = 0. Press Next tile to read the first outlined tile." :
          (`Tile ${last.i / size + 1} read ${span(last.i, size)} (score${size > 1 ? "s" : ""} ${shown(last.tile)}). `) +
          (last.dz === 0 ? "All masked, so nothing changed." :
            last.old === -Infinity ? `First tile, so m = ${last.t} and there is nothing to rescale. ` :
            last.t > last.old ? `New max ${last.t} > ${last.old}, so old z and a were multiplied by exp(${last.old} − ${last.t}) = ${fixed(last.scale)} first. ` :
            `No score above m = ${last.t}, so nothing was rescaled. `) +
          (last.dz === 0 ? "" : `Its keys added ${fixed(last.dz)} to z and ${fixed(last.da)} to a, so the output is now a ÷ z = ${fixed(a / z)}.`);
        stats.replaceChildren(stat("m · max score", shownMax), stat("z · weight sum", fixed(z)), stat("a · weighted V", fixed(a)),
          stat("Output a ÷ z", z ? fixed(a / z) : "—", done ? "good" : ""), stat("Dense answer", fixed(target)));
      }
      picture.replaceChildren();
      function line(label, xs, bars = false) {
        picture.append(el("b", {text: label}));
        xs.forEach((x, j) => {
          const cell = el("span", {text: x, class: j >= start && j < end ? "fa-active" : ""});
          if (bars) cell.style.setProperty("--weight", (100 * weights[j]) + "%");
          picture.append(cell);
        });
      }
      line("Token", keys.map((_, j) => String(j)));
      line("K", keys);
      line(`Q×K`, s.map(x => x === -Infinity ? "×" : x));
      line("V", values);
      line("P", weights.map((w, j) => !backward && j >= start ? "·" : Math.round(100 * w) + "%"), true);
      feedback.classList.toggle("good", done || guess === correct);
      feedback.textContent = done ? `All tiles read: a ÷ z matches the dense answer. Backward saves LSE = m + log(z) = ${fixed(lse)}. Change the tile width or query and stream again.` :
        guess == null ? (backward ? "Compare V with the row output." : `Next up: ${span(start, size)}. Make a prediction, then press Next tile.`) :
        guess === correct ? "Correct. " + why :
        backward ? "Try again. A masked key contributes nothing. Otherwise use the sign of V − O." :
        `Try again. Find the largest unmasked score in the outlined tile and compare it with m = ${shownMax}. Skip only if every score is ×.`;
    }
    draw();
  }

  const WIDGETS = {
    quantum,
    "flash-attention": flashAttention,
    "thread-index": threadIndex,
    coalescing,
    "bank-conflicts": bankConflicts,
    occupancy,
    roofline,
    divergence,
    reduction,
    tiling,
    streams,
    formats,
    "block-scale": blockScale,
  };

  // "name key=value key=value" on the block's first line (more key=value lines may follow).
  function parse(text) {
    const words = text.trim().split(/\s+/);
    const name = words.shift() || "";
    const params = {};
    for (const word of words) {
      const at = word.indexOf("=");
      if (at > 0) params[word.slice(0, at)] = word.slice(at + 1);
    }
    return { name, params };
  }

  function draw() {
    for (const code of document.querySelectorAll("pre > code.language-widget:not([data-drawn])")) {
      const { name, params } = parse(code.textContent);
      const build = WIDGETS[name];
      code.dataset.drawn = build ? "done" : "unknown";
      if (!build) continue;
      const root = el("div", { class: "widget", "data-widget": name });
      try {
        build(root, params);
        code.parentElement.replaceWith(root);
      } catch (error) {
        code.dataset.drawn = "failed";
        console.error(`widget ${name}`, error);
      }
    }
  }

  let queued = false;
  new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      if (document.querySelector("pre > code.language-widget:not([data-drawn])")) draw();
    });
  }).observe(document.documentElement, { childList: true, subtree: true });
  draw(); // blocks already on the page when this script runs

  return { names: Object.keys(WIDGETS), draw, quantize, FORMATS };
})();
