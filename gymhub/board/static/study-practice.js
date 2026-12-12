// A seeded URL reopens the exact same problem for a scheduled review.
// Only bounded numbers and template literals go into the scratchpad.
import {mountScratchpad} from "./scratchpad.js";

const tuple = xs => "(" + xs.join(", ") + (xs.length === 1 ? "," : "") + ")";
const display = x => Array.isArray(x) ? tuple(x) : String(x);

export function generate(topic, level, seed, family = "") {
  const pick = n => {
    seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
    return Math.floor(seed / 4294967296 * n);
  };
  const m = 2+pick(7), n = 3+pick(8), k = 2+pick(5), b = 2+pick(3);
  const bytes = [4,8,2][pick(Math.min(level+1,3))];
  const arr = `a = np.zeros((${m}, ${n}), dtype=np.float${8*bytes})`;
  const numpy = (src, answer, why, question = "What shape does the final expression return?") =>
    ({code:"import numpy as np\n" + src, answer, why, question});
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
      if (family === "weights") {
        return numpy(`losses = np.arange(1, ${n+1})\nweights = np.ones((${n}, 1))\nweighted = losses * weights\nweighted.size`, n*n,
          `The vector aligns to the last axis. (${n},) times (${n}, 1) produces (${n}, ${n}), pairing every loss with every weight. Try losses * weights[:, 0] to get ${n} values.`,
          `You need one weighted loss for each of ${n} examples. How many values does the code actually produce?`);
      }
      const mismatch = level === 3 && pick(2);
      const left = level === 1 ? [m,1] : [b,m,1];
      const right = level === 1 ? [n] : level === 2 ? [1,n] : [mismatch ? b+1 : 1,1,n];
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
      return numpy(`x = np.ones(${tuple(left)})\ny = np.ones(${tuple(right)})\nnp.einsum('${rule}', x, y).shape`,
        out, `Sum over j (size ${k}). Keep the axes in the order ${rule.split("->")[1]}.`);
    }
    case "attention": {
      const prefix = level === 1 ? [] : level === 2 ? [b] : [b,2+pick(5)];
      const keyPrefix = level === 3 ? [1,prefix[1]] : prefix;
      return numpy(`q = np.ones(${tuple([...prefix,m,k])})\nk = np.ones(${tuple([...keyPrefix,n,k])})\n(q @ k.swapaxes(-1, -2)).shape`,
        [...prefix,m,n], `Match the feature dimension ${k}. Each of ${m} queries scores ${n} keys. Keep the broadcast batch and head axes, if present.`);
    }
    case "autograd": {
      const scale = level === 1 ? 1 : level === 2 ? k : -k, bias = level === 3 ? n : 0;
      const expr = level === 1 ? "w" : `w * (${scale}.)${bias ? " + "+bias+"." : ""}`;
      return {code:`import torch\nw = torch.tensor([${m}.], requires_grad=True)\nx = ${expr}\nloss = (x * x).sum()\nloss.backward()\nw.grad.item()`,
        question:"What is the scalar gradient of loss with respect to w?", answer:2*(scale*m+bias)*scale,
        why:`x = ${scale*m+bias}. The derivative of x² is 2x, and dx/dw is ${scale}. Multiply them.`};
    }
    case "accumulation": {
      const factors = level === 1 ? [m,m] : level === 2 ? [m,n,k] : [m,-n,k,b];
      const clear = level === 3 ? 1+pick(3) : 0;
      const steps = factors.map((f,i) => (i && i === clear ? "w.grad = None\n" : "") + `(w * (${f}.)).sum().backward()`);
      const active = factors.slice(clear);
      return {code:`import torch\nw = torch.tensor([1.], requires_grad=True)\n${steps.join("\n")}\nw.grad.item()`,
        question:"What is the final gradient stored on w?", answer:active.reduce((s,x) => s+x,0),
        why:`Each backward adds its multiplier. ${clear ? "Discard the contributions before the reset. " : ""}Add ${active.join(" + ")}.`};
    }
    case "batching": {
      const devices = 2**(1+pick(3)), size = 2**(1+pick(5)), steps = level === 1 ? 1 : k;
      const last = level === 3 ? 1+pick(size-1) : size;
      return {code:`devices = ${devices}\nsteps = ${steps}\nper_device = ${size}\nlast_batch = ${last}\ndevices * ((steps - 1) * per_device + last_batch)`,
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

// A notebook entry proves a miss. Its review stage may be self-reported.
// Only checked attempts can replace it with a positive mark.
function progress(gyms, skills, book) {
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
  for (const x of skills.read()) {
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
    const level = gap || right < 2 ? 1 : right < 4 ? 2 : 3;
    const label = !count ? "Untried" : gap ? "Review" : corrected ? "Corrected" : "Practice";
    const href = gym?.problem_list?.some(p => p.slug === lesson) ? "#/gym/pytorch-numpy/" + lesson : "";
    rows[topic] = {topic,title,needs,href,recent,right,count,level,label,gap,corrected};
  }
  const all = Object.values(rows);
  const newest = (a,b) => (b.recent.at(-1)?.lastAt || 0) - (a.recent.at(-1)?.lastAt || 0);
  const next = all.filter(x=>x.gap).sort(newest)[0] || all.filter(x=>x.corrected).sort(newest)[0]
    || all.find(x=>x.right < 5) || all[0];
  return {rows,next};
}

function renderMap({rows,next}, chosen, book) {
  setCrumbs([["Plans","#/plans"],["Knowledge map",null]]);
  const current = rows[chosen] || next;
  const link = id => `<a href="${map(id)}">${rows[id].title}</a>`;
  const weak = current.needs.map(key => rows[key]).find(x=>x.gap || x.right < 2);
  const leads = Object.values(rows).filter(x=>x.needs.includes(current.topic));
  const checked = current.recent.filter(x=>typeof x.first === "boolean");
  const firstRight = checked.filter(x=>x.first).length;
  const corrected = checked.filter(x=>!x.first && x.ok).length;
  const reason = current.corrected ? "You corrected your last answer. Try a new example to check what stuck."
    : current.gap ? "Try a new example at level 1 to revisit your last mistake." : "";
  function tile(id) {
    const x = rows[id];
    return `<a href="${map(id)}" class="skill-tile" ${current === x ? 'aria-current="true"' : ""}>
      <b>${x.title}</b><span class="skill-result ${x.gap ? "gap" : ""}">${x.label}${x.count ? " · "+x.right+"/"+x.count+" now correct" : ""}</span>
      <span class="skill-meter" aria-hidden="true">${Array.from({length:5},(_,i) =>
        `<i class="${i >= x.count ? "" : x.recent[i].ok ? "hit" : "miss"}"></i>`).join("")}</span></a>`;
  }
  function path(title,ids) {
    return `<section class="skill-path"><h2>${title}</h2>${ids.map(tile).join('<span aria-hidden="true">↓</span>')}</section>`;
  }
  view.innerHTML = `<div class="plans skill-map">
    <nav class="prep-bar course-nav"><a href="#/plans">← My study plans</a><span class="spacer"></span>${book.link()}</nav>
    <h1>Knowledge map</h1>
    <p>Pick a skill to see its prerequisites and practice level. Each mark represents one exercise, oldest first.</p>
    <section class="panel skill-focus">
      <div><span class="eyebrow">${current === next ? "Recommended next" : current.label} · Level ${current.level} of 3</span>
      <h2>${current.title}</h2>
      ${checked.length ? `<p class="skill-evidence"><strong>${firstRight} of ${checked.length}</strong> correct on the first try${corrected ? " · "+corrected+" corrected on retry" : ""}</p>` : ""}
      ${reason ? `<p class="skill-reason">${reason}</p>` : ""}
      <p class="small muted">${current.needs.length ? "Builds on " + current.needs.map(link).join(", ") : "Starting skill"}
      ${leads.length ? " · Leads to " + leads.map(x=>link(x.topic)).join(", ") : ""}</p>
      ${weak ? `<p>Want a refresher? <a href="${practice(weak.topic)}">Practice ${weak.title} first</a>.</p>` : ""}</div>
      <div class="viz-controls"><a class="button primary" href="${practice(current.topic)}">${current.corrected && current.topic === "broadcast" ? "Check a weighted loss" : "Practice "+current.title} →</a>
      ${current.href ? `<a class="button" href="${current.href}">Lesson</a>` : ""}</div>
    </section>
    <div class="skill-paths">${path("Array memory",["shapes","strides"])}
      ${path("Selection",["indexing"])}
      ${path("Tensor math",["broadcast","einsum","attention"])}
      ${path("Training",["autograd","accumulation","batching"])}</div>
    <details class="skill-method"><summary>How levels work</summary>
      <p>Green marks a correct answer, amber a miss. The map uses the latest result for up to five distinct exercises per skill. Two correct unlock level 2 and four unlock level 3. A miss brings the next exercise back to level 1.</p>
      <p>First tries include only exercises with a known first check in this browser. You may have used help. A retry updates the mark and keeps the first result. Choosing “Remembered” schedules a review without changing your score.</p>
      <p>${state.guest ? "Guest history stays in this browser profile." : "The map combines recognized NumPy, PyTorch and ML Coding solves with checks and predictions saved for this account in this browser."}</p></details>
  </div>`;
}

export function renderPractice(parts, gyms, skills, book) {
  const {rows,next} = progress(gyms,skills,book);
  const chosen = Object.hasOwn(rows,parts[2]) ? parts[2] : next.topic;
  if (parts[1] === "map") return renderMap({rows,next},chosen,book);
  const row = rows[chosen];
  const exact = /^[123]$/.test(parts[3]) && /^\d{1,10}$/.test(parts[4]) && Number(parts[4]) <= 4294967295;
  // Only choose a new family for a fresh request. Saved review URLs must
  // always reopen the same exercise even if the skill history has changed.
  const family = chosen === "broadcast" && (exact ? parts[5] === "weights" : row.corrected) ? "weights" : "";
  const level = exact ? Number(parts[3]) : row.level;
  const randomSeed = () => crypto.getRandomValues(new Uint32Array(1))[0];
  let seed = exact ? Number(parts[4]) : randomSeed();
  let drill = generate(chosen,level,seed,family);
  if (!exact) {
    const seen = skills.read().filter(x=>x.topic === chosen).slice(-5);
    for (let i=0; i<32 && seen.some(x=>x.id === skills.fingerprint("drill/"+drill.code)); i++) {
      seed = randomSeed();
      drill = generate(chosen,level,seed,family);
    }
  }
  const route = practice(chosen)+"/"+level+"/"+seed+(family ? "/"+family : "");
  if (location.hash !== route) history.replaceState(history.state,"",route);
  const scalar = typeof drill.answer === "number";
  const title = row.title;
  setCrumbs([["Plans","#/plans"],["Knowledge map",map(chosen)],["Adaptive practice",null]]);
  view.innerHTML = `<div class="plans study">
    <nav class="prep-bar course-nav"><a href="${map(chosen)}">← Knowledge map</a><span class="spacer"></span>${book.link()}</nav>
    <div class="study-grid">
      <section class="panel study-lesson drill">
        <span class="eyebrow">Adaptive practice · Level ${level} of 3</span><h1>${title}</h1>
        <p>${esc(drill.question)}</p>
        ${chosen === "batching" ? "" : `<div class="plan-text"><pre>${esc(drill.code)}</pre></div>`}
        <form class="plan-check">
          <label for="skill-answer">Your answer</label>
          <input id="skill-answer" maxlength="100" autocomplete="off" required placeholder="${scalar ? "Enter a number" : "e.g. (2, 3)"}">
          <div class="plan-check-actions"><button class="primary">Check answer</button>
          <a href="${practice(chosen)}" class="button" data-another>Try another →</a></div>
          <div class="plan-feedback" role="status"></div>
        </form>
        <p class="small muted">Check your prediction, then run the code to experiment. Each distinct exercise counts once on your map.</p>
        ${row.href ? `<a href="${row.href}">Review lesson →</a>` : ""}
      </section>
      <section class="panel study-scratch" aria-label="Python scratchpad"></section>
    </div></div>`;
  const pad = view.querySelector(".study-scratch");
  const scratch = mountScratchpad(pad,drill.code,title);
  if (state.selectionScope) state.selectionScope.pad = scratch;
  pad.querySelector("#scratch-status").textContent = "Draft lasts until you leave this exercise.";
  const field = view.querySelector("#skill-answer");
  const feedback = view.querySelector(".plan-feedback");
  field.oninput = () => { feedback.replaceChildren(); feedback.className = "plan-feedback"; };
  view.querySelector(".drill form").onsubmit = event => {
    event.preventDefault();
    const ok = check(field.value,drill.answer,chosen === "broadcast" && !scalar);
    if (ok == null) {
      feedback.textContent = scalar ? "Enter a number." : "Use comma-separated integers" + (chosen === "broadcast" ? " or type incompatible" : "") + ".";
      return;
    }
    feedback.className = "plan-feedback " + (ok ? "correct" : "incorrect");
    feedback.innerHTML = `<b>${ok ? "Correct" : "Not quite"} · ${esc(display(drill.answer))}</b><p>${esc(drill.why)}</p>`;
    book.practice({id:"practice/"+route, skillId:"drill/"+drill.code, topic:chosen, route, title, kind:"Practice",
      prompt:drill.question+"\n"+drill.code,attempt:field.value,note:display(drill.answer)+" · "+drill.why},ok,feedback);
    const updated = progress(gyms,skills,book);
    const result = updated.rows[chosen];
    view.querySelector("[data-another]").textContent = chosen === "broadcast" && result.corrected
      ? "Check a weighted loss →" : "Another · Level "+result.level+" →";
    if (ok && updated.next.topic !== chosen) {
      feedback.insertAdjacentHTML("beforeend", `<a href="${practice(updated.next.topic)}">Next skill · ${updated.next.title} →</a>`);
    }
  };
  window.scrollTo(0,0);
}
