// Small, bounded visual models of the generated examples. No Python runtime
// is required to explore them. Only the form's Check action records a result.
const range = n => Array.from({length:n},(_,i)=>i);
const signed = n => n < 0 ? "−"+Math.abs(n) : "+"+n;

export function hintFor(topic, {inputs,answer}, raw = "") {
  const {n,m,bytes,scale,bias,factors,size,steps,last,left} = inputs;
  const guess = Number(raw);
  if (Array.isArray(answer) && raw && raw !== "incompatible") {
    const parts = raw.replace(/[()[\]]/g,"").replace(/,\s*$/,"").split(",").map(Number);
    if (topic === "shapes" && parts.length === answer.length-1 && parts.every((x,i)=>x === answer[i]))
      return "The shape is right. Append the byte size of one element.";
    if (topic === "strides" && parts[0] === answer[1] && parts[1] === answer[0])
      return "Those are the strides before .T. What happens to the axis order?";
    if (parts.length === answer.length && parts[0] === answer[0] && topic === "broadcast")
      return "Your first axis is right. Compare the remaining sizes from the right, one pair at a time.";
    if (topic === "einsum" && parts.length > answer.length)
      return "Only labels after the arrow belong to the output. Which label was summed out?";
  }
  switch (topic) {
    case "indexing":
      if (raw && Number.isInteger(guess) && guess >= 0 && guess < m*n)
        return `You picked a[${Math.floor(guess/n)}, ${guess%n}]. ${Math.floor(guess/n) === Math.floor(answer/n) ? "The row is right. Check the column." : "Check the row first, counting from zero."}`;
      return "Count from zero. A negative index counts from the end, and ::-1 reverses that axis.";
    case "shapes": return `The array holds ${m*n} elements. Reshaping preserves that count. Divide ${bytes*8} bits by 8 to find bytes per element.`;
    case "strides": return `Each original row takes ${n} × ${bytes} bytes. Apply the slice steps, including their signs, before swapping axes.`;
    case "broadcast": return !left ? "The losses line up with the last axis. Count every pairing of a loss with a weight."
      : "Start on the right. Equal sizes match, and a missing axis or a 1 can expand. Two different sizes above 1 clash.";
    case "einsum": return "Read the labels after the arrow in order. Find the size of each label in the inputs.";
    case "attention": return "Swap the last two axes of k. The feature dimension disappears in the dot product. Keep queries and keys.";
    case "autograd":
      if (inputs.target != null) return "Separate the two paths from w to loss. Does the target still depend on w during backward()?";
      if (raw && scale !== 1 && guess === 2*(scale*m+bias)) return "That’s the derivative with respect to x. Multiply by dx/dw to reach w.";
      return "Work backward from the square. Its slope is 2x. Multiply by the slope of the line from w to x.";
    case "accumulation": return raw && guess === factors.at(-1)
      ? "That’s just the last multiplier. Look for earlier contributions since the last reset."
      : "Each backward adds to w.grad. Setting it to None clears all earlier contributions.";
    case "batching": return raw && guess === (steps-1)*size+last
      ? "That’s one device’s total. How many devices contribute to the update?"
      : "Count the full microbatches on one device, include its last batch, then scale to all devices.";
  }
}

export function mountWorkbench(host, topic, level, {inputs}, field) {
  const {m,n,bytes,step,left,right,rule,scale,bias,factors,clear,devices,size,steps,last} = inputs;
  function predict(value) {
    field.value = String(value);
    field.dispatchEvent(new Event("input",{bubbles:true}));
  }
  function panel(title, subtitle, body) {
    host.innerHTML = `<h2>${title}</h2><p>${subtitle}</p><div class="tensor-model">${body}</div><output></output>`;
  }
  const output = text => { host.querySelector("output").textContent = text; };

  if (["indexing","shapes","strides"].includes(topic)) {
    const index = topic === "indexing", memory = topic === "strides";
    const original = range(m).map(i=>range(n).map(j=>i*n+j));
    let changed = original;
    if (memory) {
      const jump = level === 1 ? 1 : step;
      const sliced = (level === 3 ? [...original].reverse() : original).filter((_,i)=>i%jump === 0);
      changed = range(n).filter(j=>level < 3 || j%2 === 0).map(j=>sliced.map(row=>row[j]));
    } else if (!index && level === 2) changed = range(n).map(i=>range(m).map(j=>i*m+j));
    else if (!index && level === 3) changed = range(n).map(j=>original.map(row=>row[j]));
    const switchable = changed !== original;
    panel(index ? "Select a cell" : memory ? "Byte offsets" : "Array layout",
      index ? "Pick a value in a to fill your answer." : memory ? "Compare positions in the original buffer. Select a cell to inspect its offset."
      : "Select a cell to trace its position in memory.",
      (switchable ? '<div class="tensor-switch"><button aria-pressed="true">Original · a</button><button aria-pressed="false">Result · x</button></div>' : "") +
      '<div class="tensor-grid"></div>');
    const grid = host.querySelector(".tensor-grid");
    const tabs = host.querySelectorAll(".tensor-switch button");
    let selected = null;
    function draw(transformed) {
      const data = transformed ? changed : original;
      tabs.forEach((button,i)=>button.setAttribute("aria-pressed",String(i === Number(transformed))));
      grid.style.setProperty("--cols",data[0].length);
      grid.innerHTML = data.map((row,i)=>row.map((v,j)=>{
        const coords = [i,...(transformed && !memory && level === 3 ? [0] : []),j];
        const name = `${transformed ? "x" : "a"}[${coords.join(", ")}]`;
        const label = index ? v : memory ? v*bytes : 0;
        return `<button data-cell="${v}" aria-label="${name} = ${label}${memory ? ' bytes from start' : ''}" data-name="${name}" aria-pressed="${v === selected}">${label}</button>`;
      }).join("")).join("");
      function describe(button) {
        output(button ? `${button.dataset.name}${index ? " = "+selected : " · element "+selected+" · offset "+(selected*bytes)+" B"}`
          : transformed && level === 3 && !memory ? "Showing x[:, 0, :] with the singleton axis fixed."
          : selected != null ? "This element was skipped by the slice." : `a · ${m} rows × ${n} columns`);
      }
      describe(grid.querySelector('[aria-pressed="true"]'));
      grid.onclick = event => {
        const button = event.target.closest("button");
        if (!button) return;
        selected = Number(button.dataset.cell);
        for (const cell of grid.children) cell.setAttribute("aria-pressed",String(button === cell));
        describe(button);
        if (index) predict(selected);
      };
    }
    tabs.forEach((button,i)=>button.onclick = ()=>draw(i === 1));
    draw(false);
    return;
  }

  if (left) {
    const labels = rule?.split("->")[0].split(",");
    const attention = topic === "attention";
    const names = ["batch","head","query","feature"];
    if (left.length === 3) names.splice(1,1);
    function axes(name, dims, i) {
      const keys = labels ? [...labels[i]] : attention ? names.slice(-dims.length).map(x=>i && x==="query" ? "key" : x) : [];
      return `<div class="tensor-axes"><strong>${name}</strong>${dims.map((d,j)=>
        `<button data-axis="${d}">${keys[j] ? "<small>"+keys[j]+"</small>" : ""}${d}</button>`).join("")}</div>`;
    }
    panel("Build the output shape","Select input dimensions in output order. You can use a dimension more than once.",
      axes(attention ? "q" : "x",left,0)+axes(attention ? "k" : "y",right,1)+
      `<div class="tensor-tools">${topic === "broadcast" ? '<button data-fail>Incompatible</button>' : ""}<button data-undo>Undo</button><button data-clear>Clear</button></div>`);
    const parts = () => field.value.match(/-?\d+/g) || [];
    field.addEventListener("input",()=>output("Prediction   "+(field.value || "…")));
    host.onclick = event => {
      const button = event.target.closest("button");
      if (!button) return;
      const dims = parts();
      if (button.hasAttribute("data-fail")) return predict("incompatible");
      if (button.hasAttribute("data-clear")) return predict("");
      if (button.hasAttribute("data-undo")) dims.pop();
      else if (dims.length < 8) dims.push(button.dataset.axis);
      predict(dims.length ? "("+dims.join(", ")+")" : "");
    };
    output("Prediction   …");
    return;
  }

  if (topic === "autograd") {
    if (inputs.target != null) {
      const {target,k} = inputs;
      panel("Two paths to the loss","Choose the slope of the target with respect to w during backward().",
        `<div class="tensor-chain"><button aria-pressed="false"><small>constant</small>0</button>
          <button aria-pressed="false"><small>connected</small>${k}</button></div>`);
      const buttons = host.querySelectorAll("button");
      buttons.forEach((button,i)=>button.onclick = ()=>{
        buttons.forEach(other=>other.setAttribute("aria-pressed",String(button === other)));
        const slope = i*k;
        const gradient = 2*(m-target)*(1-slope);
        output(`2 × (${m} − ${target}) × (1 − ${slope}) = ${gradient}`);
        predict(gradient);
      });
      output(`w = ${m} · target = ${target} · loss = ${(m-target)**2}`);
      return;
    }
    const x = m*scale+bias;
    const nodes = [["w",m,"This leaf stores the final gradient in w.grad."],
      ["x",x,`x = ${scale} × ${m} ${bias ? "+ "+bias : ""}. The local slope dx/dw is ${scale}.`],
      ["loss",x*x,"The square contributes a slope of 2x. Follow the arrows backward to w."]];
    panel("Trace the gradient","Select a node to inspect its value and local derivative.",
      `<div class="tensor-chain">${nodes.map(([name,value],i)=>
        (i ? `<span>${i === 1 ? "× "+scale+(bias ? " + "+bias : "") : "square"}<br>⟶</span>` : "")+
        `<button aria-pressed="false"><small>${name}</small>${value}</button>`).join("")}</div>
      <div class="tensor-reverse">← &nbsp; backward()</div>`);
    const buttons = host.querySelectorAll("button");
    buttons.forEach((button,i)=>button.onclick = ()=>{
      buttons.forEach(other=>other.setAttribute("aria-pressed",String(button === other)));
      output(nodes[i][2]);
    });
    output("Forward values shown above. Start at the loss.");
    return;
  }

  if (topic === "broadcast") {
    panel("Count the pairings","Choose how the two vectors combine. Each dot represents a weighted loss.",
      `<div class="tensor-switch"><button>One to one</button><button>All pairs</button></div><div class="tensor-dots" style="--cols:${n}"></div>`);
    const buttons = host.querySelectorAll("button");
    buttons.forEach((button,i)=>button.onclick = ()=>{
      buttons.forEach(other=>other.setAttribute("aria-pressed",String(button === other)));
      const count = i ? n*n : n;
      host.querySelector(".tensor-dots").innerHTML = "<i></i>".repeat(count);
      output(`${i ? n : 1} × ${n} = ${count} values`);
      predict(count);
    });
    return;
  }

  const grad = topic === "accumulation";
  const values = grad ? factors : range(steps).map(i=>i === steps-1 ? last : size);
  panel(grad ? "Build w.grad" : "Build one update",
    grad ? "Select the backward passes that still contribute to w.grad." : "Select batches for one device, then choose how many devices to count.",
    `<div class="tensor-chain">${values.map((v,i)=>(clear && i===clear ? "<span>reset</span>" : "")+
      `<button data-term aria-pressed="false"><small>${grad ? "pass" : "batch"} ${i+1}</small>${grad ? signed(v) : v}</button>`).join("")}</div>`+
    (grad ? "" : `<label>Devices <select>${[1,devices].map(d=>`<option>${d}</option>`).join("")}</select></label>`));
  const buttons = [...host.querySelectorAll("[data-term]")];
  function update() {
    const selected = values.filter((_,i)=>buttons[i].getAttribute("aria-pressed") === "true");
    const copies = grad ? 1 : Number(host.querySelector("select").value);
    const total = selected.reduce((a,b)=>a+b,0)*copies;
    output(`(${selected.join(" + ") || "0"})${grad ? "" : " × "+copies} = ${total}`);
    predict(total);
  }
  buttons.forEach(button=>button.onclick = ()=>{
    button.setAttribute("aria-pressed",String(button.getAttribute("aria-pressed") !== "true"));
    update();
  });
  host.onchange = update;
}
