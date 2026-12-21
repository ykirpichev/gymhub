"use strict";

// A diagram is optional. Each node links an illustration to a guide step and
// a source page. Unknown papers use their own step titles and evidence.
const paperWorkspace = (() => {
  const diagrams = {
    "2205.14135v2": {
      title:"Where do the attention scores go?",
      nodes:[
        ["Load tiles","problem",2,"tiles","Move a block of queries, keys and values from GPU main memory into fast on-chip memory."],
        ["Merge rows","equation",5,"merge","Update the row maximum, total weight and output on chip. Rescale old weights when the maximum changes."],
        ["Recompute","backward",5,"reuse","Save outputs and row statistics. During backpropagation, rebuild each tile of probabilities when needed."],
        ["Check results","problem",6,"runtime","In Figure 2 the attention operation took 7.3 ms instead of 41.7 ms on one A100. This timing covers forward and backward attention."]
      ]
    },
    "2612.20507v1": {
      title:"When can a slot serve another token?",
      nodes:[
        ["Run a wave","problem",4,"wave","In this example, tokens A and B occupy two slots. Each runs one pass, even if they need different numbers of passes."],
        ["Commit exits","method",7,"exit","A exits after pass two. Commit its exit and update cache mappings before preparing the next wave. B still needs work."],
        ["Refill a slot","method",7,"refill","C starts while B continues. Reusing the slot saves idle time, but exit checks and scheduling still cost time."],
        ["Check results","results",11,"result","Compare both workloads. Early exit increased capacity on GSM8K and reduced it on ShareGPT in this comparison."]
      ]
    }
  };
  const drawings = {
    tiles:'<path d="M5 4h30v30H5zM15 4v30M25 4v30M5 14h30M5 24h30"/><path class="pw-fill" d="M5 14h30v10H5z"/><path d="M41 19h15m-5-5 5 5-5 5M62 14h28v10H62zM71 14v10m10-10v10"/>',
    merge:'<path d="M5 5h30v10H5zM5 24h30v10H5zM35 10h9l8 9-8 10h-9M52 19h8"/><path class="pw-fill" d="M60 14h30v10H60z"/>',
    reuse:'<path d="M5 13h27v12H5zM13 13v12m10-12v12M37 19h13m-5-5 5 5-5 5M63 12a12 12 0 1 1-1 14M62 5v9h9"/><circle class="pw-fill" cx="74" cy="19" r="4"/>',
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
      s.title,s.id,s.read?.[0]?.[1] || s.claims?.[0]?.[1],null,paper.guide.short[s.id]?.[1] || s.title
    ])};
  }
  const method = paper => paper.steps.find(s=>s.id==="method" || s.lab) || paper.steps.filter(s=>!s.recall)[1];
  function html(paper) {
    const {nodes,title} = diagram(paper);
    return `<section class="pw-map panel">
      <div class="paper-tag">GymHub · ${nodes[0][3] ? "Illustration" : "Reading map"}</div>
      <h3>${esc(title)}</h3>
      <div class="pw-nodes">${nodes.map(([label,,,drawing],i)=>
        `<button data-node="${i}">${icon(drawing)}<span>${esc(label)}</span></button>`).join("")}</div>
      <p class="pw-detail" aria-live="polite"></p>
      <div class="pw-links"><button data-branch>Deep dive</button><button data-lesson>Read section</button><button data-evidence></button></div>
    </section>`;
  }

  function nav(paper) {
    return `<nav class="pw-nav" aria-label="Explore paper"><button data-back aria-label="Back in guide">←</button><button data-forward aria-label="Forward in guide">→</button>
      <select aria-label="Jump to section"><option value="">Jump to…</option><option value="@map">Overview</option>
      <option value="@summary">Results &amp; limitations</option>
      ${paper.steps.map(s=>`<option value="${esc(s.id)}">${esc(s.title)}</option>`).join("")}</select>
      <button data-open-paper title="Toggle original paper">PDF</button><button data-companion title="Reading companion">Discuss</button></nav>`;
  }

  function bind(root,paper,viewer,space,save,signal,ask,restore) {
    const find = s=>root.querySelector(s);
    const guide = find(".pr-guide"), panel = find(".ps-dialog"), pdf = find(".pr-pdf");
    const steps = [...root.querySelectorAll(".paper-step")];
    const {nodes} = diagram(paper);
    const mode = paper.legacy ? "quick" : paper.mode;
    const wide = matchMedia("(min-width: 1000px)");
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
      space.pdf.open=false;
      save();
    },{signal});
    function cursor() {
      reading.step = current();
      reading.scroll = guide.scrollTop;
      reading.summary = find(".pr-summary").open;
    }
    function snapshot() {
      return {step:reading.step,scroll:reading.scroll,summary:reading.summary,node:space.node};
    }
    function buttons() {
      find("[data-back]").disabled = !reading.back.length;
      find("[data-forward]").disabled = !reading.forward.length;
    }
    function remember() {
      reading.back = [...reading.back.slice(-29),snapshot()];
      reading.forward = [];
      buttons();
    }
    function selectNode(i) {
      if (!nodes[i]) i = 0;
      space.node = i;
      const [,id,page,,detail] = nodes[i];
      root.querySelectorAll("[data-node]").forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));
      find(".pw-detail").textContent = detail;
      const source = find("[data-evidence]");
      source.hidden = !page;
      source.textContent = "Source · p. "+page;
      source.onclick = ()=>viewer.show(page);
      find("[data-lesson]").onclick = ()=>jump(id);
      find("[data-branch]").onclick = ()=>ask({area:id,mode,label:nodes[i][0],quote:detail,diagramPage:page});
    }
    function restorePosition(pos) {
      const section = steps.find(el=>el.dataset.id===pos.step);
      if (section) section.open = true;
      else for (const el of steps) el.open = false;
      if (find("details.pr-summary")) find(".pr-summary").open = !!pos.summary;
      selectNode(pos.node);
      guide.scrollTop = pos.scroll || 0;
      cursor();
      buttons();
    }
    function travel(from,to) {
      if (!from.length) return;
      to.push(snapshot());
      restorePosition(from.pop());
      save();
    }
    function jump(id) {
      const target = id==="@map" ? find(".pw-map") : id==="@summary" ? find(".pr-summary") : steps.find(s=>s.dataset.id===id);
      if (!target) {
        location.hash = "#/papers/"+paper.id+"/understand/"+encodeURIComponent(id);
        return;
      }
      remember();
      if (isRecall() && !target.matches(".paper-step")) find(".paper-step[open]").open = false;
      if (target.matches("details")) target.open = true;
      guide.scrollTop += target.getBoundingClientRect().top-guide.getBoundingClientRect().top-nav.offsetHeight-8;
      cursor();
      save();
    }
    nav.querySelector("select").onchange = e=>{ if (e.target.value) jump(e.target.value); e.target.value=""; };
    find("[data-back]").onclick = ()=>travel(reading.back,reading.forward);
    find("[data-forward]").onclick = ()=>travel(reading.forward,reading.back);
    find("[data-companion]").onclick = ()=>panel.open ? panel.close() : ask(null,null,true);
    root.querySelectorAll("[data-node]").forEach((b,i)=>b.onclick=()=>{
      if (i===space.node) return;
      remember();
      selectNode(i);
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
      if (pdf.open && find(".pr-sheet canvas")) {
        space.pdf.x = find(".pr-pages").scrollLeft;
        space.pdf.y = find(".pr-pages").scrollTop;
      }
      save();
    }
    window.addEventListener("pagehide",flush,{signal});

    // The guide absorbs unused width. Store preferences for two- and three-pane layouts separately.
    function resize() {
      const both = pdf.open && root.classList.contains("pw-chat");
      for (const side of ["pdf","chat"]) {
        const key = side+(both?"Three":"Two");
        const value = Math.min(both?33:63,Math.max(both?26:30,Number(space[key]) || (both?30:43)));
        root.style.setProperty("--pw-"+side,value+"%");
        const bar = find(".pw-"+side+"-grip");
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
      bar.setAttribute("aria-orientation","vertical");
      bar.setAttribute("aria-label",side==="pdf"?"Resize PDF":"Resize companion");
      root.append(bar);
      const direction = side==="pdf"?1:-1;
      function adjust(value) {
        const both = pdf.open && root.classList.contains("pw-chat");
        space[side+(both?"Three":"Two")] = value;
        resize();
      }
      bar.onpointerdown = e=>bar.setPointerCapture(e.pointerId);
      bar.onpointermove = e=>{
        if (!bar.hasPointerCapture(e.pointerId)) return;
        const rect = root.getBoundingClientRect();
        adjust(Math.round(100*(direction===1?e.clientX-rect.left:rect.right-e.clientX)/rect.width));
      };
      bar.onlostpointercapture = ()=>save();
      bar.onkeydown = e=>{
        if (!["ArrowLeft","ArrowRight","Home"].includes(e.key)) return;
        e.preventDefault();
        adjust(e.key==="Home"?0:Number(bar.getAttribute("aria-valuenow"))+direction*(e.key==="ArrowRight"?2:-2));
        save();
      };
    }
    const observer = new MutationObserver(resize);
    observer.observe(root,{attributes:true,attributeFilter:["class"]});
    observer.observe(panel,{attributes:true,attributeFilter:["open"]});
    observer.observe(pdf,{attributes:true,attributeFilter:["open"]});
    signal.addEventListener("abort",()=>observer.disconnect());
    resize();
    if (reading===saved) restorePosition(snapshot());
    else { selectNode(space.node); cursor(); buttons(); }
    viewer.connect(space,save,defer,signal,wide.matches && !isRecall());
    return {jump,flush};
  }
  return {bind,html,method,nav};
})();
