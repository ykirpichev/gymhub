// The only inputs to the incident desk are the public recording and observations.
// Neither the advisors nor the browser need the hidden pair.
const features = {A:"Captions", B:"4K video", C:"Live chat", D:"Surround", E:"Reactions", F:"Multi-cam"};
const flags = Object.keys(features);
const pairs = flags.flatMap((a,i)=>flags.slice(i+1).map(b=>a+b));
const includes = (selection,pair)=>[...pair].every(f=>selection.includes(f));
const frozenCount = (options,s)=>options.filter(p=>includes(s,p)).length;
const points = r=>Math.round(r.score*100)+"%";

export function evidence(trace) {
  let options=pairs, disabled="", verified="", proof="";
  for (const step of trace) {
    const [action,arg]=step.command.split(" ");
    if (action==="replay") {
      const froze=step.observation==="Frozen";
      options=options.filter(p=>includes(arg,p)===froze);
      if (froze && arg.length===2) proof=arg;
    } else if (action==="rollback") disabled=arg;
    else if (action==="verify" && disabled) {
      verified=step.observation==="Production playing."?"playing":"frozen";
      options=options.filter(p=>p.includes(disabled)===(verified==="playing"));
    }
  }
  return {options,disabled,verified,proof};
}

// Maximize the number of suspects eliminated in the worse of the two outcomes.
// Prefer a direct pair test on ties, since the grader requires a reproduction.
export function suggest(options) {
  if (options.length===1) return options[0];
  let best="", score=-1;
  for (let mask=1;mask<64;mask++) {
    const group=flags.filter((f,i)=>mask&(1<<i)).join("");
    const n=frozenCount(options,group), gain=Math.min(n,options.length-n);
    if (gain>score || (gain===score && group.length<best.length)) {
      best=group;
      score=gain;
    }
  }
  return best;
}

const repeat=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join("");
export function monitor(playing,waiting) {
  const skyline=repeat(23,i=>{
    const y=96+(i*47)%66;
    return `<rect x="${i*28}" y="${y}" width="27" height="122" fill="#281d50"/>
      ${repeat(8,j=>`<path d="M${i*28+3+j%2*11} ${y+6+9*Math.floor(j/2)}h6" stroke="${(i+j)%3?"#66448a":"#ffa77c"}" stroke-width="3"/>`)}`;
  });
  return `<div class="air-monitor ${playing?"on-air":""}" aria-label="Simulated live feed">
    <svg viewBox="0 0 640 260" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#161545"/><stop offset=".37" stop-color="#a54686"/><stop offset=".67" stop-color="#ff9568"/><stop offset="1" stop-color="#251950"/></linearGradient>
        <linearGradient id="sun" x2="0" y2="1"><stop stop-color="#fff4ba"/><stop offset="1" stop-color="#ff8668"/></linearGradient>
        <g id="skyline">${skyline}</g>
        <g id="express"><path d="M0 0h340q35 3 68 31q4 8-20 8H0Z" fill="#f9ba9f"/>
          <path d="M0 6h356l29 12H0Z" fill="#27214c"/><path d="M0 25h399" stroke="#ea4565" stroke-width="5"/>
          ${repeat(22,i=>`<rect x="${i*16+2}" y="8" rx="2" width="10" height="8" fill="${i%3?"#8ce5e8":"#ffeda5"}"/>`)}
          <path d="M390 30h12" stroke="#fff" stroke-width="4"/></g>
      </defs>
      <path fill="url(#sky)" d="M0 0h640v260H0z"/>
      ${repeat(37,i=>`<circle cx="${i*73%640}" cy="${i*i*19%95}" r="${i%3?0.7:1.5}" fill="#ffe5d4"/>`)}
      <circle cx="425" cy="125" r="79" fill="url(#sun)"/>
      <path stroke="#ec7d7a" stroke-width="3" d="M325 112h190m-180 12h180m-180 13h170"/>
      <path fill="#78417a" d="M0 105l73-35 73 50 64-18 55 34 83-26 57 45 117-58 37 22 82-49v160H0Z"/>
      <g class="air-city"><use href="#skyline"/><use href="#skyline" x="644"/></g>
      <path d="M0 213h640v47H0z" fill="#121431"/><path d="M0 220h640" stroke="#76508c" stroke-width="3"/>
      <g class="air-train"><use href="#express" x="45" y="174"/></g>
      <path d="M0 244h640M90 260V55h75m-63 0l-12 24m476 181V76h-58M0 85Q300 115 640 80" stroke="#111331" stroke-width="5" fill="none"/>
    </svg>
    <span class="air-light">${playing?"▶ Playing":waiting?"Check feed":"Ⅱ Frozen"}</span>
    <span class="air-caption">NIGHT EXPRESS &nbsp; / &nbsp; WORLD PREMIERE</span>
  </div>`;
}

function recording(seed,rows) {
  const run=rows.find(r=>r.task==="canary" && r.seed===seed && r.model==="Qwen2.5-1.5B-Instruct" && !r.guided);
  if (!run || !/^replay [A-F]+$/.test(run.trace[0].command) || !/^rollback [A-F]$/.test(run.trace[1].command)) throw Error("Recording unavailable");
  return run;
}

function debrief(result,run,auto,info) {
  const comparison=points(result);
  const qwenStatus=run && evidence(run.trace).verified;
  const delta=run && Math.round((result.score-run.score)*100);
  const intervention=run && result.trace.findIndex((s,i)=>s.command!==run.trace[i]?.command);
  const note=auto?"Qwen spent its only rollback after one replay. What evidence would justify that decision?":
    result.status==="turn_limit"?"Your handoff never reached the incident report. Leave three turns to roll back, verify and report.":
    !info.proof?"Reproduce the freeze with just two features. A larger failing set still leaves several explanations.":
    !result.checks["Preserve maximum value"]?"Compare the two feature values. Either can stop the freeze, but disabling the cheaper one preserves more value.":
    !info.verified?"Check the live feed after rolling back. A replay alone can’t confirm recovery.":
    !result.passed?"Report the exact pair that froze in isolation.":
    "You proved the conflict, restored playback and kept the more valuable feature.";
  const timeline=r=>r.trace.map(s=>`<li><code>${esc(s.command)}</code> ${esc(s.observation)}</li>`).join("");
  return `<section class="air-report panel">
    <div class="eng-line"><h2>${auto?"Qwen finished the run":result.passed?"Broadcast saved":"Incident review"}</h2>
      <strong>${comparison}</strong></div>
    <p>${esc(note)}</p>
    ${run?`<div class="air-scores"><div>Qwen alone <b>${points(run)} · ${qwenStatus}</b></div>
      ${auto?"":`<div>Your run <b>${comparison} · ${delta>0?"+":""}${delta} pts</b></div>`}</div>`:`<p>Solo · Distinct cases solved in this benchmark · ${agentBench.progress("canary")}</p>`}
    ${Object.entries(result.checks).map(([k,v])=>`<div class="${v?"eng-ok":"eng-fail"}">${v?"✓":"✗"} ${esc(k)}</div>`).join("")}
    <div class="eng-controls">${run?`<button class="primary" data-retry>${auto?"Take over at turn 2":"Retry from turn 2"}</button>
      <button data-next>Next recording →</button>`:'<button data-repeat>Retry this case</button><button data-reset>Back to Qwen</button>'}
      <button data-solo>${run?"Try solo without hints":"Next solo case →"}</button></div>
    ${run && !auto ? `<p><a href="#/arena/canary/${run.seed%3+1}">Try a different premiere in Arena →</a> Start with all eight turns and compare your score with Qwen’s.</p>` : ""}
    <details><summary>${!run?"Review your decisions":intervention<0?"Review the recording":"Compare decisions from turn "+(intervention+1)}</summary>
    <div class="air-columns">${run?`<div><b>Qwen</b><ol>${timeline(run)}</ol></div>`:""}${auto?"":`<div><b>${run?"You + Qwen":"You"}</b><ol>${timeline(result)}</ol></div>`}</div></details>
  </section>`;
}

export async function renderPremiere(nav, handoff) {
  setCrumbs([["Practice","#/tasks"],["AI Engineering Gym",null]]);
  view.innerHTML=`<div class="studio eng air">
    <header class="studio-head"><h1>AI Engineering Gym</h1><a href="#/tasks">← Practice</a></header>
    <nav aria-label="Missions">${nav}</nav>
    <div role="status" class="eng-status">Opening the recording…</div><div data-desk></div>
    <footer>Free simulation · No model calls · <a href="#/tasks/benchmarks/canary">Try the benchmark from scratch →</a></footer>
  </div>`;
  const root=view.querySelector(".air"), desk=root.querySelector("[data-desk]"), status=root.querySelector("[role=status]");
  const evaluate=agentBench.practiceRunner(status);
  const key=(state.guest?"gymhub:guest:v1:":"gymhub:"+state.me.user.uid+":")+"premiere:v1";
  let rows, run, values, seed=1, trace, result, auto=false, busy=false, active=false, selection="", mode="replay", advice="";
  const selected=()=>flags.filter(f=>selection.includes(f)).join("");
  const proposed=()=>run.trace[1].command.at(-1);
  function nextSolo() {
    let number;
    try { number=Number(localStorage.getItem(key+":next")); } catch {}
    return Number.isInteger(number)&&number>=4&&number<=999999?number:4;
  }
  function open(number) {
    seed=number;
    run=recording(seed,rows);
    values=JSON.parse(run.context.slice(run.context.indexOf("{")));
    trace=run.trace.slice(0,1);
    active=auto=false;
    result=null;
    mode="replay";
    selection=advice="";
  }
  function save() {
    if (active) {
      const guided=!!run;
      const info=evidence(trace);
      const cleared=result?.passed&&!auto;
      const note=!result?"Resume at turn "+(trace.length+1)+". "+info.options.length+" possible pairs remain.":
        auto?"The recording used its rollback after one test. Take over and prove the pair before cutting a feature.":
        cleared&&guided?"You beat Qwen by "+Math.round((result.score-run.score)*100)+" percentage points. Try an unfamiliar case solo.":
        cleared?"You isolated the conflict independently and preserved the more valuable feature.":
        !info.proof?"You didn’t isolate a pair. Freeze a replay with exactly two features first.":
        !info.verified?"You found the pair. Reserve a turn to check the live feed.":
        "Compare the values of the two features before using your rollback.";
      engineeringGym.record("premiere",{seed,note,ongoing:!result,cleared,
        practice:result&&!auto&&!cleared?(!info.proof?"buzzer":"sunset"):null,
        status:auto?"Recording viewed":!result?(guided?"Takeover":"Solo"):cleared?(guided?"Takeover passed":"Solo passed"):"Review needed"});
    }
    try { localStorage.setItem(key,JSON.stringify({seed,commands:trace.map(s=>s.command),active,auto})); }
    catch { status.textContent="Browser storage unavailable. Finish in this tab."; }
  }
  function intro(info) {
    const f=proposed(), replay=trace[0].command.split(" ")[1];
    return `<section class="air-handoff panel">
      <div class="eng-line"><b>Qwen2.5 · Recorded run ${seed} of 3</b><small>Paused at turn 2</small></div>
      <h2>Stop the rollback</h2>
      <p>The premiere froze. Exactly two of six features break playback together. Qwen tested <b>${replay}</b> and the replay <b>${trace[0].observation==="Frozen"?"froze":"played"}</b>.</p>
      <div class="air-order"><code>rollback ${f}</code> Cut ${features[f]} · lose ${values[f]} value points</div>
      <p>You have one rollback. Would you let this go through?</p>
      <div class="eng-controls"><button class="primary" data-take>Take over</button><button data-finish>Let Qwen finish</button></div>
      <button class="air-link" data-question>Challenge the rollback</button>
      ${advice?`<p class="air-reply">Iris · Only ${info.options.filter(p=>p.includes(f)).length} of the ${info.options.length} possible pairs involve ${f}. What if the other features are enough to freeze the feed?</p>`:""}
    </section>`;
  }
  function consoleHTML(info,left) {
    const {options,disabled,verified,proof}=info;
    const s=selected(), n=frozenCount(options,s);
    const allow=mode==="replay"?s.length>=2:mode==="rollback"?s.length===1:mode==="submit"?s.length===2:true;
    const prompt=mode==="replay"?"Pick two or more features to test together. A replay won’t change the live feed.":
      mode==="rollback"?"Cut one feature from the live feed. You can’t undo this choice.":
      mode==="verify"?"Check what viewers see after the rollback.":"Select the two features you believe caused the freeze. This ends your run.";
    const action={replay:"Run replay",rollback:"Confirm rollback",verify:"Verify live feed",submit:"Submit pair"}[mode];
    const last=trace.at(-1);
    const remaining=1+Number(!verified)+Number(!disabled);
    return `<div class="air-columns">
      <section class="panel air-controls">
        <div class="air-tools" aria-label="Incident tools">${["replay","rollback","verify","submit"].map((m,i)=>
          `<button data-mode="${m}" aria-pressed="${mode===m}" ${m==="rollback"&&disabled || m==="verify"&&(!disabled||verified)?"disabled":""}>${["Replay","Rollback","Verify","Report"][i]}</button>`).join("")}</div>
        <p>${prompt}</p>
        ${mode==="verify"?"":`<div class="air-features">${flags.map(f=>`<button data-flag="${f}" aria-pressed="${s.includes(f)}">
          <b>${f}</b> ${features[f]} <small>${values[f]} pts</small></button>`).join("")}</div>`}
        <div class="air-outcomes">${mode==="replay"&&allow?`If frozen <b>${n} left</b> · If playing <b>${options.length-n} left</b>${!n||n===options.length?" · No new information":""}`:
          mode==="rollback"&&allow?`Lose ${values[s]} pts · Restores playback in ${options.filter(p=>p.includes(s)).length} of ${options.length} scenarios`:
          mode==="submit"&&!proof?"No isolated freeze on record.":""}</div>
        <button data-send class="primary" ${allow?"":"disabled"}>${action} ${s} · 1 turn</button>
        ${run&&mode==="replay"&&!proof?`<button class="air-link" data-hint>Ask Iris for a test</button>`:""}
        ${advice?`<p class="air-reply">${esc(advice)}</p>`:""}
        ${left<=remaining?`<p class="eng-fail">${left===1?"Last turn. Report now to score.":"Save a turn each for "+(disabled?"verification and reporting.":"rollback, verification and reporting.")}</p>`:""}
      </section>
      <section class="panel air-evidence">
        <div class="eng-line"><h3>${options.length} possible ${options.length===1?"pair":"pairs"}</h3><small>15 at the start</small></div>
        <div class="air-pairs">${pairs.map(p=>`<button data-pair="${p}" ${options.includes(p)?"":"disabled"} class="${mode==="replay"&&includes(s,p)?"inside":""}" aria-label="Select pair ${p}">${p}</button>`).join("")}</div>
        <small>${proof?"Confirmed freeze with "+proof+".":options.length===1?"One suspect left. Reproduce it with just that pair.":"A frozen replay keeps only pairs inside it. A playing replay rules them out."}</small>
        <h3>Incident log</h3>
        <ol reversed>${[...trace].reverse().map((step,i)=>`<li><code>${esc(step.command)}</code> ${esc(step.observation)}${run&&step===trace[0]?" · Qwen":""}</li>`).join("")}</ol>
        ${run&&last!==trace[0]?`<button data-undo>Rewind one turn</button>`:""}
      </section>
    </div>`;
  }
  function draw(focus) {
    const info=evidence(trace), left=agentTasks.limit-trace.length;
    const playing=info.verified==="playing", waiting=!!info.disabled&&!info.verified;
    const last=trace.at(-1) || {command:"All features on",observation:"Frozen"};
    desk.innerHTML=`<div class="air-top ${active?"air-active":""}">
      ${monitor(playing,waiting)}
      ${active?`<div class="air-brief">
        <div class="eng-line"><strong>${run?"Guided":"Solo"} · Case ${seed} · ${left} ${left===1?"turn":"turns"} left</strong><span>${info.disabled?"Cut "+info.disabled:"1 rollback left"}</span></div>
        <h2>${result?"Final feed":playing?"Back on air":waiting?"Rollback sent":info.verified?"Still frozen":"Save the premiere"}</h2>
        <p>Freeze a replay with exactly two features. Cut the cheaper one, verify the feed and report both letters.</p>
        <div class="air-latest"><code>${esc(last.command)}</code> → ${esc(last.observation)}</div>
      </div>`:intro(info)}
    </div>
    ${result?debrief(result,run,auto,info):active?consoleHTML(info,left):""}
    <div class="eng-line air-foot"><small>Simulated stream · ${run?"Qwen2.5-1.5B-Instruct recording · Iris uses a rule-based strategy":"Solo · No hints or rewinds · Pass two distinct cases to solve the benchmark"}</small>
      ${active&&!result?`<button data-reset>${run?"Restart recording":"Back to Qwen"}</button>`:!active?'<button data-solo>Try solo without hints</button>':""}</div>`;
    engineeringGym.pathPanel(root,"premiere");
    if (focus) {
      const target=desk.querySelector(focus);
      if (target) {
        if (target.tagName!=="BUTTON") target.tabIndex=-1;
        target.focus({preventScroll:true});
        if (focus===".air-top") target.scrollIntoView({block:"start"});
      }
    }
  }
  async function play(commands,finish=false,number=seed) {
    if (busy) return;
    busy=true;
    desk.inert=true;
    status.textContent="Checking the replay…";
    desk.querySelector(".air-top")?.scrollIntoView({block:"nearest"});
    try {
      const data=await evaluate({task:"canary",seed:number,commands});
      if (!root.isConnected) return;
      if (number>=4) {
        values=JSON.parse(data.context.slice(data.context.indexOf("{")));
        run=null;
        seed=number;
        if (data.result?.passed) agentBench.progress("canary",data.result);
        if (data.result) {
          try { localStorage.setItem(key+":next",String(seed===999999?4:seed+1)); } catch {}
        }
      } else if (data.context!==run.context || data.trace[0]?.observation!==run.trace[0].observation) throw Error("Recording and scorer disagree.");
      trace=data.trace;
      result=data.result;
      auto=!!run && finish;
      active=true;
      const info=evidence(trace);
      mode=trace.length===agentTasks.limit-1?"submit":info.disabled?info.verified?"submit":"verify":info.proof?"rollback":"replay";
      selection=mode==="submit"?info.proof:"";
      advice="";
      status.textContent="";
      desk.inert=false;
      save();
      draw(".air-top");
    } catch (e) {
      status.textContent=e.message+" No turn was used. Try again.";
      status.scrollIntoView({block:"center"});
    } finally { busy=desk.inert=false; }
  }
  desk.onclick=e=>{
    const b=e.target.closest("button");
    if (!b || b.disabled || busy) return;
    const d=b.dataset, cmds=trace.map(s=>s.command);
    advice="";
    if ("solo" in d) return play([],false,run?nextSolo():seed===999999?4:seed+1);
    if ("repeat" in d) return play([]);
    if ("finish" in d) return play(run.trace.map(s=>s.command),true);
    if ("send" in d) return play([...cmds,(mode+" "+selected()).trim()]);
    if ("undo" in d) return play(cmds.slice(0,-1));
    if ("question" in d) {
      advice="challenge";
      draw("[data-question]");
    } else if ("take" in d || "retry" in d || "next" in d || "reset" in d) {
      open(!run?1:"next" in d?seed%3+1:seed);
      active="take" in d || "retry" in d;
      status.textContent="";
      save();
      draw(".air-top");
    } else if ("hint" in d) {
      const {options}=evidence(trace);
      selection=suggest(options);
      advice=options.length===1?"Iris · Test "+selection+" on its own to confirm the freeze.":
        "Iris · Try "+selection+". At most "+Math.max(frozenCount(options,selection),options.length-frozenCount(options,selection))+" of the "+options.length+" pairs will remain. Adjust my test or run it.";
      draw("[data-hint]");
    } else if (d.mode || d.pair || d.flag) {
      if (d.mode) { mode=d.mode; selection=""; }
      if (d.pair) { if (mode!=="submit") mode="replay"; selection=d.pair; }
      if (d.flag) selection=selection.includes(d.flag)?selection.replace(d.flag,""):mode==="rollback"?d.flag:selection+d.flag;
      draw(d.mode?'[data-mode="'+mode+'"]':d.flag?'[data-flag="'+d.flag+'"]':'[data-pair="'+d.pair+'"]');
      if (d.pair) desk.querySelector(".air-controls").scrollIntoView({block:"nearest"});
    }
  };
  try {
    const raw=typeof offlineBench==="undefined"?await (await fetch("/static/agent-runs.jsonl")).text():offlineBench.recordings;
    if (!root.isConnected) return;
    rows=raw.trim().split(/\r?\n/).map(line=>JSON.parse(line));
    let saved;
    try { saved=JSON.parse(localStorage.getItem(key)); } catch {}
    // A shared link must never silently replace another unfinished case.
    if (handoff==="replay" || handoff==="rewind") {
      open(1);
      status.textContent="";
      const start = async ()=>{
        history.replaceState(null, "", "#/tasks/engineering/premiere");
        draw();
        if (handoff==="replay") await play([trace[0].command,"replay CEF"]);
        else {
          active=true;
          save();
          draw(".air-top");
        }
      };
      if (!saved?.active) return start();
      desk.innerHTML=`<section class="panel">
        <h2>You have a saved premiere</h2>
        <p>Starting from the landing page replaces the replay saved in this browser. Your training checks stay intact.</p>
        <div class="eng-controls"><a href="#/tasks/engineering/premiere">Open saved case</a>
          <button data-replace>Start from my decision</button></div></section>`;
      desk.querySelector("[data-replace]").onclick=start;
      return;
    }
    open([1,2,3].includes(saved?.seed)?saved.seed:1);
    status.textContent="";
    draw();
    const cmds=saved?.commands;
    if (saved?.active && Array.isArray(cmds) && cmds.length<=agentTasks.limit &&
        cmds.every(c=>typeof c==="string" && /^(replay [A-F]{2,6}|rollback [A-F]|verify|submit [A-F]{2})$/.test(c))) {
      if (Number.isInteger(saved.seed) && saved.seed>=4 && saved.seed<=999999) await play(cmds,false,saved.seed);
      else if (cmds[0]!==trace[0].command) return;
      else if (cmds.length>1) await play(cmds,saved.auto===true);
      else { active=true; draw(); }
    }
  } catch { status.textContent="Couldn’t open this recording. Reload or try a different mission."; }
}
