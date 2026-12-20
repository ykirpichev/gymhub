// A seeded URL reopens the exact same problem for a scheduled review.
// Only bounded numbers and template literals go into the scratchpad.
import {cases} from "./tensor-cases.js";
import {mountTranslation} from "./study-translate.js";
import {mountWorkbench, hintFor} from "./study-workbench.js";
import {mountScratchpad} from "./scratchpad.js";

const tuple = xs => "(" + xs.join(", ") + (xs.length === 1 ? "," : "") + ")";
const display = x => Array.isArray(x) ? tuple(x) : String(x);

export function lossExercise(candidate) {
  // Only a bounded size enters this reviewed template. Never execute candidate source.
  const valid = candidate && Object.getPrototypeOf(candidate)===Object.prototype &&
    Object.keys(candidate).sort().join(",")==="family,n,version" &&
    candidate.family==="weights" && candidate.version===2 &&
    Number.isInteger(candidate.n) && candidate.n>=3 && candidate.n<=10;
  const n=valid ? candidate.n : 4;
  return {
    inputs:{n}, family:"weights", version:2, provenance:valid?"template":"curated",
    code:`import numpy as np\nlosses = np.arange(1, ${n+1})\nweights = np.arange(2, ${n+2}).reshape(${n}, 1)\nweighted = losses * weights\nweighted.size`,
    question:`You need one weighted loss for each of ${n} examples. How many values does the code actually produce?`,
    answer:n*n,
    why:`The length-${n} vector lines up with the last axis. Each of ${n} weights multiplies all ${n} losses. Use losses * weights[:, 0] to get ${n} paired products. Check their values too. A reduction over all pairs gives the wrong totals.`
  };
}

export function generate(topic, level, seed, family = "") {
  const pick = n => {
    seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
    return Math.floor(seed / 4294967296 * n);
  };
  const m = 2+pick(7), n = 3+pick(8), k = 2+pick(5), b = 2+pick(3);
  const bytes = [4,8,2][pick(Math.min(level+1,3))];
  const arr = `a = np.zeros((${m}, ${n}), dtype=np.float${8*bytes})`;
  const inputs = {m,n,bytes};
  const numpy = (src, answer, why, question = "What shape does the final expression return?") =>
    ({inputs,code:"import numpy as np\n" + src, answer, why, question});
  switch (topic) {
    case "shapes": {
      const dims = level === 1 ? [m,n] : level === 2 ? [n,m] : [n,1,m];
      const reshape = level === 1 ? "" : level === 2 ? `.reshape(${n}, -1)` : `.T[:, None, :]`;
      return numpy(`${arr}\nx = a${reshape}\n(*x.shape, x.itemsize)`, [...dims,bytes],
        `The shape is ${tuple(dims)}. One float${8*bytes} uses ${8*bytes} ÷ 8 = ${bytes} bytes.`,
        "Give the dimensions of x followed by the size of one element in bytes, all in one tuple.");
    }
    case "strides": {
      const step = 2+pick(3);
      inputs.step = step;
      const slice = ["","",`[::${step}, :]`,`[::-${step}, ::2]`][level];
      const row = n*bytes, scale = [0,1,step,-step][level], col = level === 3 ? 2 : 1;
      return numpy(`${arr}\nx = a${slice}.T\nx.strides`, [col*bytes,scale*row],
        `A row spans ${n} × ${bytes} = ${row} bytes. ${slice ? "Slicing multiplies each stride by its step. " : ""}Before transposing the strides are ${tuple([scale*row,col*bytes])}. Transposing swaps them.`,
        "What are x’s strides in bytes? Enter a tuple.");
    }
    case "indexing": {
      const r = pick(m), c = pick(n);
      const expr = level === 1 ? `a[${r}, ${c}]` : level === 2 ? `a[${r-m}, ${c-n}]` : `a[::-1, ::-1][${m-r-1}, ${n-c-1}]`;
      return numpy(`a = np.arange(${m*n}).reshape(${m}, ${n})\n${expr}`,r*n+c,
        `In the original array this is row ${r}, column ${c} (zero-based). Count ${r} × ${n} + ${c}.`,
        "Which integer does the last line select?");
    }
    case "broadcast": {
      if (family === "weights-v2") return lossExercise({family:"weights",version:2,n});
      if (family === "weights") {
        return numpy(`losses = np.arange(1, ${n+1})\nweights = np.ones((${n}, 1))\nweighted = losses * weights\nweighted.size`, n*n,
          `np.arange(1, ${n+1}) stops before ${n+1}, so losses contains ${n} values (1 through ${n}). Broadcasting (${n},) with (${n}, 1) pairs every loss with every weight. That gives ${n} rows × ${n} columns = ${n*n} values. Use losses * weights[:, 0] for one value per example.`,
          `You need one weighted loss for each of ${n} examples. How many values does the code actually produce?`);
      }
      const mismatch = level === 3 && pick(2);
      const left = level === 1 ? [m,1] : [b,m,1];
      const right = level === 1 ? [n] : level === 2 ? [1,n] : [mismatch ? b+1 : 1,1,n];
      Object.assign(inputs,{left,right});
      return numpy(`x = np.zeros(${tuple(left)})\ny = np.ones(${tuple(right)})\n(x + y).shape`,
        mismatch ? "incompatible" : [...left.slice(0,-1), n],
        mismatch ? `The leading sizes ${b} and ${b+1} differ and neither is 1.` :
          "Align dimensions from the right. Missing dimensions act like 1, and each singleton expands to match the other operand.",
        "What shape results? Type incompatible if the addition fails.");
    }
    case "einsum": {
      const [rule,left,right,out] = level === 1 ? ["ij,jk->ik",[m,k],[k,n],[m,n]] :
        level === 2 ? ["bij,bkj->bik",[b,m,k],[b,n,k],[b,m,n]] :
          ["bij,kj->kbi",[b,m,k],[n,k],[n,b,m]];
      Object.assign(inputs,{left,right,rule});
      return numpy(`x = np.ones(${tuple(left)})\ny = np.ones(${tuple(right)})\nnp.einsum('${rule}', x, y).shape`,
        out, `Sum over j (size ${k}). Keep the axes in the order ${rule.split("->")[1]}.`);
    }
    case "attention": {
      const prefix = level === 1 ? [] : level === 2 ? [b] : [b,2+pick(5)];
      const keyPrefix = level === 3 ? [1,prefix[1]] : prefix;
      Object.assign(inputs,{left:[...prefix,m,k],right:[...keyPrefix,n,k]});
      return numpy(`q = np.ones(${tuple([...prefix,m,k])})\nk = np.ones(${tuple([...keyPrefix,n,k])})\n(q @ k.swapaxes(-1, -2)).shape`,
        [...prefix,m,n], `Match the feature dimension ${k}. Each of ${m} queries scores ${n} keys. Keep the broadcast batch and head axes, if present.`);
    }
    case "autograd": {
      if (family === "detach") {
        const target = m*k, delta = m-target;
        return {inputs:{m,k,target},code:`import torch\nw = torch.tensor(${m}., requires_grad=True)\ntarget = w.detach() * ${k}\nloss = (w - target) ** 2\nloss.backward()\nw.grad.item()`,
          question:"A model learns from a copy of its own prediction. What gradient reaches w?",
          answer:2*delta,why:`The target has value ${target}, but detach() cuts its gradient path. Treat it as a constant. The gradient is 2 × (${m} − ${target}) = ${2*delta}.`};
      }
      const scale = level === 1 ? 1 : level === 2 ? k : -k, bias = level === 3 ? n : 0;
      const expr = level === 1 ? "w" : `w * (${scale}.)${bias ? " + "+bias+"." : ""}`;
      return {inputs:{m,scale,bias},code:`import torch\nw = torch.tensor([${m}.], requires_grad=True)\nx = ${expr}\nloss = (x * x).sum()\nloss.backward()\nw.grad.item()`,
        question:"What is the scalar gradient of loss with respect to w?", answer:2*(scale*m+bias)*scale,
        why:`x = ${scale*m+bias}. The derivative of x² is 2x, and dx/dw is ${scale}. Multiply them.`};
    }
    case "accumulation": {
      const factors = level === 1 ? [m,m] : level === 2 ? [m,n,k] : [m,-n,k,b];
      const clear = level === 3 ? 1+pick(3) : 0;
      const steps = factors.map((f,i) => (i && i === clear ? "w.grad = None\n" : "") + `(w * (${f}.)).sum().backward()`);
      const active = factors.slice(clear);
      return {inputs:{factors,clear},code:`import torch\nw = torch.tensor([1.], requires_grad=True)\n${steps.join("\n")}\nw.grad.item()`,
        question:"What is the final gradient stored on w?", answer:active.reduce((s,x) => s+x,0),
        why:`Each backward adds its multiplier. ${clear ? "Discard the contributions before the reset. " : ""}Add ${active.join(" + ")}.`};
    }
    case "batching": {
      const devices = 2**(1+pick(3)), size = 2**(1+pick(5)), steps = level === 1 ? 1 : k;
      const last = level === 3 ? 1+pick(size-1) : size;
      return {inputs:{devices,size,steps,last},code:`devices = ${devices}\nsteps = ${steps}\nper_device = ${size}\nlast_batch = ${last}\ndevices * ((steps - 1) * per_device + last_batch)`,
        question:`${devices} devices each process ${steps} microbatch${steps === 1 ? "" : "es"} per update. Each microbatch has ${size} samples${last !== size ? " except the last on each device, which has "+last : ""}. How many samples contribute to one update?`,
        answer:devices*((steps-1)*size+last), why:`Count ${steps-1} full batches plus ${last} samples on each device. Multiply that total by ${devices}.`};
    }
  }
}

export function check(raw, expected, broadcast) {
  const text = raw.trim().toLowerCase();
  if (broadcast && text === "incompatible") return expected === text;
  if (!Array.isArray(expected) && typeof expected === "number") {
    return /^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/.test(text) ? Number(text) === expected : null;
  }
  const match = text.match(/^(?:\(([^()]*)\)|\[([^\[\]]*)\]|([^()[\]]+))$/);
  if (!match) return null;
  const parts = (match[1] ?? match[2] ?? match[3]).replace(/,\s*$/,"").split(",").map(x=>x.trim());
  if (!parts.every(x=>/^[+-]?\d+$/.test(x))) return null;
  return Array.isArray(expected) && expected.length === parts.length && expected.every((x,i) => x === Number(parts[i]));
}

const practice = topic => "#/plans/practice/" + topic;
const map = topic => "#/plans/map/" + topic;
const followups = {
  broadcast:{family:"weights-v2",label:"Check a weighted loss"},
  autograd:{family:"detach",label:"Try a detached target"}
};

// A notebook entry proves a miss. Its review stage may be self-reported.
// Only checked attempts can replace it with a positive mark.
export function progress(gyms, skills, book) {
  const gym = gyms.find(g => g.id === "pytorch-numpy");
  const evidence = new Map();
  function add(item, ok) {
    const topic = skills.classify(item);
    if (topic) evidence.set(skills.fingerprint(item.skillId || item.id), {topic,ok});
  }
  for (const course of gyms) {
    for (const p of course.problem_list || []) {
      if (["lesson","checklist","essay"].includes(p.kind) || p.warmup || !isSolved(course,p.slug)) continue;
      const catalogKey = course.id+"/"+p.slug;
      add({slug:p.slug,title:p.title,catalogKey,id:"answer/#/gym/"+catalogKey},true);
    }
  }
  for (const item of book.entries().reverse()) {
    if (item.stage === 0) add(item,false);
  }
  const history = skills.read();
  for (const x of history) {
    evidence.delete(x.id);
    evidence.set(x.id,x);
  }
  const rows = {};
  for (const [topic,[title,needs,lesson]] of Object.entries(skills.topics)) {
    const recent = [...evidence.values()].filter(x => x.topic === topic).slice(-5);
    const right = recent.filter(x => x.ok).length;
    const count = recent.length;
    const last = recent.at(-1);
    const gap = count > 0 && !last.ok;
    const corrected = last?.ok && last.first === false;
    const confidentMiss = gap && last.first === false && last.confidence === "sure";
    const unsure = last?.ok && last.first && last.confidence === "unsure";
    const level = gap || right < 2 ? 1 : right < 4 ? 2 : 3;
    const label = !count ? "Untried" : gap ? "Review" : corrected ? "Corrected" : unsure ? "Check again" : "Practice";
    const href = gym?.problem_list?.some(p => p.slug === lesson) ? "#/gym/pytorch-numpy/" + lesson : "";
    const due = skills.recall(history.filter(x=>x.topic === topic));
    rows[topic] = {topic,title,needs,href,recent,right,count,level,label,gap,corrected,confidentMiss,unsure,due,library:skills.library(topic)};
  }
  return {rows,next:recommend(rows,skills.focus())};
}

export function recommend(rows, focus) {
  const pool = Object.values(rows).filter(x => focus === "Mixed" || x.library === focus);
  const newest = (a,b) => (b.recent.at(-1)?.lastAt || 0) - (a.recent.at(-1)?.lastAt || 0);
  // Alternate libraries in mixed practice, then move on after two successes.
  const last = pool.filter(x=>x.recent.at(-1)?.lastAt).sort(newest)[0];
  const ready = pool.filter(x=>x.needs.every(id=>rows[id].right >= 2));
  return pool.filter(x=>x.confidentMiss).sort(newest)[0] || pool.filter(x=>x.gap).sort(newest)[0]
    || pool.filter(x=>x.corrected).sort(newest)[0]
    || pool.filter(x=>x.due && x.due <= Date.now()).sort((a,b)=>a.due-b.due)[0]
    || pool.filter(x=>x.unsure).sort(newest)[0]
    || ready.sort((a,b)=>a.level-b.level ||
      Number(a.library === last?.library)-Number(b.library === last?.library) || a.right-b.right || newest(b,a))[0];
}

function reasonFor(row) {
  if (row.confidentMiss) return "You felt confident on a first try that missed. Try a fresh example and explain each step before checking.";
  if (row.gap) return "Your last prediction missed. Try a fresh example at level 1.";
  if (row.corrected) return "You corrected your last answer. Try a new example to check what stuck.";
  if (row.due && row.due <= Date.now()) return "Time to revisit this skill. Try a new prediction from memory.";
  if (row.unsure) return "You got it right while unsure. Try another example to see if you can explain why.";
  if (row.count) return `${row.right} of ${row.count} recent ${row.count === 1 ? "exercise" : "exercises"} correct. ${row.level < 3 ? "Practice toward level "+(row.level+1)+"." : "Try another variation."}`;
  return {
    shapes:"Explore an array and predict its shape and element size.",
    strides:"Trace how a transpose changes the distance between elements.",
    indexing:"Pick the cell selected by an index expression.",
    broadcast:"Line up two arrays and build the output shape.",
    einsum:"Follow the axis labels to predict the result of a contraction.",
    attention:"Match queries with keys to find the shape of the scores.",
    autograd:"Follow a value through a graph and predict its gradient.",
    accumulation:"Choose which backward passes contribute to the gradient.",
    batching:"Count the samples that reach a single update."
  }[row.topic];
}

function focusPicker(focus) {
  return `<div class="tensor-focus" role="group" aria-label="Practice focus">${["Mixed","NumPy","PyTorch"].map(name =>
    `<button type="button" data-focus="${name}" aria-pressed="${focus === name}">${name}</button>`).join("")}</div>`;
}

function wireFocus(host, skills, draw) {
  for (const button of host.querySelectorAll("[data-focus]")) button.onclick = () => {
    const focus = button.dataset.focus;
    skills.focus(focus);
    draw(focus);
    view.querySelector(`[data-focus="${focus}"]`).focus({preventScroll:true});
  };
}

export function mountCoursePractice(host, gym, skills, book) {
  const {rows} = progress([gym],skills,book);
  function draw(focus) {
    const row = recommend(rows,focus);
    host.innerHTML = `<div class="tensor-choice"><span class="eyebrow">Interactive practice</span>${focusPicker(focus)}</div>
      <div class="tensor-pick" aria-live="polite"><h3>${row.library} · ${row.title} <span>Level ${row.level}</span></h3>
        <p>${reasonFor(row)}</p></div>
      <div class="tensor-links">${quickRefresher.button("pytorch-numpy")}<a href="#/plans/numpy">NumPy lab</a><a href="#/plans/map">Knowledge map</a><a href="#/plans/debug">Debug code</a>
        <a class="button primary" href="${practice(row.topic)}">Try a drill →</a></div>`;
    wireFocus(host,skills,draw);
  }
  draw(skills.focus());
}


function historyEntry(mark) {
  const date = new Date(mark.firstAt).toLocaleDateString(undefined,{month:"short",day:"numeric",year:"numeric"});
  const result = mark.first ? (mark.ok ? "Correct" : "Correct, then missed") : mark.ok ? "Corrected on retry" : "Missed";
  const context = [mark.confidence === "sure" && "Confident", mark.confidence === "unsure" && "Unsure", mark.first && !mark.hint && !mark.output && "No help recorded",
    mark.hint && "Hint used", mark.output && "Scratchpad output seen", mark.seconds!=null && mark.seconds+" s active",mark.idle && "Idle time excluded"].filter(Boolean);
  return `<li><span>${date}</span><div><strong>${result}</strong>${context.length ? "<br>"+context.join(" · ") : ""}</div></li>`;
}

function renderMap({rows,next}, chosen, book, skills, focus = skills.focus()) {
  setCrumbs([["Plans","#/plans"],["Knowledge map",null]]);
  const current = rows[chosen] || next;
  const link = id => `<a href="${map(id)}">${rows[id].title}</a>`;
  const weak = current.needs.map(key => rows[key]).find(x=>x.gap || x.right < 2);
  const scenario = cases.find(item=>item.topic === current.topic);
  const leads = Object.values(rows).filter(x=>x.needs.includes(current.topic));
  const checked = current.recent.filter(x=>typeof x.first === "boolean");
  const firstRight = checked.filter(x=>x.first).length;
  const hinted = checked.filter(x=>x.first && x.hint).length;
  const corrected = checked.filter(x=>!x.first && x.ok).length;
  const reason = current.corrected || current.gap || current.unsure || current.due && current.due <= Date.now() ? reasonFor(current) : "";
  function tile(id) {
    const x = rows[id];
    return `<a href="${map(id)}" class="skill-tile" ${current === x ? 'aria-current="true"' : ""}>
      <b>${x.title}</b><span class="skill-result ${x.gap ? "gap" : ""}">${x.due && x.due <= Date.now() ? "Recall due" : x.label}${x.count ? " · "+x.right+"/"+x.count+" now correct" : ""}</span>
      <span class="skill-meter" aria-hidden="true">${Array.from({length:5},(_,i) =>
        `<i class="${i >= x.count ? "" : x.recent[i].ok ? "hit" : "miss"}"></i>`).join("")}</span></a>`;
  }
  function path(title,ids) {
    return `<section class="skill-path"><h2>${title}</h2>${ids.map(tile).join('<span aria-hidden="true">↓</span>')}</section>`;
  }
  view.innerHTML = `<div class="plans skill-map">
    <nav class="prep-bar course-nav"><a href="#/plans">← My study plans</a><span class="spacer"></span>${book.link()}</nav>
    <div class="studio-head"><h1>Knowledge map</h1>${focusPicker(focus)}</div>
    <p>Choose a focus for recommendations or pick any skill below. Each mark shows one exercise, oldest first.</p>
    <section class="panel skill-focus" aria-live="polite">
      <div><span class="eyebrow">${current === next ? "Recommended next" : current.label} · Level ${current.level} of 3</span>
      <h2>${current.title}</h2>
      ${current.due > Date.now() ? `<p class="small muted">Next recall · ${reviewDate(current.due)}</p>` : ""}
      ${checked.length ? `<p class="skill-evidence"><strong>${firstRight} of ${checked.length}</strong> correct on the first try${hinted ? " · "+hinted+" with a recorded hint" : ""}${corrected ? " · "+corrected+" corrected on retry" : ""}</p>` : ""}
      ${reason ? `<p class="skill-reason">${reason}</p>` : ""}
      ${checked.length ? `<details class="skill-history"><summary>First-check history</summary>
        <ol>${checked.sort((a,b)=>b.firstAt-a.firstAt).map(historyEntry).join("")}</ol></details>` : ""}
      <p class="small muted">${current.needs.length ? "Builds on " + current.needs.map(link).join(", ") : "Starting skill"}
      ${leads.length ? " · Leads to " + leads.map(x=>link(x.topic)).join(", ") : ""}</p>
      ${weak ? `<p>Want a refresher? <a href="${practice(weak.topic)}">Practice ${weak.title} first</a>.</p>` : ""}</div>
      <div class="viz-controls"><a class="button primary" href="${practice(current.topic)}">${current.corrected && followups[current.topic] ? followups[current.topic].label : "Practice "+current.title} →</a>
      ${scenario ? `<a class="button" href="#/plans/debug/${scenario.id}">Debug a case</a>` : ""}
      ${current.href ? `<a class="button" href="${current.href}">Lesson</a>` : ""}</div>
    </section>
    <div class="skill-paths">${path("Array memory",["shapes","strides"])}
      ${path("Selection",["indexing"])}
      ${path("Tensor math",["broadcast","einsum","attention"])}
      ${path("Training",["autograd","accumulation","batching"])}</div>
    <p><a href="#/plans/retention">Check what you remember after 7 and 30 days →</a></p>
    <p><a class="case-index" href="#/plans/debug">Debugging practice · Explore all six cases →</a></p>
    <details class="skill-method"><summary>How levels work</summary>
      <p>Green marks a correct answer, amber a miss. The map uses the latest result for up to five distinct exercises per skill. Two correct raise the recommended level to 2 and four raise it to 3. A miss brings it back to 1. You can choose any level.</p>
      <p>The first check schedules recall for tomorrow. Correct first tries on new examples when due extend the gap to 3, 7, then 14 days. A miss or a due check with help, scratch output or an “Unsure” rating resets it to one day. Retries and early successes leave the date in place.</p>
      <p>First tries include only exercises with a known first check in this browser. You may have used help. A retry updates the mark and keeps the first result. Choosing “Remembered” schedules a review without changing your score.</p>
      <p>${state.guest ? "Guest history stays in this browser profile." : "The map combines recognized NumPy, PyTorch ML Coding and LLM solves with checks and predictions saved for this account in this browser."}</p>
      <button type="button" data-clear-checks>Clear local check history</button><span role="status"></span></details>
  </div>`;
  view.querySelector("[data-clear-checks]").onclick = e => {
    if (!confirm("Clear first checks, retries and pending hints on this device? Course solves and your mistake notebook will remain.")) return;
    if (skills.clearHistory()) location.reload();
    else e.target.nextElementSibling.textContent = "Could not clear browser storage.";
  };
  wireFocus(view,skills,choice => {
    history.replaceState(history.state,"","#/plans/map");
    renderMap({rows,next:recommend(rows,choice)}, null, book, skills, choice);
  });
}

function reviewDate(time) {
  return new Date(time).toLocaleDateString(undefined,{weekday:"short",month:"short",day:"numeric"});
}

export function renderPractice(parts, gyms, skills, book, plan = null) {
  const {rows,next} = progress(gyms,skills,book);
  const chosen = Object.hasOwn(rows,parts[2]) ? parts[2] : next.topic;
  if (parts[1] === "map") return renderMap({rows,next},chosen,book,skills);
  const row = rows[chosen];
  const exact = /^[123]$/.test(parts[3]) && /^\d{1,10}$/.test(parts[4]) && Number(parts[4]) <= 4294967295;
  // Only choose a new family for a fresh request. Saved review URLs must
  // always reopen the same exercise even if the skill history has changed.
  const followup = followups[chosen];
  const family = exact && chosen==="broadcast" && parts[5]==="weights" ? "weights" : followup && (exact ? parts[5] === followup.family : !parts[3] && row.corrected) ? followup.family : "";
  const level = /^[123]$/.test(parts[3]) ? Number(parts[3]) : row.level;
  const randomSeed = () => crypto.getRandomValues(new Uint32Array(1))[0];
  let seed = exact ? Number(parts[4]) : randomSeed();
  let drill = generate(chosen,level,seed,family);
  if (!exact) {
    // Prefer a new first check for recall. A small family can run out of
    // variations, in which case revisit the least recent candidate.
    const seen = skills.read().filter(x=>x.topic === chosen).map(x=>x.id);
    const recency = item => seen.indexOf(skills.fingerprint("drill/"+item.code));
    let best = recency(drill);
    for (let i=0; i<32 && best >= 0; i++) {
      const candidate = randomSeed();
      const example = generate(chosen,level,candidate,family);
      const rank = recency(example);
      if (rank < best) {
        best = rank;
        seed = candidate;
        drill = example;
      }
    }
  }
  const route = (plan ? plan.root+"/review/"+chosen : practice(chosen))+"/"+level+"/"+seed+(family ? "/"+family : "");
  if (location.hash !== route) history.replaceState(history.state,"",route);
  const scalar = typeof drill.answer === "number";
  const title = row.title;
  setCrumbs([["Plans","#/plans"],["Knowledge map",map(chosen)],["Adaptive practice",null]]);
  view.innerHTML = `<div class="plans study tensor-practice">
    <nav class="prep-bar course-nav">${plan ? `<a href="${esc(plan.root)}">← Back to plan</a>` : `<a href="${map(chosen)}">← Knowledge map</a>`}<span class="spacer"></span>${book.link()}</nav>
    <section class="panel study-lesson drill">
      <header class="studio-head">
        <div><span class="eyebrow">${row.library} · Level ${level} of 3</span><h1>${title}</h1></div>
        <nav class="tensor-levels" aria-label="Choose a new exercise by level">${[1,2,3].map(i=>
          `<a href="${practice(chosen)}/${i}" ${level === i ? 'aria-current="true"' : ""} aria-label="Level ${i}${row.level === i ? ", recommended" : ""}">${i}</a>`).join("")}</nav>
      </header>
      <div class="tensor-prompt">
        <p>${esc(drill.question)}</p>
        ${chosen === "batching" ? "" : `<div class="plan-text"><pre>${esc(drill.code)}</pre></div>`}
      </div>
      <section class="tensor-board" aria-label="Interactive example"></section>
      <form class="plan-check">
        <div class="tensor-answer-head"><label for="skill-answer">Your answer</label>
          <select id="skill-confidence" aria-label="Confidence before first check">
            <option value="">Confidence (optional)</option><option value="sure">Confident</option><option value="unsure">Unsure</option>
          </select></div>
        <input id="skill-answer" maxlength="100" autocomplete="off" required placeholder="${scalar ? "Enter a number" : "e.g. (2, 3)"}">
        <div class="plan-check-actions"><button class="primary">Check answer</button>
          <a href="${practice(chosen)}" data-another>Try another →</a></div>
        <div class="plan-feedback" role="status"></div>
      </form>
      <div class="tensor-translate" hidden></div>
      <footer>${quickRefresher.button("pytorch-numpy")}<button type="button" data-hint aria-expanded="false">Get a hint</button>
        ${row.href ? `<a href="${row.href}">Review lesson</a>` : ""}
        <button type="button" data-experiment>Experiment in Python ↓</button>
        <p hidden role="status">${esc(hintFor(chosen,drill))}</p>
      </footer>
    </section>
    <section class="panel study-scratch" aria-label="Python scratchpad"></section>
  </div>`;
  const skillId = "drill/"+drill.code;
  if (parts[4]==="coached") skills.noteHelp(skillId,route,"hint");
  const previous = skills.read().find(x=>x.id === skills.fingerprint(skillId));
  const confidence = view.querySelector("#skill-confidence");
  if (previous) {
    confidence.value = previous.confidence || "";
    confidence.disabled = true;
    confidence.hidden = !previous.confidence;
  }
  function noteHelp(flag) {
    if (!confidence.disabled && pad.isConnected) skills.noteHelp(skillId,route,flag);
  }
  const clock=skills.activeClock();
  const pad = view.querySelector(".study-scratch");
  const scratch = mountScratchpad(pad,drill.code,title,()=>noteHelp("output"));
  if (state.selectionScope) state.selectionScope.pad = scratch;
  pad.querySelector("#scratch-status").textContent = "Draft lasts until you leave this exercise.";
  view.querySelector("[data-experiment]").onclick = () => {
    pad.scrollIntoView({block:"start"});
    scratch.editor.textarea.focus({preventScroll:true});
  };
  const hint = view.querySelector("[data-hint]");
  hint.onclick = () => {
    noteHelp("hint");
    const note = hint.parentElement.querySelector("p");
    note.hidden = !note.hidden;
    hint.setAttribute("aria-expanded",String(!note.hidden));
    hint.textContent = note.hidden ? "Get a hint" : "Hide hint";
  };
  const field = view.querySelector("#skill-answer");
  const feedback = view.querySelector(".plan-feedback");
  mountWorkbench(view.querySelector(".tensor-board"),chosen,level,drill,field);
  field.oninput = () => { feedback.replaceChildren(); feedback.className = "plan-feedback"; };
  view.querySelector(".drill form").onsubmit = event => {
    event.preventDefault();
    if (feedback.classList.contains("correct") || feedback.classList.contains("incorrect")) return;
    const ok = check(field.value,drill.answer,chosen === "broadcast" && !scalar);
    if (ok == null) {
      feedback.textContent = scalar ? "Enter a number." : "Use comma-separated integers" + (chosen === "broadcast" ? " or type incompatible" : "") + ".";
      return;
    }
    feedback.className = "plan-feedback " + (ok ? "correct" : "incorrect");
    const solution = `<b>${ok ? "Correct" : "Result"} · ${esc(display(drill.answer))}</b><p>${esc(drill.why)}</p>`;
    feedback.innerHTML = ok ? solution :
      `<b>Try again</b><p>${esc(hintFor(chosen,drill,field.value.trim().toLowerCase()))}</p>
        <details><summary>Show solution</summary></details>`;
    const details = feedback.querySelector("details");
    if (details) details.ontoggle = () => {
      if (details.open && !details.querySelector("b")) details.insertAdjacentHTML("beforeend",solution);
    };
    if (!confidence.disabled) {
      const note = ok && confidence.value === "unsure" ? "Right while unsure. Try explaining the rule on a fresh example." :
        !ok && confidence.value === "sure" ? "You felt confident. Which step gave you a different result?" : "";
      if (note) feedback.insertAdjacentHTML("beforeend",`<p>${note}</p>`);
      confidence.disabled = true;
      confidence.hidden = !confidence.value;
    }
    const issue=chosen==="broadcast" && !ok && !family && typeof drill.answer!=="string" ?
      (field.value.trim().toLowerCase()==="incompatible" ? "expand" : "align") : null;
    book.practice({id:"practice/"+route, skillId, topic:chosen, family:drill.family||family||"tensor",version:drill.version,provenance:drill.provenance||"template",seed,issue,time:clock.lap(), route, title, kind:"Practice",confidence:confidence.value,
      prompt:drill.question+"\n"+drill.code,attempt:field.value,note:display(drill.answer)+" · "+drill.why},ok,feedback);
    const updated = progress(gyms,skills,book);
    const result = updated.rows[chosen];
    if (issue && skills.read().filter(x=>x.issue===issue).length>=2) {
      const box=document.createElement("aside");
      box.className="panel";
      const why=issue==="expand" ? "A singleton can stretch. Adding (3, 1) and (1, 2) produces (3, 2), even though neither input has that shape." :
        "Match axes from the right. With (2, 3) and (3,), the three values run across columns. A length-two vector would fail.";
      box.innerHTML=`<b>Try a counterexample</b><p>${why}</p>
        <details><summary>Simpler explanation</summary><p>Line up the last numbers first. A 1 can copy itself. Two unequal numbers larger than 1 cannot match.</p></details>
        <a href="#/plans/practice/broadcast/1/coached">Try a fresh example →</a> <button type="button">Dismiss</button>`;
      box.querySelector("button").onclick=()=>box.remove();
      feedback.append(box);
    }
    if (chosen==="broadcast" && !skills.retention())
      feedback.insertAdjacentHTML("beforeend",'<p><a href="#/plans/retention">Schedule 7 and 30 day checks →</a></p>');

    view.querySelector("[data-another]").textContent = followup && result.corrected
      ? followup.label+" →" : "Another · Level "+result.level+" →";
    if (ok && result.due > Date.now()) {
      feedback.insertAdjacentHTML("beforeend", `<p class="small">Next recall · ${reviewDate(result.due)}</p>`);
    }
    const scenario = cases.find(item=>item.topic === chosen);
    if (ok) {
      const transfer = view.querySelector(".tensor-translate");
      if (transfer.hidden) {
        mountTranslation(transfer,chosen,level,drill,scratch);
        transfer.hidden = false;
      }
    }
    if (ok && scenario) {
      feedback.insertAdjacentHTML("beforeend", `<p><a href="#/plans/debug/${scenario.id}">Debug a real example · ${scenario.title} →</a></p>`);
    }
    if (ok && updated.next.topic !== chosen) {
      feedback.insertAdjacentHTML("beforeend", `<a href="${practice(updated.next.topic)}">Next skill · ${updated.next.title} →</a>`);
    }
  };
  window.scrollTo(0,0);
}
