"use strict";

const studyUpdates = (function studyUpdates(){
  // Local review queue only. The release manifest controls publication, never a remote feed.
  const lesson={
    id:"fa4",version:1,topic:"attention",goals:["engineering","gpu"],
    platforms:["hopper","blackwell","study"],published:"2026-03-05",reviewed:"2026-12-13",
    source:"https://pytorch.org/blog/flexattention-flashattention-4-fast-and-flexible/",
    status:"verified",minutes:3,
    questions:[
      ["A short-sequence demo is faster. What do you predict for long requests?",
        ["The same gain on every GPU","The gain can change with sequence length and hardware"],1],
      ["Which property should survive the backend change?",
        ["Equivalent masked outputs within the agreed precision tolerance","Identical kernel timings"],0],
      ["How would you check the claim?",
        ["Compare the fastest published results","Change precision and backend together","Check outputs, then time both backends on the same GPU with the same masks, precision and representative lengths"],2]
    ]
  };
  const queue=[lesson];
  const release={fa4:1}; // Remove this entry to withdraw the lesson without erasing outcomes.
  function rank(settings,candidates=queue,now=Date.now(),live=release) {
    const eligible=new Map();
    const withdrawn=new Set(candidates.filter(c=>c.status==="retracted").map(c=>c.source));
    for (const c of candidates) {
      const age=now-Date.parse(c.reviewed);
      if (c.status!=="verified" || withdrawn.has(c.source) || !(age>=0 && age<30*86400000) ||
          !(Date.parse(c.published)<=Date.parse(c.reviewed)) || live[c.id]!==c.version ||
          c.topic!==settings.topic || !c.platforms.includes(settings.platform)) continue;
      const priority=c.goals.indexOf(settings.goal);
      if (priority<0) continue;
      const old=eligible.get(c.source);
      if (!old || priority<old.priority) eligible.set(c.source,{priority,c});
    }
    return [...eligible.values()].sort((a,b)=>a.priority-b.priority || b.c.published.localeCompare(a.c.published)).map(x=>x.c);
  }
  function offer(root,x,rows,refresh){
    const [item]=rank(x);
    if (!item) return;
    const key=item.id+"-"+item.version;
    const results=Array.isArray(x.maintenance)?x.maintenance:[];
    const outcome=results.find(r=>r?.id===key);
    const i=rows.findIndex(r=>r.slot==="Practice" && !r.done && !r.pinned && r.minutes>=item.minutes);
    if (outcome || i<0) return;
    const host=document.createElement("div");
    root.querySelector(".daily-foot").before(host);
    host.innerHTML=`<p>Optional · ${item.minutes} min · FlexAttention has another backend. Check whether it helps your ${x.goal==="gpu"?"GPU workload":"model’s attention layers"}.</p>
      <button data-swap>Swap ${esc(rows[i].title)} for this update</button> <button data-hide>Dismiss update</button>`;
    host.querySelector("[data-hide]").onclick=()=>refresh({id:key,dismissed:true});
    host.querySelector("[data-swap]").onclick=()=>{
      // Keep the reserved minutes in the total. Restore the original agenda on cancellation.
      const slot=root.querySelectorAll("li")[i];
      slot.onclick=null;
      slot.innerHTML=`<div><span>Update · ${item.minutes} min of ${rows[i].minutes} reserved</span>
        <p>Compare your current FlexAttention backend with FlashAttention-4 on Hopper or Blackwell. Assume a PyTorch build supporting both. This is a reasoning exercise.</p>
        <form>${item.questions.map(([question,options],j)=>`<fieldset><legend>${question}</legend>${options.map((o,k)=>`<label><input required type="radio" name="u${j}" value="${k}"> ${o}</label>`).join("")}</fieldset>`).join("")}
        <button>Check prediction</button> <button type="button">Restore practice</button></form></div>`;
      host.remove();
      slot.querySelector("button[type=button]").onclick=()=>refresh();
      const form=slot.querySelector("form");
      form.onsubmit=e=>{
        e.preventDefault();
        if (rank(x)[0]!==item) return refresh();
        const answers=new FormData(form);
        const bits=item.questions.map((q,j)=>answers.get("u"+j)===String(q[2]));
        refresh({id:key,bits},rows[i].href);
      };
      form.querySelector("input").focus();
    };
  }
  function history(x){
    const records=Array.isArray(x.maintenance)?x.maintenance:[];
    return records.filter(r=>r && /^fa4-\d+$/.test(r.id) && Array.isArray(r.bits) && r.bits.length===3)
      .map(r=>`<p>Update · ${esc(r.id)} · ${r.bits.filter(Boolean).length}/3 correct. Separate from core review.</p>`+
        (rank(x)[0]===lesson && r.id==="fa4-"+lesson.version ?
          `<p>Preserve mask semantics, check numerical agreement and benchmark both implementations on representative requests. The result can vary across devices and shapes.
          <a href="${lesson.source}" target="_blank" rel="noopener noreferrer">PyTorch announcement</a> · ${lesson.published} · Verified ${lesson.reviewed}</p>`:"")).join("");
  }
  return {rank,offer,history,queue};
})();

// Suggestions are local and never launch compute. A day is a local calendar day.
// Only catalog IDs, preference fields and outcomes are persisted.
const dailyPractice = (() => {
  const paths = {
    interview: ["ML interview", ["broadcast","autograd","einsum"], ["torch-grad","ml-threshold","algo-bound"]],
    engineering: ["AI engineering", ["attention","batching","broadcast"], ["leak","cache","stream"]],
    gpu: ["GPU programming", ["strides","indexing","shapes"], ["gpu-layout","gpu","cache"]],
    competition: ["USAAIO", ["shapes","broadcast","indexing"], ["ml-threshold","algo-bound","leak"]],
    lead: ["Leading agents", ["attention","batching","autograd"], ["double-charge","stream","cache"]]
  };
  const questions = {
    broadcast:["What shape results from adding arrays shaped (3, 1) and (1, 4)?",["(3, 4)","(4, 3)","Shape error"],0,"Each singleton axis expands to its matching dimension."],
    autograd:["What happens when PyTorch runs backward twice on separate losses for the same leaf without clearing gradients?",["The second replaces the first","The gradients add","The first is ignored"],1,"Backward accumulates into the leaf’s gradient."],
    attention:["Q is (5, 8) and K is (7, 8). What is the shape of Q @ K.T?",["(8, 8)","(7, 5)","(5, 7)"],2,"Each of five queries gets seven scores."],
    batching:["Four workers each process eight examples per step. Two steps per update. Effective batch?",["32","64","16"],1,"Multiply workers by examples per worker and steps per update."],
    strides:["In a contiguous row-major matrix, which pattern reads neighboring elements?",["Adjacent columns of a row","Adjacent rows of a column"],0,"The final axis has unit stride."],
    indexing:["Which zero-based index selects the last element in a vector of length 32?",["32","1","31"],2,"Indices range from 0 through 31."],
    shapes:["A tensor has shape (2, 3, 4). How many elements does it hold?",["9","24","12"],1,"Multiply all three dimensions."],
    review:["An agent claims a cache fix passes. What best checks the claim?",["Repeat the happy path","Test identical prompts for two different tenants"],1,"A counterexample can expose an unsafe reuse rule."],
    delegation:["Two agents propose changes to one shared interface. What should you establish first?",["A shared contract and integration test","Which patch is shorter"],0,"Agree on observable behavior before merging either change."]
  };
  const key = () => state.guest ? "gymhub:guest:v1:today" : state.me?.user?.uid ? "gymhub:today:v1:"+state.me.user.uid : null;
  const today = () => dayKey(new Date());
  const session = new Map();
  function read() {
    const k = key();
    if (!k) return null;
    try {
      const x = session.get(k) || JSON.parse(localStorage.getItem(k));
      if (!x || x.v !== 1 || !Object.hasOwn(paths,x.goal) || typeof x.deadline!=="string" || typeof x.browser!=="boolean" || !Number.isInteger(x.minutes) || x.minutes < 5 || x.minutes > 120) return null;
      if (x.day !== today()) return {...x,day:today(),skip:[],swap:{},done:[]};
      if (x.pins && (!Array.isArray(x.pins) || !x.pins.every(v=>typeof v==="string"))) return null;
      if (![x.done,x.skip].every(a=>Array.isArray(a) && a.every(v=>typeof v==="string")) || !x.swap || typeof x.swap!=="object") return null;
      return x;
    } catch { return null; }
  }
  function save(x) {
    const k = key();
    if (!k) return;
    try { localStorage.setItem(k,JSON.stringify(x)); session.delete(k); }
    catch { session.set(k,x); }
  }
  function clear() {
    session.delete(key());
    try { localStorage.removeItem(key()); } catch {}
  }
  function choices(x, focus, history, reviews=[]) {
    const [,skills,rounds] = paths[x.goal];
    const gaps=skills.flatMap(topic=>studySkills.topics[topic][1]).filter(topic=>{
      const last=history.filter(m=>m.topic===topic).at(-1);
      return last?.ok===false;
    });
    const topics = [...new Set([...gaps,...skills])].map(topic => {
      const marks = history.filter(m=>m.topic===topic);
      return {topic,last:marks.at(-1),due:studySkills.recall(marks),prerequisite:gaps.includes(topic),ready:marks.filter(m=>m.first && m.ok && !m.hint && !m.output && !m.seen && m.confidence!=="unsure").length>=2};
    });
    const due = topics.filter(t=>t.due && t.due<=Date.now()).sort((a,b)=>a.due-b.due);
    const priority = t => t.last?.ok === false ? 0 : t.last?.first === false ? 1 : !t.last ? 2 : 3;
    topics.sort((a,b)=>priority(a)-priority(b));
    const result = [];
    const pins=Array.isArray(x.pins) ? x.pins : [];
    let left = x.minutes;
    function offer(slot, options) {
      if (x.skip.includes(slot)) return;
      const pool = options.filter(o=>o.minutes<=left && !result.some(r=>r.href===o.href));
      if (!pool.length) return;
      const pinned=pool.findIndex(o=>pins.includes(o.href) || x.done.includes(o.href));
      const index = pinned>=0 ? pinned : Number.isSafeInteger(x.swap[slot]) && x.swap[slot]>=0 ? x.swap[slot]%pool.length : 0;
      const item = pool[index];
      result.push({...item,slot,swap:pool.length>1 && !pins.includes(item.href),pinned:pins.includes(item.href),done:x.done.includes(item.href)});
      left -= item.minutes;
    }
    const drill = ({topic,last,ready,prerequisite},review) => ({
      title:studySkills.topics[topic][0], minutes:review || prerequisite ? 3 : 5, href:"#/plans/practice/"+topic+(ready && last?.ok && !review ? "/3" : ""),
      why:review ? "Due for recall. Try from memory." : prerequisite ? "Refresh a missed prerequisite first." :
        ready && last?.ok ? "Two fresh successes. Try a harder example." : last?.ok===false ? "Your last check missed. Try a different example." :
        last?.first===false ? "You corrected a miss. Try a fresh example." : last ? "Apply the same idea to another example." : "Check a skill for your goal."
    });
    // When the target is close, prioritize a short independent check over new material.
    const until = Date.parse(x.deadline+"T23:59:59")-Date.now();
    const near = until >= 0 && until <= 3*86400000;
    const checks = reviews.map(item=>({
      title:item.title, href:"#/review/"+encodeURIComponent(item.gym)+"/"+encodeURIComponent(item.slug),
      minutes:10, why:(item.mastery_check ? "A delayed mastery check is due." : "Retry a solved exercise without hints.") +
        (near ? " Check recall before your target date." : "")
    }));
    const delayed=studySkills.dueCheck();
    if (delayed) offer("Check",[{title:"Day "+delayed+" check",minutes:5,href:"#/plans/retention",
      why:"Try a new problem before reviewing notes."}]);
    if (!x.browser && (near || !due.length || left>=15)) offer("Review",checks);
    if (due.length && left>=5) offer("Recall",due.map(t=>drill(t,true)));
    const step = focus?.step;
    if (step && !step.missing && !step.done && Number.isInteger(step.minutes) && step.minutes>0 &&
        /^#\/(plans|prep|ml100|gym)\//.test(step.href) && (!x.browser || step.card || /^#\/plans\/(practice|numpy|debug)/.test(step.href))) {
      offer("Resume",[{title:step.title,href:step.href,minutes:step.minutes,why:"Continue your active plan."}]);
    }
    const application = () => {
      const bank = [...skillRounds,...agentDrills];
      const order = x.gap==="delegation" ? ["cache","double-charge","stream"] : rounds;
      const list = order.map(id=>bank.find(d=>d.id===id)).filter(Boolean);
      list.sort((a,b)=>Number(drillBest(a)!=null)-Number(drillBest(b)!=null));
      offer("Apply",list.map(d=>({title:d.title,href:"#/tasks/drill/"+d.id,minutes:d.minutes,
        why:x.gap==="review" || x.gap==="delegation" ? "Practice the decision you missed." : near ? "Try a timed decision before your target date." : "Test a decision in a short scenario."})));
    };
    if (x.goal==="lead" || near) application();
    offer("Practice",topics.map(t=>drill(t,false)));
    if (x.goal!=="lead" && !near) application();
    if (left>=10 && ["lead","engineering"].includes(x.goal))
      offer("Challenge",[{title:"Fix the baggage bot",href:"#/tasks/engineering/prefix",minutes:10,why:"Lead a simulated team through a cache repair."},
        {title:"Audit a sales forecast",href:"#/tasks/review/forecast/1/team",minutes:10,why:"Check for information leaks with two teammates."}]);
    return result;
  }
  function mount(root,focus,reviews=[]) {
    if (!root || !key()) return;
    if (!read() && root.hasAttribute("data-today")) studySkills.retentionOffer(root);
    const title = t=>studySkills.topics[t]?.[0] || (t==="review" ? "Checking a patch" : "Delegation");
    let previous;
    function show(message="") {
      const x=read();
      const rows=x ? choices(x,focus,studySkills.read(),reviews) : [];
      const remaining=rows.reduce((n,row)=>n+(row.done?0:row.minutes),0);
      root.innerHTML = `<div class="daily-top"><div><h2>${x?"Today’s practice":"What are you working toward?"}</h2>
        <p>${x?esc(paths[x.goal][0])+" · "+remaining+" min left of "+x.minutes+" min"+(x.deadline?" · Target "+esc(x.deadline):""):"Choose a goal and get a short session. No model or setup required."}</p></div>
        <button type="button" class="${x?"":"primary"}" data-edit>${x?"Edit goal":"Choose a goal"}</button></div>
        ${x ? `<ol>${rows.map(r=>`<li class="${r.done?"daily-done":""}"><div><span>${r.slot} · ${r.minutes} min</span>
          ${x.replaced===r.href && r.done ? "<b>Completed update in place of "+esc(r.title)+"</b>" : `<a href="${esc(r.href)}">${esc(r.title)} →</a><p>${esc(r.why)}</p>`}</div>
          <div class="daily-actions">${r.swap&&!r.done?'<button data-act="swap">Swap</button>':""}
          ${!r.done?`<button data-act="pin" aria-pressed="${r.pinned}">${r.pinned?"Unpin":"Pin"}</button>${r.pinned?"":'<button data-act="skip">Skip</button>'}`:""}<button data-act="done" aria-pressed="${r.done}">${r.done?"Undo":"Done"}</button></div></li>`).join("")}</ol>
          <div class="daily-foot"><a href="#/plans/map">View skill history →</a>
          ${previous?'<button data-undo>Undo plan change</button>':""}${x.skip.length?'<button data-reset>Restore skipped steps</button>':""}<small>Done tracks your checklist only. Times are estimates.</small></div>`:""}
          <p role="status">${session.has(key())?"Browser storage unavailable. Changes last until reload.":esc(message)}</p>`;
      if (x) {
        root.insertAdjacentHTML("beforeend",studyUpdates.history(x));
        studyUpdates.offer(root,x,rows,(outcome,href)=>{
          if (outcome) {
            x.maintenance=[...(Array.isArray(x.maintenance)?x.maintenance:[]),outcome].slice(-20);
            if (href) {x.replaced=href;x.done.push(href);}
            save(x);
            previous=null;
          }
          show();
        });
      }
      root.querySelector("[data-edit]").onclick=()=>edit(x);
      const undo=root.querySelector("[data-undo]");
      if (undo) undo.onclick=()=>{save(previous);previous=null;show("Plan restored. Recorded checks are unchanged.");};
      root.querySelectorAll("li").forEach((el,i)=>el.onclick=e=>{
        const act=e.target.dataset.act, slot=rows[i].slot;
        if (!act) return;
        if (act==="pin") {
          const href=rows[i].href;
          x.pins=rows[i].pinned ? x.pins.filter(s=>s!==href) : [...(x.pins||[]),href];
        }
        if (act==="swap") x.swap[slot]=(Number(x.swap[slot])||0)+1;
        if (act==="done" && x.replaced===rows[i].href) delete x.replaced;
        if (act==="done") x.done=rows[i].done ? x.done.filter(s=>s!==rows[i].href) : [...x.done,rows[i].href];
        if (act==="skip") x.skip.push(slot);
        save(x); show(slot+" updated.");
        (root.querySelectorAll("li")[i]?.querySelector("a")||root.querySelector("[data-edit]")).focus();
      });
      const reset=root.querySelector("[data-reset]");
      if (reset) reset.onclick=()=>{x.skip=[];save(x);show();};
    }
    function edit(prev) {
      root.innerHTML=`<form><h2>Plan your day</h2><div class="daily-fields">
        <label>Goal<select name="goal">${Object.entries(paths).map(([k,[name]])=>`<option value="${k}" ${prev?.goal===k?"selected":""}>${name}</option>`).join("")}</select></label>
        <label>Minutes today<input type="number" min="5" max="120" required name="minutes" value="${prev?.minutes||20}"></label>
        <label>Target date (optional)<input type="date" name="deadline" value="${esc(prev?.deadline||"")}"></label></div>
        <label><input type="checkbox" name="browser" ${prev?.browser?"checked":""}> Browser only · no runner required</label>
        <details><summary>Optional placement · two questions</summary><div data-check></div></details>
        <details><summary>Optional technology updates</summary>
          <label><input name="updates" type="checkbox" ${prev?.topic==="attention"?"checked":""}> Attention backends for AI engineering or GPU programming</label>
          <label>Target hardware<select name="platform"><option value="study">Study only</option><option value="hopper">Hopper</option><option value="blackwell">Blackwell</option><option value="other">Other GPU</option></select></label>
          <p>Reviewed sources only. Your goal stays in this browser.</p></details>
        <div class="daily-actions"><button class="primary">Preview session</button><button type="button" data-cancel>Cancel</button>
        ${prev?'<button type="button" data-clear>Remove goal</button>':""}</div></form>`;
      const form=root.querySelector("form"), f=form.elements;
      if (prev?.platform) f.platform.value=prev.platform;
      let ids;
      function reset() {
        ids=f.goal.value==="lead" ? ["review","delegation"] : paths[f.goal.value][1].slice(0,2);
        root.querySelector("[data-check]").innerHTML=ids.map((id,i)=>`<fieldset><legend>${questions[id][0]}</legend>
          ${questions[id][1].map((opt,j)=>`<label><input type="radio" name="q${i}" value="${j}"> ${opt}</label>`).join("")}
          <label><input type="radio" name="q${i}" value="" checked> Skip</label></fieldset>`).join("");
      }
      reset(); f.goal.onchange=reset; f.goal.focus();
      root.querySelector("[data-cancel]").onclick=()=>show();
      if (prev) root.querySelector("[data-clear]").onclick=()=>{previous=null;clear();show();};
      form.onsubmit=e=>{
        e.preventDefault();
        const picks=ids.flatMap((topic,i)=>f["q"+i].value==="" ? [] :
          [{topic,ok:Number(f["q"+i].value)===questions[topic][2]}]);
        const x={v:1,day:today(),goal:f.goal.value,minutes:f.minutes.valueAsNumber,deadline:f.deadline.value,
          topic:f.updates.checked?"attention":null,platform:f.platform.value,maintenance:prev?.maintenance,replaced:prev?.replaced,
          browser:f.browser.checked,gap:picks.find(p=>!p.ok)?.topic||"",swap:{},skip:[],done:prev?.done||[],pins:prev?.pins||[]};
        const marks=picks.map(p=>{
          const id=studySkills.fingerprint("placement/v1/"+p.topic);
          const original=studySkills.read().find(m=>m.id===id);
          return {...(original||{first:p.ok,firstAt:Date.now()}),...p,id};
        });
        const rows=choices(x,focus,[...studySkills.read().filter(m=>!marks.some(p=>p.id===m.id)),...marks],reviews);
        const before=prev ? choices(prev,focus,studySkills.read(),reviews) : [];
        const deferred=before.filter(b=>(b.pinned || b.done) && !rows.some(x=>x.href===b.href));
        const preview=document.createElement("section");
        preview.innerHTML=`<h2 tabindex="-1">Your session · ${rows.reduce((n,r)=>n+r.minutes,0)} min</h2>
          ${prev?`<p>Previous session · ${before.reduce((n,r)=>n+r.minutes,0)} min. Completed work and pins are saved. ${deferred.length?"Outside this budget or goal · "+deferred.map(b=>esc(b.title)).join(", "):""}</p>`:""}
          ${picks.length?picks.map(p=>`<p><b>${title(p.topic)} · ${p.ok?"Correct":"Review"}</b> ${questions[p.topic][3]}</p>`).join(""):"<p>Placement skipped. Unchecked skills stay unknown.</p>"}
          <ol>${rows.map(r=>`<li><div><b>${esc(r.title)} · ${r.minutes} min</b><p>${r.why}</p></div></li>`).join("")}</ol>
          <div class="daily-actions"><button class="primary">Use this session</button><button>Change choices</button></div>`;
        form.hidden=true; root.append(preview);preview.querySelector("h2").focus();
        preview.querySelector("button").onclick=()=>{
          for(const p of picks) if (studySkills.topics[p.topic]) studySkills.track({id:"placement/v1/"+p.topic,topic:p.topic},p.ok);
          previous=prev;save(x);show("Session saved on this device.");root.querySelector("a")?.focus();
        };
        preview.querySelector("button:last-child").onclick=()=>{preview.remove();form.hidden=false;f.goal.focus();};
      };
    }
    show();
  }
  return {mount,choices,clear};
})();
