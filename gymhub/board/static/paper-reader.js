"use strict";

// Hand-authored companions to the two reviewed paths. The regions below are
// [left, top, right, bottom] in PDF points on the pinned 612 × 792 pages.
const paperReader = (() => {
  const flash = {
    version: "2205.14135v2", page: 6, figureStep: "problem",
    short: {
      problem: [2, "Figure 2 shows why attention can run faster while doing more arithmetic. FlashAttention keeps small blocks of scores and probabilities on chip and recomputes probabilities during the backward pass. Traffic through GPU main memory (HBM) falls from 40.3 to 4.4 GB. On the A100, runtime falls from 41.7 to 7.3 ms even as arithmetic rises from 66.6 to 75.2 GFLOPs."],
      equation: [5, "Suppose a tile averages the values 2 and 6 to get 4. Another tile holds 10. A plain average of 4 and 10 loses track of how much each tile counts. Store the maximum score m and the total weight ℓ alongside each average. At the shared maximum M, a tile weighs ℓ × exp(m − M). In the lab, move the last score and watch when a plain average works."],
      backward: [2, "Consider the first key from the example. Its score was 0. The row ended with maximum ln 4 and total weight 1.5. During training the GPU can reconstruct that key’s probability as exp(0 − ln 4) / 1.5 = 1/6, use it for the gradient and discard it again."],
      new: [2, "Online softmax was already known. FlashAttention combines tiling, fusion and recomputation to reduce memory traffic while keeping dense attention exact up to rounding."],
      recall: [4, "Close your notes. Merge the two devices’ results from memory."]
    },
    idea: "Compute exact attention for 1,024 tokens. Each head produces 1,048,576 scores and as many probabilities. Instead of saving both matrices in GPU memory, FlashAttention keeps a running weighted average on chip. On one A100, this cut attention time from 41.7 to 7.3 ms.",
    title: "Less traffic, even with more arithmetic",
    caption: "Figure 2 · Forward and backward attention on one A100, GPT-2 medium, batch 64, 16 heads, head size 64, sequence length 1,024.",
    series: ["Standard", "FlashAttention"],
    rows: [["HBM traffic", 40.3, 4.4, " GB"], ["Runtime", 41.7, 7.3, " ms"], ["Arithmetic", 66.6, 75.2, " GFLOPs"]],
    result: "For GPT-2 medium, the attention operation ran about 5.7× faster. It moved 35.9 GB less data through GPU main memory per measured forward and backward pass, even with 8.6 billion extra floating-point operations.",
    limit: "These timings cover the attention operation. Whole-model speedup depends on the other layers, the hardware and the sequence length. Dense attention still does quadratic work.",
    takeaway: "When an operation is limited by memory bandwidth, check how many bytes it moves before optimizing its FLOP count.",
    regions: {
      1: [98,310,515,503], 2: [68,67,545,322], 4: [68,538,545,703],
      5: [68,492,545,565], 6: [67,67,546,211], 7: [68,551,546,675],
      8: [68,304,546,451], 9: [329,344,548,472], 21: [68,108,548,583]
    },
    claims: {
      problem: [[70,70,249,202],[365,70,547,202],[110,85,281,132]],
      equation: [[68,619,546,652]], backward: [[68,232,546,274]],
      new: [null,[68,109,546,221]]
    },
    diagramRegions: {2:[68,177,546,254]},
    reads: {equation: [[68,67,546,154]], backward: [[68,177,546,254]], new: [null,null,[68,610,546,725]]}
  };
  const loop = {
    version: "2612.20507v1", page: 11, figureStep: "results",
    idea: "One token needs two passes through the model. Another needs four. LoopServe checks after each pass so the GPU can reuse a free slot. Those checks cost time. With Inkling, early exit served 32% more requests per second on GSM8K and 16% fewer on ShareGPT at the same latency threshold.",
    title: "Early exit helps on only one of these workloads",
    caption: "Figure 11 and §6.2 · Inkling 2 Mini. Capacity is the request rate at three times fixed-depth vLLM’s low-load latency.",
    series: ["Fixed-depth vLLM", "LoopServe early exit"],
    rows: [["GSM8K", 1, 1.32, "×"], ["ShareGPT", 1, 0.84, "×"]],
    result: "In Figure 11, follow the dotted latency limit to each curve and compare the request rates. On GSM8K the early-exit curve reaches that limit farther to the right. On ShareGPT, tokens tend to exit later and pay for more checks through Inkling’s six final layers. The advantage reverses.",
    limit: "Both the serving system and exit policy changed. This single-GPU comparison cannot isolate the scheduler’s contribution or predict multi-GPU performance.",
    takeaway: "Measure exit depth and the cost of each check on your own workload. Counting skipped steps alone can lead to the wrong decision.",
    regions: {
      4: [51,411,301,568], 5: [51,244,301,411], 7: [314,207,561,346],
      9: [314,425,561,621], 10: [314,328,561,459], 11: [314,634,561,706], 13: [51,418,301,589]
    },
    claims: {
      problem: [[51,361,301,399]], method: [[51,650,301,692]],
      results: [null,[314,178,561,205]], new: [[51,585,301,631],[51,550,301,590]]
    },
    short: {
      problem: [3, "Give tokens A and B one GPU slot each. A needs two passes and B needs four. Waiting for both reserves eight slot-passes for six passes of loop work. Reusing A’s slot can recover up to two passes, but the CPU must finalize A’s exit and preserve its cached keys and values first."],
      method: [4, "Token A exits at step two while B continues. The host commits A, reserves space for B and packs the next batch. If the model aliases skipped steps, later reads for A can point to its step-two entry without copying it. Other models overwrite state instead."],
      results: [3, "Normalize fixed-depth capacity to 100 requests per unit time for each workload. At the same latency limit, Inkling with early exit handles 132 on GSM8K and 84 on ShareGPT. These are ratios expressed on a common scale. The authors attribute the reversal to later exits and extra checks. Both the scheduler and exit policy changed."],
      new: [2, "Earlier systems could already batch mixed depths. LoopServe brings exit decisions, execution and cache management under one host-owned state. A fixed-depth model with a simple cache may gain little from that machinery."],
      recall: [3, "Close the source and reason through the new cache policy from memory."]
    },
    diagramRegions: {2:[315,391,562,555]},
    // Three additional source-reading exercises extend the 32-minute path.
    deep: {
      method: [5, "Trace Algorithm 1", "Draw two slots. A exits after pass 2 and B continues to pass 4. Mark when A’s cache becomes final and when its slot can be reused. Compare the order against the walkthrough on page 7."],
      results: [5, "Read the curves", "Find Inkling in the last column of Figure 11. For each workload, trace the dotted latency threshold to the two curves. Which intersection lies farther right? Explain the reversal using exit depth and check cost."],
      new: [3, "Design a control", "Keep the model, exit policy, hardware and input requests fixed. Choose a baseline that supports the same exit rules. Which measurements would separate scheduling overhead from saved computation?"]
    }
  };

  // Load the library notes only for imported papers. Never send a draft or
  // its source to a third party to build a summary.
  let catalog;
  function guides() {
    catalog ??= fetch("/static/paper-guides.json", {credentials:"omit"})
      .then(response => {
        if (!response.ok) throw Error("No reader notes");
        return response.json();
      }).catch(() => { catalog = null; return {}; });
    return catalog;
  }

  function brief(step) {
    // Preserve complete Markdown paragraphs, especially displayed equations.
    return step.aid?.trim().split(/\n\s*\n/)[0] || step.title;
  }

  function companion(source, notes) {
    const reading = source.steps.filter(s => !s.recall);
    const results = reading.find(s => s.id === "results") || reading.find(s => s.prediction) || reading.at(-1);
    const method = reading.find(s => s.id === "method") || reading[1];
    const claim = results.claims?.[0];
    const page = claim?.[1] || results.read?.[0]?.[1] || reading.find(s => s.read?.length)?.read[0][1];
    // New imports can arrive between releases. Use their own evidence and
    // draw the reading sequence instead of inferring numbers from prose.
    const guide = notes || {
      version:source.arxiv, page, focus:claim?.[2],
      idea:source.blurb || brief(method),
      result:claim?.[0] || brief(results),
      limit:"This guide has no separate assessment of limitations. Check the reported baseline, sample and evaluation conditions before generalizing.",
      takeaway:results.check.hint || "What would you change in the experiment to test whether this finding holds in a new setting?",
      flow:reading.slice(0,3)
    };
    const short = {};
    const deep = {};
    const count = source.steps.length;
    const total = source.steps.reduce((n,s) => n + s.minutes, 0);
    // Budget 15 minutes across the original checks. Master keeps the full
    // text and allocates extra time to inspect the method and evidence.
    const extra = Math.max(0, 45 - total);
    const trace = Math.floor(extra / 2);
    source.steps.forEach((step,i) => {
      let aid = brief(step);
      if (step.recall) aid = "Put the paper aside. Apply the idea to this new case from memory.";
      else if (step === method && notes) aid = guide.idea;
      else if (step === results && notes) aid = guide.result + " " + guide.limit;
      else if (step.id === "new" && notes) aid = step.aid.length <= 450 ? step.aid : brief(step);
      short[step.id] = [Math.floor(15 / count) + (i < 15 % count ? 1 : 0), aid];
    });
    if (trace) deep[method.id] = [trace, "Trace the method",
      "Choose one example. Follow its inputs through the method and identify the first decision that differs from the baseline. Compare your trace with the paper."];
    if (extra) deep[results.id] = [extra - trace, "Check the comparison",
      "Find the reported outcome in the source. Write down the baseline, units and test conditions. " + guide.takeaway];
    return {...guide, short, deep, figureStep:results.id, labStep:method.id,
      experiment:paperLabs.experiment(source,method)};
  }

  async function prepare(source, route, quickPath) {
    let guide = source.id === "flash-attention" ? flash : source.id === "loopserve" ? loop : null;
    if (guide && guide.version.split("v")[0] !== source.arxiv) guide = null;
    if (!guide) {
      if (!/^\d{4}\.\d{4,5}$/.test(source.arxiv) || source.steps.filter(s => !s.recall).length < 3) return source;
      guide = companion(source, (await guides())[source.arxiv]);
    }
    const mode = route === "skim" ? "skim" : ["quick", "understand"].includes(route) ? "understand" : "master";
    const paper = mode === "understand" && guide === flash ? quickPath(source) : source;
    // Keep the original /quick itinerary for pilot links and bookmarks.
    const legacy = route === "quick" && guide === flash;
    const steps = paper.steps.map(step => {
      const short = mode === "understand" && !legacy && guide.short[step.id];
      const deep = mode === "master" && guide.deep?.[step.id];
      if (short) return {...step, minutes:short[0], aid:short[1],
        expanded:!step.recall && !paper.quick && step.aid !== short[1] ? step.aid : ""};
      if (deep) return {...step, minutes:step.minutes + deep[0], exercise:deep};
      return step;
    });
    return {...paper, steps, guide, mode, legacy, pdf:"https://arxiv.org/pdf/" + guide.version,
      masterMinutes:Math.max(45,source.steps.reduce((n,s) => n + s.minutes,0)),
      prediction_first:paper.prediction_first || steps.some(s => s.prediction)};
  }

  function modes(paper) {
    const options = [["skim","Skim",3], [paper.legacy ? "quick" : "understand","Understand",paper.legacy ? paperPaths.quickMinutes : 15],
      ["master","Master",paper.masterMinutes]];
    return `<nav class="pr-modes" aria-label="Reading mode">${options.map(([mode,label,time]) =>
      `<a href="#/papers/${paper.id}/${mode}" ${paper.mode === mode || mode === "quick" ? 'aria-current="page"' : ""}>${label} <small>${time} min</small></a>`).join("")}</nav>`;
  }

  function comparison(g) {
    const max = Math.max(...g.values.map(([,v]) => Math.abs(Number(v))), Number.EPSILON);
    const signed = g.values.some(([,v]) => Number(v) < 0);
    return `${g.title ? `<h3>${esc(g.title)}</h3>` : ""}
      <dl class="pr-bars${signed ? " signed" : ""}">${g.values.map(([label,value]) => {
        const n = Number(value);
        const width = Math.abs(n) / max * (signed ? 50 : 100);
        const formatted = Number.isInteger(n) && Math.abs(n) >= 1000 ? n.toLocaleString("en-US") : value;
        return `<div><dt>${esc(label)}</dt><dd><span aria-hidden="true"><i style="left:${signed ? 50 - (n < 0 ? width : 0) : 0}%;width:${width}%"></i></span>
          <b class="${n < 0 ? "negative" : ""}">${signed && n > 0 ? "+" : ""}${esc(formatted)}${esc(g.unit)}</b></dd></div>`;
      }).join("")}</dl>`;
  }

  function citation(paper, page, label, attr = "") {
    if (!page) return "";
    return `<a href="https://arxiv.org/pdf/${paper.guide.version}#page=${Number(page)}" data-source="${Number(page)}" ${attr}>${esc(label)}</a>`;
  }

  function figure(paper) {
    const g = paper.guide;
    if (g.flow) return `<figure class="pr-chart"><h3>From question to evidence</h3>
      <ol class="pr-flow">${g.flow.map(s => {
        const n = s.read?.[0]?.[1] || s.claims?.[0]?.[1];
        return `<li>${esc(s.title)} ${citation(paper,n,"p. " + n)}</li>`;
      }).join("")}</ol></figure>`;
    const chart = g.values ? comparison(g) : `<h3>${g.title}</h3>
      <div class="pr-legend">${g.series.map(label => `<span>${label}</span>`).join("")}</div>
      ${g.rows.map(([label,a,b,unit]) => `<div class="pr-metric"><b>${label}</b><div>${[a,b].map((v,i) =>
        `<div aria-label="${g.series[i]}"><i style="width:${100*v/(g === loop ? 1.32 : Math.max(a,b))}%"></i><strong>${v}${unit}</strong></div>`).join("")}</div></div>`).join("")}
    `;
    return `<figure class="pr-chart">${chart}
      <figcaption>GymHub redraw of the authors’ results${g.caption ? " · " + g.caption : ""}
        ${citation(paper,g.page,"View p. " + g.page,"data-figure")}
      </figcaption>
    </figure>`;
  }

  function findings(paper) {
    const g = paper.guide;
    const limitSource = g === loop ? citation(paper,10,"p. 10","data-prototype")
      : g === flash ? citation(paper,5,"p. 5","data-theorem") : "";
    return `<h3>What the authors measured</h3><p>${esc(g.result)} ${citation(paper,g.page,"p. " + g.page)}</p>
      <h3>Limitations</h3><p>${esc(g.limit)} ${limitSource}</p>
      <h3>Practical takeaway</h3><p>${esc(g.takeaway)}</p>`;
  }

  function summary(paper, prediction = "") {
    const g = paper.guide, skim = paper.mode === "skim";
    const map = paperWorkspace.html(paper);
    if (!skim && paperLessons.get(paper)) return "";
    const extra = paperLessons.get(paper)
      ? paperLessons.opening(paper) + paperLessons.help(paper,"problem") : "";
    return skim ? `<article class="panel pr-summary"><h2>Core idea</h2><p>${esc(g.idea)}</p>${extra}${prediction}${map}${figure(paper)}${findings(paper)}
        <a class="button primary" href="#/papers/${paper.id}/understand/${esc(paperWorkspace.method(paper).id)}">Walk through the method →</a></article>`
      : map;
  }

  // The results close the longer guides, after the steps that explain them.
  const outcome = paper => `<details class="panel pr-summary"><summary>Results &amp; limitations</summary>${findings(paper)}</details>`;

  function derivation(paper, step) {
    if (step.id === "method" && paper.guide?.walkthrough) {
      return `<details class="pr-derive"><summary>Work through the equation</summary>
        <p>${esc(paper.guide.walkthrough)}</p></details>`;
    }
    if (!step.lab) return "";
    return `<details class="pr-derive">
      <summary>Why multiply the mass by exp(m − M)?</summary>
      <p>Write the output as a weighted sum divided by the total weight. Subtracting the same maximum M from every score scales both sums equally, so their ratio stays the same.</p>
      <p>A block used its own maximum m. To put its weights on the shared scale, split each exponential into two factors.</p>
      <p><b>exp(s − M) = exp(s − m) × exp(m − M)</b></p>
      <p>The second factor is constant within the block. Multiply the block’s mass ℓ and its weighted sum ℓO by that factor. Add the corrected sums across blocks, then divide by the corrected total mass.</p>
      <a data-source="5" data-decomposition href="https://arxiv.org/pdf/2205.14135#page=5">See the decomposition on p. 5</a>
    </details>`;
  }

  function bind(root, paper) {
    const g = paper.guide;
    const pdf = paperScroll.bind(root,paper);
    // Keep the derivation accessible through its summary even without KaTeX.
    const derivation = root.querySelector(".pr-derive");
    for (const formula of root.querySelectorAll(".paper-step:has(.pr-derive) .paper-aid .katex-display")) {
      formula.title = "Show the derivation";
      formula.onclick = () => {
        if (window.getSelection()?.toString()) return;
        derivation.open = true;
        derivation.scrollIntoView({block:"nearest"});
      };
    }
    const targets = new Map();
    for (const link of root.querySelectorAll("[data-source]")) {
      const n = Number(link.dataset.source);
      let box = g.regions?.[n] || (n === g.page ? g.focus : null);
      if (link.hasAttribute("data-figure") && g === loop) box = [51,65,561,306];
      if (link.hasAttribute("data-prototype")) box = loop.claims.results[1];
      if (link.hasAttribute("data-theorem")) box = flash.claims.equation[0];
      if (link.hasAttribute("data-decomposition")) box = flash.reads.equation[0];
      if (link.hasAttribute("data-lab-source")) {
        const method = paper.steps.find(s=>s.id===g.labStep);
        const ref = method?.read?.find(([,page])=>page===n);
        box = g.anchors?.[n + " " + ref?.[0]] || box;
      }
      targets.set(link, [n,box]);
    }
    for (const section of root.querySelectorAll(".paper-step")) {
      const id = section.dataset.id;
      section.name = "paper-guide-step";
      const step = paper.steps.find(s => s.id === id);
      for (const [selector,regions] of [[".paper-read a",g.reads],[".paper-claims a",g.claims]]) {
        section.querySelectorAll(selector).forEach((link,i) => {
          const n = Number(link.hash.split("=")[1]);
          // The short FlashAttention path has different page links and only one claim.
          const overrides = paper.quick && id !== "backward" ? null : regions;
          const excerpt = selector === ".paper-read a"
            ? g.anchors?.[n + " " + step.read[i][0]] || step.claims?.find(c => c[1] === n)?.[2]
            : step.claims[i][2];
          targets.set(link,[n,overrides?.[id]?.[i] || g.regions?.[n] || excerpt]);
          link.textContent = link.textContent.replace(" ↗","");
        });
      }
      section.addEventListener("toggle", () => {
        if (!section.open || !root.isConnected) return;
        setTour(section);
        if (step.recall) {
          pdf.suspend();
          root.querySelector(".pr-summary").open = false;
        } else pdf.follow(section);
      });
    }
    // Walk through the open step's passages in order from the PDF toolbar.
    const tour = root.querySelector(".pr-tour");
    const [tourBack,tourLabel,tourNext] = tour.querySelectorAll("button");
    let stops = [], stop = -1, tourSection;
    function setStop(i) {
      stops[stop]?.link.removeAttribute("aria-current");
      stop = i;
      stops[stop]?.link.setAttribute("aria-current","true");
      tour.hidden = stops.length<2;
      tourBack.disabled = stop<1;
      tourNext.disabled = stop===stops.length-1;
      const at = stops[stop];
      tourLabel.textContent = at ? `${stop+1} of ${stops.length} · ${at.label}` : `Follow this step’s ${stops.length} passages`;
      tourLabel.title = at?.label || "";
    }
    function setTour(section) {
      if (section===tourSection) return;
      setStop(-1);
      tourSection = section;
      const step = paper.steps.find(s=>s.id===section?.dataset.id);
      const seen = new Set();
      stops = [];
      for (const [selector,items] of [[".paper-read a",step?.read],[".paper-claims a",step?.claims]]) {
        section?.querySelectorAll(selector).forEach((link,i)=>{
          const key = JSON.stringify(targets.get(link));
          if (!seen.has(key)) stops.push({link,label:items[i][0]});
          seen.add(key);
        });
      }
      setStop(-1);
    }
    // Opening the PDF on a phone shrinks the guide. Keep the citation in sight.
    function open(link) {
      pdf.show(...targets.get(link));
      link.scrollIntoView({block:"nearest"});
    }
    function visit(i) {
      setStop(i);
      open(stops[i].link);
    }
    tourBack.onclick = ()=>visit(stop-1);
    tourLabel.onclick = ()=>visit(Math.max(0,stop));
    tourNext.onclick = ()=>visit(stop+1);
    setTour(root.querySelector(".paper-step[open]"));

    function sectionTarget(section,nodeTarget) {
      const link = section?.querySelector(".paper-read a");
      if (link) {
        setTour(section);
        setStop(0);
        return targets.get(link);
      }
      const [n,box] = nodeTarget();
      return n ? [n,box || passage(n)] : [g.page,passage(g.page)];
    }
    for (const [link,target] of targets) {
      link.onclick = event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const key = JSON.stringify(target);
        setStop(stops.findIndex(s=>JSON.stringify(targets.get(s.link))===key));
        open(link);
      };
    }
    // Reuse the page's verified passage for companion links. Passing null
    // bypasses this default when the notebook restores an exact selection.
    const passage = n => g.regions?.[n] || [...targets.values()].find(([p,box])=>p===n && box)?.[1];
    return {
      connect:(...args)=>pdf.connect(sectionTarget,...args),
      capture:pdf.capture,
      align:(n,box=passage(n))=>pdf.align(n,box),
      show:(n,box=passage(n),noteId)=>pdf.show(n,box,noteId)
    };
  }
  return {prepare, modes, comparison, figure, summary, outcome, derivation, viewer:paperScroll.viewer, bind};
})();
