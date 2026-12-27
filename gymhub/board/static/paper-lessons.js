"use strict";

// Reviewed teaching examples. Match both the path and PDF version so an imported
// paper with a similar name cannot inherit a different paper's lesson.
const paperLessons = (() => {
  const lessons = {
    biseek:{
      version:"2612.20721v1",
      why:"Why does the question need to reach the video?",
      question:"Which person should the camera follow?",
      scene:"Watch a package change hands. First find the giver. Now find the receiver. Same recording, different person. At what point should the question change how the model interprets the video?",
      snag:"A model can watch the clip, read the question and write an answer. But with causal attention, information only flows forward, so the earlier video positions never see the question. It is hard to read a box directly from them.",
      insight:"Let each video position read the question as well as the rest of the recorded clip. It can now represent the person you asked for while keeping its original time and location.",
      terms:{problem:["attention","causal","patch"],method:["logit","patch","attention"],results:["IoU","patch"],new:["causal","attention","patch"]},
    },
    loopserve:{
      version:"2612.20507v1",
      why:"What happens to the cache after a token exits?",
      question:"When can LoopServe reuse a token’s GPU slot?",
      scene:"Two tokens, A and B, are using the GPU. Each occupies one slot for as many passes through the model as it needs. A third token, C, is waiting.",
      snag:"If A finishes first, waiting for B leaves a slot idle. Hand it to C too early and later tokens could read C’s data in place of A’s.",
      insight:"LoopServe records each exit and updates the KV cache before it refills the slot. That bookkeeping costs time, even when nobody exits early.",
      terms:{problem:["token","wave","KV cache"],method:["KV cache","alias","attention"],results:["capacity","wave"],new:["alias","KV cache"]},
    }
  };
  // Keep one source of truth for the measured result, its limits and the
  // numerical example. The loader supplies a pinned guide only for known PDFs.
  for (const [id,story] of Object.entries(paperStories)) {
    const [primary,secondary,metric]=story.terms;
    lessons[id]={...story,method:"method",
      terms:{problem:[primary,secondary],method:[primary,secondary,metric],
        results:[metric,"baseline"].filter((t,i,a)=>a.indexOf(t)===i),new:[secondary,metric]}};
  }
  // The published OpenSauce path predates the bundled slug. Preserve its
  // links and notebook key, with the same PDF version check as the bundle.
  lessons["opensauce-robot-skills-via-coding-agents"]=lessons["opensauce-robot-skills-not-weights"];
  const get = paper => {
    if (paper.flash) return null;
    const lesson = Object.hasOwn(lessons,paper.id) && lessons[paper.id];
    const g = paper.guide;
    if (!lesson || lesson.version!==g?.version) return null;
    if (!g.experiment || g.experiment.planning ||
        !["problem","method","results","new","recall"].every(id=>paper.steps.some(s=>s.id===id))) return null;
    return lesson;
  };

  // Only include terms chosen for the current guide.
  const glossary = {
    expert:"A part of the network that handles only some of the tokens.",
    gate:"A switch that decides when a signal or action can pass.",
    latitude:"How far above or below the equator a point lies.",
    "error rate":"The share of cases a system gets wrong.",
    budget:"How much you have left to spend.",
    agent:"A system that observes a situation, chooses an action and checks what happened.",
    "success rate":"How often the goal was reached.",
    depth:"How far away something is along the camera’s viewing axis.",
    projection:"Where a point in space lands on a flat picture.",
    noise:"Random variation mixed into a clean signal.",
    trajectory:"The path followed over time.",
    "context window":"The material a model can see in one request.",
    advantage:"How much better or worse an outcome was than expected.",
    baseline:"The alternative used as a point of comparison.",
    loss:"A penalty for an incorrect prediction.",
    "relative gain":"How large an improvement is compared with the starting value.",
    mask:"A rule for which positions can participate.",
    cache:"A place to keep work you expect to reuse.",
    latency:"How long you wait for one result.",
    throughput:"How much work finishes in a given time.",
    timeout:"The longest a command may keep running.",
    weight:"How much influence one contribution gets.",
    "held-out data":"Examples set aside to test a method.",
    reference:"An example or measurement to compare against.",
    state:"The information describing the situation now.",
    benchmark:"A shared set of tasks and scoring rules.",
    normalization:"Putting measurements on a common scale.",
    return:"The total reward earned along a path.",
    teacher:"A model whose predictions help train another model.",
    pipeline:"A series of steps that turns raw inputs into usable examples.",
    prefetch:"Bring the next item over before you need it.",
    interface:"The commands available to a controller.",
    demonstration:"A worked example available during a later attempt.",
    probability:"A number from zero to one describing how likely an event is.",
    hinge:"A joint that lets a part turn around a fixed axis.",
    rotation:"A turn around a center or axis.",
    precision:"How much of what you selected was relevant.",
    "mean absolute error":"How far off predictions are on average.",

    attention:"A question gives more weight to the pieces that matter for its answer.",
    tile:"A chunk small enough to work on at once.",
    HBM:"The GPU’s big store of data. Fetching from it takes time.",
    softmax:"Turn scores into shares of one vote. Larger scores get a larger share.",
    mass:"How many votes the average represents, measured on a particular scale.",
    causal:"Each position can look back, never ahead.",
    patch:"A small rectangle of one image, like the part containing a hand.",
    logit:"A raw score. Higher means more support.",
    IoU:"How much two shapes overlap compared with everything they cover.",
    token:"One piece of text the model processes, sometimes just part of a word.",
    wave:"One round of work across all the slots.",
    "KV cache":"A record of earlier tokens that the model needs later.",
    alias:"Two labels can point to the same saved item.",
    capacity:"How many requests arrive each second before the service gets too slow."
  };

  function scene(id) {
    if (id==="biseek") return `
      <div class="pl-options"><label>Find the <select data-person><option>giver</option><option>receiver</option></select></label>
        <label>Attention <select data-mask><option value="both">BiSeek</option><option value="past">Video-first causal</option></select></label></div>
      <svg viewBox="0 0 320 110" aria-hidden="true">
        ${[0,1].map(i=>`<g transform="translate(${i*164} 0)">
          <rect x="1" y="2" width="154" height="105" rx="10" fill="var(--panel)"/>
          ${[0,1].map(j=>`<g data-actor="${j}" transform="translate(${j?116:40} 42)">
            <rect x="-25" y="-30" width="50" height="70" rx="8" fill="none" stroke-width="2"/>
            <circle r="9" cy="-12" fill="currentColor"/>
            <path d="M0 0v18m-10 15 10-15 10 15M0 2l${j?-1:1}8 6" stroke="currentColor" fill="none" stroke-width="5" stroke-linecap="round"/>
          </g>`).join("")}
          <rect x="${i?84:53}" y="40" width="19" height="17" rx="2" fill="#df9133"/>
          <text x="78" y="99">Unit ${i+1}</text></g>`).join("")}
      </svg><div class="pl-flow" data-flow></div>`;
  }

  function updateScene(box) {
    const find = s=>box.querySelector(s);
    const say = text=>find("output").textContent=text;
    if (find("[data-mask]")) {
      const both = find("[data-mask]").value==="both", who = find("[data-person]").value;
      const actor = who==="giver" ? "0" : "1";
      box.querySelectorAll("[data-actor]").forEach(el=>el.classList.toggle("pl-target",both && el.dataset.actor===actor));
      find("[data-flow]").textContent = both ? "Video positions ↔ Find the "+who : "Video positions → Find the "+who;
      say(both ? "Both units can use the instruction. The "+who+" is on the "+(actor==="0"?"left":"right")+". The outlines illustrate the requested target." :
        "The question can read the clip, but the clip’s earlier positions cannot read “"+who+"”. Switch people and those positions stay the same.");
    }
  }

  // Shared by the reviewed guides. Do not replace text inside math or controls.
  function inlineHelp(root,{space,persist,signal,ask,viewer,available,ratings=space.ratings},pattern,identify,describe) {
    const find=s=>root.querySelector(s);
    const panel=document.createElement("aside");
    panel.className="fa-help";
    panel.tabIndex=-1;
    let trigger,anchor;
    function place() {
      if (!anchor) return;
      const {width,height}=space.explanationSize || {};
      panel.style.width=width ? width+"px" : "";
      panel.style.height=height ? height+"px" : "";
      const left=Math.max(8,Math.min(anchor.left,innerWidth-panel.offsetWidth-8));
      const top=Math.max(8,Math.min(anchor.top,innerHeight-panel.offsetHeight-8));
      panel.style.left=left+"px";
      panel.style.top=top+"px";
      return {left,top};
    }
    window.addEventListener("resize",place,{signal});
    function floating(rect) {
      panel.classList.add("fa-floating");
      const grip=document.createElement("button");
      grip.className="fa-resize";
      grip.setAttribute("aria-label","Resize explanation");
      panel.append(grip);
      find(".pr-pdf").append(panel);
      function nearPassage() {
        anchor={left:rect.left,top:rect.bottom+6};
        place();
        if (anchor.top+panel.offsetHeight>innerHeight-8 && rect.top>panel.offsetHeight+14) {
          anchor.top=rect.top-panel.offsetHeight-6;
          place();
        }
      }
      // A taller explanation or smaller window may need a temporary adjustment.
      // Only deliberate moves change the preferred position.
      const saved=space.explanationPosition;
      if (Number.isFinite(saved?.left) && Number.isFinite(saved?.top)) {
        anchor=saved;
        place();
      } else nearPassage();
      paperWorkspace.dragHandle(panel.querySelector(".fa-move"),{
        action:"move",
        start() {
          const {left,top}=panel.getBoundingClientRect();
          return (dx,dy)=>{
            anchor={left:left+dx,top:top+dy};
            space.explanationPosition=place();
            anchor=space.explanationPosition;
          };
        },
        reset() {
          delete space.explanationPosition;
          nearPassage();
        },
        save:persist
      });
      paperWorkspace.dragHandle(grip,{
        start() {
          const {width:w,height:h,left,top}=panel.getBoundingClientRect();
          anchor={left,top};
          return (dx,dy)=>{
            space.explanationSize={
              width:Math.min(innerWidth-16,Math.max(220,Math.round(w+dx))),
              height:Math.min(innerHeight-16,Math.max(110,Math.round(h+dy)))
            };
            place();
          };
        },
        reset() {
          delete space.explanationSize;
          place();
        },
        save:persist
      });
    }
    function hide() {
      trigger?.setAttribute("aria-expanded","false");
      anchor=null;
      panel.remove();
    }
    function explain(el,note,key) {
      const same=trigger===el && panel.isConnected;
      hide();
      if (same && key) return;
      trigger=key ? el : null;
      trigger?.setAttribute("aria-expanded","true");
      const id=el.closest(".paper-step")?.dataset.id || find(".paper-step[open]")?.dataset.id || "problem";
      const term=key || identify(note.quote);
      const quote=note?.quote || el.textContent;
      const match=describe(term,id,note?.page,quote);
      // A PDF page can contain several unrelated claims. Label supporting
      // material as context instead of attributing a page-wide hint to the quote.
      const related=match ? [] : [...new Set([...quote.matchAll(pattern)].map(m=>identify(m[0])).filter(Boolean))].slice(0,2);
      const [label,page,meaning]=match || (related.length ?
        ["Terms in this passage",null,related.map(t=>{const [name,,text]=describe(t,id);return name+" — "+text;}).join("\n\n")] :
        ["Selected passage",null,available ? "Ask the tutor to unpack the wording or work through a specific step." :
          "This excerpt isn’t covered by the guide. Open Discuss for the paper’s worked example and evidence."]);
      const closeButton='<button class="fa-close" aria-label="Close explanation">×</button>';
      const body=`<p>${esc(meaning)}</p>
        ${!page?"":`<button data-original>See p. ${page}</button>`}
        ${available?'<button data-followup>Ask about this passage</button>':""}`;
      panel.innerHTML=note?.page ?
        `<div class="fa-heading"><button class="fa-move" aria-label="Move explanation" aria-describedby="fa-explanation-title"><b id="fa-explanation-title">${esc(label)}</b></button>${closeButton}</div>
         <div class="fa-content">${body}</div>` :
        `${closeButton}<b>${esc(label)}</b>${body}`;
      const close=()=>{hide();trigger?.focus({preventScroll:true});};
      panel.querySelector(".fa-close").onclick=close;
      panel.onkeydown=e=>{if(e.key==="Escape") close();};
      panel.querySelector("[data-original]")?.addEventListener("click",()=>{hide();viewer.show(page);});
      panel.querySelector("[data-followup]")?.addEventListener("click",()=>{
        hide();
        ask({area:id,quote,label,...note,source:page || undefined,local:page ? meaning : undefined,topic:0,
          prompt:term ? "What does “"+quote+"” mean in this step? Show how it is used in a small example." :
            note?.page ? "Explain the selected passage in plain language. How does it relate to this section?" :
            "Explain the selected passage in plain language. Walk through the missing reasoning and connect it to the current question."},0);
      });
      if (note?.page) {
        floating(window.getSelection().getRangeAt(0).getBoundingClientRect());
      } else {
        panel.classList.remove("fa-floating");
        panel.style.cssText="";
        (el.closest(".paper-aid > p,.pr-chart,.pr-derive p,.fa-calc,.ps-experiment > p,.fa-merge > p") || el).after(panel);
        panel.scrollIntoView({block:"nearest"});
      }
      panel.focus({preventScroll:true});
    }
    find(".pr-pdf").addEventListener("close",()=>{if(panel.classList.contains("fa-floating")) hide();});
    // Only split plain text we own. Keep its characters and offsets intact.
    const seen=new Set();
    for (const el of root.querySelectorAll(".paper-aid > p,.ps-experiment > p:first-child,.fa-merge > p:not([data-scale],[data-scores]),.pr-derive p")) {
      const matches=[...el.textContent.matchAll(pattern)];
      const node=el.firstChild;
      if (!node || node.nodeType!==Node.TEXT_NODE || el.childNodes.length>1) continue;
      // Annotate only the first occurrence in the guide.
      const selected=[];
      for (const match of matches) {
        const key=identify(match[0]);
        if (!key || seen.has(key) || ratings?.[key]?.known) continue;
        seen.add(key);
        selected.push(match);
      }
      for (const match of selected.reverse()) {
        const word=node.splitText(match.index);
        word.splitText(match[0].length);
        const button=document.createElement("button");
        button.className="pl-inline";
        button.textContent=word.data;
        button.setAttribute("aria-label","Explain "+word.data);
        button.setAttribute("aria-expanded","false");
        button.onclick=()=>{if(window.getSelection()?.isCollapsed) explain(button,null,identify(match[0]));};
        word.replaceWith(button);
      }
    }
    for (const el of root.querySelectorAll(".paper-step")) el.addEventListener("toggle",()=>{if(!el.open) hide();});
    return {explain,hide};
  }

  function prepare(source,guide,story) {
    const loop=source.id==="loopserve", handoff=source.id==="biseek";
    const lab=guide.experiment;
    const original=id=>source.steps.find(s=>s.id===id);
    // Keep source IDs stable for notes, progress and old section links.
    const steps=[
      {id:"problem",title:story.question,aid:[story.scene,story.snag,story.insight].join("\n\n")},
      {id:"method",title:lab.title,aid:lab.concept,check:{kind:"number",prompt:"",tolerance:0.0001}},
      {id:"new",title:story.why,aid:loop ?
        "A’s slot can be reused while its keys and values remain available. Under the alias policy, a later request for a skipped pass points to A’s last saved entry. C writes to its own entries.\n\nSome models overwrite state instead. The server needs to know which policy the model uses." :
        handoff ? "A decoder can read the question when it writes an answer. But the earlier positions in a video-first causal model still describe the same people regardless of whom you asked about.\n\nBiSeek lets each position read both the question and the clip before it predicts a time or a box. That requires access to the full recording." :
        story.remove+"\n\n"+guide.idea},
      {id:"results",title:"What did the authors measure?",aid:guide.result},
      {id:"recall",title:"When might the result change?",aid:guide.limit+"\n\n"+guide.takeaway,
        check:{...original("recall").check,recall:true}}
    ].map(step=>{
      const old=original(step.id);
      const read=[...(old.read || [])];
      if (step.id==="new" && loop) read.unshift(["Cache mapping",9]);
      if (step.id==="method") read.sort((a,b)=>Number(b[1]===lab.page)-Number(a[1]===lab.page));
      if (step.id==="results") {
        if (!read.some(([,page])=>page===guide.page)) read.push(["Reported comparison",guide.page]);
        read.sort((a,b)=>Number(b[1]===guide.page)-Number(a[1]===guide.page));
      }
      if (step.id==="recall") read.push(loop ? ["Experimental setup",10] : ["Check the comparison",guide.page]);
      return {...step,minutes:3,read,claims:old.claims,
        expanded:["method","new","results"].includes(step.id) ? old.aid : ""};
    });
    return {steps,story};
  }

  function body(paper,step) {
    if (step.id==="problem" && paper.id==="biseek")
      return `<figure class="pl-scene">${scene(paper.id)}<output aria-live="polite"></output></figure>`;
    if (step.id==="results") return paperReader.figure(paper);
    if (step.id!=="method") return "";
    const lab=paper.guide.experiment;
    return `<div class="ps-lab"><div class="ps-experiment">
      <div class="ps-params">${lab.inputs.map(([key,label,options,initial])=>paperLabs.choice(label,key,options,initial)).join("")}
        <button type="button" data-reset>Reset</button></div>
      ${paper.story.picture ? '<div class="pi-picture"></div><output aria-live="polite"></output>' : ""}
      <div class="ps-model"></div><p class="ps-caption" role="status"></p>
      ${paper.id==="loopserve" ? "" : `<div class="fa-controls">
        <button data-prev aria-label="Previous calculation">← Back</button>
        <span data-count></span><button data-advance>Next calculation →</button></div>`}
      <small>${paper.id==="loopserve" ? "This example omits exit checks, host delays and final layers." : "Illustrative example. The paper’s measurements follow separately."}</small>
    </div></div>`;
  }

  function bind(root,paper,context) {
    const {story,steps,guide}=paper;
    const terms=[...new Set(Object.values(story.terms).flat())].filter(t=>Object.hasOwn(glossary,t));
    const names=new Map();
    for (const term of terms) {
      const key=term.toLowerCase();
      names.set(key,term);
      names.set(key+(key.endsWith("ch")?"es":"s"),term);
    }
    const identify=q=>names.get(q.trim().toLowerCase());
    const pattern=new RegExp("\\b(?:"+[...names.keys()].sort((a,b)=>b.length-a.length).join("|")+")\\b","gi");
    // Honor terms already marked familiar by this reader in an older guide.
    const ratings={};
    for (const [id,version] of [["flash-attention","2205.14135v2"],
      ...Object.entries(lessons).filter(([,lesson])=>Object.values(lesson.terms).flat().some(t=>terms.includes(t)))
        .map(([id,lesson])=>[id,lesson.version])]) {
      const saved=context.read(id).workspace;
      if (saved?.version!==version) continue;
      for (const term of terms) {
        const rating=saved.ratings?.[term];
        if (rating && (!ratings[term] || rating.time>ratings[term].time)) ratings[term]=rating;
      }
    }
    const help=inlineHelp(root,{...context,ratings},pattern,identify,(term,id,page,quote)=>{
      const step=steps.find(s=>s.id===id);
      if (term) {
        const section=steps.find(s=>s.aid.toLowerCase().includes(term.toLowerCase())) || step;
        return [term,section.read[0]?.[1],glossary[term]];
      }
      if (!step) return;
      if (page) {
        const normalize=s=>s.toLowerCase().replace(/\s+/g," ").trim();
        const selected=normalize(quote);
        const claim=steps.flatMap(s=>s.claims || []).find(([,n,excerpt])=>n===page && excerpt && selected.length>=12 &&
          (normalize(excerpt).includes(selected) || selected.includes(normalize(excerpt))));
        if (claim) return ["What the authors claim",page,claim[0]];
        return;
      }
      if (id==="method") {
        const inputs=[...root.querySelectorAll(".ps-lab [data-param]")].map(el=>Number(el.value));
        const worked=paperLabs.workedExample(guide.experiment,inputs.length ? inputs : undefined);
        return ["With your current inputs",guide.experiment.page,worked.example+"\n"+guide.experiment.steps.split("|").at(-1)];
      }
      const cue={problem:story.insight.includes(quote) ? story.snag : story.insight, new:story.snag,results:guide.limit,recall:guide.takeaway};
      return ["Related idea · "+step.title,step.read[0]?.[1],cue[id]];
    });
    const sceneBox=root.querySelector(".pl-scene");
    if (sceneBox) {
      sceneBox.onchange=()=>updateScene(sceneBox);
      updateScene(sceneBox);
    }
    paperLabs.bindExample(root,paper,context);
    return help;
  }
  const reviewed=card=>Object.hasOwn(lessons,card.id) && lessons[card.id].version.split("v")[0]===card.arxiv;
  return {get,prepare,body,bind,inlineHelp,reviewed};
})();
