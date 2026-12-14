// Build the companion from the SAME dimensions and parameters as the drill.
// For training, NumPy spells out the arithmetic rather than recording a graph.
export function companion(topic,level,{inputs,answer}) {
  const {m,n,bytes,step,left,right,rule,scale,bias,target,k,factors,clear,devices,steps,size,last} = inputs;
  const shape = dims=>"("+dims.join(", ")+(dims.length === 1 ? "," : "")+")";
  const array = `a = torch.zeros((${m}, ${n}), dtype=torch.float${8*bytes})`;
  const make = (lib,body,options,why,result=answer)=>{
    const source = (lib === "PyTorch" ? "import torch" : "import numpy as np")+"\n"+body;
    return {lib,source,options,why,answer:result,code:source.replace("___",options[0][0])};
  };
  const torch = (...args)=>make("PyTorch",...args);
  const numpy = (...args)=>make("NumPy",...args);
  switch (topic) {
    case "shapes": {
      const transform = ["","",`.reshape(${n}, -1)`,".T.unsqueeze(1)"][level];
      return torch(`${array}\nx = a${transform}\n(*x.shape, ___)`,[
        ["x.element_size()","Bytes occupied by one element."],
        ["x.numel()","This counts elements across the whole tensor."],
        ["x.size(0)","This returns the length of the first axis."]],"NumPy’s itemsize and PyTorch’s element_size() both measure bytes per element.");
    }
    case "strides": {
      const expr = level === 1 ? "a.T" : level === 2 ? `a[::${step}, :].T` : `torch.flip(a, [0])[::${step}, ::2].T`;
      return torch(`${array}\nx = ${expr}\n___`,[
        ["x.stride()","The jumps between adjacent positions, in elements."],
        ["x.size()","This describes the lengths of axes, not the storage layout."],
        ["x.storage_offset()","This describes the starting position only."]],
        "NumPy reports strides in bytes. PyTorch reports them in elements."+
        (level === 3 ? " PyTorch’s flip copies the reversed data, so the following slice has positive strides." : ""),
        answer.map(x=>Math.abs(x)/bytes));
    }
    case "indexing": {
      const r = Math.floor(answer/n), c = answer%n;
      const expr = level === 1 ? `a[${r}, ${c}]` : level === 2 ? `a[${r-m}, ${c-n}]` :
        `torch.flip(a, [0, 1])[${m-r-1}, ${n-c-1}]`;
      return torch(`a = torch.arange(${m*n}).reshape(${m}, ${n})\ncell = ${expr}\ncell.___`,[
        ["item()","Read one value as a Python number."],
        ["dim()","This returns the number of axes, not the selected value."],
        ["numel()","This counts elements. Every selected cell here has one."]],
        "item() extracts a Python scalar from a one-element tensor."+(level===3 ? " Use flip to reverse both axes in PyTorch." : ""));
    }
    case "broadcast":
      if (!left) return torch(`losses = torch.arange(1, ${n+1})\nweights = torch.ones((${n}, 1))\nweighted = losses * weights\nweighted.___`,[
        ["numel()","Count all the values."],["size(0)","Only counts rows."],["dim()","Counts axes."]],
        "NumPy’s size attribute counts elements. PyTorch’s size() gives the shape, and numel() counts elements.");
      return torch(`x = torch.zeros(${shape(left)})\ny = torch.ones(${shape(right)})\ntuple(torch.___(x, y).shape)`,[
        ["add","Elementwise addition uses broadcasting."],["cat","Concatenation joins tensors along an existing axis."],
        ["stack","Stacking adds a new axis and requires equal shapes."]],
        "Both libraries align trailing dimensions for addition. A mismatch between two non-singleton dimensions fails in both.");
    case "einsum":
      return torch(`x = torch.ones(${shape(left)})\ny = torch.ones(${shape(right)})\ntuple(torch.___('${rule}', x, y).shape)`,[
        ["einsum","Contract the axes described by the equation."],["matmul","Matrix multiplication does not accept a label equation."],
        ["outer","An outer product takes two vectors and keeps all their axes."]],
        "The same explicit equation works here in both libraries. The labels after the arrow set the output order.");
    case "attention":
      return torch(`q = torch.ones(${shape(left)})\nk = torch.ones(${shape(right)})\ntuple((q @ k.___).shape)`,[
        ["transpose(-1, -2)","Swap the key and feature axes."],["transpose(-1, -1)","Swapping an axis with itself leaves the layout unchanged."],
        ["flatten()","Flattening collapses the key and feature axes together."]],
        "PyTorch transpose takes two axis indices. Using negative indices leaves the leading batch and head axes alone.");
    case "autograd":
      if (target != null) return numpy(`w = np.float64(${m})\ntarget = ${k} * w\nerror = w - target\ngrad = ___\ngrad`,[
        ["2 * error","While differentiating, keep the target fixed."],
        [`2 * error * (1 - ${k})`,"This lets the gradient flow through the target."],
        ["error ** 2","That computes the loss itself."]],
        "NumPy has no automatic backward pass here. Detaching the target means its derivative contributes zero.");
      return numpy(`w = np.float64(${m})\nslope = ${scale}\nx = slope * w + ${bias}\ngrad = ___\ngrad`,[
        ["2 * x * slope","Multiply the local slopes."],["x ** 2","This evaluates the loss, not its derivative."],
        ["2 * slope","This drops the factor x from the derivative of the square."]],
        "The derivative of the square is 2x, and the derivative of the affine operation is slope. Multiply both to reach w.");
    case "accumulation":
      return numpy(`terms = np.array([${factors.join(", ")}])\nstart = ${clear}  # first active pass\ngrad = ___\ngrad`,[
        ["terms[start:].sum()","Combine all active contributions."],["terms[:start].sum()","Those terms come before the last reset."],
        ["terms[start:].mean()","Backward adds gradients without dividing by the number of calls."]],
        "Summing the terms since the most recent reset models PyTorch’s leaf gradient buffer.");
    case "batching":
      return numpy(`devices = ${devices}\ncounts = np.array([${Array(steps-1).fill(size).concat(last).join(", ")}])\ntotal = ___\ntotal`,[
        ["counts.sum() * devices","Sum all local samples, then count all devices."],
        ["counts.size * devices","This counts microbatches instead of samples."],
        ["counts.sum()","This covers only one device."]],
        "The entries in counts are batch sizes on one device. The number of entries is the number of microbatches.");
  }
}

export function mountTranslation(host,topic,level,drill,pad) {
  const model = companion(topic,level,drill);
  if (!model) return;
  const manual = model.lib === "NumPy";
  const prompt = {shapes:"Which method measures bytes per element?",strides:"How do you read the strides in elements?",
    indexing:"How do you extract the cell’s value as a Python number?",broadcast:drill.inputs.left ? "Which operation applies the same elementwise addition?" : "Which method counts every output element?",
    einsum:"Which function accepts this contraction equation?",attention:"How do you swap only the two trailing axes?",
    autograd:"Which expression gives the gradient with respect to w?",accumulation:"How do you reconstruct the accumulated gradient?",
    batching:"Which expression counts every sample in the update?"};
  const rank = i => studySkills.fingerprint(model.code+model.options[i][0])>>>0;
  const order = model.options.map((_,i)=>i).sort((a,b)=>rank(a)-rank(b));
  host.innerHTML = `<details><summary>${manual ? "Work it out with NumPy" : "Try the PyTorch version"}</summary>
    <div class="case-columns"><div class="case-source"><div class="case-caption">${model.lib} · Same inputs</div>
      <pre>${esc(model.source)}</pre></div>
      <div><h2>${prompt[topic]}</h2><div class="translate-choices">${order.map(i=>
        `<button type="button" data-option="${i}"><code>${esc(model.options[i][0])}</code></button>`).join("")}</div>
        <div role="status" class="plan-feedback"></div>
        <button type="button" hidden data-copy>Copy to scratchpad ↓</button>
      </div></div></details>`;
  const feedback = host.querySelector(".plan-feedback");
  const buttons = host.querySelectorAll("[data-option]");
  const copy = host.querySelector("[data-copy]");
  const pre = host.querySelector("pre");
  const expected = Array.isArray(model.answer) ? "("+model.answer.join(", ")+")" :
    model.answer === "incompatible" ? "Incompatible shapes" : String(model.answer);
  copy.onclick = ()=>pad.insert(model.code);
  for (const button of buttons) button.onclick = ()=>{
    const index = Number(button.dataset.option);
    const [line,reason] = model.options[index];
    const ok = index === 0;
    pre.textContent = model.source.replace("___",line);
    feedback.className = "plan-feedback "+(ok ? "correct" : "incorrect");
    feedback.textContent = ok ? "Correct. "+model.why : reason+" Try another option.";
    button.disabled = true;
    if (ok) {
      for (const other of buttons) other.hidden = other !== button;
      button.classList.add("translated");
      copy.hidden = false;
      feedback.insertAdjacentHTML("beforeend",`<p><b>${model.lib} result · ${esc(expected)}</b></p>`);
    }
  };
}
