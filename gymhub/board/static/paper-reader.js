"use strict";

// Hand-authored companions to the two reviewed paths. The regions below are
// [left, top, right, bottom] in PDF points on the pinned 612 × 792 pages.
const paperReader = (() => {
  const flash = {
    version: "2205.14135v2", page: 6, figureStep: "problem",
    short: {
      problem: [2, "The GPU does more arithmetic, yet finishes faster. Each block of scores and probabilities lives only in fast on-chip memory. Look at how much less data crosses the main memory interface."],
      equation: [5, "Each block has a maximum score m, mass ℓ and output O. Pick the largest maximum M. Weight each output by ℓ × exp(m − M), then divide their weighted sum by the total weight. Try equal masses in the lab, then move the slider."],
      backward: [2, "Keep the output, maximum and mass for each row. During training, rebuild each probability as exp(score − m) / ℓ when the backward pass needs it."],
      new: [2, "Online softmax was already known. FlashAttention combines tiling, fusion and recomputation to reduce memory traffic while keeping dense attention exact up to rounding."],
      recall: [4, "Close your notes. Merge the two devices’ results from memory."]
    },
    idea: "Compute exact attention one tile at a time. Keep scores and probabilities in fast on-chip memory, then combine tiles using a running maximum and a weighted sum.",
    title: "Less traffic, even with more arithmetic",
    caption: "Figure 2 · Forward and backward attention on one A100, GPT-2 medium, batch 64, 16 heads, head size 64, sequence length 1,024.",
    series: ["Standard", "FlashAttention"],
    rows: [["HBM traffic", 40.3, 4.4, " GB"], ["Runtime", 41.7, 7.3, " ms"], ["Arithmetic", 66.6, 75.2, " GFLOPs"]],
    result: "Attention took 7.3 ms instead of 41.7 ms. Recomputing probabilities added arithmetic but cut traffic to GPU main memory by about 9×.",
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
    reads: {equation: [[68,67,546,154]], backward: [[68,177,546,254]], new: [null,null,[68,610,546,725]]}
  };
  const loop = {
    version: "2612.20507v1", page: 11, figureStep: "results",
    idea: "A token can leave a looped model after a different number of passes than its neighbors. LoopServe schedules one pass at a time and coordinates exits, GPU slots and cache updates together.",
    title: "Early exit helps on only one of these workloads",
    caption: "Figure 11 and §6.2 · Inkling 2 Mini. Capacity is the request rate at three times fixed-depth vLLM’s low-load latency.",
    series: ["Fixed-depth vLLM", "LoopServe early exit"],
    rows: [["GSM8K", 1, 1.32, "×"], ["ShareGPT", 1, 0.84, "×"]],
    result: "At the same latency threshold, early exit increased capacity by 32% on GSM8K and reduced it by 16% on ShareGPT. The authors attribute the drop to deeper exits and costly exit checks.",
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
      problem: [3, "Two tokens need two and four passes. Refilling the first slot after pass two saves idle time. Before the next batch runs, the server must commit the exit and point later reads at the right cached keys and values."],
      method: [4, "Token A exits at step two while B continues. The host commits A, reserves space for B and packs the next batch. If the model aliases skipped steps, later reads for A can point to its step-two entry without copying it. Other models overwrite state instead."],
      results: [3, "Saving passes only helps when the work saved exceeds the cost of checking for exits. Compare the two workloads below. The baseline changes both system and policy, so this experiment cannot tell us how much the scheduler alone helped."],
      new: [2, "Earlier systems could already batch mixed depths. LoopServe brings exit decisions, execution and cache management under one host-owned state. A fixed-depth model with a simple cache may gain little from that machinery."],
      recall: [3, "Close the source and reason through the new cache policy from memory."]
    },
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

  function summary(paper) {
    const g = paper.guide, skim = paper.mode === "skim";
    const limitSource = g === loop ? citation(paper,10,"p. 10","data-prototype")
      : g === flash ? citation(paper,5,"p. 5","data-theorem") : "";
    const body = `<h3>What the authors measured</h3><p>${esc(g.result)} ${citation(paper,g.page,"p. " + g.page)}</p>
      <h3>Limitations</h3><p>${esc(g.limit)} ${limitSource}</p>
      <h3>Practical takeaway</h3><p>${esc(g.takeaway)}</p>`;
    return skim ? `<article class="panel pr-summary"><h2>Core idea</h2><p>${esc(g.idea)}</p>${figure(paper)}${body}
        <a class="button primary" href="#/papers/${paper.id}/understand/${esc(paperWorkspace.method(paper).id)}">Walk through the method →</a></article>`
      : `<details class="panel pr-summary"><summary>Results &amp; limitations</summary>${body}</details>`;
  }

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

  function viewer() {
    return `<dialog class="pr-pdf" aria-label="Original paper">
      <div class="pr-tools">
        <button data-pdf-back aria-label="Previous PDF location" title="Previous PDF location">↶</button>
        <button data-pdf-forward aria-label="Next PDF location" title="Next PDF location">↷</button>
        <button data-prev aria-label="Previous page">‹</button>
        <form data-page-form><input type="number" min="1" required aria-label="PDF page number"><span data-counter aria-live="polite"></span></form>
        <button data-next-page aria-label="Next page">›</button>
        <button data-pin aria-pressed="false" title="Keep this page when changing guide sections">Pin</button>
        <button data-zoom aria-label="Toggle zoom">Zoom</button>
        <a data-external target="_blank" rel="noopener noreferrer">PDF ↗</a>
        <button data-close>Guide</button>
      </div>
      <div class="pr-pages" tabindex="0" aria-label="PDF page">
        <p role="status"></p><div class="pr-sheet"></div>
      </div>
    </dialog>`;
  }

  // Fetch only after a reader requests the source. Reuse one worker while
  // moving between checks, and release it when the route changes.
  const build = "https://cdn.jsdelivr.net/npm/pdfjs-dist@5.4.624/build/";
  let task, active;
  function dispose() {
    task?.destroy().catch(() => {});
    task = null;
  }
  async function documentFor(guide) {
    const pdf = await import(build + "pdf.min.mjs");
    if (guide.version !== active?.version) return;
    pdf.GlobalWorkerOptions.workerSrc = build + "pdf.worker.min.mjs";
    task ??= pdf.getDocument({url:"https://arxiv.org/pdf/" + guide.version, isEvalSupported:false});
    return task.promise;
  }

  // Match only the exact normalized excerpt on this page. PDF.js may
  // split a word across text items or use ligatures. Never guess a region
  // when the source changed or the PDF has no text layer.
  async function locate(source, viewport, excerpt) {
    const normalize = s => s.normalize("NFKD").toLowerCase().replace(/[^a-z0-9]/g,"");
    const phrase = normalize(excerpt);
    if (!phrase || !source.getTextContent) return null;
    const {items} = await source.getTextContent();
    const spans = [];
    let text = "";
    for (const item of items) {
      if (!item.str) continue;
      const start = text.length;
      text += normalize(item.str);
      if (start !== text.length) spans.push({item,start,end:text.length});
    }
    const first = text.indexOf(phrase);
    if (first < 0) return null;
    let left = viewport.width, top = viewport.height, right = 0, bottom = 0;
    for (const {item,start,end} of spans) {
      if (end <= first || start >= first + phrase.length) continue;
      const [x,y] = viewport.convertToViewportPoint(item.transform[4],item.transform[5]);
      left = Math.min(left,x);
      right = Math.max(right,x + item.width * viewport.scale);
      top = Math.min(top,y - item.height * viewport.scale);
      bottom = Math.max(bottom,y + item.height * viewport.scale * .25);
    }
    return [left/viewport.width,top/viewport.height,right/viewport.width,bottom/viewport.height];
  }

  function bind(root, paper) {
    const g = paper.guide;
    if (active?.version !== g.version) {
      active = g;
      state.disposers.push(() => { active = null; dispose(); });
    }
    const dialog = root.querySelector(".pr-pdf");
    const find = selector => dialog.querySelector(selector);
    const pages = find(".pr-pages"), sheet = find(".pr-sheet"), status = find("[role=status]");
    const wide = () => matchMedia("(min-width: 1000px)").matches;
    let page, region, zoom = false, generation = 0, lastLink;
    let position = {}, save = ()=>{}, defer = ()=>{};
    const field = find("[data-page-form] input");
    find("[data-page-form]").onsubmit = e=>{
      e.preventDefault();
      if (field.checkValidity()) show(field.valueAsNumber,null);
    };
    function locationInPaper() {
      return {page,box:region,zoom,x:pages.scrollLeft,y:pages.scrollTop};
    }
    function travel(from,to) {
      if (!from.length) return;
      to.push(locationInPaper());
      const target = from.pop();
      zoom = target.zoom;
      show(target.page,target.box,undefined,target);
    }
    find("[data-pdf-back]").onclick = ()=>travel(position.back,position.forward);
    find("[data-pdf-forward]").onclick = ()=>travel(position.forward,position.back);
    function togglePin() {
      find("[data-pin]").setAttribute("aria-pressed",String(!!position.locked));
      find("[data-pin]").textContent = position.locked ? "Pinned" : "Pin";
    }
    find("[data-pin]").onclick = ()=>{
      position.locked = !position.locked;
      togglePin();
      save();
    };
    function close() {
      generation++;
      position.open = false;
      save();
      dialog.close();
      root.classList.remove("pr-split");
    }
    find("[data-close]").onclick = () => { close(); lastLink?.focus({preventScroll:true}); };
    dialog.oncancel = close;
    find("[data-prev]").onclick = () => show(page - 1, null);
    find("[data-next-page]").onclick = () => show(page + 1, null);
    find("[data-zoom]").onclick = () => {
      zoom = !zoom;
      find("[data-zoom]").textContent = zoom ? "Fit" : "Zoom";
      show(page, region);
    };
    async function show(n, box, noteId, offsets) {
      if (!Number.isSafeInteger(n) || n<1) return;
      if (!offsets && page && (page!==n || JSON.stringify(region)!==JSON.stringify(box))) {
        position.back = [...position.back.slice(-19),locationInPaper()];
        position.forward = [];
      }
      find("[data-pdf-back]").disabled = !position.back.length;
      find("[data-pdf-forward]").disabled = !position.forward.length;
      Object.assign(position,{open:true,page:n,box,zoom,x:offsets?.x || 0,y:offsets?.y || 0});
      save();
      field.value = n;
      find("[data-zoom]").textContent = zoom ? "Fit" : "Zoom";
      const token = ++generation;
      page = n;
      region = box;
      if (!dialog.open) {
        if (wide()) {
          root.classList.add("pr-split");
          dialog.show();
        } else dialog.showModal();
      }
      find("[data-external]").href = `https://arxiv.org/pdf/${g.version}#page=${n}`;
      const counter = find("[data-counter]");
      counter.textContent = "";
      find("[data-prev]").disabled = n === 1;
      find("[data-next-page]").disabled = true;
      sheet.replaceChildren();
      status.textContent = "Loading page " + n + "…";
      const stale = () => token !== generation || !root.isConnected;
      try {
        const doc = await documentFor(g);
        if (!doc || stale()) return;
        field.max = doc.numPages;
        counter.textContent = " / " + doc.numPages;
        find("[data-next-page]").disabled = n >= doc.numPages;
        const source = await doc.getPage(n);
        if (stale()) return;
        const canvas = document.createElement("canvas");
        const viewport = source.getViewport({scale:2.5});
        canvas.width = viewport.width;
        canvas.height = viewport.height;
        canvas.setAttribute("aria-label", paper.title + ", page " + n);
        await source.render({canvasContext:canvas.getContext("2d"), viewport}).promise;
        if (stale()) return;
        const bounds = typeof box === "string"
          ? await locate(source, viewport, box).catch(() => null)
          : box?.map((v,i) => v / (i % 2 ? 792 : 612));
        if (stale()) return;
        const layer = paperStudy.enabled(paper) && await paperStudy.pdfText(source,viewport).catch(() => null);
        if (stale()) return;
        status.textContent = "";
        sheet.style.width = zoom ? "190%" : "100%";
        sheet.append(canvas);
        if (layer) {
          layer.dataset.page = n;
          sheet.append(layer);
        }
        pages.scrollTo(0,0);
        if (bounds) {
          const [x,y,right,bottom] = bounds;
          const mark = document.createElement("mark");
          mark.style.cssText = `left:${x*100}%;top:${y*100}%;width:${(right-x)*100}%;height:${(bottom-y)*100}%`;
          sheet.append(mark);
          pages.scrollTo(mark.offsetLeft - Math.max(15,(pages.clientWidth - mark.offsetWidth)/2),
            mark.offsetTop - Math.max(15,(pages.clientHeight - mark.offsetHeight)/2));
        }
        if (offsets) pages.scrollTo(offsets.x,offsets.y);
        if (layer) root.dispatchEvent(new CustomEvent("paperpage",{detail:noteId}));
      } catch {
        if (stale()) return;
        task?.destroy().catch(() => {});
        task = null;
        status.innerHTML = 'Page unavailable. Use the PDF link above or <button>retry</button>.';
        status.querySelector("button").onclick = () => show(n, box, noteId);
      }
    }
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
    let initial = root.querySelector(".paper-step[open]");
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
        if (step.recall) {
          close();
          root.querySelector(".pr-summary").open = false;
        } else if (dialog.open && !position.locked && wide() && section!==initial) follow(section);
        initial = null;
      });
    }
    function follow(section) {
      const link = section?.querySelector(".paper-read a") || root.querySelector("[data-source]");
      if (link) show(...targets.get(link));
    }
    for (const [link,target] of targets) {
      link.onclick = event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        lastLink = link;
        show(...target);
      };
    }
    const open = root.querySelector("[data-open-paper]");
    open.onclick = () => {
      if (dialog.open) return close();
      lastLink = open;
      if (position.locked && position.page) show(position.page,position.box,undefined,{...position});
      else follow(root.querySelector(".paper-step[open]"));
    };
    function connect(space,persist,later,signal,restore) {
      position = space.pdf ??= {};
      position.back ??= [];
      position.forward ??= [];
      initial = root.querySelector(".paper-step[open]");
      save = persist;
      defer = later;
      zoom = !!position.zoom;
      togglePin();
      pages.addEventListener("scroll",()=>{
        if (!dialog.open || !sheet.firstChild) return;
        position.x = pages.scrollLeft;
        position.y = pages.scrollTop;
        defer();
      },{signal});
      if (restore && position.open) show(position.page,position.box,undefined,{...position});
      else if (!wide()) position.open = false;
      matchMedia("(min-width: 1000px)").addEventListener("change",()=>{
        if (dialog.open) close();
      },{signal});
    }
    // Reuse the page's verified passage for companion links. Passing null
    // bypasses this default when the notebook restores an exact selection.
    const passage = n => g.regions?.[n] || [...targets.values()].find(([p,box])=>p===n && box)?.[1];
    return {connect,show:(n,box = passage(n),noteId) => show(n,box,noteId)};
  }
  return {prepare, modes, comparison, figure, summary, derivation, viewer, bind};
})();
