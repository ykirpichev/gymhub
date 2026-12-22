"use strict";

// A diagram is optional. Each node links an illustration to a guide step and
// a source page. Unknown papers use their own step titles and evidence.
const paperWorkspace = (() => {
  const diagrams = {
    "2205.14135v2": {
      title:"How can you average values before seeing all the scores?",
      nodes:[
        ["First tile","problem",2,"tiles","One query attends to three values, 2, 6 and 10. Only two fit in our first tile. Their scores are both 0, so each has weight 1. Keep the maximum score 0, total weight 2 and average (2 + 6) / 2 = 4. Discard both scores."],
        ["Merge tiles","equation",5,"merge","The last value, 10, has score ln 4, giving it four times the weight of either earlier value. Rescale the old weights by exp(0 − ln 4) = ¼. Together they now weigh ½. The new value weighs 1. The merged output is (½ × 4 + 1 × 10) / (½ + 1) = 8. Averaging the tile outputs equally would give 7."],
        ["Recompute","backward",5,"reuse","During training, rebuild the first weight from its score and the saved row statistics. Its probability is exp(0 − ln 4) / 1.5 = 1/6. The full row would be [1/6, 1/6, 4/6]. Its weighted sum is also 8. The GPU never had to save that row."],
        ["Check results","problem",6,"runtime","Figure 2 measures a full attention operation on one A100. Recomputing probabilities raised arithmetic from 66.6 to 75.2 GFLOPs, but memory traffic fell from 40.3 to 4.4 GB. Forward and backward took 7.3 ms instead of 41.7 ms."]
      ]
    },
    "2612.20507v1": {
      title:"What happens when one token finishes its loop early?",
      nodes:[
        ["Run a wave","problem",4,"wave","A GPU batch has two slots. Token A needs two passes through the same layers and B needs four. After two passes a whole-token scheduler can leave A’s slot idle for two more passes. Which work can start sooner?"],
        ["Commit exits","method",7,"exit","After pass 2, the CPU records A’s exit and schedules its final layers. B needs pass 3. Under the paper’s aliasing policy, a later lookup for A at pass 3 or 4 points to A’s pass-2 keys and values. No extra copy is needed."],
        ["Refill a slot","method",7,"refill","After A’s final layers release its slot, C starts at pass 1 while B continues. The two tokens use the same weights, but each reads its own cache entries. If the server reused A’s slot before recording the exit, later tokens could read the wrong state."],
        ["Check results","results",11,"result","Each Inkling exit check runs six extra layers. On GSM8K the skipped passes paid for the checks. On ShareGPT tokens tended to exit later and needed more checks. At the same latency threshold, capacity fell to 0.84× the fixed-depth baseline."]
      ]
    }
  };
  const drawings = {
    tiles:'<path d="M3 10h38v20H3zM22 10v20M46 20h15m-5-5 5 5-5 5"/><path class="pw-fill" d="M67 10h24v20H67z"/><text x="12" y="24">2</text><text x="32" y="24">6</text><text x="79" y="24">4</text>',
    merge:'<path d="M4 2h31v15H4zM4 23h31v15H4zM35 10h9l8 10-8 10h-9M52 20h10"/><path class="pw-fill" d="M62 10h28v20H62z"/><text x="19" y="13">4</text><text x="19" y="34">10</text><text x="76" y="24">8</text>',
    reuse:'<path d="M5 30h86M5 22h24v8H5zM36 22h24v8H36z"/><path class="pw-fill" d="M67 3h24v27H67z"/><text x="17" y="18">⅙</text><text x="48" y="18">⅙</text><text x="79" y="20">⅔</text>',
    runtime:'<path d="M8 7h78v9H8z"/><path class="pw-fill" d="M8 23h14v9H8z"/>',
    result:'<path d="M5 32h84M46 4v28"/><path class="pw-fill" d="M46 7h37v8H46z"/><path d="M28 20h18v8H28z"/>'
  };
  function icon(name) {
    let shape = drawings[name];
    if (!shape && name) {
      const tokens = {wave:"AB",exit:"AABB",refill:"AACBBB"}[name];
      const n = tokens.length/2;
      shape = [...tokens].map((t,i)=>{
        const x = 48 + (i%n - n/2)*29, y = 2 + Math.floor(i/n)*19;
        return '<rect x="'+x+'" y="'+y+'" width="25" height="15" rx="3" class="'+(t==="B"?"":"pw-fill")+'"/>'+
          '<text x="'+(x+12)+'" y="'+(y+11)+'">'+(name==="exit" && i===1 ? "A✓" : t+(t==="C"?1:i%n+1))+'</text>';
      }).join("");
    }
    return shape ? '<svg aria-hidden="true" viewBox="0 0 96 40">'+shape+'</svg>' : "";
  }
  function diagram(paper) {
    const authored = diagrams[paper.guide.version];
    if (authored && authored.nodes.every(([,id])=>paper.steps.some(s=>s.id===id))) return authored;
    const steps = paper.steps.filter(s=>!s.recall);
    return {title:"Explore the paper",nodes:steps.map(s=>[
      s.title,s.id,s.read?.[0]?.[1] || s.claims?.[0]?.[1],null,
      (s.id==="method" && paper.guide.walkthrough) || paper.guide.short[s.id]?.[1] || s.title
    ])};
  }
  const method = paper => paper.steps.find(s=>s.id==="method" || s.lab) || paper.steps.filter(s=>!s.recall)[1];
  function html(paper) {
    const {nodes,title} = diagram(paper);
    // Without a worked example, the map only repeats the steps listed below it.
    if (paper.mode!=="skim" && !nodes[0][3]) return "";
    return `<section class="pw-map panel">
      <div class="paper-tag">${nodes[0][3] ? "Worked example · GymHub" : "Reading map"}</div>
      <h3>${esc(title)}</h3>
      <div class="pw-nodes">${nodes.map(([label,,,drawing],i)=>
        `<button data-node="${i}">${icon(drawing)}<span>${esc(label)}</span></button>`).join("")}</div>
      <p class="pw-detail" aria-live="polite"></p>
      <div class="pw-links"><button data-branch>Deep dive</button><button data-lesson>Read section</button><button data-evidence></button></div>
    </section>`;
  }

  function nav(paper,progress) {
    return `<nav class="pw-nav" aria-label="Explore paper"><button data-back aria-label="Back in guide" hidden>←</button><button data-forward aria-label="Forward in guide" hidden>→</button>
      <select aria-label="Jump to section"><option value="">Jump to…</option>${html(paper) ? '<option value="@map">Overview</option>' : ""}
      <option value="@summary">Results &amp; limitations</option>
      ${paper.mode!=="skim" && paperLessons.get(paper)?'<option value="@review">Explain it back</option>':""}
      ${paper.steps.map(s=>`<option value="${esc(s.id)}">${esc(s.title)}</option>`).join("")}</select>
      <button data-open-paper title="Toggle original paper">PDF</button><button data-companion title="Reading companion">Discuss</button>${progress}</nav>`;
  }

  function bind(root,paper,viewer,space,save,signal,ask,restore) {
    const find = s=>root.querySelector(s);
    const guide = find(".pr-guide"), panel = find(".ps-dialog"), pdf = find(".pr-pdf");
    const steps = [...root.querySelectorAll(".paper-step")];
    const {nodes} = diagram(paper);
    const mode = paper.legacy ? "quick" : paper.mode;
    const nav = find(".pw-nav");
    const current = ()=>steps.find(el=>el.open)?.dataset.id;
    const isRecall = ()=>paper.steps.some(s=>s.id===current() && s.recall);
    const saved = space.reading;
    const reading = space.reading = restore && saved?.mode===mode ? saved : {mode,back:[],forward:[]};
    // Reset the itinerary without erasing pinned references, conversations or notebook items.
    root.addEventListener("paperreset",()=>{
      delete space.reading;
      delete space.node;
      space.discuss=false;
      delete space.pdf;
      save();
    },{signal});
    function cursor() {
      reading.step = current();
      reading.scroll = guide.scrollTop;
      reading.summary = find(".pr-summary").open;
      const i = paper.steps.findIndex(s=>s.id===reading.step);
      nav.querySelector("option").textContent = i<0 ? "Jump to…" : `${i+1} of ${paper.steps.length} · ${paper.steps[i].title}`;
    }
    function snapshot() {
      return {step:reading.step,scroll:reading.scroll,summary:reading.summary,node:space.node};
    }
    function buttons() {
      const back = find("[data-back]"), forward = find("[data-forward]");
      back.disabled = !reading.back.length;
      forward.disabled = !reading.forward.length;
      // Both appear with the first jump, so neither moves under the pointer afterwards.
      back.hidden = forward.hidden = back.disabled && forward.disabled;
    }
    function remember() {
      reading.back = [...reading.back.slice(-29),snapshot()];
      reading.forward = [];
      buttons();
    }
    function nodeTarget(i) {
      const [,id,page] = nodes[i];
      const step = paper.steps.find(s=>s.id===id);
      const ref = step.read?.find(([,n])=>n===page);
      const box = paper.guide.diagramRegions?.[i] || paper.guide.anchors?.[page+" "+ref?.[0]];
      return [page,box];
    }
    function selectNode(i,align=false) {
      if (!nodes[i]) i = 0;
      space.node = i;
      const [,id,page,,detail] = nodes[i];
      if (!find(".pw-map")) return;
      root.querySelectorAll("[data-node]").forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));
      find(".pw-detail").textContent = detail;
      const source = find("[data-evidence]");
      source.hidden = !page;
      source.textContent = "Source · p. "+page;
      source.onclick = ()=>viewer.show(...nodeTarget(i));
      if (align && page) viewer.align(...nodeTarget(i));
      find("[data-lesson]").onclick = ()=>jump(id);
      find("[data-branch]").onclick = ()=>ask({area:id,mode,label:nodes[i][0],quote:detail,diagramPage:page});
    }
    function restorePosition(pos,align=false) {
      const section = steps.find(el=>el.dataset.id===pos.step);
      if (section) section.open = true;
      else for (const el of steps) el.open = false;
      if (find("details.pr-summary")) find(".pr-summary").open = !!pos.summary;
      selectNode(pos.node,align && pos.node!==space.node);
      guide.scrollTop = pos.scroll || 0;
      cursor();
      buttons();
    }
    function travel(from,to) {
      if (!from.length) return;
      to.push(snapshot());
      restorePosition(from.pop(),true);
      save();
    }
    function jump(id) {
      // While a skim prediction is pending, its result and overview are still covered.
      const pending = find("article.pr-summary .paper-predict:not(.answered)");
      if (pending && (id==="@map" || id==="@summary")) {
        pending.scrollIntoView({block:"nearest"});
        pending.querySelector("button")?.focus();
        return;
      }
      const target = id==="@review" ? find(".pl-review") : id==="@map" ? find(".pw-map") : id==="@summary" ? find("details.pr-summary, article.pr-summary .pr-chart") : steps.find(s=>s.dataset.id===id);
      if (!target) {
        location.hash = "#/papers/"+paper.id+"/understand/"+encodeURIComponent(id);
        return;
      }
      remember();
      if (isRecall() && !target.matches(".paper-step")) find(".paper-step[open]").open = false;
      if (target.matches("details")) target.open = true;
      if (id==="@map") viewer.align(...nodeTarget(space.node));
      if (id==="@summary") viewer.align(paper.guide.page);
      guide.scrollTop += target.getBoundingClientRect().top-guide.getBoundingClientRect().top-nav.offsetHeight-8;
      cursor();
      save();
    }
    nav.querySelector("select").onchange = e=>{ if (e.target.value) jump(e.target.value); e.target.value=""; };
    find("[data-back]").onclick = ()=>travel(reading.back,reading.forward);
    find("[data-forward]").onclick = ()=>travel(reading.forward,reading.back);
    find("[data-companion]").onclick = ()=>panel.open ? panel.close() : ask(null,null,true);
    root.querySelectorAll("[data-node]").forEach((b,i)=>b.onclick=()=>{
      if (i!==space.node) remember();
      selectNode(i,true);
      // Keep the explanation in view after a tap, including in stacked mode.
      const detail = find(".pw-detail").getBoundingClientRect();
      const frame = guide.getBoundingClientRect();
      if (detail.bottom>frame.bottom) {
        guide.scrollTop+=Math.min(detail.bottom-frame.bottom+12,detail.top-frame.top-nav.offsetHeight);
      }
      cursor();
      save();
    });
    for (const chart of root.querySelectorAll(".pr-guide .pr-chart")) {
      const group = document.createElement("div");
      group.className = "pw-links pw-guide-link";
      group.innerHTML = '<button>Pin figure</button>';
      group.firstChild.onclick = ()=>ask({area:"overview",mode,figure:true,label:"Results",quote:paper.guide.result},null,false,true);
      chart.after(group);
    }
    for (const section of steps) {
      const step = paper.steps.find(s=>s.id===section.dataset.id);
      if (!step.recall) {
        section.querySelector("[data-discuss-step]").onclick = ()=>ask();
        section.querySelector("[data-keep-step]").onclick = ()=>ask({area:step.id,mode,label:step.title,
          section:true,quote:step.aid.slice(0,4000)},null,false,true);
      }
      section.addEventListener("toggle",()=>{
        if (!section.open || !root.isConnected) return;
        if (reading.step!==current()) {
          remember();
          cursor();
          save();
        }
        if (isRecall()) panel.close();
      },{signal});
    }
    // Batch scroll writes and flush the latest position on navigation or reload.
    let timer;
    function defer() {
      clearTimeout(timer);
      timer = setTimeout(save,200);
    }
    signal.addEventListener("abort",()=>clearTimeout(timer));
    guide.addEventListener("scroll",()=>{reading.scroll=guide.scrollTop;defer();},{signal});
    panel.addEventListener("scroll",()=>{
      const thread = space.discuss && space.threads.find(t=>t.id===space.active);
      if (thread && panel.open) {
        thread.channels[thread.role].scroll = panel.scrollTop;
        defer();
      }
    },{signal});
    find(".pr-summary").addEventListener("toggle",()=>{reading.summary=find(".pr-summary").open;defer();},{signal});
    function flush() {
      if (!root.isConnected) return;
      cursor();
      viewer.capture();
      save();
    }
    window.addEventListener("pagehide",flush,{signal});

    // The guide absorbs unused width. Store preferences for two- and three-pane layouts separately.
    const stacked = matchMedia("(max-width: 799px)");
    function resize() {
      const both = pdf.open && root.classList.contains("pw-chat");
      for (const side of ["pdf","chat"]) {
        const vertical = side==="pdf" && stacked.matches;
        const key = vertical ? "pdfHeight" : side+(both?"Three":"Two");
        const value = Math.min(both?33:63,Math.max(both?26:30,Number(space[key]) || (vertical?42:both?31:side==="pdf"?55:38)));
        root.style.setProperty("--pw-"+side,value+"%");
        const bar = find(".pw-"+side+"-grip");
        bar.setAttribute("aria-orientation",vertical?"horizontal":"vertical");
        bar.setAttribute("aria-valuenow",value);
        bar.setAttribute("aria-valuemin",both?26:30);
        bar.setAttribute("aria-valuemax",both?33:63);
      }
      find("[data-open-paper]").setAttribute("aria-pressed",String(pdf.open));
      find("[data-companion]").setAttribute("aria-pressed",String(panel.open));
    }
    for (const side of ["pdf","chat"]) {
      const bar = document.createElement("button");
      bar.className = "pw-grip pw-"+side+"-grip";
      bar.setAttribute("role","separator");
      const vertical = ()=>side==="pdf" && stacked.matches;
      bar.setAttribute("aria-label",side==="pdf"?"Resize PDF":"Resize companion");
      root.append(bar);
      const direction = side==="pdf"?1:-1;
      function adjust(value) {
        const both = pdf.open && root.classList.contains("pw-chat");
        space[vertical()?"pdfHeight":side+(both?"Three":"Two")] = value;
        resize();
      }
      bar.onpointerdown = e=>bar.setPointerCapture(e.pointerId);
      bar.onpointermove = e=>{
        if (!bar.hasPointerCapture(e.pointerId)) return;
        const rect = root.getBoundingClientRect();
        const ratio = vertical() ? (e.clientY-rect.top)/rect.height :
          (direction===1?e.clientX-rect.left:rect.right-e.clientX)/rect.width;
        adjust(Math.round(100*ratio));
      };
      bar.onlostpointercapture = ()=>save();
      bar.onkeydown = e=>{
        const [less,more] = vertical() ? ["ArrowUp","ArrowDown"] : ["ArrowLeft","ArrowRight"];
        if (![less,more,"Home"].includes(e.key)) return;
        e.preventDefault();
        adjust(e.key==="Home"?0:Number(bar.getAttribute("aria-valuenow"))+direction*(e.key===more?2:-2));
        save();
      };
    }
    stacked.addEventListener("change",resize,{signal});
    const observer = new MutationObserver(resize);
    observer.observe(root,{attributes:true,attributeFilter:["class"]});
    observer.observe(panel,{attributes:true,attributeFilter:["open"]});
    observer.observe(pdf,{attributes:true,attributeFilter:["open"]});
    signal.addEventListener("abort",()=>observer.disconnect());
    resize();
    if (reading===saved) restorePosition(snapshot());
    else { selectNode(space.node); cursor(); buttons(); }
    viewer.connect(space,save,defer,signal,reading===saved,isRecall(),()=>nodeTarget(space.node));
    if (reading===saved) guide.scrollTop=reading.scroll || 0;
    return {jump,flush};
  }
  return {bind,html,method,nav};
})();
