// Only data crosses the worker boundary. In particular the learner's guess
// and target name are compared locally and are never evaluated as Python.
const tuple = values => "(" + values.join(", ") + (values.length === 1 ? "," : "") + ")";
const strings = xs => Array.isArray(xs) ? xs.filter(x => typeof x === "string").slice(0,128) : [];
const numbers = xs => Array.isArray(xs) && xs.length <= 64 && xs.every(Number.isSafeInteger);

export function snapshot(data) {
  const matrix = a => a.shape.length && Array.isArray(a.values) && a.values.length && a.values.length <= 8 &&
    a.values.every(row => Array.isArray(row) && row.length && row.length === a.values[0].length &&
      row.length <= 8 && row.every(x => typeof x === "string"));
  const collect = (list, torch) => (Array.isArray(list) ? list : []).slice(0,128)
    .filter(x => typeof x?.name === "string" && typeof x.dtype === "string" && numbers(x.shape) &&
      numbers(x.strides) && x.strides.length === x.shape.length && (torch || Number.isSafeInteger(x.size)))
    .map(x => ({...x, torch, shared:strings(x.shared), possible:strings(x.possible),
      values:!torch && matrix(x) ? x.values : null}));
  const items = [...collect(data?.arrays, false), ...collect(data?.tensors, true)];
  return {items, last:typeof data?.last === "string" ? data.last : null, truncated:data?.truncated};
}

function layoutLabel(item) {
  if (item.contiguous && item.fortran) return "C- and F-contiguous";
  if (item.contiguous) return item.preview ? "Packed C order (browser preview)" : "C-contiguous";
  return item.fortran ? "F-contiguous" : "Non-contiguous";
}

export function mountInspector(panel, visualize) {
  const summary = panel.querySelector("summary");
  const body = panel.lastElementChild;
  let selected;
  function update({items, truncated}) {
    summary.textContent = "Variables" + (items.length ? " · " + items.length + (truncated ? "+" : "") : "");
    if (!items.length) {
      selected = null;
      body.textContent = "Run code to inspect NumPy arrays and torch tensors.";
      return;
    }
    body.innerHTML = `<div class="variable-list">${items.map(item => `<button type="button">
      <b>${esc(item.name)}</b> ${esc(tuple(item.shape))}</button>`).join("")}</div>
      <div class="variable-info"></div>${truncated ? '<p>Showing up to 128 variables with names up to 128 characters.</p>' : ""}`;
    const info = body.querySelector(".variable-info");
    const buttons = body.querySelectorAll(".variable-list button");
    function choose(i) {
      const item = items[i];
      selected = item.name;
      buttons.forEach((button,j) => button.setAttribute("aria-pressed", j === i));
      const rows = [
        [item.torch ? "Tensor" : "Array", item.name + " · " + item.dtype + " " + tuple(item.shape)],
        ["Strides", tuple(item.strides) + (item.torch ? " elements" : " bytes")],
        ["Layout", layoutLabel(item)],
        [item.torch ? "Same storage" : "Overlaps", item.shared.join(", ") || "No other listed variable"],
      ];
      if (item.possible.length) rows.push(["May overlap", item.possible.join(", ")]);
      if (item.torch) {
        rows.push(["Requires grad", item.requiresGrad ? "True" : "False"],
          ["Gradient", typeof item.grad === "string" ? item.grad : "None"]);
      } else rows.push(["Item size", item.size + " bytes"]);
      info.innerHTML = `<dl>${rows.map(([key,value]) => `<dt>${key}</dt><dd>${esc(value)}</dd>`).join("")}</dl>`;
      if (item.preview) info.innerHTML += "<p class='muted'>The browser preview materializes transposes. Native PyTorch can share storage and swap strides.</p>";
      if (!item.torch && item.values?.length) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = "Show layout";
        button.onclick = () => visualize(item.name);
        info.append(button);
      }
    }
    buttons.forEach((button,i) => button.onclick = () => choose(i));
    choose(Math.max(0, items.findIndex(item => item.name === selected)));
  }
  update({items:[]});
  return {update};
}

function sameOutput(a, b) {
  const compact = line => /^\([\d,\s+-]*\)$/.test(line) ? line.replace(/\s+/g, "") : line;
  return compact(a.trim()) === compact(b.trim());
}

function outputResult(guess, output, source) {
  if (output.includes("… output truncated …")) return {note:"Output was truncated. Predict a shorter selection."};
  if (!output.trim()) return {ok:guess.toLowerCase() === "no output",
    note:"There was no output. Assignments store values silently. Display an expression or use print to see a result."};
  const lines = output.trim().split("\n"), predicted = guess.trim().split("\n");
  const i = Array.from({length:Math.max(lines.length, predicted.length)}, (_, i) => i)
    .find(i => predicted[i] == null || lines[i] == null || !sameOutput(predicted[i], lines[i]));
  const why = /\.strides\b/.test(source) ? "Each stride is a byte jump along one axis. A transpose reorders the jumps and a slice multiplies the jump by its step." :
    /\.shape\b/.test(source) ? "Shape lists the length of each axis in order." :
    "Each displayed expression and print contributes output in execution order. Assignments alone display nothing.";
  if (i == null) return {ok:true, note:why};
  return {ok:false, note:`Line ${i+1} gave ${JSON.stringify(lines[i] ?? "(no line)")} instead of ${JSON.stringify(predicted[i] ?? "(no line)")}. ${why}`};
}

export function comparePrediction({kind, target, guess, source}, output, {items, last}) {
  if (kind === "Output") return outputResult(guess, output, source);
  const name = target || last;
  const transposed = name?.endsWith(".T");
  const item = items.find(x => x.name === (transposed ? name.slice(0,-2) : name));
  if (!item || (item.torch && transposed)) {
    return {note:"Assign the result to an array or tensor, then predict using that variable’s name."};
  }
  const shape = [...item.shape], strides = [...item.strides];
  if (transposed) { shape.reverse(); strides.reverse(); }
  if (kind === "Dtype") {
    const clean = text => text.trim().replace(/^(np|numpy|torch)\./,"");
    const why = item.torch ? "The dtype describes one tensor element." :
      `Each element occupies ${item.size} bytes. Slicing and transposing preserve dtype.`;
    return {ok:clean(guess) === clean(item.dtype), note:`${name} uses ${item.dtype}. ${why}`};
  }
  const actual = kind === "Shape" ? shape : strides;
  const raw = guess.trim().replace(/^\((.*)\)$|^\[(.*)\]$/, "$1$2").replace(/,\s*$/, "").trim();
  const parts = raw ? raw.split(",").map(x => x.trim()) : [];
  const ok = parts.length === actual.length && parts.every((v,i) => /^[+-]?\d+$/.test(v) && Number(v) === actual[i]);
  const units = item.torch ? "elements" : "bytes";
  let why;
  if (!actual.length) why = "A scalar has no axes.";
  else if (kind === "Shape") why = shape.length === 2 ? `There are ${shape[0]} rows and ${shape[1]} columns.` :
    "The lengths in axis order are " + shape.join(", ") + ".";
  else if (shape.length === 2) {
    why = `A step down moves ${strides[0]} ${units}. A step right moves ${strides[1]} ${units}.`;
    if (!item.torch && strides[0] === shape[1]*item.size && strides[1] === item.size) {
      why += ` Each row spans ${shape[1]} × ${item.size} = ${strides[0]} bytes.`;
    }
  } else why = "Steps in " + units + " by axis are " + strides.join(", ") + ".";
  if (transposed) why += ` Transposing reverses the axes of ${item.name}.`;
  if (kind === "Strides" && item.preview) why += " The browser preview packs data in row-major order.";
  return {ok, note:`${name} has ${kind.toLowerCase()} ${tuple(actual)}. ${why}`};
}

export function mountPrediction(host, execute, title) {
  const form = host.querySelector(".scratch-prediction");
  const result = host.querySelector(".prediction-feedback");
  form.innerHTML = `<div class="scratch-bar"><b>Predict before running</b><button type="button">Cancel</button></div>
    <pre></pre><div class="viz-controls"><label>Predict <select>
    <option>Output</option><option>Shape</option><option>Strides</option><option>Dtype</option></select></label>
    <label hidden>Variable <input maxlength="130" placeholder="a or a.T" autocomplete="off"></label></div>
    <p class="muted"></p><label>Your prediction<textarea rows="2" maxlength="4000" required spellcheck="false"></textarea></label>
    <p class="muted">Missed predictions and their code are saved in your local mistake notebook.</p>
    <button type="submit" class="primary">Run &amp; check</button>`;
  const kind = form.querySelector("select"), target = form.querySelector("input"), guess = form.querySelector("textarea");
  let source, snippet, pending;
  function hint() {
    const output = kind.value === "Output";
    target.parentElement.hidden = output;
    form.querySelector("p").textContent = output ? "Enter the full output, one line per result, or “no output”." :
      "Name an array or tensor, or leave blank for the last displayed array. " +
      (kind.value === "Strides" ? "Use bytes for NumPy and elements for torch." : "");
    guess.placeholder = {Shape:"(rows, columns)", Strides:"(row stride, column stride)", Dtype:"float32", Output:"Expected output"}[kind.value];
  }
  kind.onchange = hint;
  form.querySelector("button").onclick = () => { form.hidden = true; };
  form.onsubmit = event => {
    event.preventDefault();
    if (!guess.value.trim() || form.hidden) return;
    execute(source, snippet, {source, kind:kind.value, target:target.value.trim(), guess:guess.value.trim()});
  };
  function open(code, example, preset) {
    source = code;
    snippet = example;
    form.hidden = false;
    result.hidden = true;
    form.querySelector("pre").textContent = source;
    target.value = [...source.matchAll(/^([a-zA-Z_]\w*)\s*=(?!=)/gm)].at(-1)?.[1] || "";
    if (preset) { kind.value = preset.kind; target.value = preset.target; }
    guess.value = "";
    hint();
    guess.focus({preventScroll:true});
    form.scrollIntoView({block:"nearest"});
  }
  function start(prediction) {
    pending = prediction;
    form.hidden = result.hidden = true;
  }
  function finish(output, data, failed) {
    if (!pending) return;
    const {ok, note} = failed ? {note:"Fix the error and try predicting again."} : comparePrediction(pending, output, data);
    result.hidden = false;
    result.className = "prediction-feedback " + (ok == null ? "" : ok ? "correct" : "incorrect");
    result.querySelector("b").textContent = ok == null ? "Not checked" : ok ? "Correct" : "Try again";
    result.querySelector("span").textContent = (ok === false ? "You predicted " + pending.guess.slice(0,160) + ". " : "") + note;
    result.querySelector(".book-notice")?.remove();
    if (typeof mistakeBook !== "undefined") mistakeBook.prediction(title, pending, {ok, note}, result);
    pending = null;
  }
  return {open, start, finish};
}
