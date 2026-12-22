"use strict";

// Deterministic illustrations. None of the outputs below are benchmark results.
const paperLabs = (() => {
  function choice(label, key, options, initial) {
    return `<label>${esc(label)}<select data-param="${key}">${options.map(n =>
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
    inputs ??= lab.inputs.map(input=>input[3]);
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
    if (step !== "skim" && step !== paper.guide.labStep) return "";
    return exampleHtml(paper.guide.experiment, step === "skim", paper.pdf);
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
      <output data-sum aria-live="polite"></output>
      <strong>Choose (i, j) = arg maxᵢ ≤ ⱼ (startᵢ + endⱼ)</strong>
      i is the first unit, j the last. Reject 2 → 1 even though its sum is ${s} + ${e} = ${s+e}. Among the remaining rows, keep the largest sum.
      </div>`;
    return {diagram,caption:(winners.length>1?"Tie · ":"Winner · ")+winners.join(" and ")+" with "+best+" points."};
  }

  function bind(box,lab) {
    const params=[...box.querySelectorAll("select")];
    const update=()=>{
      const {values}=workedExample(lab,params.map(el=>Number(el.value)));
      box.querySelector(".ps-model").innerHTML=paperReader.comparison({values,unit:""});
      const [label,value]=values.at(-1);
      box.querySelector(".ps-caption").textContent=label+" = "+value+". "+lab.steps.split("|").at(-1);
    };
    params.forEach(el=>el.onchange=update);
    box.querySelector("[data-reset]").onclick=()=>{
      params.forEach((el,i)=>el.value=lab.inputs[i][3]);
      update();
    };
    update();
  }

  const loop={
    page:7,title:"How soon can C start?",
    concept:"A, B and C arrive together. A and B start first. One wave runs one pass in each occupied slot. Compare waiting for both tokens with starting C as soon as either finishes.",
    inputs:["A","B","C"].map((key,i)=>[key,"Passes for "+key,[1,2,3,4,5,6],[2,4,2][i]]),
    rows:["Waves waiting for the batch","Waves with refill","Waves saved"],
    calculate:(A,B,C)=>{
      const wait=schedule({A,B,C},false).length, refill=schedule({A,B,C},true).length;
      return [wait,refill,wait-refill];
    },
    steps:"Run A and B until one finishes.|Record its exit and cache mapping before assigning the slot to C.|Compare when the last slot finishes under each policy.",
    python:"wait = max(A, B) + C\nrefill = max(max(A, B), min(A, B) + C)\nprint(wait, refill, wait - refill)"
  };

  // Prefer a change to the final result. At a cap or a closed gate,
  // the useful observation may be that the answer stays the same.
  function challenge(lab,inputs,values,story) {
    let fallback;
    for (const [i,[,name,options]] of lab.inputs.entries()) {
      for (let n=1;n<options.length;n++) {
        const changed=inputs.slice();
        changed[i]=options[(options.indexOf(inputs[i])+n)%options.length];
        const next=workedExample(lab,changed).values;
        const row=lab.intervals ? next.findLastIndex(([,v],j)=>v!==values[j][1]) : next.length-1;
        if (row<0) continue;
        const [label,answer]=next[row];
        const formula=story.picture ? paperIllustrations.formulas(story,lab,changed,next)[row] :
          lab===loop ? "Waiting takes "+next[0][1]+" waves. Refilling takes "+next[1][1]+" waves." :
          ["2 + "+changed[1],"2 + 0",changed[0]+" + 0"][row];
        const question={kind:"number",tolerance:0.00005,prompt:`If only “${name}” changed from ${inputs[i]} to ${changed[i]}, what would “${label}” be?${Number.isInteger(answer) ? "" : " Round to four decimal places if needed."}`,
          answer,why:lab===loop ? formula : formula+" = "+answer+".",
          hint:lab===loop ? "C starts one wave after the first exit with refill, or after the last exit with batching." :
            story.picture ? lab.steps.split("|")[row] : "Add the start and end scores for that interval."};
        if (answer!==values[row][1]) return question;
        fallback ??= question;
      }
    }
    return fallback;
  }

  function bindExample(root,paper,{space,persist}) {
    const lab=paper.guide.experiment;
    const box=root.querySelector(".ps-lab");
    const find=s=>box.querySelector(s);
    const params=[...box.querySelectorAll("select")];
    const form=root.querySelector("#step-method .paper-check");
    const model=find(".ps-model"), caption=find(".ps-caption");
    const story=paper.story;
    let index=0;
    function focusRow(i) {
      index=i;
      const rows=model.querySelectorAll(".pi-work > div,tbody tr:not(.pl-invalid)");
      rows.forEach((row,j)=>row.classList.toggle("pi-current",j===i));
      if (lab.intervals) {
        const [start,end,sum]=[...rows[i].cells].slice(1).map(cell=>parseInt(cell.textContent,10));
        find("[data-sum]").textContent=start+" + "+end+" = "+sum;
      }
      find("[data-prev]").disabled=i===0;
      find("[data-count]").textContent=(i+1)+" / "+rows.length;
      find("[data-advance]").textContent=i===rows.length-1?"Start over":"Next calculation →";
    }
    function update() {
      const inputs=params.map(el=>Number(el.value));
      const {values}=workedExample(lab,inputs);
      if (lab===loop) {
        const result=timing(Object.fromEntries(params.map(el=>[el.dataset.param,+el.value])));
        model.innerHTML=result.diagram;
        const slider=find("input");
        slider.oninput=()=>{
          const n=+slider.value;
          find("output").value=n;
          model.querySelectorAll("[data-wave]").forEach(cell=>cell.classList.toggle("current",+cell.dataset.wave===n));
          caption.textContent=result.inspect(n)+" "+result.caption;
        };
        slider.oninput();
      } else {
        if (lab.intervals) {
          const result=intervals(...inputs,values);
          model.innerHTML=result.diagram;
          caption.textContent=result.caption;
        } else {
          paperIllustrations.render(box,story,inputs,values);
          model.innerHTML=paperIllustrations.arithmetic(story,lab,inputs,values);
        }
        focusRow(index);
      }
      // Keep the published step immutable for reports. The live question
      // belongs to this form and changes with the current example only.
      form.currentCheck=challenge(lab,inputs,values,story);
      form.querySelector(".paper-check-q").textContent=form.currentCheck.prompt;
      form.reset();
      form.querySelector(".paper-feedback").hidden=true;
      space.inputs=inputs;
    }
    if (lab!==loop) {
      find("[data-prev]").onclick=()=>focusRow(Math.max(0,index-1));
      find("[data-advance]").onclick=()=>focusRow((index+1)%lab.rows.length);
    }
    params.forEach((el,i)=>{
      if (lab.inputs[i][2].includes(space.inputs?.[i])) el.value=space.inputs[i];
      el.onchange=()=>{update();persist();};
    });
    find("[data-reset]").onclick=()=>{
      params.forEach((el,i)=>el.value=lab.inputs[i][3]);
      index=0;
      update();
      persist();
    };
    root.addEventListener("paperreset",()=>{delete space.inputs;persist();});
    update();
  }

  return {html,bind,experiment,workedExample,loop,choice,bindExample};
})();
