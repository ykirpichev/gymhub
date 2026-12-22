"use strict";

// Deterministic illustrations. None of the outputs below are benchmark results.
const paperLabs = (() => {
  function choice(label, key, options, initial) {
    return `<label>${label}<select data-param="${key}">${options.map(n =>
      `<option ${n === initial ? "selected" : ""}>${n}</option>`).join("")}</select></label>`;
  }
  // On-demand imports can be read before a method simulation is authored.
  // Budget a source check using only the distinct pages in that actual path.
  function experiment(source, method) {
    const known = paperExperiments[source.arxiv];
    if (known) return known;
    const refs = source.steps.flatMap(s => (s.read || []).map(([,n]) => n));
    const count = new Set(refs).size;
    return {
      page:method.read?.[0]?.[1] || refs[0], title:"How much of the source can you check?",
      concept:`This guide points to ${count} distinct PDF pages. Plan one visit per page, combining references to the same page.`,
      inputs:[["minutes","Minutes available",[3,5,10,15,30],10],["cost","Minutes per page",[1,2,3,4],2]],
      rows:["Referenced pages","Pages you can check","Pages left"],
      calculate:(time,cost)=>[count,Math.min(count,Math.floor(time/cost)),Math.max(0,count-Math.floor(time/cost))],
      python:`pages = ${count}\nchecked = min(pages, minutes // cost)\nprint(pages, checked, pages - checked)`,
      steps:"Count each linked page once.|Divide available minutes by the time per page and round down.|Check the main claim first. Spend any remaining time on assumptions and limitations.",
      planning:true
    };
  }

  function workedExample(lab, inputs) {
    const values = lab.calculate(...inputs).map((n,i) => [lab.rows[i],Number(n.toFixed(4))]);
    const settings = lab.inputs.map(([,label],i) => label + " = " + inputs[i]).join(", ");
    const code = lab.inputs.map(([name],i) => name + " = " + inputs[i]).join("\n");
    const outputs = values.map(([label,value]) => label + " = " + value).join("\n");
    return {values, outputs, example:lab.title + "\n" + settings + "\n\n" + outputs,
      code:code + "\n" + lab.python + "\n\n" + values.map(([label,n])=>"# " + label + " = " + n).join("\n")};
  }

  function exampleHtml(lab, skim, pdf) {
    return `<details class="ps-lab" ${skim ? "" : "open"}>
      <summary><span class="paper-tag">${lab.planning ? "Source check" : "Interactive lab"}</span> ${esc(lab.title)}</summary>
      <div class="ps-experiment">
        <p>${esc(lab.concept)}</p>
        <div class="ps-params">
          ${lab.inputs.map(([name,label,options,initial])=>choice(label,name,options,initial)).join("")}
          <button type="button" data-reset>Reset</button>
        </div>
        <div class="ps-model"></div>
        <p class="ps-caption" role="status"></p>
        <p class="small muted">Illustrative example from GymHub.
          <a href="${pdf}#page=${lab.page}" data-source="${lab.page}" data-lab-source>Source · p. ${lab.page}</a></p>
        <button class="small-button" data-explain-lab>Explain these numbers</button>
      </div>
    </details>`;
  }
  function html(paper, step) {
    if (paper.guide.experiment) {
      if (step !== "skim" && step !== paper.guide.labStep) return "";
      return exampleHtml(paper.guide.experiment, step === "skim", paper.pdf);
    }
    const flash = paper.id === "flash-attention";
    if (step !== (flash ? "new" : "method") && step !== "skim") return "";
    const page = flash ? 5 : 7;
    return `<details class="ps-lab${flash ? " fa-extra" : ""}" ${flash || step === "skim" ? "" : "open"}>
      <summary>${flash ? "Estimate traffic for one attention head" : '<span class="paper-tag">Interactive lab</span> When can a GPU slot be reused?'}</summary>
      <div class="ps-experiment">
        <p>${flash ? "This estimate covers one head in the forward pass. Figure 2 measures a full batch across many heads, including the backward pass. Change the tile size to see how often the GPU reloads each query."
          : "A, B and C arrive together. Each pass takes one wave. Follow the two GPU slots as tokens finish."}</p>
        <div class="ps-params">${flash ?
          choice("Tokens","n",[512,1024,2048,4096],1024) + choice("Keys per tile","tile",[16,32,64,128],64)
          : ["A","B","C"].map((name,i) => choice("Passes · "+name,name,[1,2,3,4,5,6],[2,4,2][i])).join("")}
          <button type="button" data-reset>Reset</button>
        </div>
        <div class="ps-model"></div>
        <p class="ps-caption" role="status"></p>
        <p class="small muted">${flash ?
          "Illustrative traffic for one FP16 head of width 64. Counts matrix reads and writes with no cache reuse. Excludes row statistics, softmax temporaries and backward work."
          : "Illustrative scheduling model. Every pass takes one wave. Exits and cache updates commit before reuse. Check costs, host delays and final layers are omitted."}
          <a href="${paper.pdf}#page=${page}" data-source="${page}">Algorithm 1 · p. ${page}</a></p>
      </div>
    </details>`;
  }

  function traffic({n,tile}) {
    const passes = n / tile;
    const matrix = n * 64 * 2;
    // Naive reads Q,K,V once and writes O. S and P each cross HBM twice.
    const ordinary = [4 * matrix, 4 * n * n * 2];
    // KV outer loop: read K,V once. For each tile read Q and write O.
    // Read the preceding partial O except on the first tile.
    const tiled = [(2 + 2 * passes) * matrix, (passes - 1) * matrix];
    const sum = row => row[0] + row[1];
    const scale = Math.max(sum(ordinary),sum(tiled));
    const mib = bytes => +(bytes / 1048576).toFixed(3) + " MiB";
    const row = (label,parts,detail) => `<div class="ps-volume">
      <div><b>${label}</b><strong>${mib(sum(parts))}</strong></div>
      <div class="ps-track" aria-hidden="true">${parts.map(n => `<i style="width:${100*n/scale}%"></i>`).join("")}</div>
      <small>${mib(parts[0])} + ${mib(parts[1])} ${detail}</small></div>`;
    const change = (sum(tiled) / sum(ordinary) - 1) * 100;
    return {
      diagram:`<div class="ps-tiles" style="--tiles:${Math.min(32, passes)}" aria-hidden="true">
        ${Array.from({length:passes},()=>"<i></i>").join("")}</div>
        <p><b>${passes} tiles</b> × ${tile} keys · ${passes} passes over Q</p>
        ${row("Standard attention",ordinary,"for scores and probabilities")}
        ${row("Tiled attention",tiled,"to reload partial outputs")}`,
      caption:`${Math.abs(change).toFixed(1)}% ${change > 0 ? "more" : "less"} traffic in this model. ${change > 0 ?
        "Small tiles can make repeated reads and writes cost more than the matrices they replace." :
        "Larger tiles reduce repeat visits, but need more on-chip space."}`
    };
  }

  function schedule(depths, refill) {
    const pending = Object.entries(depths).map(([name,depth]) => ({name,depth,pass:0}));
    const slots = [null,null], waves = [];
    while (pending.length || slots.some(Boolean)) {
      if (refill || slots.every(s => !s))
        for (let i=0; i<slots.length; i++) slots[i] ??= pending.shift();
      waves.push(slots.map((token,i) => {
        if (!token) return null;
        const exit = ++token.pass === token.depth;
        if (exit) slots[i] = null;
        return {name:token.name, pass:token.pass, exit};
      }));
    }
    return waves;
  }

  function timing(depths) {
    const fixed = schedule(depths,false), mixed = schedule(depths,true);
    const length = Math.max(fixed.length, mixed.length);
    const lane = (label,waves) => `<div class="ps-lane"><b>${label}</b> · ${waves.length} waves
      <div class="ps-timeline" style="--waves:${length}">
      ${[0,1].map(slot=> Array.from({length},(_,i) => {
        const cell = waves[i]?.[slot];
        const text = cell ? cell.name+cell.pass : i < waves.length ? "·" : "";
        const desc = cell ? `Token ${cell.name}, pass ${cell.pass}${cell.exit ? ", exits" : ""}` : text ? "Idle" : "Finished";
        return `<span data-wave="${i+1}" data-token="${cell?.name || ""}" title="${desc}" aria-label="Slot ${slot+1}, wave ${i+1}. ${desc}">${text}</span>`;
      }).join("")).join("")}</div></div>`;
    const describe = (waves,n) => waves[n-1]?.map(c => !c ? "idle" : c.name + c.pass + (c.exit ? " exits" : "")).join(" and ") || "finished";
    const delta = fixed.length - mixed.length;
    const work = Object.values(depths).reduce((sum,n)=>sum+n,0);
    const idle = waves=>2*waves.length-work;
    return {
      diagram:`${lane("Wait for the batch",fixed)}${lane("Refill each step",mixed)}
        <small>Each row is one slot. A2 means token A on pass 2. A dot means idle.</small>
        <div class="pl-math"><strong>Idle slots = 2 × waves − useful passes</strong>
          A + B + C = ${Object.values(depths).join(" + ")} = ${work} useful passes.<br>
          Wait for the batch · 2 × ${fixed.length} − ${work} = ${idle(fixed)} idle.<br>
          Refill each step · 2 × ${mixed.length} − ${work} = ${idle(mixed)} idle.<br>
          Saving ${idle(fixed)-idle(mixed)} idle slot-passes saves ${delta} waves in this idealized schedule.</div>
        <label class="ps-wave">Wave <output></output><input aria-label="Inspect wave" type="range" min="1" max="${length}" value="${Math.min(3,length)}"></label>`,
      caption:delta === 0 ? "Both schedules finish together." :
        `Step refill takes ${Math.abs(delta)} ${delta > 0 ? "fewer" : "more"} wave${Math.abs(delta) === 1 ? "" : "s"}.`,
      inspect:n => `Batch waits · ${describe(fixed,n)}. Step refill · ${describe(mixed,n)}.`
    };
  }

  function intervals(s,e,values) {
    const best = Math.max(...values.map(([,value])=>value));
    const rows = [[1,1,2,e],[1,2,2,0],[2,2,s,0],[2,1,s,e]];
    const winners = values.filter(([,score])=>score===best).map(([name])=>name);
    const diagram = `<div class="pl-math">
      <table><thead><tr><th>i → j</th><th>Start</th><th>End</th><th>Sum</th></tr></thead>
      <tbody>${rows.map(([i,j,start,end],index)=>{
        const score = values[index]?.[1], win = score===best;
        return `<tr class="${i>j?"pl-invalid":win?"pl-best":""}"><td>${i} → ${j}</td><td>${start}</td><td>${end}</td>
          <td>${i>j?"Invalid":score+(win?" ✓":"")}</td></tr>`;
      }).join("")}</tbody></table>
      <strong>Choose (i, j) = arg maxᵢ ≤ ⱼ (startᵢ + endⱼ)</strong>
      i is the first unit, j the last. Reject 2 → 1 even though its sum is ${s} + ${e} = ${s+e}. Among the remaining rows, keep the largest sum.
      </div>`;
    return {diagram,caption:(winners.length>1?"Tie · ":"Winner · ")+winners.join(" and ")+" with "+best+" points."};
  }

  function bind(lab, experiment, lesson, scene) {
    const params = [...lab.querySelectorAll("select")];
    const controls = lesson?.picture ? [...scene.querySelectorAll("[data-control]")] : [];
    // The first scene and the method are two views of the same example.
    controls.forEach((el,i)=>el.onchange=()=>{params[i].value=el.value; update();});
    const model = lab.querySelector(".ps-model"), caption = lab.querySelector(".ps-caption");
    const update = () => {
      if (experiment) {
        const inputs=params.map(el=>Number(el.value));
        const {values} = workedExample(experiment,inputs);
        if (controls.length) {
          controls.forEach((el,i)=>el.value=params[i].value);
          paperIllustrations.render(scene,lesson,inputs,values);
          model.innerHTML=paperIllustrations.arithmetic(lesson,experiment,inputs,values);
          caption.textContent=experiment.steps.split("|").at(-1);
          return;
        }
        if (experiment.intervals) {
          const result = intervals(Number(params[0].value),Number(params[1].value),values);
          model.innerHTML = result.diagram;
          caption.textContent = result.caption;
          return;
        }
        model.innerHTML = paperReader.comparison({values,unit:""});
        const [label,value] = values.at(-1);
        caption.textContent = label + " = " + value + ". " + experiment.steps.split("|").at(-1);
        return;
      }
      const inputs = Object.fromEntries(params.map(el => [el.dataset.param,Number(el.value)]));
      const result = inputs.tile ? traffic(inputs) : timing(inputs);
      model.innerHTML = result.diagram;
      caption.textContent = result.caption;
      if (result.inspect) {
        const slider = model.querySelector("input");
        slider.oninput = () => {
          const n = Number(slider.value);
          model.querySelector("output").value = n;
          model.querySelectorAll("[data-wave]").forEach(cell => cell.classList.toggle("current",Number(cell.dataset.wave) === n));
          caption.textContent = result.inspect(n) + " " + result.caption;
        };
        slider.oninput();
      }
    };
    params.forEach(el => el.onchange = update);
    lab.querySelector("[data-reset]").onclick = () => {
      for (const el of params) el.value = el.querySelector("[selected]").value;
      update();
    };
    update();
  }
  return {html,bind,experiment,workedExample};
})();
