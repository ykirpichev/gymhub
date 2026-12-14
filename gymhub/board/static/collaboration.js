"use strict";

// Every turn replays on the board or in guest Python. The graph and the thread
// are two views of the same trace. Never infer an approval from a chat message.
const collaborationGym = (() => {
  const titles = {buzzer:"Live voting", forecast:"Sales forecast", prefix:"Prefix cache"};
  const labels = {solo:"Solo", agent:"Agent", pair:"Pair", team:"Team lead"};
  const names = {iris:"Iris", theo:"Theo", you:"You", agent:"Automated lead"};
  const descriptions = {
    solo:"Review both patches yourself. Start by opening each one.",
    pair:"Take one patch and assign the other to Iris. You review both.",
    team:"Assign one patch to Iris and one to Theo. You decide what ships.",
    agent:"Watch a rule-based lead test each patch and cycle through alternatives on failure."
  };
  const percent = score=>(Math.round(score*1000)/10)+"%";
  const delta = (a,b)=>{
    const n=Math.round((a-b)*1000)/10;
    return (n>0?"+":"")+n+" pp";
  };
  const modes = Object.keys(labels);
  const choices = (list,current)=>Object.entries(list).map(([k,v])=>
    `<option value="${k}" ${k===current?"selected":""}>${esc(v)}</option>`).join("");

  function graph(spec, data, selected) {
    const {team:t,result} = data;
    const node = (id,title,detail,tone="")=>`<button class="cr-node ${tone}" data-thread="${id}" aria-pressed="${id===selected}">
        <strong>${esc(title)}</strong><small>${esc(detail)}</small></button>`;
    const branch = role=>{
      const owner=t.owner[role], checked=t.probes[role], ok=t.approved.includes(role);
      const stage = !owner?"Unassigned":checked===false?"Failed":ok&&checked?"Approved":ok?"Approved untested":checked?"Test passed":"Needs test";
      return node(role,spec.roles[role],owner?`${names[owner]} · r${t.revisions[role]} · ${stage}`:stage,
        checked===false||ok&&!checked?"warn":ok?"done":"");
    };
    const both=Object.keys(t.owner).length===2;
    const ready=t.integrated && t.approved.length===2 && t.reproduced && Object.values(t.probes).filter(Boolean).length===2;
    const connector=(path)=>`<svg viewBox="0 0 300 32" preserveAspectRatio="none" aria-hidden="true"><path d="${path}" /></svg>`;
    return `<section class="cr-map" aria-label="Release dependencies">
      <h3>Release plan</h3><div class="cr-grid">
        ${node("all","Incident brief",t.changed?"Requirements changed":"Review both patches",t.changed?"warn":"")}
        ${connector("M150 0V16 M75 31V16H225V31 M71 25L75 31L79 25 M221 25L225 31L229 25")}
        <div class="cr-fork">${Object.keys(spec.roles).map(branch).join("")}</div>
        ${connector("M75 0V16H225V0 M150 16V31 M146 25L150 31L154 25")}
        ${node("integrate","Integration",t.integrated===true?"Passed":t.integrated===false?"Failed":both?"Ready to run":"Waiting for patches",
          t.integrated===true?"done":t.integrated===false?"warn":"")}
        ${connector("M150 0V31 M146 25L150 31L154 25")}
        ${node("release","Release",result?result.passed?"Verified":result.status==="turn_limit"?"Out of turns":"Check results":
          ready?"Ready to submit":t.approved.length+"/2 approved",result?result.passed?"done":"warn":"")}
      </div></section>`;
  }

  function timeline(spec,trace,selected,canReplay) {
    const posts=trace.map((step,i)=>{
      if (selected!=="all" && selected!=="release" && step.role && selected!==step.role) return "";
      const author=names[step.actor];
      return `<li><div class="cr-line"><b>${author}</b><code>${esc(step.action)}</code>
        ${canReplay?`<button data-replay="${i}" title="Rewind to just before this action">Replay turn ${i+1}</button>`:`<small>Turn ${i+1}</small>`}</div>
        <p class="${step.observation.startsWith("Fail")||step.changed_role?"cr-alert":""}">${esc(step.observation)}</p></li>`;
    }).join("");
    return `<ol class="cr-log" aria-label="Decision thread">${posts||`<li><b>Release manager</b>
      <p>${esc(spec.summary)} Find a failing test on the original code. Check and approve both final patches, run integration and save one turn to submit.</p></li>`}</ol>`;
  }

  function debrief(data,mode,saved,link) {
    const {result:r,baseline,trace}=data;
    const control=baseline||r;
    const risk=trace.findIndex(e=>e.action.startsWith("approve ")&&!e.tested);
    const fail=trace.findIndex(e=>e.action.startsWith("probe ")&&!e.tested);
    const changed=trace.findIndex(e=>e.changed_role);
    const solo=mode==="solo"?r:saved.solo;
    const matched=mode==="team"||mode==="pair";
    const point=risk>=0?risk:changed>=0?changed:fail>=0?fail:trace.length-1;
    const note=risk>=0?"Approval preceded a passing test. Inspect the evidence before signing off.":
      changed>=0?"The client changed one requirement. Only the affected patch lost its evidence and approval.":
      fail>=0?"This test exposed a defect. Check the corrected revision before shipping.":"Test the original code before revising it.";
    const scoreRows=modes.map(k=>{
      const item=k===mode?r:k==="agent"?control:saved[k];
      return `<tr><th scope="row"><a href="${link(k)}">${labels[k]}</a>${k===mode?" · current":""}</th>
        ${item?`<td>${percent(item.score)}</td><td>${item.turns}</td><td>${k==="agent"?"Control":delta(item.score,control.score)}</td>`:
        '<td colspan="3">No independent run</td>'}</tr>`;
    }).join("");
    return `<section class="cr-report" tabindex="-1">
      <div><h2>${r.passed?"Release verified":r.status==="turn_limit"?"Turn limit reached":"Release incomplete"} · ${percent(r.score)}</h2>
      <p>${r.status==="turn_limit"?"The run ended without submission. ":""}${r.turns} turns · ${trace.filter(e=>e.command.startsWith("delegate ")).length} delegated actions · ${trace.filter(e=>e.action.startsWith("revise ")).length} revisions${data.receipt?` · ${data.elapsed}s elapsed on board`:""}</p>
      ${Object.entries(r.checks).map(([k,v])=>`<div class="${v?"cr-pass":"cr-alert"}">${v?"✓":"×"} ${esc(k)}</div>`).join("")}
      <p>${esc(note)}</p>
      ${mode!=="agent"&&point>=0?`<button data-replay="${point}">Replay turn ${point+1}</button>`:""}</div>
      <div><h3>Same case · ${data.limit} turns</h3>
        <table><thead><tr><th>Mode</th><th>Score</th><th>Turns</th><th>vs. agent</th></tr></thead><tbody>${scoreRows}</tbody></table>
        ${matched&&solo?`<p><b>${delta(r.score,solo.score)} vs. your solo review</b> · ${r.turns===solo.turns?"Same number of turns":Math.abs(r.turns-solo.turns)+(r.turns<solo.turns?" fewer turns":" more turns")}</p>`:""}
        <small>Differences in percentage points against the rule-based lead. Other human modes show the last independent run here. Repeating a case can help.</small>
        <details><summary>Automated lead · ${control.turns} turns</summary>${timeline(agentTasks.missions[r.task],control.trace,"all",false)}</details>
      </div></section>`;
  }

  function standings(board) {
    if (!board) return "<small>Standings unavailable. You can still finish your trial.</small>";
    let rank=1;
    return board.groups.map(g=>{
      const row=`<div class="cr-line"><b>#${rank} · ${percent(g.score)}</b><span>${g.count} member${g.count===1?"":"s"}${g.mine?" · includes you":""}</span></div>`;
      rank+=g.count;
      return row;
    }).join("")||"<small>No shared scores for this case yet.</small>";
  }

  // Mirror review_study.schedule. The offline reader checks the order and regrades every action.
  function studyPage(block, slot) {
    if (!Number.isInteger(block) || block<4 || block>999999 || ![0,1,2].includes(slot)) {
      view.textContent="This study link is invalid.";
      return;
    }
    const protocol=agentTasks.version+"-review-1-block-1";
    const key=(state.guest?"gymhub:guest:v1:":"gymhub:"+state.me.user.uid+":")+[protocol,block,slot].join(":");
    const schedule=[0,1,2].map(i=>({
      task:["buzzer","forecast","prefix"][(block+i)%3],
      mode:["solo","pair","team"][(slot+(block%2?-i:i)+3)%3]
    }));
    setCrumbs([["Practice","#/tasks"],["Review study",null]]);
    view.innerHTML=`<div class="studio cr"><header class="studio-head"><h1>Review study</h1>
      <a href="#/tasks/review">Back to practice</a></header><section class="panel" data-study></section></div>`;
    const panel=view.querySelector("[data-study]");
    let raw, record;
    try {
      raw=localStorage.getItem(key);
      record=JSON.parse(raw);
    } catch { panel.textContent="Browser storage is required for this study."; return; }
    function persist(value) {
      if (localStorage.getItem(key)!==raw) throw Error("Your study changed in another tab. Reload to resume.");
      const next=JSON.stringify(value);
      localStorage.setItem(key,next);
      raw=next;
      record=value;
    }
    const index=record?.runs.length||0;
    const done=index===3;
    const results=done?`<table><thead><tr><th>Case</th><th>Mode</th><th>Score</th><th>Turns</th></tr></thead>
      <tbody>${schedule.map((c,i)=>{
        const r=record.runs[i];
        return `<tr><td>${titles[c.task]}</td><td>${labels[c.mode]}</td><td>${r.forfeit?"Forfeit · 0%":percent(r.score)}</td><td>${r.commands.length}</td></tr>`;
      }).join("")}</tbody></table><p>Each mode used a different incident. Compare modes on the same cases once all three participants export their runs.</p>`:"";
    panel.innerHTML=`<h3>${done?"Study complete":"Three incidents · three ways to work"}</h3>
      ${done?results:`<p>Try Solo, Pair and Team lead once each. The group comparison runs offline after export.</p>
      <ol>${schedule.map((c,i)=>`<li>${titles[c.task]} · ${labels[c.mode]}${i<index?(record.runs[i].forfeit?" · forfeited":" · finished"):""}</li>`).join("")}</ol>
      <p>One attempt per case. You can resume here or forfeit for zero. No hints from live models, retries or Arena scores.</p>`}
      <p>With your consent, this browser saves your assignment and decisions until you clear them.
      ${state.guest?"Guest scoring runs in this browser.":"The board receives your commands to score each turn."}
      Your export contains the assignment, commands, scores and forfeits. It includes no account name. Only share it if you agree to participate.</p>
      <div class="cr-actions"><button class="primary" data-continue>${!record?"I agree · Start study":index===3?"Export study":`Resume case ${index+1}`}</button>
      ${record?'<button data-clear>Clear study data</button>':""}</div><p role="status"></p>`;
    panel.querySelector("[data-clear]")?.addEventListener("click",()=>{
      if (confirm("Delete this study’s saved decisions from this browser?")) {
        localStorage.removeItem(key);
        studyPage(block,slot);
      }
    });
    panel.querySelector("[data-continue]").onclick=()=>{
      if (index===3) {
        downloadJSON(record,`gymhub-study-${block}-${slot}.json`);
        return;
      }
      try {
        if (!record) persist({protocol,consented:true,block,slot,runs:[],commands:[]});
      } catch { panel.querySelector("[role=status]").textContent="Unable to save. Reload and check browser storage."; return; }
      const {task,mode}=schedule[index];
      return render(["tasks","review",task,String(block),mode],{
        index,commands:record.commands,
        save(commands,result,forfeit=false) {
          if (!result && !forfeit) return persist({...record,commands});
          persist({...record,commands:[],runs:[...record.runs,{task,mode,commands,forfeit,score:result?.score??0}]});
          studyPage(block,slot);
        }
      });
    };
  }

  function downloadJSON(record,name) {
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:"application/json"}));
    a.download=name;
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),10000);
  }

  async function render([area,,mission,number,requested],study=null) {
    if (area==="tasks" && mission==="study") return studyPage(Number(number),Number(requested));
    const arena=area==="arena", task=Object.hasOwn(titles,mission)?mission:"forecast";
    const mode=Object.hasOwn(labels,requested)?requested:"team";
    const seed=study || ["1","2","3"].includes(number)?Number(number):1;
    const spec=agentTasks.missions[task], roles=Object.keys(spec.roles);
    const link=(m=mode,t=task,s=seed,a=area)=>`#/${a}/review/${t}/${s}/${m}`;
    const key=(state.guest?"gymhub:guest:v1:":"gymhub:"+state.me.user.uid+":")+"review:"+agentTasks.version+":1:"+area+":"+task+":"+seed+":";
    const ranked=arena && !state.guest && mode!=="agent";
    const live=!study && !arena && !state.guest && state.me?.plan_agent && ["pair","team"].includes(mode);
    let data, selected="all", busy=false, guided=false, assisted=false, suggestion, shared=false;
    let commands=[], saved={}, board, persistent=true;
    function read(suffix) {
      try { return JSON.parse(localStorage.getItem(key+suffix)); } catch { return null; }
    }
    function save(suffix,value) {
      try { localStorage.setItem(key+suffix,JSON.stringify(value)); }
      catch { persistent=false; }
    }
    let receipt=null;
    const previous=study||read(mode);
    if (mode!=="agent" && Array.isArray(previous?.commands) && previous.commands.length<=spec.limit &&
        previous.commands.every(c=>typeof c==="string"&&/^[a-z ]{1,50}$/.test(c))) {
      if (!ranked || /^[a-f0-9]{48}$/.test(previous.receipt)) {
        commands=previous.commands;
        receipt=previous.receipt||null;
      }
    }
    const payload=()=>({task,mode,seed,commands});
    const crumbs=arena?"Arena":"Practice";
    setCrumbs([[crumbs,"#/"+area],["Human + AI Engineering",null]]);
    view.innerHTML=`<div class="studio cr">
      <header class="studio-head"><h1>Human + AI Engineering</h1>
        <div class="practice-links"><a href="#/${area}">← ${crumbs}</a>
        <a href="#/${area}/boxoffice">Last 100 Seats · Advanced →</a>
        <a href="${link(mode,task,seed,arena?"tasks":"arena")}">${arena?"Practice":"Arena"} →</a></div></header>
      <div class="cr-picker">
        <label>Incident <select data-mission>${choices(titles,task)}</select></label>
        <label>Case <select data-seed>${choices({1:1,2:2,3:3},String(seed))}</select></label>
        <nav aria-label="Review mode">${modes.map(k=>`<a href="${link(k)}" ${k===mode?'aria-current="page"':""}>${labels[k]}</a>`).join("")}</nav>
      </div>
      <div class="cr-banner"><div><small>${arena?"Arena":"Practice"} · ${esc(spec.track)} · Simulation</small>
        <h2>${esc(spec.title)}</h2><p>${descriptions[mode]}</p></div>
        <div><strong data-remaining>${spec.limit}</strong> turns left</div></div>
      <div role="status" aria-live="polite"></div><div data-stage></div>
      <div data-board></div>
      <footer>One action per turn. Six equally weighted checks. No submission scores zero.
        ${state.guest?"Guest play uses browser Python. ":""}<span data-storage></span>
        <a href="#/tasks/engineering/${task}">Practice with custom tests →</a></footer>
    </div>`;
    const root=view.querySelector(".cr"), get=s=>root.querySelector(s), stage=get("[data-stage]"), status=get("[role=status]");
    if (study) {
      get(".practice-links").remove();
      get(".cr-picker").textContent=`Study · ${study.index+1} of 3 · ${labels[mode]}`;
      get("footer").innerHTML='Each turn saves in this browser. <button data-forfeit>Forfeit this case</button>';
    } else if (task==="prefix" && !state.guest && state.me?.env_tasks) {
      const repos=state.me.practiceRepos;
      (repos ? Promise.resolve({tasks:repos}) : api("/api/env/tasks")).then(({tasks})=>{
        if (root.isConnected && tasks.some(t=>t.gym==="teams" && t.slug==="prefix_cache_serving")) {
          get("footer").insertAdjacentHTML("beforeend", ' <a href="#/task/teams/prefix_cache_serving">Open the five-part repository task →</a>');
        }
      }).catch(()=>{ /* Repository tasks are optional on this board. */ });
    }
    if (!study) {
      get("[data-mission]").onchange=e=>location.hash=link(mode,e.target.value);
      get("[data-seed]").onchange=e=>location.hash=link(mode,task,e.target.value);
    }
    const evaluate=agentBench.practiceRunner(status,true);
    function leaderboard() {
      if (!arena || mode==="agent") return;
      get("[data-board]").innerHTML=`<section class="cr-board panel"><h3>${labels[mode]} standings · ${titles[task]} · Case ${seed}</h3>
        ${state.guest?`<a href="/${link()}">Sign in to enter Arena</a> · Guest results stay private.`:
        `${standings(board)}<small>Best shared score per member. The board checks each turn and keeps a receipt, turn count and timestamps for the latest attempt. Commands stay out of storage on the server. Outside help is self-reported.</small>
        ${data?.result&&!guided&&!assisted?(shared?"<b>Score entered</b>":'<button data-share>Enter my score</button>'):""}`}</section>`;
    }
    if (ranked) {
      api(`/api/arena/review?task=${task}&seed=${seed}&mode=${mode}`).then(value=>{
        if (!shared && root.isConnected) {board=value;leaderboard();}
      }).catch(()=>leaderboard());
    }
    // Questions only read visible evidence. They never apply a patch or use a turn.
    const conversations=new Map();
    function discussion(role) {
      const {team}=data;
      const owner=team.owner[role];
      if (data.result || !owner || owner==="you") return "";
      const peer=Object.values(team.owner).find(k=>k!==owner&&k!=="you");
      const messages=conversations.get(role)||[];
      return `<div class="cr-chat">
        <div class="cr-line"><strong>Chat with ${names[owner]}</strong><small>Scripted · no turn</small></div>
        ${messages.length?`<div class="cr-messages" role="log">${messages.map(m=>`<p><b>You</b> ${esc(m.question)}</p><p><b>${names[m.by]}</b> ${esc(m.reply)}</p>`).join("")}</div>`:""}
        <div class="cr-actions">
          <button data-ask="evidence">Show evidence</button>
          <button data-ask="plan">What’s next?</button>
          ${peer?`<button data-ask="peer">Ask ${names[peer]} to review</button>`:""}
        </div></div>`;
    }
    function ask(kind,question) {
      const {team,trace}=data, r=selected, owner=team.owner[r];
      const peer=Object.values(team.owner).find(k=>k!==owner&&k!=="you");
      const checked=team.probes[r];
      const probe=trace.findLast(e=>e.role===r&&e.action.startsWith("probe "));
      const current=checked==null?"There’s no current test result.":checked?"The current revision passed its patch test.":"The current revision failed its patch test.";
      const evidence=checked==null?`Test revision ${team.revisions[r]} against the current requirements. Earlier results can’t verify it.`:probe.observation;
      const plan=checked==null?`I’d run “${spec.tests[r]}” before changing the patch.`:checked?
        "I’d keep this revision, inspect the other patch and check integration. A single pass doesn’t verify the release.":
        "I can try the next alternative, but you can also choose the replacement yourself. Retest after any change.";
      const reply=kind==="peer"?current+" "+spec.tips[r]:kind==="plan"?plan:evidence;
      const messages=conversations.get(r)||[];
      conversations.set(r,[...messages,{question,by:kind==="peer"?peer:owner,reply}].slice(-4));
      draw();
      const box=get(".cr-messages");
      box.scrollTop=box.scrollHeight;
      get('[data-ask="'+kind+'"]').focus({preventScroll:true});
    }

    function controls() {
      const {team:t,actions}=data;
      const act=(cmd,label,primary=false)=>actions.includes(cmd)?
        `<button data-act="${cmd}" class="${primary?"primary":""}">${esc(label)}</button>`:"";
      const owner=names[t.owner[selected]];
      if (selected==="all") return `<div class="cr-list">${roles.map(r=>`<div>
        <b>${esc(spec.roles[r])}</b><div class="cr-actions">${t.owner[r]?
        `<button data-thread="${r}">Review · ${names[t.owner[r]]} →</button>`:
        ["you","iris","theo"].map(k=>act("assign "+k+" "+r,k==="you"?"Take patch":"Assign "+names[k])).join("")}</div></div>`).join("")}</div>`;
      if (selected==="integrate") return actions.includes("integrate")?
        `<p>${task!=="buzzer"&&!t.changed?"The client will change one requirement after this replay. Recheck the affected patch.":"Run both patches against the latest requirements."}</p>${act("integrate","Run integration",true)}`:
        '<button data-thread="all">Assign both patches first →</button>';
      if (selected==="release") return `<p>${t.reproduced?"Original defect reproduced.":"No original defect reproduced."} ${t.approved.length}/2 approved.
        ${t.integrated?"Integration passed.":"Integration has not passed."} Submission ends the case.</p>${act("submit","Submit release",true)}`;
      if (!owner) return '<button data-thread="all">Choose an owner →</button>';
      const r=selected, code=spec.choices[r], patch=t.patches[r], checked=t.probes[r];
      const delegate=act("delegate "+r,checked===false?`Ask ${owner} to try the next fix`:`Ask ${owner} to test`);
      return `<div class="cr-patch"><div class="cr-line"><strong>${owner} · Revision ${t.revisions[r]}</strong>
        <span>${checked==null?"Untested":checked?"Test passed":"Test failed"}${t.approved.includes(r)?" · Approved":""}</span></div>
        <pre>${esc(code[patch])}</pre>
        <div class="cr-actions">${act("probe "+r,"Run test",checked==null)}${delegate}${act("approve "+r,"Approve",checked===true)}</div>
        <details ${checked===false?"open":""}><summary>${owner==="You"?"Edit patch":"Request a revision"}</summary>
          ${Object.entries(code).map(([k,v])=>act("revise "+r+" "+k,v)).join("")}</details>
        ${discussion(r)}
        ${live && owner!=="You"?`<details><summary>Open practice · Ask DeepSeek</summary>
          <p>Send this simulated patch, requirements and test history for one recommendation. This run will be marked assisted.</p>
          <button data-advice>Request advice · 1 paid call</button></details>`:""}
        ${suggestion&&suggestion.role===r?`<p>${esc(suggestion.model)} suggests <code>${esc(suggestion.action)}</code></p>${act(suggestion.action,"Apply suggestion")}`:""}
      </div>`;
    }

    function draw() {
      const {team:t,trace,result}=data, left=spec.limit-trace.length;
      get("[data-remaining]").textContent=left;
      if (!study) get("[data-storage]").textContent=persistent?"Independent progress saves in this browser. ":"Browser storage unavailable. ";
      const title=selected==="all"?(mode==="solo"?"Review log":"Team thread"):spec.roles[selected]|| (selected==="integrate"?"Integration":"Release");
      stage.innerHTML=`${guided||assisted?`<p class="cr-alert">${guided?"Guided replay":"Model-assisted practice"} · Outside the standard comparison.
          <button data-restore>Return to standard run</button></p>`:""}
        ${result?debrief(data,mode,saved,link):""}
        <div class="cr-requirements"><b>${t.changed?"Updated requirements":"Requirements"}</b> ${esc(t.contract)}</div>
        <div class="cr-work">${graph(spec,data,selected)}
          <section class="cr-thread panel">
            <div class="cr-line"><h3 tabindex="-1">${esc(title)}</h3>
            ${selected!=="all"?'<button data-thread="all">All decisions</button>':"<small>Structured actions</small>"}</div>
            ${timeline(spec,trace,selected,!!result&&mode!=="agent")}
            ${result?"":`<div class="cr-buttons">${controls()}</div>
            <div class="cr-line cr-bottom">${selected!=="integrate"?'<button data-thread="integrate">Integration →</button>':""}
              ${selected!=="release"?`<button data-thread="release">${left===1?"Last turn · submit now":"Release →"}</button>`:""}</div>`}
          </section>
        </div>
        <div class="cr-actions cr-end" ${study?"hidden":""}>
          ${mode==="agent"?'':`<button data-reset>${result?"Retry from start":"Start over"}</button>`}
          ${result?`<button data-export>Export run</button><a href="${link(mode,task,seed%3+1)}">Next case →</a>`:""}
          ${mode!=="agent"&&trace.length&&!result?'<button data-replay="'+(trace.length-1)+'">Undo · guided</button>':""}
        </div>`;
      if (study) get(".cr-end").remove();
      const log=get(".cr-thread .cr-log");
      log.scrollTop=result?0:log.scrollHeight;
      leaderboard();
    }

    function restore() {
      const record=read(mode);
      receipt=record?.receipt||null;
      return play(Array.isArray(record?.commands)?record.commands:[],false,false);
    }

    async function play(next,replay=guided,open=assisted) {
      const verified=ranked&&!replay&&!open;
      const trial={task,seed,mode,commands:next};
      const value=verified ? await api("/api/arena/review/turn",{method:"POST",
        body:JSON.stringify({...trial,receipt:next.length?receipt:null})}) : await evaluate(trial);
      if (!root.isConnected) return;
      if (study) {
        study.save(next,value.result);
        if (value.result) return;
      }
      const last=value.trace.at(-1);
      data=value;
      if (next.length<=commands.length || open!==assisted) conversations.clear();
      else if (last?.role || last?.changed_role) conversations.delete(last.role || last.changed_role);
      commands=next;
      guided=replay;
      assisted=open;
      shared=false;
      suggestion=null;
      if (!study&&mode!=="agent"&&!guided&&!assisted) {
        receipt=value.receipt||null;
        save(mode,{commands,receipt});
        if (value.result) save("last:"+mode,commands);
      }
      if (value.result) {
        saved={};
        // Recompute local comparison rows. Stored scores never enter the report.
        for (const k of modes.filter(k=>k!=="agent"&&k!==mode)) {
          const history=read("last:"+k);
          if (!Array.isArray(history)||!history.length||history.length>spec.limit) continue;
          try {
            saved[k]=(await evaluate({task,seed,mode:k,commands:history})).result;
          } catch { /* A missing or invalid comparison must not discard this result. */ }
          if (!root.isConnected) return;
        }
      }
      selected=value.result?"all":last?.changed_role||last?.role||(last?"integrate":"all");
      if (!value.result && last?.action.startsWith("assign ") && Object.keys(value.team.owner).length<2) selected="all";
      if (!value.result && last?.action.startsWith("approve ")) {
        selected=roles.find(r=>!value.team.approved.includes(r))||(value.team.integrated?"release":"integrate");
      }
      if (!value.result && last?.action==="integrate"&&value.team.integrated&&value.team.approved.length===2) selected="release";
      draw();
      status.textContent=value.result?"":last?.changed_role?"Client update · Recheck "+spec.roles[last.changed_role]+". Other evidence still holds.":
        last?.action.startsWith("approve ")&&!last.tested?"You approved without a passing test.":"";
      if(value.result) get(".cr-report").focus();
      else {
        get(".cr-thread h3").focus({preventScroll:true});
        if (matchMedia("(max-width:850px)").matches) get(".cr-thread").scrollIntoView({block:"nearest"});
      }
    }

    async function run(action) {
      if (busy) return;
      busy=true;
      status.textContent="Checking…";
      root.setAttribute("aria-busy","true");
      try {
        await action();
        if (status.textContent==="Checking…"||status.textContent==="Loading browser Python…") status.textContent="";
      } catch (err) {
        status.textContent=err.message;
      } finally {
        busy=false;
        root.removeAttribute("aria-busy");
      }
    }
    root.onclick=e=>{
      const button=e.target.closest("button");
      if (!button || busy) return;
      const d=button.dataset;
      if (study && "forfeit" in d) {
        if (confirm("End this case for zero points?")) run(()=>study.save(commands,null,true));
      } else if (d.ask) ask(d.ask,button.textContent);
      else if (d.thread) {
        selected=d.thread;
        draw();
        get(".cr-thread h3").focus({preventScroll:true});
        if (matchMedia("(max-width:850px)").matches) get(".cr-thread").scrollIntoView({block:"nearest"});
      } else if (d.act) run(()=>play([...commands,d.act]));
      else if ("start" in d) run(()=>play(commands));
      else if ("reset" in d) {
        if (commands.length && !data?.result && !guided && !confirm("Restart this case and clear the current attempt?")) return;
        run(()=>play([],false,false));
      } else if ("restore" in d) run(restore);
      else if ("replay" in d) run(()=>play(commands.slice(0,Number(d.replay)),true,assisted));
      else if ("share" in d && ranked && !guided && !assisted && data.result) run(async()=>{
        board=await api("/api/arena/review",{method:"POST",body:JSON.stringify({...payload(),receipt})});
        shared=true;
        leaderboard();
        status.textContent="Best score saved for this mode and case.";
      });
      else if ("advice" in d && live) run(async()=>{
        assisted=true;
        suggestion=null;
        draw();
        status.textContent="Requesting one paid recommendation…";
        const reply=await api("/api/agent-benchmarks/review/advice",{method:"POST",
          body:JSON.stringify({...payload(),role:selected,confirm_paid:true})});
        suggestion={...reply,role:selected};
        status.textContent="Recommendation ready. Review before applying.";
        draw();
      });
      else if ("export" in d) {
        const record={...payload(),version:data.version,limit:data.limit,guided,assisted,area,
          elapsed:data.elapsed,result:data.result,baseline:data.baseline};
        downloadJSON(record,`gymhub-${task}-${seed}-${mode}.json`);
      }
    };
    stage.innerHTML=`<section class="cr-start panel">
      <div><h3>${esc(spec.summary)}</h3>
      <p>Reproduce a defect, fix it, verify both patches and approve the release. ${task==="buzzer"?"":"Expect a requirement change after the first integration test."}</p>
      <div class="cr-actions"><button class="primary" data-start>${mode==="agent"?"Watch automated review":commands.length?"Resume case":"Start case"} ${seed}</button>
        ${commands.length?'<button data-reset>Start over</button>':""}</div></div>
      <div><b>Matched comparison</b><p>Every mode starts with the same patches and turn budget. Scripted agents run tests and try the next fix after a failure. Each action costs one turn.</p>
      <small>Free simulation · ${state.guest?"Downloads browser Python on first use. ":""}${ranked?"The board keeps turn receipts and timing. Scores are shared only if you enter them.":arena?"No scores are saved to the board.":"Practice stays off the leaderboard."}</small></div>
    </section>`;
    if (study) {
      stage.innerHTML='<button data-start>Retry loading case</button>';
      return run(()=>play(commands));
    }
    leaderboard();
  }
  return {render};
})();
