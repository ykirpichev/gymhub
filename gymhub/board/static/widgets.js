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
    } else if (p.mode === "sites") {
      title = "Two sites · Compare molecular shapes";
      specs = {
        coupling: { label: "Model", value: 1, options: [[1, "Shape A"], [0.6, "Shape B"]] },
        state: { label: "Preparation", value: "+", options: [["+", "Equal signs"], ["-", "Opposite signs"], ["L", "Left only"]] },
        basis: { label: "Readout", value: "site", options: [["site", "Site"], ["energy", "Energy"]] },
      };
      trace = ({ state, basis }) => {
        const input = state === "L" ? [1, 0] : [s, state === "+" ? s : -s];
        return [[basis === "energy" ? "Energy" : "Site", basis === "energy" ? h(input) : input]];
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
      if (p.mode === "sites") {
        // K = 2I − tX has the same eigenvectors at both couplings. Only the bit labels change.
        const t = values.coupling, energy = values.basis === "energy";
        picture.append(el("div", { class: "w-readout", "aria-live": "polite" },
          stat("Coupling", "t = " + fmt(t)),
          stat("Bit 0", energy ? "E = " + fmt(2 - t) : "Left"),
          stat("Bit 1", energy ? "E = " + fmt(2 + t) : "Right")));
        picture.append(note(energy ? "H applied before readout. The amplitudes are now in the energy basis."
          : "Direct readout. A click tells you which site was detected."));
      }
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

  function cmosInverter(root, p) {
    frame(root, "CMOS inverter · 1 V supply", {
      input: {label: "Input step", value: num(p, "input", 1), options: [[1, "Low → High"], [0, "High → Low"]]},
      r: {label: "On resistance", value: num(p, "r", 4), min: 1, max: 10, show: v => v + " kΩ"},
      c: {label: "Load", value: num(p, "c", 20), min: 5, max: 60, step: 5, show: v => v + " fF"},
    }, ({input, r, c}, picture, readout) => {
      const tau = r * c, half = tau * Math.LN2;
      const ink = "var(--d-a-ink)", muted = "var(--muted)";
      const diagram = svg("svg", {viewBox: "0 0 190 200", width: 190, role: "img",
        "aria-label": input ? "nMOS closed to ground, pMOS open" : "pMOS closed to VDD, nMOS open"});
      const label = (x, y, value, fill = muted, anchor = "middle") =>
        svg("text", {x, y, fill, "text-anchor": anchor, "font-size": 13}, value);
      const line = (d, stroke, width = 2) => svg("path", {d, stroke, fill: "none", "stroke-width": width});
      diagram.append(label(94, 16, "VDD"), label(94, 196, "GND"),
        line("M73 24H115 M73 177H115 M94 100H158 M158 100V130 M144 130H172 M144 136H172 M158 136V177H115", muted),
        label(158, 93, "Out", ink), label(176, 153, "C"));
      for (const [name, y, on] of [["pMOS", 60, !input], ["nMOS", 140, input]]) {
        const color = on ? ink : muted;
        diagram.append(label(5, y, name, color, "start"), label(5, y+16, on ? "closed" : "open", color, "start"),
          line(`M94 ${y-14}V${y < 100 ? 24 : 100} M94 ${y+14}V${y < 100 ? 100 : 177} M94 ${y+14}l${on ? 0 : -18} -28`, color, on ? 3 : 2));
        for (const cy of [y-14, y+14]) diagram.append(svg("circle", {cx: 94, cy, r: 3, fill: color}));
      }
      // Keep the same time scale when doubling the example load from 20 to 40 fF.
      const end = tau <= 25 ? 100 : tau <= 180 ? 500 : 1500;
      const x = t => 46 + 240 * t / end;
      const plot = svg("svg", {viewBox: "0 0 306 200", width: 306, role: "img",
        "aria-label": `Output ${input ? "falls" : "rises"} through 0.5 V after ${fmt(half)} ps`});
      for (const v of [0, 0.5, 1]) {
        const y = 158 - 128 * v;
        plot.append(label(38, y+4, v+" V", muted, "end"), line(`M46 ${y}H286`, "var(--line)", 1));
      }
      const points = Array.from({length: 161}, (_, i) => {
        const t = i * end / 160, decay = Math.exp(-t / tau);
        return `${x(t)},${158 - 128 * (input ? decay : 1 - decay)}`;
      });
      plot.append(label(46, 15, "Output voltage", ink, "start"),
        line("M" + points.join("L"), ink, 3),
        svg("path", {d: `M${x(half)} 94V158`, stroke: muted, "stroke-dasharray": "4 3"}),
        svg("circle", {cx: x(half), cy: 94, r: 5, fill: ink}),
        label(46, 178, "0"), label(166, 178, end/2), label(286, 178, end), label(166, 198, "Time (ps)"));
      picture.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;justify-content:space-evenly";
      picture.append(diagram, plot);
      readout.setAttribute("aria-live", "polite");
      readout.append(stat("Final output", input ? "0 V" : "1 V"), stat("Time constant", tau+" ps"),
        stat("Half-swing delay", fmt(half)+" ps"), note(input ? "The nMOS discharges the load." : "The pMOS charges the load."));
    });
  }

  // Shared, high-contrast instruments. Enlarge lettering on narrow screens by
  // shortening the plot, keeping the labels at the same size in viewBox units.
  function scope(root, height, description) {
    const width = (root.clientWidth || window.innerWidth) < 510 ? 345 : 570;
    const chart = svg("svg", {viewBox:`0 0 ${width} ${height}`, role:"img", "aria-label":description, class:"gd-scope"});
    function line(d, color, weight=1, dash=null) {
      chart.append(svg("path",{d,stroke:color,"stroke-width":weight,"stroke-dasharray":dash,fill:"none","stroke-linejoin":"round","stroke-linecap":"round"}));
    }
    function label(x,y,value,color="#bdcfe0",anchor="middle",size=13) {
      chart.append(svg("text",{x,y,fill:color,"text-anchor":anchor,"font-size":size},value));
    }
    function box(x,y,w,h,fill,rx=3) {
      chart.append(svg("rect",{x,y,width:w,height:h,fill,rx}));
    }
    const dot = (cx,cy,fill,r=4) => chart.append(svg("circle",{cx,cy,fill,r}));
    root.replaceChildren(chart);
    return {width,line,label,box,dot};
  }

  function counterWaves(host,en,reset,counts,firstFull) {
    const {width,line,label,box} = scope(host,200,"Ideal clock and inputs, followed by both post-edge count bits. Counts: "+counts.join(", "));
    const pitch = (width-70)/counts.length;
    const x = i => 58 + pitch*i;
    if (firstFull) box(x(firstFull-1),7,pitch,186,"#91623555");
    counts.forEach((_,i)=>{
      line(`M${x(i)} 26V190`,"#58738d",1,"2 4");
      label(x(i)+pitch/2,20,i+1,i+1===firstFull ? "#ffa852" : "#b3c5d9");
    });
    label(12,20,"Edge","#b3c5d9","start",11);
    const signals = [
      ["CLK",null,"#d5dfef"],["EN",en,"#bb9bff"],["RST",reset,"#ffbc6e"],
      ["Q1",counts.map(q=>q>>1),"#55dfc5"],["Q0",counts.map(q=>q&1),"#78bdff"]
    ];
    signals.forEach(([name,values,color],j)=>{
      const y = 47+j*34;
      label(12,y-3,name,color,"start",13);
      line(`M48 ${y}H${width-11}`,"#263c55");
      let d = `M48 ${y - (j<3 && values?.[0] ? 16 : 0)}`;
      counts.forEach((_,i)=>{
        if (j===0) d += ` H${x(i)}v-16h${pitch/2}v16`;
        else d += ` H${x(i)+(j<3 ? -pitch*.18 : pitch*.08)}V${y-16*values[i]}`;
      });
      line(d+` H${x(counts.length)}`,color,2.3);
    });
  }

  function clockWindow(root) {
    frame(root,"Clock skew · find the safe interval",{
      skew:{label:"Capture skew",min:-40,max:40,value:0,show:s=>s+" ps"},
      period:{label:"Period",min:460,max:540,value:500,show:t=>t+" ps"},
      buffer:{label:"Data path",options:[[0,"Original"],[1,"Buffered (+6 / +9 ps)"]],value:0}
    },({skew,period,buffer},picture,readout)=>{
      const early = 45 + 6*buffer, late = 430 + 9*buffer;
      const low = late + 60 - period, high = early - 50;
      const setup = skew-low, hold = high-skew;
      const {width,line,label,box,dot} = scope(picture,204,`Skew ${skew} ps. Setup slack ${setup} ps. Hold slack ${hold} ps.`);
      const x = t => 28+(width-56)*(t+60)/120;
      const good="#56e2bd", bad="#ff977c";
      const rows=[["Setup",low,60,setup],["Hold",-60,high,hold],["Both",low,high,Math.min(setup,hold)]];
      rows.forEach(([name,l,r,slack],i)=>{
        const y = 42+i*53;
        label(16,y-15,name,"#d2e5fb","start");
        label(width-16,y-15,l>r ? "No overlap" : i===0 ? `s ≥ ${l} ps` : i===1 ? `s ≤ ${r} ps` : `${l} to ${r} ps`,slack<0 ? bad : good,"end");
        box(x(-60),y-5,x(60)-x(-60),10,"#573a42");
        if(l<=r) box(x(l),y-5,Math.max(2,x(r)-x(l)),10,"#217862");
        line(`M${x(skew)} ${y-9}v18`,"white",1.5);
        dot(x(skew),y,slack<0 ? bad : good,4.5);
      });
      for (let s=-60;s<=60;s+=30) {
        line(`M${x(s)} 160v5`,"#8aa6c5");
        label(x(s),180,s);
      }
      label(width/2,198,"Capture skew (ps)","#b4c8dc","middle",11);
      readout.append(stat("Setup slack",setup+" ps",setup<0?"bad":"good"),stat("Hold slack",hold+" ps",hold<0?"bad":"good"),
        note(low>high ? "No skew satisfies both checks. Try a longer period." :
          setup<0 ? "Capture later to give the slow path more time." : hold<0 ? "Capture earlier to protect the old value." :
          "Both checks pass. Try to maximize the smaller margin."));
    });
  }

  // Plot the discarded fraction directly, including the distance to each neighbor.
  function roundingScale(host,raw,unit,base,round) {
    const t = raw/unit-base;
    const {width,line,label,dot,box} = scope(host,112,`${raw/unit} rounds to ${round}. Left candidate ${base}, right candidate ${base+1}.`);
    const x = k => 50+k*(width-100);
    const chosen = round-base;
    const color = "#58e1c5";
    box(x(chosen/2),42,(width-100)/2,25,"#1a4b50",5);
    line(`M${x(0)} 55H${x(1)}`,"#91aac7",1.5);
    for(let i=0;i<=unit;i++) {
      const h = i===unit/2 ? 12 : i%2===0 ? 7 : 4;
      line(`M${x(i/unit)} ${55-h}v${h*2}`,"#a2bcd6");
    }
    for(let k=0;k<2;k++) {
      dot(x(k),55,k===chosen ? color : "#9eb5cd",5);
      label(x(k),88,base+k,k===chosen ? color : "#9eb5cd","middle",16);
      label(x(k),104,k===chosen ? "KEPT" : "OTHER",k===chosen ? color : "#9eb5cd","middle",10);
    }
    label(x(.5),88,t===.5 ? "TIE" : "½","#e2edff","middle",12);
    line(`M${x(t)} 28V55`,"#ffbf74",2);
    dot(x(t),55,"#ffbf74");
    label(x(t),20,raw/unit,"#ffbf74","middle",15);
  }

  function counterTrace(root, p) {
    const en = [1, 0, 1, 1, 1, 1, 1, 0], reset = [0, 0, 0, 0, 0, 1, 0, 0];
    const mode = control({label: "At the fourth event", value: p.mode, options: [
      ["saturate", "Stay at 3"], ["wrap", "Wrap to 0"]]}, draw);
    const waves = el("div");
    const grid = el("div", {class: "w-picture counter-grid"});
    const summary = el("p", {class: "w-readout w-note", "aria-live": "polite"});
    root.append(el("div", {class: "w-title", text: "Event counter · starts at 00"}), mode.wrap, grid, waves, summary);
    grid.append(el("span", {text: "Edge"}), ...en.map((_, i) => el("span", {text: i+1})));
    for (const [name, row] of [["en", en], ["reset", reset]]) {
      grid.append(el("span", {text: name}));
      row.forEach((value, i) => {
        const button = el("button", {type: "button", "aria-label": name+" at edge "+(i+1),
          "aria-pressed": String(!!value), text: value, onclick() {
            row[i] ^= 1;
            button.textContent = row[i];
            button.setAttribute("aria-pressed", String(!!row[i]));
            draw();
          }});
        grid.append(button);
      });
    }
    const outputs = en.map(() => el("b"));
    grid.append(el("span", {text: "Q1 Q0"}), ...outputs);
    function draw() {
      let count = 0, firstFull = 0;
      outputs.forEach((out, i) => {
        if (reset[i]) count = 0;
        else if (en[i]) {
          if (count === 3 && !firstFull) firstFull = i + 1;
          count = mode.read() === "wrap" ? (count + 1) % 4 : Math.min(3, count + 1);
        }
        out.textContent = count.toString(2).padStart(2, "0");
        out.classList.toggle("at-limit", firstFull === i+1);
      });
      counterWaves(waves,en,reset,outputs.map(node=>parseInt(node.textContent,2)),firstFull);
      summary.textContent = firstFull ? `Edge ${firstFull} tries to count past 3. The output ${mode.read() === "wrap" ? "wraps to 00" : "stays at 11"}.` :
        "No enabled edge tries to count past 3. Both policies give the same trace.";
    }
    draw();
  }

  // Switch-level and register-level views of the same counter.
  function logicLab(root, p) {
    const nand = p.mode === "nand";
    const actions = el("div", {class: "w-steprow"});
    const picture = el("div", {class: "w-picture"});
    const status = el("div", {class: "w-readout", "aria-live": "polite"});
    root.append(el("div", {class:"w-title", text: nand ? "Trace the conducting path" : "One clock edge at a time"}), actions, picture, status);
    let a = 1, b = 0, q = 0, cycle = 0;
    const bits = n => n.toString(2).padStart(2,"0");
    const next = () => b ? 0 : Math.min(3, q + a);
    const A = el("button", {type:"button", onclick(){ a ^= 1; draw(); }});
    const B = el("button", {type:"button", onclick(){ b ^= 1; draw(); }});
    actions.append(A,B);
    if (!nand) actions.append(el("button", {type:"button", text:"Clock ↑", onclick(){ q = next(); cycle++; draw(); }}),
      el("button", {type:"button", text:"Restart", onclick(){ q = cycle = b = 0; a = 1; draw(); }}));
    function draw() {
      A.textContent = (nand ? "A" : "Enable") + " = " + a;
      B.textContent = (nand ? "B" : "Reset") + " = " + b;
      A.setAttribute("aria-pressed", String(!!a));
      B.setAttribute("aria-pressed", String(!!b));
      const blue = "var(--d-a-ink)", green = "var(--d-b-ink)", muted = "var(--muted)";
      const panel = svg("svg", {viewBox: nand ? "0 0 400 282" : "0 0 460 188", width:nand ? 440 : 560, role:"img"});
      const label = (x,y,value,fill = "var(--text)",size = 15) =>
        panel.append(svg("text",{x,y,fill,"font-size":size,"text-anchor":"middle","font-weight":550},value));
      const wire = (d,color=muted,width=2) => panel.append(svg("path",{d,stroke:color,fill:"none","stroke-width":width,"stroke-linejoin":"round","stroke-linecap":"round"}));
      if (nand) {
        const high = !(a && b);
        const up = high ? green : muted, down = high ? muted : blue;
        panel.setAttribute("aria-label",`NAND with A=${a}, B=${b}. Output ${+high} connected to ${high ? "VDD" : "ground"}`);
        label(173,19,"VDD · 1 V",up);
        wire("M96 32H250",up);
        wire("M96 105H250 M173 105V121H297",high ? up : down,3);
        function contact(x,y,enabled,color,name,tx) {
          const ink = enabled ? color : muted;
          wire(`M${x} ${y-29}v17 M${x} ${y+29}v-17 M${x} ${y+12}l${enabled?0:-16} -24`,ink,enabled?3:1.6);
          for (const cy of [y-12,y+12]) panel.append(svg("circle",{cx:x,cy,r:3,fill:ink}));
          label(tx,y-1,name,ink,14);
          label(tx,y+14,enabled ? "closed" : "open",ink,12);
        }
        contact(96,68,!a,green,"p(A)",42);
        contact(250,68,!b,green,"p(B)",302);
        for (const [x,on] of [[96,!a],[250,!b]]) wire(`M${x} 32V39 M${x} 97V105`, on ? green : muted);
        contact(173,150,a,blue,"n(A)",113);
        contact(173,208,b,blue,"n(B)",113);
        wire("M173 237V247 M152 247H194 M160 253H186 M168 259H178",down);
        label(173,278,"GND",down,13);
        panel.append(svg("circle",{cx:173,cy:121,r:4,fill:high?up:down}),
          svg("rect",{x:294,y:99,width:93,height:44,rx:9,fill:high?"var(--d-b)":"var(--d-a)"}));
        label(340,127,"Y = "+Number(high),high ? green : blue,18);
        status.replaceChildren(note(high ? `High through ${!a&&!b ? "both parallel branches" : !a ? "p(A)" : "p(B)"}. The series path to ground is broken.` :
          "Low through n(A) and n(B) in series. Both upper branches are open."));
      } else {
        panel.setAttribute("aria-label",`Count ${q}, next value ${next()} at rising edge`);
        wire("M27 86H64 M56 81L65 86L56 91 M214 86H271 M263 81L272 86L263 91 M398 86H441 M433 81L442 86L433 91",blue,2.5);
        wire("M420 86V150H27V86",blue,2.5);
        wire("M139 25V51 M335 25V51",muted);
        label(139,16,`en ${a}   reset ${b}`,muted,14);
        label(335,16,"Clock ↑",muted,14);
        for (const [x,w,t,v,k] of [[65,149,"Next count",bits(next()),"b"],[272,126,"Register",bits(q),"a"]]) {
          panel.append(svg("rect",{x,y:51,width:w,height:70,rx:10,fill:`var(--d-${k})`,stroke:`var(--d-${k}-ink)`}));
          label(x+w/2,75,t,`var(--d-${k}-ink)`);
          label(x+w/2,105,v,`var(--d-${k}-ink)`,24);
        }
        label(243,73,"D",green);
        label(420,73,"Q",blue);
        label(230,173,"Feedback · current count",blue,14);
        status.replaceChildren(stat("Clock edges",cycle),stat("Now",q),stat("Next edge",next()),note(b ? "Reset wins on the next edge." :
          !a ? "Disabled. The register will keep its current bits." : q===3 ? "Full. Another box leaves the count at 11." : "Enabled. The next edge will count one box."));
      }
      picture.replaceChildren(panel);
    }
    draw();
  }

  // The teaching format's operands and all exact products are dyadic and
  // small enough for these additions to be exact in binary64.
  function miniValue(n) {
    const e = (n>>3)&15;
    return e === 0 || e === 15 ? 0 : (n&128 ? -1 : 1)*(8+(n&7))*2**(e-10);
  }

  function fusedPath(root) {
    function pack(v) {
      if (Math.abs(v)<1/64) return 0;
      let nearest = 8;
      for (let i=9;i<=119;i++) {
        const d = Math.abs(miniValue(i)-Math.abs(v));
        const best = Math.abs(miniValue(nearest)-Math.abs(v));
        if (d<best || (d===best && i%2===0)) nearest=i;
      }
      return v<0 ? -miniValue(nearest) : miniValue(nearest);
    }
    const cases = [
      [1.25,1.25,-1.5,"The early round removes the residual."],
      [0.015625,0.5,0.015625,"The split product flushes before addition."],
      [240,2,-240,"The split product saturates before subtraction."],
      [1.5,1.5,-1.25,"The product is exactly representable. Both paths agree."]
    ];
    frame(root,"Two datapaths · one extra rounding point",{
      example:{label:"Experiment",value:0,options:[[0,"Cancellation"],[1,"Tiny product"],[2,"Clipping"],[3,"Exact product"]]}
    },({example},picture,readout)=>{
      const [a,b,c,reason] = cases[example];
      const p=a*b, mid=pack(p), fused=pack(p+c), split=pack(mid+c);
      const {width,line,label,box} = scope(picture,283,`Fused result ${fused}. Split result ${split}.`);
      const center=width/2, l=width*.255, r=width*.745;
      const teal="#58e1c5", gold="#ffbc70";
      label(center,24,`${a} × ${b} = ${p}`,"#edf6ff","middle",15);
      for (const [x,name,v,out,color] of [[l,"FUSED",p,fused,teal],[r,"SPLIT",mid,split,gold]]) {
        line(`M${center} 34V43H${x}V48`,color,1.7);
        label(x,62,name,color,"middle",12);
        const block = (y,t,desc) => {
          box(x-width*.216,y,width*.432,46,x===l?"#163f48":"#443439",8);
          label(x,y+16,desc,color,"middle",11);
          label(x,y+36,t,"#f7fcff","middle",15);
        };
        block(71,v,x===l ? "Keep full product" : "Pack to 8 bits");
        line(`M${x} 117v30 M${x} 193v25`,color,2);
        block(147,v+c,c<0 ? "Subtract "+(-c) : "Add "+c);
        block(218,out,"Final pack");
      }
      readout.append(stat("Fused",fused),stat("Split",split),stat("Difference",fused-split),note(reason));
    });
  }

  function miniFloat(root) {
    const inputs = [0x3a,0x3a];
    const picture = el("div",{class:"w-picture"});
    const status = el("div",{class:"w-readout","aria-live":"polite"});
    const presets = el("div",{class:"w-steprow"});
    const hex = n => "0x"+n.toString(16).toUpperCase().padStart(2,"0");
    const value = miniValue;
    const samples = [["Tie ↓",58,58],["Tie ↑",57,60],["Carry",57,62],["Negative",188,60],["Overflow",119,64],["Tiny",8,48]];
    root.append(el("div",{class:"w-title",text:"Inside an 8-bit multiplier"}),presets,picture,status);
    for (const [name,a,b] of samples) {
      presets.append(el("button",{type:"button",text:name,onclick(){ inputs[0]=a; inputs[1]=b; draw(); }}));
    }
    const grid = el("div",{class:"mf-bits"});
    picture.append(grid);
    for(const [n,t] of [[1,""],[1,"S"],[4,"Exponent"],[3,"Fraction"]])
      grid.append(el("span",{text:t,style:"grid-column:span "+n}));
    const rows = ["A","B","Y"].map((name,i)=>{
      grid.append(el("strong",{text:name}));
      const bits = Array.from({length:8},(_,j)=>el(i===2?"b":"button",{
        class:"mf-field"+(j===0?0:j<5?1:2),...(i===2 ? {} : {type:"button","aria-label":name+" bit "+(7-j),
          onclick(){ inputs[i] ^= 1<<(7-j); draw(); }})}));
      grid.append(...bits);
      return bits;
    });
    const flow = el("div",{class:"mf-flow"});
    const scale = el("div");
    picture.append(flow,scale);
    function draw() {
      const [a,b] = inputs;
      samples.forEach(([,x,y],i) => presets.children[i].setAttribute("aria-pressed",String(x===a && y===b)));
      const m = 8+(a&7), n = 8+(b&7), raw = m*n;
      const wide = raw >= 128, unit = wide ? 16 : 8;
      const e = ((a>>3)&15)+((b>>3)&15)-7+Number(wide);
      const base = Math.floor(raw/unit), remainder = raw%unit;
      const tie = remainder*2 === unit;
      const round = base + Number(remainder*2>unit || (tie && base%2));
      const finalE = e + Number(round===16);
      const zero = !value(a) || !value(b);
      const magnitude = zero || e<1 ? 0 : finalE>14 ? 119 : (finalE<<3) | (round&7);
      const y = magnitude ? magnitude | ((a^b)&128) : 0;
      if (zero || e<1 || finalE>14) scale.replaceChildren();
      else roundingScale(scale,raw,unit,base,round);
      const words = [a,b,y];
      rows.forEach((row,i)=>row.forEach((cell,j)=>{
        const bit = (words[i]>>(7-j))&1;
        cell.textContent=bit;
        if (i!==2) cell.setAttribute("aria-pressed",String(!!bit));
      }));
      flow.replaceChildren(...(zero ? [["Zero input","Bypass"]] : [
        ["Multiply",`${m} × ${n} = ${raw}`],["Normalize",`${raw} ÷ ${unit}`],["Round", e<1 ? "Flush" : `${raw/unit} → ${round}`],
      ]).map(([t,v])=>stat(t,v)));
      const reason = zero ? "Exponent 0 or 15 maps to zero." : e<1 ? "Below the smallest normal. Flush to zero before rounding." :
        finalE>14 ? "The exponent exceeds 14. Saturate the magnitude at 240." :
        round===16 ? "Rounding carries out. Store 8 and raise the exponent by one." :
        tie ? "Exactly halfway. The even integer wins." : remainder ? "Choose the nearest integer." : "No bits lost. The product is exact.";
      status.replaceChildren(...words.map((v,i)=>stat(["A","B","Product"][i]+" · "+hex(v),value(v))),
        note(`Exact product = ${value(a)*value(b)}. ${reason}`));
    }
    draw();
  }

  function multiplierPipeline(root, params) {
    const elastic = params.mode === "elastic";
    const actions = el("div",{class:"w-steprow"}), picture = el("div",{class:"w-picture mf-flow"}),
      status = el("div",{class:"w-readout","aria-live":"polite"});
    const timeline = el("div",{class:"mf-history","aria-label":"Last five edges"});
    let ready, valid, slots, cycle, issued, received, history;
    function reset() {
      ready = valid = true;
      slots = [null,null]; cycle = issued = received = 0; history = [];
      draw();
    }
    const source = el("button",{type:"button",onclick(){valid=!valid; draw();}});
    const sink = el("button",{type:"button",onclick(){ready=!ready; draw();}});
    const blocked = () => slots[1]!=null && !ready;
    const canAccept = () => !blocked() || (elastic && slots[0]==null);
    function step() {
      cycle++;
      const stalled = blocked(), delivered = stalled ? null : slots[1];
      if (delivered!=null) received++;
      const incoming = canAccept() ? (valid ? ++issued : null) : slots[0];
      slots = [incoming,stalled ? slots[1] : slots[0]];
      history.push([cycle, ...slots, delivered, stalled]);
      if (history.length > 5) history.shift();
      draw();
    }
    function draw() {
      source.textContent = "Input valid = "+Number(valid);
      source.disabled = !canAccept() && valid;
      sink.textContent = "Output ready = "+Number(ready);
      picture.replaceChildren(stat("1 · Multiply",slots[0] ? "#"+slots[0] : "Empty"),stat("2 · Pack",slots[1] ? "#"+slots[1] : "Empty"));
      timeline.replaceChildren();
      ["Edge","Multiply","Pack","Delivered"].forEach((name,row)=>{
        timeline.append(el("span",{text:name}));
        for (let i=0;i<5;i++) {
          const entry = history[i], id = entry?.[row];
          const tone = row && id ? "w-tone"+((id-1)%3) : "";
          timeline.append(el("b",{class:tone+(entry?.[4] ? " held" : ""),
            text: id ? (row ? "#" : "")+id : entry ? "–" : "·"}));
        }
      });
      status.replaceChildren(stat("Edges",cycle),stat("Input ready",Number(canAccept())),stat("Delivered",received),
        note(blocked() && canAccept() ? "The output is held. The empty first stage can still accept a word." :
          blocked() ? "Stalled. Both stages hold their values until the receiver is ready." :
          `Next edge · ${valid ? "accept #"+(issued+1) : "insert a bubble"}${slots[1] ? ", deliver #"+slots[1] : ""}.`));
    }
    actions.append(source,sink,el("button",{type:"button",text:"Clock ↑",onclick:step}),el("button",{type:"button",text:"Reset",onclick:reset}));
    root.append(el("div",{class:"w-title",text:elastic ? "Elastic pipeline · independent enables" : "Two pipeline registers · one shared enable"}),actions,picture,timeline,status);
    reset();
  }

  // Planar enhancement-mode nMOS, shown at two rail voltages with the body tied to ground.
  function mosSection(root) {
    frame(root,"Under the gate · planar nMOS",{
      gate:{label:"Gate voltage",value:0,options:[[0,"0 V · low"],[1,"1 V · high"]]},
      drain:{label:"Drain voltage",value:0.1,options:[[0.1,"0.1 V"],[0,"0 V"]]},
    },({gate,drain},picture,readout)=>{
      const flows = gate && drain;
      const panel = svg("svg",{viewBox:"0 0 460 244",width:560,role:"img",
        "aria-label":`Planar nMOS, gate at ${gate} volts, ${gate ? "electron channel joins source and drain" : "no conducting channel"}. ${flows ? "Electrons move from source to drain." : "No net current in this model."}`});
      const ink = k => `var(--d-${k}-ink)`;
      const box = (x,y,width,height,k,rx=5)=>panel.append(svg("rect",{x,y,width,height,rx,fill:`var(--d-${k})`,stroke:ink(k)}));
      const label = (x,y,t,k,size=15)=>panel.append(svg("text",{x,y,"text-anchor":"middle",fill:k ? ink(k) : "var(--text)","font-size":size,"font-weight":550},t));
      const wire = (d,color="var(--muted)")=>panel.append(svg("path",{d,stroke:color,"stroke-width":2,fill:"none"}));
      box(9,105,442,128,"c",9);
      box(35,105,102,63,"a");
      box(323,105,102,63,"a");
      label(86,85,"Source · 0 V");
      label(374,85,`Drain · ${drain} V`);
      wire("M86 90V105 M374 90V105 M230 23V40");
      label(86,143,"n+","a",18);
      label(374,143,"n+","a",18);
      label(230,217,"p-type silicon · body at 0 V","c");
      box(137,40,186,37,"b");
      label(230,19,`Gate · ${gate} V`);
      label(230,64,"Conductor","b");
      box(137,78,186,26,"a",1);
      label(230,96,"Insulator","a",14);
      if (gate) {
        box(137,105,186,23,"b",1);
        for(let i=0;i<11;i++) {
          label(150+16*i,122,"−","b");
          label(150+16*i,76,"+","b",12);
        }
        if(flows) wire("M164 148H296L285 140 M296 148L285 156",ink("b"));
        label(230,180,flows ? "Electron flow" : "Channel · no net flow","b",14);
      } else {
        label(230,139,"No channel","c");
        for(let i=0;i<6;i++) label(155+30*i,165,"+","c",17);
      }
      picture.style.textAlign="center";
      picture.append(panel);
      readout.replaceChildren(stat("Channel",gate ? "Present" : "Absent"),stat("Net current",flows ? "Conducting" : "Zero"),
        note(!gate ? "The source and drain are separated by p-type material. This switch model ignores leakage." :
          flows ? "Electrons travel toward the higher drain voltage. Conventional current points in the opposite direction." :
          "The gate creates a channel, but equal terminal voltages give no net flow."));
    });
  }

  // Distributed GPU lab
  function distributedGpu(root, {mode}) {
    const title = el("span");
    const picture = el("div", {class: "w-picture"});
    const note = el("div", {class: "w-readout", "aria-live": "polite"});
    const controls = el("div", {class: "dg-controls"});
    function layout(heading, kind) {
      root.append(el("div", {class: "dg-title"}, el("b", {}, heading), title), picture, controls, note);
      picture.classList.add(kind);
    }

    if (mode === "ring") {
      layout("Ring all-reduce", "dg-ring");
      const ranks = [0, 1, 2, 3];
      const cards = ranks.map(r => el("div", {class: "dg-card"}, el("b", {}, `Rank ${r}`), el("div")));
      const arrow = text => el("span", {"aria-hidden": true}, text);
      picture.append(cards[0], arrow("→"), cards[1], arrow("↑"), arrow(""), arrow("↓"),
        cards[3], arrow("←"), cards[2]);
      let step = 0;
      const back = el("button", {type: "button", onclick: () => show(step - 1)}, "Back");
      const next = el("button", {type: "button", onclick: () => show(step === 6 ? 0 : step + 1)});
      const count = el("span");
      controls.append(back, count, next);
      function show(n) {
        step = n;
        back.disabled = !step;
        next.textContent = step === 6 ? "Reset" : "Next";
        count.textContent = `${step} / 6`;
        title.textContent = !n ? "Start" : n <= 3 ? "Reduce-scatter" : "All-gather";
        let data = ranks.map(r => ranks.map(c => (r + 1) * (c + 1)));
        const touched = [];
        let event = "Follow the arrows. Each rank sends one chunk clockwise per step.";
        for (let t = 0; t < n; t++) {
          // All sends read from the previous round, even when the receiver also sends.
          const previous = data;
          data = previous.map(row => row.slice());
          for (const r of ranks) {
            const dest = (r + 1) % 4;
            const c = (r + (t >= 3 ? 1 : 0) - t % 3 + 4) % 4;
            const value = previous[r][c];
            data[dest][c] = t < 3 ? previous[dest][c] + value : value;
            touched[dest] = c;
            if (!dest) event = `Rank 0 receives chunk ${c} from rank 3. ` + (t < 3
              ? `Add ${previous[0][c]} + ${value} = ${data[0][c]}.` : `Copy ${value} into slot ${c}.`);
          }
        }
        cards.forEach((card, r) => card.lastChild.replaceChildren(...data[r].map((v, c) =>
          el("span", {class: touched[r] === c ? "dg-hot" : "", title: `Chunk ${c}`}, v))));
        note.textContent = event + (n === 6 ? " All four ranks now hold the same sum." : "");
      }
      show(0);
    } else if (mode === "route") {
      layout("Expert routing", "dg-route");
      title.textContent = "Select a token";
      const tokens = [2, 3, 4], experts = [1, 0, 1], scales = [10, -1];
      const paths = svg("svg", {viewBox: "0 0 100 120", preserveAspectRatio: "none", "aria-hidden": true});
      picture.append(paths);
      const lines = tokens.map((_, i) => {
        const y = 20 + i * 40, mid = [60, 20, 100][i];
        const path = svg("path", {d: `M18 ${y} C34 ${y} 28 ${mid} 42 ${mid} H58 C72 ${mid} 66 ${y} 82 ${y}`,
          "vector-effect": "non-scaling-stroke"});
        paths.append(path);
        return path;
      });
      const inputs = tokens.map((v, i) => el("button", {type: "button", onclick: () => select(i),
        "aria-label": `Token ${v} on rank ${i === 2 ? 1 : 0}`}, `R${i === 2 ? 1 : 0} · ${v}`));
      const outputs = tokens.map((v, i) => el("span", {}, v * scales[experts[i]]));
      const nodes = [el("span", {}, "E0 × 10"), el("span", {}, "E1 × −1")];
      picture.append(el("div", {}, inputs), el("div", {}, nodes), el("div", {}, outputs));
      function select(index) {
        inputs.forEach((btn, i) => {
          btn.setAttribute("aria-pressed", String(i === index));
          for (const part of [lines[i], outputs[i]]) part.classList.toggle("dg-hot", i === index);
        });
        paths.append(lines[index]);
        nodes.forEach((node, i) => node.classList.toggle("dg-hot", experts[index] === i));
        note.textContent = `Expert ${experts[index]} maps ${tokens[index]} to ${outputs[index].textContent}. Return it to rank ${index === 2 ? 1 : 0}, position ${index === 1 ? 1 : 0}.`;
      }
      select(0);
    } else {
      layout("Device mesh", "dg-mesh");
      title.textContent = "Select a rank";
      const width = mode === "groups" ? 3 : 2;
      picture.style.gridTemplateColumns = `repeat(${width}, 1fr)`;
      const buttons = Array.from({length: 2 * width}, (_, r) =>
        el("button", {type: "button", onclick: () => focusRank(r)}, el("b", {}, `Rank ${r}`),
          el("span", {}, `${r < width ? "A" : "B"} · shard ${r % width}`)));
      picture.append(...buttons);
      function focusRank(rank) {
        const row = [], column = [];
        buttons.forEach((btn, i) => {
          const sameBatch = Math.floor(i / width) === Math.floor(rank / width);
          const sameShard = i % width === rank % width;
          if (sameBatch) row.push(i);
          if (sameShard) column.push(i);
          btn.classList.toggle("dg-batch", sameBatch);
          btn.classList.toggle("dg-shard", sameShard);
          btn.classList.toggle("dg-horizontal", sameBatch && i % width !== 0);
          btn.classList.toggle("dg-vertical", sameShard && i >= width);
          btn.setAttribute("aria-pressed", String(i === rank));
        });
        note.replaceChildren(el("span", {class: "dg-batch"}, `Tensor group [${row.join(", ")}]`),
          el("span", {class: "dg-shard"}, `Data group [${column.join(", ")}]`));
      }
      focusRank(width === 3 ? 4 : 0);
    }
  }
  // End distributed GPU lab


  // The same three-word reduction as examples/rv32/lab.py. Each row represents
  // one dynamic instruction, including repeated visits to the same byte PC.
  const rvMint = "#60f4cb", rvGold = "#ffc173", rvBlue = "#88caff", rvPurple = "#bca8ff";
  const rvHex = n => "0x" + (n>>>0).toString(16).padStart(8,"0");
  function rvLoop(scheduled) {
    const rows = [], reg = [0,0,0,0,0], ram = [3,-2,7,0];
    let pc = 0;
    while (rows.length < 15) {
      const key = scheduled && (pc===8 || pc===12) ? 20-pc : pc;
      const [op,args,rs,rd,alu,effect,value] = {
        0:["addi","x2,x0,12",[0],2,"0 + 12","x2 ← 12",12],
        4:["lw","x4,0(x1)",[1],4,reg[1]+" + 0","x4 ← "+ram[reg[1]/4],ram[reg[1]/4]],
        8:["add","x3,x3,x4",[3,4],3,reg[3]+" + "+reg[4],"x3 ← "+(reg[3]+reg[4]),reg[3]+reg[4]],
        12:["addi","x1,x1,4",[1],1,reg[1]+" + 4","x1 ← "+(reg[1]+4),reg[1]+4],
        16:["bne","x1,x2,-12",[1,2],0,reg[1]+" ≠ 12?",reg[1]!==12?"Taken":"Fall through"],
        20:["sw","x3,12(x0)",[0,3],0,"0 + 12","M[12] ← "+reg[3]],
        24:["jal","x0,0",[],0,"24 + 0","Self-loop"],
      }[key];
      const next = op==="jal" ? pc : op==="bne" && reg[1]!==12 ? 4 : pc+4;
      const sources = rs.map(i=>"x"+i+"="+reg[i]).join(" ");
      const address = op==="lw" ? reg[1] : op==="sw" ? 12 : null;
      if (rd) reg[rd] = value;
      if (op==="sw") ram[3] = reg[3];
      rows.push({pc,next,op,args,rs,rd,alu,effect,sources,address,reg:reg.slice(),ram:ram.slice()});
      pc = next;
    }
    return rows;
  }

  function rvSteps(ui, key, buttons) {
    const c = ui.controls[key];
    const row = el("div",{class:"w-steprow"});
    for (const [name,value] of buttons) {
      row.append(el("button",{type:"button",text:name,onclick:()=>{
        c.set(typeof value==="function" ? value(c.read()) : value);
        ui.update();
      }}));
    }
    c.wrap.closest(".widget").querySelector(".w-controls").after(row);
  }

  function rvCore(root,params) {
    const rows = rvLoop(false);
    const ui = frame(root,"Inside the CPU · Single step",{
      step:{label:"Instruction",min:1,max:rows.length,value:num(params,"step",2)}
    },({step},pic,out)=>{
      const r = rows[step-1], isMem = r.address!==null;
      const {width:w,label,box,line} = scope(pic,263,"PC "+r.pc+" "+r.op+" "+r.args+". "+r.effect+". Next PC "+r.next);
      const dx=(w-32)/3, center=i=>16+(i+.5)*dx;
      function block(i,y,head,value,color) {
        const x=center(i);
        box(x-dx/2+5,y,dx-10,52,color+"23",8);
        label(x,y+19,head,color,"middle",11);
        label(x,y+39,value,"#f5faff","middle",w<400 ? 11 : 14);
      }
      label(18,26,r.op+" "+r.args,rvMint,"start",16);
      label(w-18,26,"#"+step+" / 15",rvBlue,"end",12);
      const a=center(0), b=center(1), c=center(2);
      line("M"+c+" 91V122",rvMint,2);
      for (const x of [a+dx/2,b+dx/2]) {
        line("M"+(x-5)+" 65h10m-10 83h10",rvMint,2);
        line("M"+(x-3)+" 61l5 4-5 4",rvMint,2);
        line("M"+(x+3)+" 144l-5 4 5 4",rvMint,2);
      }
      line("M"+(c-4)+" 103l4 5 4-5",rvMint,2);
      block(0,39,"PC",r.pc,rvBlue);
      block(1,39,"Decode",r.op.toUpperCase(),rvPurple);
      block(2,39,"Read",r.sources || "—",rvBlue);
      block(2,122,"Execute",r.alu,rvGold);
      block(1,122,isMem ? "RAM · byte "+r.address : "Memory",isMem ? (r.op==="lw"?"Read ":"Write ")+r.ram[r.address/4] : "Bypass",isMem?rvPurple:rvBlue);
      block(0,122,r.rd?"Writeback":"Control",r.effect,rvMint);
      label(17,199,"Data RAM after instruction",rvBlue,"start",12);
      r.ram.forEach((n,i)=>{
        const x=16+i*(w-32)/4, active=r.address===4*i;
        box(x,209,(w-32)/4-4,38,active?"#664828":"#1b334c",6);
        label(x+9,233,"@"+i*4,active?rvGold:rvBlue,"start",11);
        label(x+(w-32)/4-13,234,n,"white","end",16);
      });
      out.append(...r.reg.slice(1).map((n,i)=>stat("x"+(i+1),n)),stat("Next PC",r.next),
        note(r.op==="bne" ? r.effect+". The target is 16 − 12 = 4. Equality exits the loop at 20." :
          r.op==="lw" ? "Byte address "+r.address+" selects word "+r.address/4+". The register receives the word at that address." :
          r.op==="jal" ? "The testbench stops on retirement. The hardware would jump back to byte 24." :
          r.op==="sw" ? "The store changes RAM. All register values stay intact." :
          "Read the old operands first. After the operation, "+r.effect+"."));
    });
    rvSteps(ui,"step",[["Reset",1],["← Back",v=>v-1],["Step →",v=>v+1],["Store",14]]);
  }

  function rvFields(root,params) {
    const ui = frame(root,"Bit routing · bne x1, x2, offset",{
      offset:{label:"Byte displacement",min:-4096,max:4094,step:2,value:num(params,"offset",-12)}
    },({offset:d},pic,out)=>{
      const word = (d>>12&1)<<31 | (d>>5&63)<<25 | 0x209063 | (d>>1&15)<<8 | (d>>11&1)<<7;
      const {width:w,label,line,box} = scope(pic,220,"BNE encoding "+rvHex(word)+". Offset "+d+". Taken target "+rvHex(16+d));
      const bits = (word>>>0).toString(2).padStart(32,"0");
      const groups = [[1,"12",rvGold],[6,"10:5",rvMint],[5,"x2"],[5,"x1"],[3,"f3"],[4,"4:1",rvBlue],[1,"11",rvPurple],[7,"opcode"]];
      const dx=(w-32)/32, locations=[];
      label(16,22,"Instruction [31:0]",rvBlue,"start");
      label(w-16,22,rvHex(word),"white","end");
      let pos=0;
      groups.forEach(([n,name,color],i)=>{
        const x=16+pos*dx, mid=x+n*dx/2;
        label(mid,47,name,color,"middle",11);
        box(x,54,n*dx-1,30,color?color+"33":"#1c354f");
        for (let j=0;j<n;j++) label(x+(j+.5)*dx,74,bits[pos+j],color,"middle",w<400?12:14);
        locations[i]=[mid,bits.slice(pos,pos+n),color];
        pos+=n;
      });
      const unit=(w-74)/13;
      let start=37;
      for (const i of [0,6,1,5,-1]) {
        const [from,str,color]=locations[i] || [0,"0","#a1b3ca"];
        const len=unit*str.length, mid=start+len/2;
        if (from) line("M"+from+" 84C"+from+" 124 "+mid+" 104 "+mid+" 148",color,2);
        box(start,148,len-2,32,color+"33");
        [...str].forEach((bit,j)=>label(start+(j+.5)*unit,169,bit,color));
        start+=len;
      }
      label(w/2,204,"Signed [12:0]  ·  "+d+" bytes","white");
      out.append(stat("From PC",16),stat("Taken target",rvHex(16+d)),stat("4-byte aligned",(d&3)?"No":"Yes"),
        note(d&3 ? "Encodable. A taken branch would be misaligned on this core. The project assembler rejects this offset." :
        "The gray low bit is implicit. The sign comes from bit 31. An aligned target must also fall inside the program to execute here."));
    });
    rvSteps(ui,"offset",[["−4096",-4096],["Loop",-12],["Bit 1",2],["Bit 11",2048],["+4094",4094]]);
  }

  // Track speculative fetch separately from the known in-order operand trace.
  function rvCycles(scheduled) {
    const rows=rvLoop(scheduled), cycles=[];
    let f=0, d=null, x=null, m=null, w=null, issued=0, retired=0, stalls=0;
    const program=new Map(rows.map(r=>[r.pc,r]));
    const fetch=pc=>program.get(pc) || {op:"nop",pc,rs:[]};
    while (retired<rows.length && cycles.length<40) {
      const stall=x?.op==="lw" && d?.rs.includes(x.rd);
      const kill=x && x.next!==x.pc+4;
      if (w) retired++;
      if (stall) stalls++;
      const bypass=[];
      for (const reg of x?.rs || []) {
        if (reg && m?.rd===reg) bypass.push("MEM → EX x"+reg);
        else if (reg && w?.rd===reg) bypass.push("WB → EX x"+reg);
      }
      const why = w?.op==="jal" ? "The stop jump retires. Its own redirect adds no time to this measurement." :
        kill ? (bypass.length ? bypass.join(" and ")+". " : "")+"Redirect to PC "+x.next+". Discard IF and ID. Older work continues." :
        stall ? "x4 arrives too late. Hold IF and ID and insert a bubble into EX." :
        bypass.length ? bypass.join(" and ")+". Use the newest available value." :
        m?.op==="sw" ? "The store writes 8 to byte 12 at this edge." :
        !x && d ? "Decode holds the next instruction. EX has no valid work." :
        x ? "EX · "+x.op+" "+x.args+"   →   "+x.effect : "Empty stages have no side effects.";
      cycles.push({slots:[fetch(f),d,x,m,w],stall,kill,retired,stalls,why});
      w=m; m=x;
      if (kill) { f=x.next; d=null; x=null; }
      else if (stall) x=null;
      else { x=d ? rows[issued++] : null; d=fetch(f); f+=4; }
    }
    return cycles;
  }

  function rvPipeline(root,params) {
    const runs=[rvCycles(false),rvCycles(true)];
    const ui=frame(root,"Pipeline · Follow a clock edge",{
      scheduled:{label:"Loop order",options:[[0,"Load → add"],[1,"Load → increment → add"]],value:num(params,"scheduled",0)},
      cycle:{label:"Cycle",min:1,max:runs[0].length,value:num(params,"cycle",4)}
    },({scheduled,cycle},pic,out,controls)=>{
      const run=runs[scheduled];
      controls.cycle.input.max=run.length;
      cycle=Math.min(cycle,run.length);
      controls.cycle.set(cycle);
      const cur=run[cycle-1];
      const {width:w,label,box,line}=scope(pic,294,"Cycle "+cycle+". "+cur.why);
      const pitch=(w-42)/5, start=clamp(cycle-4,0,run.length-7);
      const colors=[rvBlue,rvPurple,rvGold,"#ffa3bb",rvMint];
      ["IF","ID","EX","MEM","WB"].forEach((name,i)=>label(35+(i+.5)*pitch,23,name,colors[i]));
      run.slice(start,start+7).forEach(({slots,stall,kill},j)=>{
        const n=start+j+1, y=34+34*j;
        if (n===cycle) box(4,y-2,w-8,33,"#3c5674",5);
        label(26,y+19,n,n===cycle?"white":"#a2bbd6","end",12);
        slots.forEach((r,i)=>{
          const x=35+i*pitch, killed=i<2 && kill, held=i<2 && stall;
          const color=killed?"#ff8796":held?rvGold:colors[i];
          box(x,y,pitch-4,28,r?color+"23":"#0c1a2c",4);
          label(x+pitch/2-2,y+18,r?r.op+"·"+r.pc:"·",r?color:"#668299","middle",w<400?11:13);
          if (killed) line("M"+(x+3)+" "+(y+14)+"h"+(pitch-10),color,2);
          if (held) line("M"+(x+3)+" "+(y+25)+"h"+(pitch-10),color,2);
        });
      });
      label(14,284,"op·PC",rvBlue,"start",12);
      label(w/2,284,"Underline = hold",rvGold,"middle",12);
      label(w-14,284,"Strike = kill","#ff8796","end",12);
      out.append(stat("Retired",cur.retired),stat("Stalls",cur.stalls),stat("Total cycles",run.length),note(cur.why));
    });
    rvSteps(ui,"cycle",[["Reset",1],["← Back",v=>v-1],["Clock ↑",v=>v+1],["Finish",40]]);
  }

  // Course 4. Keep the word-level model separate from the edge-level bus trace.
  const cacheColors = [rvPurple,rvMint,rvGold,rvBlue];
  function cacheWalk(root,params) {
    // Seven data operations from the same loop used by the instruction-level view.
    const rows=rvLoop(false).filter(r=>["lw","add","sw"].includes(r.op));
    const ui=frame(root,"Trace loads, additions and a store",{
      step:{label:"Action",min:0,max:rows.length,value:num(params,"step",0)}
    },({step},pic,out)=>{
      const r=rows[step-1], read=r?.op==="lw", add=r?.op==="add", write=r?.op==="sw";
      const sample=r ? r.reg[4] : "–", total=r ? r.reg[3] : 0;
      const ram=r ? r.ram : [3,-2,7,0], slot=(r?.address??-4)/4;
      const previous=step>1 ? rows[step-2].reg[3] : 0;
      const action=read?"Load reading "+(slot+1):add?"Add to total":write?"Store result":"Ready to start";
      const why=read?"Copy "+sample+" from RAM into the reading register. The total stays at "+total+".":
        add?"The adder combines "+previous+" and "+sample+". The total register now holds "+total+".":
        write?"Copy the total into RAM. The result is now available outside the CPU.":
        "The readings are in RAM. The CPU starts with a total of zero. Press Step to load the first reading.";
      const {width:w,label,box,line}=scope(pic,282,action+". "+why);
      const dx=(w-32)/4, a=16+dx, b=16+3*dx;
      const arrow=(x,y,direction,c)=>line("M"+(x-5)+" "+(y-direction*6)+"l5 "+direction*6+" 5 "+(-direction*6),c,2);
      box(8,8,w-16,119,"#122f49",10);
      label(20,31,"CPU",rvBlue,"start",14);
      label(w-20,31,action,"#eff8ff","end",14);
      function register(x,title,value,active){
        box(x-dx+4,43,2*dx-8,70,active?"#185854":"#1d405e",8);
        label(x,65,title,active?rvMint:"#d1e5f6","middle",13);
        label(x,97,String(value),"white","middle",24);
      }
      register(a,"Reading",sample,read||add);
      register(b,"Total",total,add||write);
      const col=i=>16+(i+.5)*dx;
      box(8,176,w-16,98,"#122f49",10);
      label(20,197,"RAM",rvPurple,"start",14);
      for(let i=0;i<4;i++){
        box(19+dx*i,206,dx-6,58,slot===i?"#66472d":"#253952",7);
        label(col(i),225,i===3?"Result":"Hour "+(i+1),slot===i?rvGold:"#d1e5f6","middle",12);
        label(col(i),252,String(ram[i]),"white","middle",20);
      }
      if(read){
        line("M"+col(slot)+" 205V151H"+a+"V115",rvMint,2.5);
        arrow(a,115,-1,rvMint);
        label(b,156,"Load "+sample,rvMint);
      } else if(write){
        line("M"+b+" 115V151H"+col(3)+"V204",rvGold,2.5);
        arrow(col(3),204,1,rvGold);
        label(a,156,"Store "+total,rvGold);
      } else if(add){
        const expr=previous+(sample<0?" − "+Math.abs(sample):" + "+sample)+" = "+total;
        line("M"+a+" 115V151H"+b+"V115",rvMint,2.5);
        arrow(b,115,-1,rvMint);
        box(w/2-58,134,116,34,"#184e49",7);
        label(w/2,156,expr,rvMint,"middle",16);
      } else label(w/2,156,"Waiting for the first load",rvBlue);
      out.append(stat("Loads",Math.min(3,Math.ceil(step/2))),stat("Additions",Math.min(3,Math.floor(step/2))),
        stat("Stores",write?1:0),note(why));
    });
    rvSteps(ui,"step",[["Reset",0],["← Back",v=>v-1],["Step →",v=>v+1],["Finish",7]]);
  }


  function cacheCost(root,params) {
    frame(root,"Three readings, two ways to fetch them",{
      count:{label:"Readings used",min:1,max:3,value:num(params,"count",3)},
      setup:{label:"RAM preparation cycles",min:0,max:12,value:num(params,"setup",5)}
    },({count,setup},pic,out)=>{
      const direct=count*(setup+1), cached=1+setup+4+1+(count-1), saved=direct-cached;
      const {width:w,label,box}=scope(pic,204,"Direct reads take "+direct+" cycles. Cached reads take "+cached+" cycles.");
      const unit=(w-36)/Math.max(direct,cached);
      const left=18;
      function strip(y,name,cycles,segments){
        label(left,y,name,"#eff8ff","start",14);
        label(w-left,y,cycles+" cycles",rvBlue,"end",13);
        let start=0;
        for(const [n,color] of segments){
          if(!n) continue;
          const len=unit*n;
          box(left+unit*start,y+10,len-1,32,color,3);
          if(len>14) label(left+unit*start+len/2,y+31,n,"#102438","middle",13);
          start+=n;
        }
      }
      const work=[];
      for(let i=0;i<count;i++) work.push([setup,rvPurple],[1,rvGold]);
      strip(27,"Direct reads",direct,work);
      strip(101,"With cache",cached,[[1,rvMint],[setup,rvPurple],[4,rvGold],[1,rvMint],[count-1,rvMint]]);
      ["RAM setup","Data transfer","Cache check"].forEach((s,i)=>{
        const color=[rvPurple,rvGold,rvMint][i], x=w*(i+.5)/3;
        box(x-24,161,48,4,color,2);
        label(x,184,s,color,"middle",12);
      });
      const verdict=saved===0?"Tie":Math.abs(saved)+(saved>0?" saved":" extra");
      out.append(stat("Direct",direct),stat("Cached",cached),stat("Cycles",verdict),
        note("RAM prepares "+count+(count===1?" request":" requests")+" for the direct path. The cache prepares one request for four words and serves "+(count-1)+(count===2?" hit.":" hits.")));
    });
  }


  function cacheMap(root,params) {
    const ui = frame(root,"Inside a 10-bit byte address",{
      addr:{label:"Address",min:0,max:1020,step:4,value:num(params,"addr",92)}
    },({addr},pic,out)=>{
      const t=addr>>6, r=(addr>>4)&3, s=(addr>>2)&3, base=addr&~15;
      const {width:w,box,label,line,dot}=scope(pic,248,"Tag "+t+", row "+r+", word "+s+", block base "+base);
      const dx=(w-24)/10;
      const bits=addr.toString(2).padStart(10,"0");
      ["Tag","Row","Word","Byte"].forEach((title,i)=>{
        const start=[0,4,6,8][i], len=i===0?4:2, color=cacheColors[i];
        label(12+dx*(start+len/2),22,title,color);
        for(let j=start;j<start+len;j++){
          box(13+dx*j,32,dx-3,32,color+"29",5);
          label(12+dx*(j+.5),54,bits[j],color,"middle",17);
        }
      });
      const cell=(w-98)/4, y=107+36*r;
      line("M"+(w/2)+" 67V79H65V"+y+"H76",rvMint,2);
      dot(76,y,rvMint,3);
      for(let i=0;i<4;i++) {
        const shade=i===r?rvMint:"#96aabf";
        label(32,112+i*36,"Row "+i,shade);
        for(let j=0;j<4;j++){
          const x=82+j*cell, active=i===r&&j===s;
          box(x,92+i*36,cell-4,30,active?rvGold:i===r?"#195452":"#1d3751",5);
          label(x+cell/2-2,112+i*36,i===r?base+4*j:"·",active?"#152535":shade);
        }
      }
      out.append(stat("Tag",t),stat("Row",r),stat("Word",s),stat("Block base",base),
        note("The highlighted row shows byte addresses for tag "+t+". Change the tag by adding or subtracting 64."));
    });
    rvSteps(ui,"addr",[["−64",v=>v-64],["−4",v=>v-4],["+4",v=>v+4],["+64",v=>v+64]]);
  }

  function cacheTrace(root,params) {
    const programs = {sum:[[0],[4],[8],[12,8]],conflict:[[0],[4,99],[64],[4]],allocate:[[4,99],[0],[4],[8]]};
    const ui=frame(root,"Follow the newest copy",{
      mode:{label:"Program",options:[["sum","Sum loop"],["conflict","Collision"],["allocate","Store first"]],value:params.case||"conflict"},
      step:{label:"Completed",min:0,max:4,value:num(params,"step",2)}
    },({mode,step},pic,out)=>{
      const ops=programs[mode], ram=[3,-2,7,0,...Array(12).fill(0),11,12,13,14];
      let base=-1, words=[], dirty=false, reads=0,writes=0,hits=0, result="Cold", explanation="All four rows start invalid.";
      const events=ops.slice(0,step).map(([a,v])=>{
        const hit=base===(a&~15), slot=(a>>2)&3;
        explanation="";
        if (!hit) {
          if (dirty) {
            explanation+="Write "+base+"–"+(base+12)+" back. ";
            ram.splice(base/4,4,...words);
            writes+=4;
          }
          base=a&~15;
          words=ram.slice(base/4,base/4+4);
          dirty=false;
          reads+=4;
          explanation+="Read "+base+"–"+(base+12)+" into row 0. ";
        } else hits++;
        if (v!==undefined) {
          words[slot]=v;
          dirty=true;
          explanation+="Store "+v+" in slot "+slot+". RAM stays unchanged.";
        } else explanation+="Return "+words[slot]+" from slot "+slot+".";
        result=hit?"Hit":"Miss";
        return result;
      });
      const {width:w,box,label,line}=scope(pic,252,result+". "+explanation);
      const dx=(w-20)/4, cell=(w-94)/4;
      ops.forEach(([a,v],i)=>{
        const color=i>=step?"#91a7bf":events[i]==="Hit"?rvMint:rvGold;
        box(12+dx*i,10,dx-4,50,color+(i===step-1?"39":"10"),6);
        label(10+dx*(i+.5),30,v===undefined?"R"+a:"W"+a+"="+v,color);
        label(10+dx*(i+.5),49,events[i]||"·",color,"middle",12);
        if(i===step-1)line("M"+(15+dx*i)+" 60h"+(dx-10),color,3);
      });
      label(14,88,step?"Row 0   ·   tag "+(base>>6)+"   ·   "+(dirty?"dirty":"clean"):"Row 0   ·   invalid",dirty?rvGold:rvMint,"start",14);
      [["Cache",words],["RAM 0",ram.slice(0,4)],["RAM 64",ram.slice(16)]].forEach(([name,data],r)=>{
        const y=99+r*47;
        label(14,y+23,name,r?"#b2cbe1":rvMint,"start");
        for(let j=0;j<4;j++){
          const chosen=!r&&step&&((ops[step-1][0]>>2)&3)===j;
          box(80+cell*j,y,cell-4,35,chosen?rvMint:r?"#203954":"#17514f",6);
          label(78+cell*(j+.5),y+23,data[j]??"–",chosen?"#0c2b30":"#eff8ff","middle",15);
        }
      });
      out.append(stat("Hits",hits),stat("RAM reads",reads),stat("RAM writes",writes),note(explanation));
    });
    rvSteps(ui,"step",[["Reset",0],["← Back",v=>v-1],["Step →",v=>v+1],["Finish",4]]);
  }

  function cacheStride(root,params) {
    frame(root,"Read two matrix columns",{
      stride:{label:"Stride in lines",min:1,max:12,value:num(params,"stride",4)},
      ways:{label:"Ways",options:[[1,"1 · direct"],[2,"2 ways"],[4,"4 ways"]],value:num(params,"ways",1)}
    },({stride,ways},pic,out)=>{
      const count=4/ways, sets=Array.from({length:count},()=>[]);
      let hits=0;
      const {width:w,box,label,line}=scope(pic,255,"Sets visited for two columns with line stride "+stride);
      const dx=(w-22)/8;
      for(let i=0;i<8;i++){
        const block=(i%4)*stride, s=block%count, row=sets[s], hit=row.includes(block);
        if(hit){ hits++; row.splice(row.indexOf(block),1); }
        else if(row.length===ways)row.shift();
        row.push(block);
        const x=11+dx*(i+.5), c=cacheColors[s];
        label(x,49,block*16+(i>=4?4:0),"#e0f0ff");
        line("M"+x+" 59V76",c,2);
        box(x-dx/2+2,76,dx-4,28,c+"30",5);
        label(x,95,"S"+s,c);
        label(x,126,hit?"Hit":"Miss",hit?rvMint:rvGold,"middle",12);
      }
      label(w/4,22,"Column 0 · bytes",rvBlue);
      label(3*w/4,22,"Column 1 · bytes",rvBlue);
      line("M"+w/2+" 10V137","#6284a4",1,"3 4");
      label(w/2,160,"Final blocks   ·   oldest first in each set");
      sets.forEach((row,s)=>{
        const size=(w-20)/count;
        box(12+size*s,172,size-4,65,cacheColors[s]+"22",7);
        label(10+size*(s+.5),195,"Set "+s,cacheColors[s]);
        label(10+size*(s+.5),220,row.join("   →   ")||"empty","#fff");
      });
      out.append(stat("Sets used",sets.filter(s=>s.length).length+" / "+count),stat("Hits",hits+" / 8"),stat("Bytes fetched",(8-hits)*16),
        note("Each number above a set is a byte address. Each block below contains four words. Total capacity stays at four lines."));
    });
  }

  function cacheBus(root,params) {
    const ui=frame(root,"One request, two handshakes",{
      dirty:{label:"Before R64",options:[[1,"Dirty row 0"],[0,"Empty row 0"]],value:num(params,"dirty",1)},
      gap:{label:"Pauses per beat",min:0,max:3,value:num(params,"gap",1)},
      cycle:{label:"Cycle",min:1,max:34,value:num(params,"cycle",3)}
    },({dirty,gap,cycle},pic,out,controls)=>{
      const edges=[{phase:"Lookup",why:dirty?"Miss. Preserve tag 0 and begin writing the old block.":"Miss. Start fetching block 4."}];
      for(const writing of (dirty?[true,false]:[false])){
        for(let j=0;j<4;j++)for(let k=0;k<=gap;k++){
          const addr=(writing?0:64)+j*4, value=(writing?[3,99,7,0]:[11,12,13,14])[j];
          const fire=k===gap;
          edges.push({phase:writing?"Drain":"Fill",j,addr,value,fire,writing,
            why:!fire?"Ready is low. Keep the same address, direction and beat.":
              (writing?"Write ":"Read ")+value+" at byte "+addr+". "+(j===3?(writing?"Release victim and begin refill.":"Publish tag 1 as valid. Replay next cycle."):"Advance to beat "+(j+1)+".")});
        }
      }
      edges.push({phase:"Replay",done:true,why:"The held R64 now hits. Return 11 and advance the CPU exactly once."});
      controls.cycle.input.max=edges.length;
      cycle=Math.min(cycle,edges.length);
      controls.cycle.set(cycle);
      const e=edges[cycle-1], accepted=edges.slice(0,cycle).filter(b=>b.fire).length;
      const {width:w,box,label,line}=scope(pic,266,"Cycle "+cycle+". "+e.phase+". "+e.why);
      const dx=(w-20)/4, pitch=(w-26)/edges.length;
      ["Lookup","Drain","Fill","Replay"].forEach((p,i)=>{
        const x=10+dx*i;
        box(x+2,12,dx-4,34,p===e.phase?cacheColors[i]:"#223b56",6);
        label(x+dx/2,34,p,p===e.phase?"#0e2538":"#bcd6ef");
      });
      label(w/2,72,e.j===undefined?(e.done?"R64   →   11":"R64   ·   tag 1, row 0"):"Beat "+e.j+"   ·   "+(e.writing?"W":"R")+e.addr+"   ·   "+(e.fire?"accepted":"waiting"),"#f1f9ff","middle",15);
      const rows=[["CPU ready",b=>b.done],["RAM valid",b=>b.j!==undefined],["RAM ready",b=>b.fire??(gap===0)],["Transfer",b=>b.fire]];
      rows.forEach(([title,on],i)=>{
        const y=95+32*i;
        label(13,y+8,title,on(e)?rvMint:"#a7bad2","start",12);
        const dx=(w-106)/edges.length;
        edges.forEach((b,k)=>{
          box(93+dx*k,y-9,Math.max(1,dx-1),19,on(b)?(i===3?rvGold:rvMint):"#223b56",2);
        });
        line("M"+(93+dx*(cycle-.5))+" "+(y-12)+"v25","#fff",2);
      });
      edges.forEach((b,i)=>box(13+i*pitch,221,pitch-1,6,cacheColors[["Lookup","Drain","Fill","Replay"].indexOf(b.phase)],1));
      label(w/2,250,"Cycle "+cycle+" of "+edges.length+"   ·   "+(e.done?"CPU advances":"CPU held"),rvBlue);
      out.append(stat("Phase",e.phase),stat("Transfers",accepted),stat("Total holds",edges.length-1),note(e.why));
    });
    rvSteps(ui,"cycle",[["Reset",1],["← Back",v=>v-1],["Clock ↑",v=>v+1],["Finish",34]]);
  }



  function cacheDram(root,params) {
    frame(root,"One DRAM bank · four independent reads",{
      grouped:{label:"Schedule",options:[[0,"Arrival order"],[1,"Group by row"]],value:num(params,"grouped",0)},
      pre:{label:"Precharge cycles",min:1,max:6,value:num(params,"pre",3)}
    },({grouped,pre},pic,out)=>{
      let time=0, open=-1, hits=0, switches=0;
      const schedule=(grouped?[0,16,64,80]:[0,64,16,80]).map(addr=>{
        const row=addr>>6, spans=[];
        const command=(name,n,color)=>{
          spans.push({name,n,color,start:time});
          time+=n;
        };
        if(open===row) hits++;
        else {
          if(open!==-1){ command("P",pre,rvGold); switches++; }
          command("A",4,rvPurple);
          open=row;
        }
        command("R",2,rvMint);
        return {addr,row,spans,finish:time};
      });
      const {width:w,box,label,line}=scope(pic,245,time+" total cycles, "+hits+" row hits, "+switches+" precharges");
      const scale=(w-99)/time;
      [["P · Close",rvGold],["A · Open",rvPurple],["R · Read",rvMint]].forEach(([title,color],i)=>label(w*(i+.5)/3,24,title,color));
      schedule.forEach(({addr,row,spans,finish},i)=>{
        const y=45+i*43;
        label(10,y+11,"R"+addr,"#eff8ff","start");
        label(10,y+27,"row "+row,rvBlue,"start",11);
        line("M62 "+(y+14)+"H"+(w-34),"#35516f",1,"2 4");
        spans.forEach(({name,n,color,start})=>{
          const x=62+start*scale;
          box(x,y,n*scale-1,29,color,3);
          if(n*scale>=12) label(x+n*scale/2-.5,y+19,name,"#0e2538","middle",11);
        });
        label(w-8,y+19,finish,"#deefff","end");
      });
      label(w/2,232,"Time →     ·     completion cycle at right");
      out.append(stat("Cycles",time),stat("Row hits",hits),stat("Switches",switches),
        note("R64 finishes at cycle "+schedule.find(r=>r.addr===64).finish+". Each strip shows commands required for one 16-byte block."));
    });
  }


  // Clock-by-clock memory model. Only the two real RV32 loops include pipeline cycles.
  const memoryTraces = {
    conflict:[[0],[4,99],[64],[4]],
    collision:Array.from({length:16},(_,i)=>[64*(i%2)]),
    scan:Array.from({length:16},(_,i)=>[16*i]),
    tile:Array.from({length:20},(_,i)=>[16*[0,4,0,2,4][i%5]]),
    stream:Array.from({length:16},(_,i)=>[4*i]),
    policy:[[0],[64],[0],[32],[64]],
    dirty:[[84,99],[80],[16],[84]]
  };
  const machinePrograms=[["sum","Sensor loop"],["scheduled","Scheduled loop"],["conflict","Dirty collision"],
    ["stream","Sequential words"],["policy","LRU vs FIFO"],["dirty","Lost update"],["collision","Alternating blocks"],
    ["tile","Three-block tile"],["scan","One word per line"],["custom","My trace"]];
  function parseMemoryTrace(raw) {
    const tokens=raw.trim().split(/[\s,]+/);
    if(tokens.length>32) return null;
    const ops=[];
    for(const token of tokens){
      const read=/^R(\d+)$/i.exec(token), write=/^W(\d+)=(-?\d+)$/i.exec(token);
      if(!read&&!write) return null;
      const a=Number((read||write)[1]);
      if(a>1020||a%4) return null;
      if(write && Math.abs(Number(write[2]))>9999) return null;
      ops.push(read?[a]:[a,Number(write[2])]);
    }
    return ops;
  }

  function memoryRun({program,lines,ways,policy,gap,custom}) {
    const cpu=program==="sum"||program==="scheduled", sets=lines/ways;
    const rom=cpu?rvCycles(program==="scheduled"):null;
    const cache=Array(lines).fill(null), order=Array.from({length:sets},()=>[]);
    const ram=Array.from({length:256},(_,i)=>program==="stream"?i:0);
    if(program!=="stream"){
      ram.splice(0,4,3,-2,7,0);
      if(!cpu) ram.splice(16,4,11,12,13,14);
    }
    const frames=[], stats={hits:0,misses:0,reads:0,writes:0,held:0,retired:0,done:0};
    let slots=[], op="", row=-1, a=-1, value, registers=[0,0,0,0],ramView=ram.slice();
    function record(phase,why,{beat=null,accepted=false,hold=false,complete=false}={}){
      if(hold) stats.held++;
      if(accepted) stats[phase==="Drain"?"writes":"reads"]++;
      if(complete) stats.done++;
      if(!hold&&slots[4]){
        stats.retired++;
        registers=slots[4].reg.slice(1);
      }
      frames.push({phase,why,slots,op,row,a,beat,accepted,hold,complete,registers,ram:ramView,
        queue:a<0?[]:order[(a>>4)%sets].map(i=>i%ways),
        cache:cache.map(l=>l&&({...l,words:l.words.slice()})),...stats});
    }
    function access(addr,v) {
      a=addr; value=v;
      const block=a>>4, index=block%sets, offset=(a>>2)&3, base=index*ways;
      const q=order[index], write=value!==undefined;
      op=write?"W"+a+"="+value:"R"+a;
      row=cache.findIndex(l=>l?.block===block);
      const hit=row>=0;
      if(!hit){
        row=cache.findIndex((l,i)=>!l&&i>=base&&i<base+ways);
        if(row<0) row=q[0];
        const old=cache[row];
        stats.misses++;
        if(old&&!old.dirty) cache[row]=null;
        record("Miss",old?.dirty?"Preserve block "+old.block+" until four writes complete.":"Fetch block "+block+" into set "+index+".",{hold:true});
        function transfer(phase,b,j,data,commit){
          const beat={address:16*b+4*j,j,data};
          for(let t=0;t<gap;t++) record(phase,"RAM paused. Keep beat "+j+" stable.",{beat,hold:true});
          commit();
          record(phase,(phase==="Drain"?"Wrote ":"Read ")+data+" at byte "+beat.address+"."+
            (j===3?(phase==="Fill"?" All words are valid.":" Victim released."):""),{beat,accepted:true,hold:true});
        }
        if(old?.dirty)for(let j=0;j<4;j++)transfer("Drain",old.block,j,old.words[j],()=>{
          ram[4*old.block+j]=old.words[j];
          ramView=ram.slice();
          if(j===3)cache[row]=null;
        });
        for(let j=0;j<4;j++)transfer("Fill",block,j,ram[4*block+j],()=>{
          if(!j) cache[row]={block,valid:false,dirty:false,words:Array(4).fill(null)};
          cache[row].words[j]=ram[4*block+j];
          cache[row].valid=j===3;
        });
      } else stats.hits++;
      if(!hit||policy==="LRU"){
        if(q.includes(row)) q.splice(q.indexOf(row),1);
        q.push(row);
      }
      if(write){cache[row].words[offset]=value;cache[row].dirty=true;}
      record(hit?"Hit":"Replay",write?"Store "+value+" in slot "+offset+". RAM is unchanged.":
        "Return "+cache[row].words[offset]+" from slot "+offset+" to the CPU.",{complete:true});
    }
    if(cpu){
      for(const c of rom){
        slots=c.slots;
        const m=slots[3];
        if(m?.op==="lw"||m?.op==="sw")access(m.address,m.op==="sw"?m.ram[m.address/4]:undefined);
        else {
          row=-1; a=-1; op="";
          record(c.stall?"Bubble":c.kill?"Redirect":"Advance",c.why);
        }
      }
    } else for(const [address,v] of (program==="custom"?parseMemoryTrace(custom):memoryTraces[program])) access(address,v);
    return frames;
  }

  const memoryKey="gymhub.memory.machine.v2";
  let lastMachine;
  function cacheMachine(root,params) {
    const preset=machinePrograms.some(([v])=>v===params.scene)?params.scene:"sum";
    const ways=[1,2,4].includes(+params.ways)?+params.ways:1;
    const gap=[0,1,2,3].includes(+params.gap)?+params.gap:0;
    const custom=params.trace && params.trace.length<=512 && parseMemoryTrace(params.trace)
      ?params.trace.replaceAll(","," "):"R0 W4=99 R64 R4";
    const defaults={program:preset,lines:4,ways,policy:"LRU",gap,cycle:1,custom,inspect:-1};
    let saved=lastMachine;
    if(!saved){try {saved=JSON.parse(localStorage.getItem(memoryKey));} catch{}}
    const valid=s=>s&&machinePrograms.some(([v])=>v===s.program)&&[4,8,16].includes(s.lines)&&
      [1,2,4].includes(s.ways)&&["LRU","FIFO"].includes(s.policy)&&[0,1,2,3].includes(s.gap)&&
      Number.isInteger(s.cycle)&&Number.isInteger(s.inspect)&&s.inspect>=-1&&s.inspect<64&&
      typeof s.custom==="string"&&s.custom.length<=512&&parseMemoryTrace(s.custom);
    // Keep the latest experiment available in the standalone lab. Embedded
    // lessons resume independently, even when two lessons use the same trace.
    const lesson=params.lesson;
    const runs=new Map(Array.isArray(saved?.runs) ? saved.runs.filter(pair=>
      Array.isArray(pair)&&typeof pair[0]==="string"&&valid(pair[1])) : []);
    const previous=lesson?runs.get(lesson):saved?.settings;
    let settings=valid(previous)?{...previous}:{...defaults};
    let pin=valid(saved?.pin)?saved.pin:null;
    const group=(cls,...kids)=>el("div",{class:cls},...kids);
    const button=(label,fn)=>el("button",{type:"button",text:label,onclick:fn});
    const options={}, controls=group("machine-grid");
    function select(key,label,items) {
      const input=el("select",{"aria-label":label},items.map(([v,t])=>el("option",{value:v,text:t})));
      options[key]=input;
      input.addEventListener("change",()=>{
        settings[key]=typeof items[0][0]==="number"?Number(input.value):input.value;
        settings.cycle=1; settings.inspect=-1; recompute();
      });
      controls.append(el("label",{},el("span",{text:label}),input));
    }
    select("program","Workload",machinePrograms);
    select("lines","Capacity",[[4,"64 B"],[8,"128 B"],[16,"256 B"]]);
    select("ways","Ways",[[1,"1 · direct"],[2,"2 ways"],[4,"4 ways"]]);
    select("policy","Policy",[["LRU","LRU"],["FIFO","FIFO"]]);
    select("gap","Wait / beat",[0,1,2,3].map(n=>[n,String(n)]));
    const raw=el("input",{type:"text",maxlength:"512","aria-label":"Custom trace",placeholder:"R0 W4=99 R64 R4"});
    const warning=el("div",{role:"alert",class:"w-note"});
    const trace=group("machine-custom",raw,button("Run trace",()=>{
      if(!parseMemoryTrace(raw.value)){warning.textContent="Use 1–32 requests like R0 W4=99. Addresses must be multiples of 4 from 0 to 1020. Write values range from −9999 to 9999.";return;}
      settings.custom=raw.value;settings.cycle=1;settings.inspect=-1;recompute();
    }),warning);
    const pic=group("w-picture"),out=group("w-readout"), legend=group("machine-note"), compare=group("machine-result");
    const edges=el("input",{type:"range",min:1,step:1,"aria-label":"Clock cycle"});
    const position=el("b",{}), live=el("div",{"aria-live":"polite",class:"machine-status"});
    const inspect=el("select",{"aria-label":"Inspect RAM block"},el("option",{value:-1,text:"Follow active address"}),
      ...Array.from({length:64},(_,b)=>el("option",{value:b,text:"Bytes "+(b*16)+"–"+(b*16+15)})));
    inspect.addEventListener("change",()=>{settings.inspect=Number(inspect.value);show();});
    const ramText=el("div",{class:"machine-values"});
    const queue=el("div",{class:"machine-note"});
    let history;
    function jump(c){settings.cycle=clamp(c,1,history.length);show();}
    function next(field){
      const f=history[settings.cycle-1];
      const index=history.findIndex((x,i)=>i>=settings.cycle&&x[field]>f[field]);
      jump(index<0?history.length:index+1);
    }
    edges.addEventListener("input",()=>jump(Number(edges.value)));
    const retire=button("Retire →",()=>next("retired"));
    const labelConfig=s=>machinePrograms.find(([v])=>v===s.program)[1]+" · "+(16*s.lines)+" B · "+s.ways+" way · "+s.policy+" · gap "+s.gap;
    const score=(s,run)=>{
      const f=run[run.length-1];
      return labelConfig(s)+" — "+run.length+" cycles, "+f.misses+(f.misses===1?" miss, ":" misses, ")+(f.reads+f.writes)*4+" B on RAM port";
    };
    const setup=el("span",{});
    const title=el("div",{class:"w-title"});
    function downloadRun(){
      const rows=["cycle,request,phase,hold,ram_address,ram_accepted,transferred_word,completed,retired,hits,misses,reads,writes"];
      history.forEach((f,i)=>rows.push([i+1,f.op,f.phase,+f.hold,f.beat?.address??"",+f.accepted,
        f.accepted?f.beat.data:"",+f.complete,f.retired,f.hits,f.misses,f.reads,f.writes].join(",")));
      const uri=URL.createObjectURL(new Blob([rows.join("\n")+"\n"],{type:"text/csv"}));
      const link=el("a",{download:settings.program+"-cycles.csv",href:uri});
      link.click();
      setTimeout(()=>URL.revokeObjectURL(uri),1000);
    }
    const reset=button("Load lesson setup",()=>{settings={...defaults};recompute();});
    root.append(title,group("machine-start",reset,setup), controls,trace,
      group("machine-dial",position,edges),
      group("w-steprow",button("Reset",()=>jump(1)),button("← Back",()=>jump(settings.cycle-1)),
        button("Clock ↑",()=>jump(settings.cycle+1)),button("Access →",()=>next("done")),retire,
        button("Finish",()=>jump(history.length))),pic,live,queue,out,legend,
      group("machine-inspect",inspect,ramText),
      group("w-steprow",button("Pin run",()=>{pin={...settings};show();}),button("Restore pin",()=>{if(pin){settings={...pin};recompute();}}),
        button("Clear pin",()=>{pin=null;show();}),button("Save CSV",downloadRun)),compare);
    function recompute(){
      title.textContent="Memory lab · "+machinePrograms.find(([v])=>v===settings.program)[1];
      setup.textContent="Setup · "+labelConfig(defaults);
      for(const key in options)options[key].value=String(settings[key]);
      trace.hidden=settings.program!=="custom"; raw.value=settings.custom;warning.textContent="";
      inspect.value=String(settings.inspect);
      history=memoryRun(settings); edges.max=history.length;
      retire.hidden=!history[0].slots.length;
      jump(settings.cycle);
    }
    function show(){
      if(lesson) runs.set(lesson,{...settings});
      lastMachine={settings:{...settings},pin,runs:Array.from(runs)};
      try{localStorage.setItem(memoryKey,JSON.stringify(lastMachine));}catch{}
      const {cycle,ways,lines}=settings, sets=lines/ways, f=history[cycle-1],cpu=f.slots.length>0;
      edges.value=cycle;position.textContent=cycle+" / "+history.length;
      const y0=cpu?159:111, h=y0+lines*31+94;
      const {width:w,line,label,box}=scope(pic,h,"Cycle "+cycle+" · "+f.phase+". "+f.why);
      const cell=(w-24)/5;
      label(14,23,"CLOCK "+cycle,rvBlue,"start",12);
      label(w-14,23,f.phase+" · "+(f.hold?"HOLD":f.complete?"DONE":"RUN"),f.hold?rvGold:rvMint,"end",13);
      if(cpu){
        f.slots.forEach((s,i)=>{
          const x=12+cell*i, color=i===3&&f.op?rvGold:rvBlue;
          box(x+1,34,cell-3,44,color+"1f",5);
          label(x+cell/2,50,["IF","ID","EX","MEM","WB"][i],color,"middle",11);
          label(x+cell/2,68,s?s.op+"·"+s.pc:"—","#fff","middle",w<400?10:13);
        });
      }
      const y=y0-70;
      const cap=f.a>=0?"Tag "+Math.floor(f.a/16/sets)+"   Set "+((f.a>>4)%sets)+"   Slot "+((f.a>>2)%4):"Data port idle";
      label(14,y+12,f.op||"CPU",rvMint,"start",14);
      label(w-14,y+12,cap,"#e2edf9","end",12);
      const half=w-151, inc=half/4, col=i=>140+inc*(i+.5);
      ["Set","Way","Tag","V·D"].forEach((s,j)=>label(24+j*32,y0-12,s,rvPurple,"middle",11));
      for(let j=0;j<4;j++)label(col(j),y0-12,"W"+j,rvBlue,"middle",12);
      const pick=f.beat?.j??((f.a>>2)&3);
      if(f.row!==-1) {
        const x=col(pick);
        line("M16 "+(y+22)+"V"+(y+31)+"H"+x+"v7",rvMint,2);
        line("M"+(x-4)+" "+(y+34)+"l4 5 4-5",rvMint,2);
      }
      f.cache.forEach((l,i)=>{
        const active=i===f.row, y=y0+i*31;
        box(9,y,w-18,28,active?"#235359":i%2?"#1e344d":"#152d44",4);
        const data=[Math.floor(i/ways),i%ways,l?Math.floor(l.block/sets):"–",(l?.valid?1:0)+"·"+(l?.dirty?1:0)];
        data.forEach((v,j)=>label(24+j*32,y+18,v,j===3&&l?.dirty?rvGold:active?rvMint:"#b1c2db","middle",12));
        for(let j=0;j<4;j++){
          const focus=active&&pick===j;
          if(focus)box(col(j)-inc/2+2,y+2,inc-4,24,rvMint,4);
          label(col(j),y+18,l?.words[j]??"·",focus?"#092c36":"#f0f5ff","middle",w<400?11:13);
        }
      });
      const b=f.beat, selected=b?b.address:Math.max(0,f.a), start=selected&~15;
      const msg=b?(f.phase==="Drain"?"↓ WRITE ":"↑ READ ")+b.address+"   ·   "+(f.accepted?"ACCEPT":"PAUSE")+"   ·   beat "+b.j:"RAM port idle";
      label(w/2,h-71,msg,b?(f.accepted?rvMint:rvGold):rvBlue,"middle",13);
      box(10,h-58,w-20,46,"#352f58",6);
      label(18,h-30,"RAM @"+start,rvPurple,"start",12);
      for(let j=0;j<4;j++)label(col(j),h-30,f.ram[start/4+j],b&&j===b.j?rvGold:"white","middle",12);
      live.textContent=f.why;
      queue.hidden=ways===1||f.a<0;
      queue.textContent="Set "+((f.a>>4)%sets)+" · "+settings.policy+" ways, oldest first · "+
        (f.queue.length?f.queue.join(" → "):"empty")+" · Updated on CPU completion.";
      out.replaceChildren(stat("Hit rate",f.hits+f.misses?pct(f.hits/(f.hits+f.misses)):"—"),
        stat("Misses",f.misses),stat("Holds",f.held),stat("RAM R / W",f.reads+" / "+f.writes),
        stat("Bus B/cycle",((f.reads+f.writes)*4/cycle).toFixed(2)));
      if(cpu)out.append(stat("Retired",f.retired),stat("CPI",f.retired?(cycle/f.retired).toFixed(2):"—"));
      legend.textContent=(cpu?"x1…x4 after retirement · "+f.registers.join("  /  ")+". Stage labels show operation · PC. ":"Data-port trace only. ")+
        "V = valid, D = dirty. Stage labels and signals describe the edge. Storage and counters include its effects.";
      const inspectBase=settings.inspect===-1?start:settings.inspect*16;
      ramText.textContent="@"+inspectBase+"   [ "+f.ram.slice(inspectBase/4,inspectBase/4+4).join(", ")+" ]";
      compare.replaceChildren(note("Full run · "+score(settings,history)));
      if(pin){
        const old=memoryRun(pin);
        compare.append(note("Pinned · "+score(pin,old)));
        if(settings.program===pin.program&&(pin.program!=="custom"||settings.custom===pin.custom))
          compare.append(note("Cycle change from pin · "+(history.length-old.length)));
        else compare.append(note("Workloads differ. Compare equal work before inferring a speedup."));
      }else compare.append(note("Pin a full run, then vary one setting to compare."));
    }
    recompute();
  }

  function cacheCell(root,params){
    const ui=frame(root,"Read an SRAM cell",{
      bit:{label:"Stored bit",options:[[1,"1"],[0,"0"]],value:1},
      step:{label:"Phase",min:0,max:3,value:1}
    },({bit,step},pic,out)=>{
      const {width:w,box,line,label,dot}=scope(pic,225,"SRAM read phase "+step+", Q is "+bit);
      const mid=w/2, on=step===1||step===2;
      label(mid,23,["Precharge","Select row","Sense","Isolate"][step],rvMint,"middle",15);
      line("M22 64H"+(w-22),on?rvMint:"#6882a3",2);
      label(mid,55,on?"WL high":"WL low",on?rvMint:rvBlue);
      for(const side of [-1,1]){
        const x=mid+side*(mid-35), q=side<0?bit:1-bit, open=on&&!q;
        const color=open?rvGold:rvBlue;
        line("M"+x+" 42V184",color,3);
        label(x,30,side<0?"BL":"BL′",color);
        label(x,205,open?"drops":step===3?"idle":"high",color);
        const inner=mid+side*49, gate=(inner+x)/2;
        line("M"+gate+" 64V107",on?rvMint:"#6882a3");
        line("M"+x+" 121H"+(gate+side*9)+"M"+(gate-side*9)+" 121H"+inner,rvBlue,2);
        line("M"+(gate-side*9)+" 121L"+(gate+side*9)+" "+(on?121:110),on?rvMint:rvGold,3);
        dot(inner,121,rvMint,4);
        label(inner,106,(side<0?"Q ":"Q′ ")+q,rvMint);
      }
      box(mid-35,111,70,27,"#423b65",6);label(mid,129,"Latch",rvPurple);
      label(mid,178,step===2?"Sense → "+bit:"Feedback holds "+bit,"white");
      out.append(note(["Both read wires start at the same high voltage. The latch remains isolated.",
        "The selected cell begins to discharge the side connected to zero.",
        "The sense amplifier compares BL with BL′. A higher BL means one.",
        "Disconnect the cell before preparing both wires again. The stored bit survives."][step]));
    });
    rvSteps(ui,"step",[["Reset",0],["← Back",v=>v-1],["Step →",v=>v+1]]);
  }

  function cacheCharge(root){
    frame(root,"Charge sharing · ideal capacitors",{
      bit:{label:"Cell voltage",options:[[1,"1 V"],[0,"0 V"]],value:1},
      ratio:{label:"Bit line / cell",min:1,max:24,value:9}
    },({bit,ratio},pic,out)=>{
      const v=(bit+.5*ratio)/(1+ratio),mv=(v-.5)*1000;
      const {width:w,box,label,line}=scope(pic,212,"After sharing "+v.toFixed(3)+" volts");
      line("M14 102H"+(w-14),rvGold,1,"4 4");
      [bit,.5,v,bit].forEach((level,i)=>{
        const x=w*(i+.5)/4,c=[rvBlue,rvPurple,rvGold,rvMint][i];
        box(x-17,44,34,116,"#213853",5);
        if(level)box(x-17,160-level*116,34,level*116,c,4);
        label(x,29,level.toFixed(3),c);
        label(x,186,["Cell","Bit line","Shared","Restored"][i],c,"middle",12);
      });
      out.append(stat("Signal",(mv>0?"+":"")+Math.round(mv*10)/10+" mV"),note("The dashed reference is 0.5 V. The final column assumes ideal sensing and restoration."));
    });
  }

  function cacheWays(root){
    const ui=frame(root,"Same blocks · different victims",{
      step:{label:"Access",min:1,max:5,value:3}
    },({step},pic,out)=>{
      const {width:w,label,box}=scope(pic,220,"LRU vs FIFO after "+step+" accesses");
      const trace=[0,4,0,2,4],dx=(w-24)/5;
      trace.forEach((b,i)=>{
        box(14+i*dx,16,dx-5,32,step===i+1?rvMint:"#223953",6);
        label(12+dx*(i+.5),37,b,step===i+1?"#163445":"#fff");
      });
      label(14,74,"Set 0   ·   oldest → newest",rvBlue,"start");
      ["LRU","FIFO"].forEach((policy,i)=>{
        const q=[]; let hits=0,event;
        for(const b of trace.slice(0,step)){
          const found=q.indexOf(b);
          if(found>=0){
            hits++;event="hit";
            if(i===1)continue;
            q.splice(found,1);
          }else event=q.length===2?"evict "+q.shift():"fill";
          q.push(b);
        }
        const y=90+i*56;
        label(14,y+23,policy,rvBlue,"start");
        for(let j=0;j<2;j++){
          const x=w*(.3+j*.2);
          box(x-24,y,48,35,"#3b395f",6);
          label(x,y+23,q[j]??"–",rvPurple);
        }
        label(w-14,y+23,event,event==="hit"?rvMint:rvGold,"end");
        out.append(stat(policy+" hits",hits));
      });
      out.append(note("Order shows replacement priority. A hit promotes its block only under LRU."));
    });
    rvSteps(ui,"step",[["Reset",1],["← Back",v=>v-1],["Step →",v=>v+1]]);
  }

  function cacheAhead(root){
    frame(root,"Can the next line arrive on time?",{
      distance:{label:"Lookahead",min:1,max:5,value:2}, period:{label:"Cycles per block",min:1,max:8,value:4},
      latency:{label:"Fill latency",min:2,max:20,value:10}
    },({distance,period,latency},pic,out)=>{
      const need=period*distance, span=Math.max(need,latency);
      const {width:w,box,label,line}=scope(pic,162,"Need cycle "+need+", arrives cycle "+latency);
      const dx=(w-40)/span;
      label(20,25,"Prefetch in flight",rvPurple,"start");
      box(20,35,latency*dx,20,rvPurple,4);
      label(20,83,"Useful work before demand",rvMint,"start");
      box(20,92,need*dx,20,rvMint,4);
      line("M"+(20+need*dx)+" 31V122",rvGold,2);
      label(20,144,"0",rvBlue);label(w-20,144,span,rvBlue);
      out.append(stat("Demand",need),stat("Arrival",latency),stat("Wait",Math.max(0,latency-need)),
        note("Assumes enough slots, no queueing and no eviction before use."));
    });
  }

  function cacheWindow(root){
    frame(root,"Independent line reads · one issue port",{
      slots:{label:"Miss entries",min:1,max:6,value:2},
      latency:{label:"Latency",min:2,max:16,value:8}
    },({slots,latency},pic,out)=>{
      const ends=[],start=[];
      for(let i=0;i<8;i++){
        start.push(Math.max((start[i-1]??-1)+1,ends[i-slots]||0)); ends.push(start[i]+latency);
      }
      const {width:w,box,label}=scope(pic,244,"Eight fills finish in "+ends[7]+" cycles");
      const dx=(w-85)/ends[7];
      start.forEach((t,i)=>{
        label(12,23+25*i,"B"+i,rvBlue,"start");
        box(46+dx*t,10+25*i,dx*latency,17,cacheColors[i%4],4);
        label(w-12,23+25*i,ends[i],"#fff","end");
      });
      label(w/2,229,"Time →    ·    completion at right");
      out.append(stat("Last finish",ends[7]),stat("Peak in flight",Math.min(slots,latency)),
        note("One start per cycle at most. A completed fill releases a slot immediately."));
    });
  }

  function cacheShare(root){
    const ui=frame(root,"Two cores · one physical line",{
      step:{label:"Completed events",min:0,max:5,value:2},
      protocol:{label:"Protocol",options:[[1,"Snooping MSI"],[0,"Private copies"]],value:1}
    },({step,protocol},pic,out)=>{
      const events=[[0],[1],[0,8],[1],[1,12]],state=["I","I"],values=[0,0];
      let ram=0,why="No copies yet.",result="—";
      for(const [i,v] of events.slice(0,step)){
        const j=1-i,write=v!==undefined;
        const intervene=protocol&&state[j]==="M"&&state[i]==="I";
        if(intervene){ram=values[j];state[j]="S";}
        if(state[i]==="I"){values[i]=ram;state[i]="S";}
        if(write){
          if(protocol)state[j]="I";
          values[i]=v;state[i]="M";
        }
        result=values[i];
        why=(intervene?"Owner writes back before the read. ":"")+"Core "+(i?"B":"A")+(write?" stores ":" reads ")+result+".";
      }
      const {width:w,box,label,line}=scope(pic,229,why);
      const dx=(w-20)/5;
      ["A R","B R","A W8","B R","B W12"].forEach((s,i)=>{
        const x=10+i*dx;
        box(x+2,10,dx-4,28,step===i+1?rvMint:"#243853",4);
        label(x+dx/2,29,s,step===i+1?"#102738":"#fff","middle",12);
      });
      state.forEach((s,i)=>{
        const x=w*(.25+.5*i),c=s==="I"?"#9fb4cd":s==="M"?rvGold:rvMint;
        box(x-w*.21,56,w*.42,70,c+"20",7);
        label(x,79,"Core "+(i?"B":"A")+" · "+s,c);
        label(x,109,s==="I"?"—":values[i],"white","middle",19);
        line("M"+x+" 127V150H"+w/2+"V172",c,2);
      });
      box(w/2-68,172,136,40,"#373957",6);
      label(w/2,197,"RAM · "+ram,rvPurple);
      out.append(stat("Last value",result),note(why+(protocol?"":" I, S and M now denote absent, clean and dirty local copies only.")));
    });
    rvSteps(ui,"step",[["Reset",0],["← Back",v=>v-1],["Step →",v=>v+1],["Finish",5]]);
  }

  function cachePages(root){
    frame(root,"Index bits vs page offset",{
      size:{label:"Capacity",options:[[16,"16 KiB"],[32,"32 KiB"],[64,"64 KiB"]],value:64},
      ways:{label:"Ways",options:[[2,"2 ways"],[4,"4 ways"],[8,"8 ways"],[16,"16 ways"]],value:8}
    },({size,ways},pic,out)=>{
      const n=Math.log2(size*1024/64/ways),extra=Math.max(0,6+n-12);
      const {width:w,box,label,line}=scope(pic,142,n+" index bits, "+extra+" outside the page offset");
      const dx=(w-24)/16;
      for(let i=0;i<16;i++){
        const bit=15-i,c=bit<6?rvGold:bit>=6+n?rvPurple:bit>=12?"#ff8498":rvMint;
        box(12+dx*i,49,dx-2,32,c+"32",3);
        label(11+dx*(i+.5),69,bit,c,"middle",11);
      }
      line("M"+(12+4*dx)+" 33v62","#fff",2);
      label(15+4*dx,25,"← 4 KiB boundary",rvBlue,"start");
      label(w/2,119,"Tag   ·   set index   ·   6-bit offset",rvBlue);
      out.append(stat("Sets",2**n),stat("Index bits",n),stat("Outside page",extra),
        note("Low 16 bits shown. Pink bits need translation or extra alias handling. Line size is 64 bytes."));
    });
  }

  function cacheLanes(root){
    frame(root,"Eight lanes · two views of the same addresses",{
      stride:{label:"Word stride",min:0,max:9,value:8},base:{label:"First word",min:0,max:7,value:0}
    },({stride,base},pic,out)=>{
      const banks=Array.from({length:8},()=>new Set()),blocks=new Set();
      const {width:w,box,line,label}=scope(pic,213,"Bank map for word stride "+stride);
      const dx=(w-20)/8, center=i=>10+(i+.5)*dx;
      label(12,21,"Word per lane",rvBlue,"start");
      for(let i=0;i<8;i++){
        const word=base+i*stride,b=word%8;
        blocks.add(word>>2);banks[b].add(word);
        box(center(i)-dx/2+2,33,dx-4,30,"#273c5a",4);
        label(center(i),53,word,"white");
        line("M"+center(i)+" 64L"+center(b)+" 142",cacheColors[i%4],1.8);
      }
      banks.forEach((s,i)=>{
        const c=s.size>1?rvGold:s.size?rvMint:rvBlue;
        box(center(i)-dx/2+2,143,dx-4,30,c+"33",4);label(center(i),163,"B"+i,c);
      });
      label(12,198,"Banks · amber means multiple rounds",rvGold,"start",12);
      out.append(stat("Lines",blocks.size),stat("Bank rounds",Math.max(...banks.map(b=>b.size))),
        note("One transaction per distinct 16-byte line. One read per distinct word per bank, with broadcast."));
    });
  }

  // Distributed GPU lab
  function distributedGpu(root, {mode}) {
    const title = el("span");
    const picture = el("div", {class: "w-picture"});
    const note = el("div", {class: "w-readout", "aria-live": "polite"});
    const controls = el("div", {class: "dg-controls"});
    function layout(heading, kind) {
      root.append(el("div", {class: "dg-title"}, el("b", {}, heading), title), picture, controls, note);
      picture.classList.add(kind);
    }

    if (mode === "counts") {
      layout("Two workers", "dg-counts");
      title.textContent = "[correct, checked]";
      const inputs = [[3, 4], [1, 4]];
      const totals = inputs[0].map((value, i) => value + inputs[1][i]);
      const pair = values => `[${values.join(", ")}]`;
      const results = inputs.map(() => el("span", {class: "dg-hot"}));
      inputs.forEach((values, rank) => picture.append(el("div", {class: "dg-card"},
        el("b", {}, `Rank ${rank}`), el("span", {}, pair(values)), el("b", {"aria-hidden": true}, "↓"), results[rank])));
      const choices = [
        ["All-reduce", [totals, totals], "Add matching counts. Both ranks can report 4 out of 8 correct."],
        ["All-gather", [inputs.flat(), inputs.flat()], "Keep the two pairs in order. Both ranks can inspect each worker’s score."],
        ["Reduce-scatter", totals.map(value => [value]), "Add matching counts and split the totals. Rank 0 gets correct predictions and rank 1 gets images checked."],
      ];
      const buttons = choices.map(([name], i) =>
        el("button", {type: "button", onclick: () => select(i)}, name));
      controls.append(...buttons);
      function select(index) {
        const [, outputs, explanation] = choices[index];
        buttons.forEach((button, i) => button.setAttribute("aria-pressed", String(index === i)));
        results.forEach((result, i) => { result.textContent = pair(outputs[i]); });
        note.textContent = explanation;
      }
      select(0);
    } else if (mode === "ring") {
      layout("Ring all-reduce", "dg-ring");
      const ranks = [0, 1, 2, 3];
      const cards = ranks.map(r => el("div", {class: "dg-card"}, el("b", {}, `Rank ${r}`), el("div")));
      const arrow = text => el("span", {"aria-hidden": true}, text);
      picture.append(cards[0], arrow("→"), cards[1], arrow("↑"), arrow(""), arrow("↓"),
        cards[3], arrow("←"), cards[2]);
      let step = 0;
      const back = el("button", {type: "button", onclick: () => show(step - 1)}, "Back");
      const next = el("button", {type: "button", onclick: () => show(step === 6 ? 0 : step + 1)});
      const count = el("span");
      controls.append(back, count, next);
      function show(n) {
        step = n;
        back.disabled = !step;
        next.textContent = step === 6 ? "Reset" : "Next";
        count.textContent = `${step} / 6`;
        title.textContent = !n ? "Start" : n <= 3 ? "Reduce-scatter" : "All-gather";
        let data = ranks.map(r => ranks.map(c => (r + 1) * (c + 1)));
        const touched = [];
        let event = "Follow the arrows. Each rank sends one chunk clockwise per step.";
        for (let t = 0; t < n; t++) {
          // All sends read from the previous round, even when the receiver also sends.
          const previous = data;
          data = previous.map(row => row.slice());
          for (const r of ranks) {
            const dest = (r + 1) % 4;
            const c = (r + (t >= 3 ? 1 : 0) - t % 3 + 4) % 4;
            const value = previous[r][c];
            data[dest][c] = t < 3 ? previous[dest][c] + value : value;
            touched[dest] = c;
            if (!dest) event = `Rank 0 receives chunk ${c} from rank 3. ` + (t < 3
              ? `Add ${previous[0][c]} + ${value} = ${data[0][c]}.` : `Copy ${value} into slot ${c}.`);
          }
        }
        cards.forEach((card, r) => card.lastChild.replaceChildren(...data[r].map((v, c) =>
          el("span", {class: touched[r] === c ? "dg-hot" : "", title: `Chunk ${c}`}, v))));
        note.textContent = event + (n === 6 ? " All four ranks now hold the same sum." : "");
      }
      show(0);
    } else if (mode === "route") {
      layout("Expert routing", "dg-route");
      title.textContent = "Select a token";
      const tokens = [2, 3, 4], experts = [1, 0, 1], scales = [10, -1];
      const paths = svg("svg", {viewBox: "0 0 100 120", preserveAspectRatio: "none", "aria-hidden": true});
      picture.append(paths);
      const lines = tokens.map((_, i) => {
        const y = 20 + i * 40, mid = [60, 20, 100][i];
        const path = svg("path", {d: `M18 ${y} C34 ${y} 28 ${mid} 42 ${mid} H58 C72 ${mid} 66 ${y} 82 ${y}`,
          "vector-effect": "non-scaling-stroke"});
        paths.append(path);
        return path;
      });
      const inputs = tokens.map((v, i) => el("button", {type: "button", onclick: () => select(i),
        "aria-label": `Token ${v} on rank ${i === 2 ? 1 : 0}`}, `R${i === 2 ? 1 : 0} · ${v}`));
      const outputs = tokens.map((v, i) => el("span", {}, v * scales[experts[i]]));
      const nodes = [el("span", {}, "E0 × 10"), el("span", {}, "E1 × −1")];
      picture.append(el("div", {}, inputs), el("div", {}, nodes), el("div", {}, outputs));
      function select(index) {
        inputs.forEach((btn, i) => {
          btn.setAttribute("aria-pressed", String(i === index));
          for (const part of [lines[i], outputs[i]]) part.classList.toggle("dg-hot", i === index);
        });
        paths.append(lines[index]);
        nodes.forEach((node, i) => node.classList.toggle("dg-hot", experts[index] === i));
        note.textContent = `Expert ${experts[index]} maps ${tokens[index]} to ${outputs[index].textContent}. Return it to rank ${index === 2 ? 1 : 0}, position ${index === 1 ? 1 : 0}.`;
      }
      select(0);
    } else {
      layout("Device mesh", "dg-mesh");
      title.textContent = "Select a rank";
      const width = mode === "groups" ? 3 : 2;
      picture.style.gridTemplateColumns = `repeat(${width}, 1fr)`;
      const buttons = Array.from({length: 2 * width}, (_, r) =>
        el("button", {type: "button", onclick: () => focusRank(r)}, el("b", {}, `Rank ${r}`),
          el("span", {}, `${r < width ? "A" : "B"} · shard ${r % width}`)));
      picture.append(...buttons);
      function focusRank(rank) {
        const row = [], column = [];
        buttons.forEach((btn, i) => {
          const sameBatch = Math.floor(i / width) === Math.floor(rank / width);
          const sameShard = i % width === rank % width;
          if (sameBatch) row.push(i);
          if (sameShard) column.push(i);
          btn.classList.toggle("dg-batch", sameBatch);
          btn.classList.toggle("dg-shard", sameShard);
          btn.classList.toggle("dg-horizontal", sameBatch && i % width !== 0);
          btn.classList.toggle("dg-vertical", sameShard && i >= width);
          btn.setAttribute("aria-pressed", String(i === rank));
        });
        note.replaceChildren(el("span", {class: "dg-batch"}, `Tensor group [${row.join(", ")}]`),
          el("span", {class: "dg-shard"}, `Data group [${column.join(", ")}]`));
      }
      focusRank(width === 3 ? 4 : 0);
    }
  }
  // End distributed GPU lab

  const WIDGETS = {
    "cache-machine": cacheMachine,
    "cache-cell": cacheCell,
    "cache-charge": cacheCharge,
    "cache-ways": cacheWays,
    "cache-ahead": cacheAhead,
    "cache-window": cacheWindow,
    "cache-share": cacheShare,
    "cache-pages": cachePages,
    "cache-lanes": cacheLanes,
    "cache-dram": cacheDram,
    "cache-walk": cacheWalk,
    "cache-cost": cacheCost,
    "cache-map": cacheMap,
    "cache-trace": cacheTrace,
    "cache-stride": cacheStride,
    "cache-bus": cacheBus,
    quantum,
    "rv-core": rvCore,
    "rv-fields": rvFields,
    "rv-pipeline": rvPipeline,
    "clock-window": clockWindow,
    "fused-path": fusedPath,
    "mos-section": mosSection,
    "logic-lab": logicLab,
    "mini-float": miniFloat,
    "mul-pipeline": multiplierPipeline,
    "cmos-inverter": cmosInverter,
    "counter-trace": counterTrace,
    "flash-attention": flashAttention,
    "distributed-gpu": distributedGpu,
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
