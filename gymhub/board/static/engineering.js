"use strict";

// The board and guest Python worker reconstruct the entire exercise from actions.
// Save only the action history, never trust an earlier grade as the current state.
const engineeringGym = (() => {
  const missions = agentTasks.missions;
  const ids = Object.keys(missions);
  const names = {iris:"Iris", theo:"Theo"};
  const followup = {buzzer:"canary", forecast:"reward", prefix:"flash"};
  const short = {buzzer:"Live voting", forecast:"Sales forecast", prefix:"Prefix cache"};
  const url = id => "#/tasks/engineering/" + id;
  const premiere = {title:"Stop the rollback", summary:"Qwen wants to cut a feature during a live premiere. Take over the controls or let the agent finish. Can you save the broadcast?",
    topic:"Team leadership", format:"Team simulation", difficulty:"medium", minutes:4, href:url("premiere")};
  const sunset = {title:"Race the Sunset", summary:"Direct two autonomous rovers before dark. Divide the search, respond to a dust storm and get both home on one battery.",
    topic:"Team leadership",format:"Team simulation",difficulty:"hard",minutes:8,href:url("sunset")};
  function tabs(current) {
    return [premiere,sunset].map(m=>`<a href="${m.href}" ${m.href===url(current)?'aria-current="page"':""}><b>${m.title}</b></a>`).join("")+
      ids.map((id,i)=>{
        const n=agentBench.progress(id);
        return `<a href="${url(id)}" ${id===current?'aria-current="page"':""}>
          <span>0${i+1}</span><b>${short[id]}</b><small>${n>=2?"✓ Solved":n+"/2"}</small></a>`;
      }).join("");
  }

  const tracks = {
    premiere:["Stop the rollback","Challenge the agent’s first decision", "Beat the recording or solve a solo incident."],
    sunset:["Race the Sunset","Resolve a resource conflict","Deliver the target with both rovers home without rewinding."],
    buzzer:["Live voting","Find a boundary case","Design tests that catch a defect and verify the fix."],
    forecast:["Sales forecast","Recheck changed assumptions","Design tests that respect the new prediction time and store policy."],
    prefix:["Prefix cache","Protect isolation under pressure","Design tests for cache identity and safe eviction."]
  };
  const scope=()=>state.guest?"gymhub:guest:v1:":"gymhub:"+state.me?.user?.uid+":";
  function readPath() {
    try {
      const raw=JSON.parse(localStorage.getItem(scope()+"leadership:v1"));
      const rows={};
      for (const id of Object.keys(tracks)) {
        const r=raw?.[id];
        if (r && typeof r.note==="string" && typeof r.status==="string" && Number.isInteger(r.seed)) rows[id]=r;
      }
      return rows;
    } catch { return {}; }
  }
  function record(id,{seed,status,note,cleared=false,ongoing=false,lab=false,practice}) {
    const rows=readPath();
    rows[id]={seed,status,note,ongoing,lab,practice,cleared:cleared||rows[id]?.cleared===true,at:Date.now()};
    try { localStorage.setItem(scope()+"leadership:v1",JSON.stringify(rows)); } catch {}
  }
  function pathPanel(root,id) {
    const rows=readPath(), list=Object.keys(tracks);
    const count=list.filter(k=>rows[k]?.cleared).length;
    const recent=list.filter(k=>rows[k]?.ongoing && k!==id).sort((a,b)=>rows[b].at-rows[a].at)[0];
    const current=rows[id];
    const focus=list.find(k=>k!==id&&k===current?.practice);
    const next=recent||focus||list.find(k=>!rows[k]?.cleared&&k!==id);
    let panel=root.querySelector(".eng-path");
    if (!panel) {
      panel=document.createElement("div");
      panel.className="eng-path";
      root.querySelector("nav").after(panel);
    }
    const open=panel.querySelector("details")?.open;
    panel.innerHTML=`<div class="eng-line"><details ${open?"open":""}><summary>Training path · ${count}/5 skills</summary>
      <ol>${list.map(k=>{
        const entry=rows[k];
        return `<li class="${entry?.cleared?"done":""}"><div>
          <b>${entry?.cleared?"✓ ":""}${tracks[k][1]}</b>
          <p>${tracks[k][2]}</p>
          ${entry?`<small>${esc(entry.status)} · Case ${entry.seed} · ${esc(entry.note)}</small>`:""}
        </div>${k===id?"<span>Here</span>":`<a href="${url(k)}">${entry?.ongoing?"Resume ":""}${tracks[k][0]} →</a>`}</li>`;
      }).join("")}</ol>
      <small>Progress stays in this browser. Replays and preset tests are practice. Complete a test design case from the start to earn its check.</small>
    </details>
    ${next?`<a href="${url(next)}">${recent?"Resume":"Up next"} · ${tracks[next][0]} →</a>`:count===5?"<b>All five skills complete</b>":"<b>Final skill</b>"}</div>`;
    const result=root.querySelector(".eng-result,.sun-report,.air-report");
    if (result && current && !result.querySelector(".eng-coach")) {
      const onward=focus||list.find(k=>k!==id&&!rows[k]?.cleared);
      result.insertAdjacentHTML("beforeend",`<div class="eng-coach"><b>${esc(current.status)}</b>
        <p>${esc(current.note)}</p>
        ${onward&&(current.cleared||focus)?`<a href="${url(onward)}">Practice next · ${tracks[onward][1]} →</a>`:""}
        ${ids.includes(id)&&!current.lab?'<button data-mode="lab">Try test design</button>':""}</div>`);
    }
  }
  function reviewProgress(task,seed,{team,trace,result},guided,lab) {
    const passed=result?.passed;
    const risky=trace.findIndex(t=>t.command.startsWith("approve ")&&!t.tested);
    const weak=trace.findIndex((t,i)=>{
      if (!t.command.startsWith("probe ")||!t.tested) return false;
      const role=t.command.split(" ")[1];
      const next=trace.slice(i+1).find(e=>e.changed_role===role||e.command.startsWith("revise "+role+" ")||e.command.startsWith("probe "+role+" "));
      return next?.observation.startsWith("Fail");
    });
    const note=!result?"Resume at turn "+(trace.length+1)+" with "+(lab?"your own inputs.":"preset tests."):
      passed&&!lab?"You verified the release with preset tests. Now choose an input that would expose the same defect.":
      passed&&guided?"Your replay passed. Retry from the beginning without rewinding.":
      passed?"You reproduced a defect and checked the revised patch with the same input.":
      weak>=0?"A passing input on turn "+(weak+1)+" missed a later failure. Replay it and change one input.":
      risky>=0?"You approved without a passing check on turn "+(risky+1)+". Verify the revision first.":
      !team.reproduced?"The original defect went unproven. Try a boundary input before changing either patch.":
      lab&&!team.retested?"Run the failing input again on a corrected patch before integration.":
      team.changed?"Keep the unaffected test. Recheck the new requirement before approving.":
      "Leave one turn each for integration and submission.";
    const practice=!result||passed?null:risky>=0?"premiere":!team.reproduced?"buzzer":
      team.changed?"forecast":result.status==="turn_limit"?"sunset":null;
    record(task,{seed,lab,note,ongoing:!result,cleared:passed&&lab&&!guided,practice,
      status:!result?(lab?"Test design":"Preset tests"):passed?(guided?"Replay passed":lab?"Skill verified":"Preset passed"):"Review needed"});
  }
  function items() {
    const rows=readPath();
    return [sunset,premiere, ...ids.map((id,i)=>({...missions[id],topic:"Team leadership",format:"Team simulation",
      difficulty:["easy","medium","hard"][i], minutes:[6,9,12][i], href:url(id),
      solved:agentBench.progress(id)>=2}))].map(item=>{
        const row=rows[item.href.split("/").at(-1)];
        return row?{...item,solved:item.solved||row.cleared,summary:(row.ongoing?"Resume case "+row.seed+" · ":"")+item.summary}:item;
      });
  }

  const fields={
    clock:[["Phone timestamp",0,9999,0]],
    gate:[["Milliseconds from close",-10,10,-1]],
    window:[["Sales today",0,99,0],["Sales tomorrow",0,99,0]],
    split:[["Day relative to cutoff",-1,1,1],["Store",["Existing","Held out"],1]],
    key:[["Tenant",["Same","Different"],0],["Model",["Same","Different"],0]],
    evict:[["Oldest block P",["Idle","Pinned"],0],["Middle block Q hits",0,9,1]]
  };
  function experiment(team,role,trace) {
    const events=trace.filter(t=>t.command.split(" ")[1]===role&&t.command.startsWith("probe "));
    const last=events.at(-1), example=team.examples[role], checked=team.probes[role];
    const args=example || (last?last.command.split(" ").slice(2).map(Number):[]);
    const retest=example&&team.revisions[role]>1&&checked==null;
    const controls=fields[role].map(([label,min,max,initial],i)=>{
      const v=args[i]??(Array.isArray(min)?max:initial);
      const field=Array.isArray(min)?`<select>${min.map((label,j)=>`<option value="${j}" ${v===j?"selected":""}>${label}</option>`).join("")}</select>`:
        `<input required type="number" min="${min}" max="${max}" step="1" value="${v}">`;
      return `<label>${label}${field}</label>`;
    }).join("");
    const hint={key:"The two requests use identical tokens.",evict:"P, Q, R from oldest to newest. Hits start at 0 for P and 2 for R. Ties favor the older block.",
      clock:"Enter the raw value sent by the phone.",gate:"Zero means exactly at close.",window:"Earlier sales were 2 and 3. Today is day 2.",split:"Zero is the cutoff day."}[role];
    return `<form class="eng-experiment" data-probe="${role}">
      <small>${hint}</small>${controls}
      <button type="submit">${retest?"Retest failing input":"Test this input"} · 1 turn</button>
      ${last&&checked!=null?`<div class="eng-observation ${checked?"":"miss"}"><b>${names[team.owner[role]]} · r${team.revisions[role]}</b>
        <p>${esc(last.observation)}</p>${checked===false?"My patch still has a known failure. What should I change?":
          example&&example.join(" ")===last.command.split(" ").slice(2).join(" ")?"The failing input now passes. Check the rest of my change before approval.":"One example passed. What would break this patch?"}</div>`:""}
      ${retest?"<small>Loaded the original failing input. Run it again to check the correction.</small>":""}
    </form>`;
  }

  function card(spec, team, role, ended, lab, trace) {
    const owner = team.owner[role], revision = team.revisions[role], patch = team.patches[role];
    const checked = team.probes[role], accepted = team.approved.includes(role);
    const name = owner ? names[owner] : "Unassigned";
    const test = spec.tests[role];
    const options = owner ? Object.entries(spec.choices[role]).filter(([key])=>key!==patch) : [];
    return `<article class="eng-card" data-role="${role}">
      <div class="eng-line"><span class="eng-agent ${owner||""}">${owner ? name[0] : "+"}</span>
        <div><strong>${name}</strong><small>${owner ? "Revision "+revision : "Choose an agent"}</small></div>
        <span class="spacer"></span>${accepted ? '<b class="eng-ok">✓ Approved</b>' : ""}</div>
      <h3>${esc(spec.roles[role])}</h3>
      ${!owner ? `<div class="eng-controls">${Object.entries(names).map(([agent,label])=>
        `<button data-command="assign ${agent} ${role}" ${Object.values(team.owner).includes(agent)||ended ? "disabled" : ""}>Assign ${label}</button>`).join("")}</div>` :
        `<pre><code>${esc(spec.choices[role][patch])}</code></pre>
         <div class="eng-line"><small>${lab?"Your test · r"+revision:esc(test)}</small>
         <b class="${checked===true ? "eng-ok" : checked===false ? "eng-fail" : ""}">${checked===true?"Passed":checked===false?"Failed":"Untested"}</b></div>
         ${ended ? "" : `${lab?experiment(team,role,trace):""}<div class="eng-controls">
           ${lab?"":`<button data-command="probe ${role}">Run test</button>`}
           <button data-command="approve ${role}" ${accepted?"disabled":""}>Approve</button>
         </div>
         <details><summary>Request a revision</summary>
           <small>Choose the replacement code. This clears the old test, approval and integration result.</small>
           ${options.map(([key,code])=>`<button data-command="revise ${role} ${key}"><code>${esc(code)}</code></button>`).join("")}
         </details>`}`}
    </article>`;
  }

  function advice(team, spec, ended) {
    const roles = Object.keys(spec.roles);
    if (!roles.every(role=>team.owner[role])) return "Assign one part to each agent. You have the final say on what ships.";
    const failed = roles.find(role=>team.probes[role]===false);
    if (failed) return spec.tips[failed];
    if (!team.reproduced) return ended || team.changed
      ? "Revisit the first decision to change a patch or run integration. Test the original proposals before changing them."
      : "Find a failing test before asking for a fix. Without a reproduction, you can’t prove what changed.";
    if (team.lab&&!team.retested) return "Run an original failing input against the corrected patch before the requirements change.";
    if (roles.some(role=>team.probes[role]!==true)) return "Check the current code for both parts. A revision or a new requirement can invalidate a passing test.";
    if (team.integrated!==true) return "Replay both changes together under the latest requirements.";
    if (team.approved.length<2) return "Review both current revisions and approve the ones you trust.";
    return ended ? "Compare your investigation with a fresh case. Which tests will you run first?" : "Review the evidence before submitting. The final check uses new inputs.";
  }

  function debrief(spec, result, team) {
    const trace = result.trace;
    const update = trace.findIndex(step=>step.changed_role);
    const firstFailure = trace.findIndex(step=>step.command.startsWith("probe ") && step.observation.startsWith("Fail"));
    const role = index=>trace[index].command.split(" ")[1];
    let turn, note;
    if (!team.reproduced) {
      turn = trace.findIndex(step=>/^(revise |integrate$|submit$)/.test(step.command));
      note = "Get evidence first. Test both original proposals while you still have the original requirements.";
    } else if (result.passed && update>=0) {
      turn = update;
      note = "The client changed one requirement. Which agent’s test still applied, and which needed a new input?";
    } else if (result.passed) {
      turn = firstFailure;
      note = names[team.owner[role(turn)]] + " proposed a patch that failed this test. What input would have made the defect invisible?";
    } else {
      turn = trace.findIndex(step=>step.command.startsWith("approve ") && step.tested===false);
      if (turn>=0) note = "You approved " + names[team.owner[role(turn)]] + "’s patch without a passing test for that revision. Test before signing off.";
      else if (update>=0) {
        turn = update;
        note = "Compare the two versions of the requirements. Keep the unaffected work and recheck the part that changed.";
      } else {
        turn = firstFailure;
        note = spec.tips[role(turn)];
      }
    }
    if (turn<0) return "";
    return `<div class="eng-debrief"><h3>Review turn ${turn+1}</h3>
      <p>${esc(trace[turn].observation)}</p><p>${esc(note)}</p>
      <button data-rewind="${turn}">Replay this decision</button></div>`;
  }

  function report(task, result, team) {
    const spec = missions[task], next = ids[ids.indexOf(task)+1];
    const passed = result.passed;
    const feedback = result.status==="turn_limit" ? "Reserve the final turn for submission. " : "";
    return `<section class="eng-result panel" tabindex="-1">
      <div class="studio-head"><h2>${passed ? "Release verified" : result.status==="turn_limit" ? "Turn limit reached" : "Review your release"}</h2>
        <strong>${Math.round(result.score*100)}%</strong></div>
      <p>${esc(feedback+advice(team,spec,true))}</p>
      ${Object.entries(result.checks).map(([label,ok])=>`<div class="${ok?"eng-ok":"eng-fail"}">${ok?"✓":"✗"} ${esc(label)}</div>`).join("")}
      ${debrief(spec,result,team)}
      <div class="eng-controls">
        <button data-retry>Retry this case</button><button class="primary" data-next>New case</button>
        ${next && passed ? `<a href="${url(next)}">Next mission →</a>` : ""}
        <a href="#/tasks/benchmarks/${followup[task]}">Try a related benchmark →</a>
      </div>
    </section>`;
  }

  async function render(requested, handoff) {
    if (requested==="prefix" && handoff!=="lab") {
      const here = location.hash;
      const {renderPrefix} = await import("./prefix.js");
      if (here===location.hash) renderPrefix(scope()+"prefix-guide:v1");
      return;
    }
    if (!requested || requested==="premiere" || requested==="sunset") {
      const here=location.hash;
      const renderMission=requested==="sunset"?(await import("./sunset.js")).renderSunset:(await import("./premiere.js")).renderPremiere;
      if (location.hash===here) await renderMission(tabs(requested||"premiere"), handoff);
      return;
    }
    const task = Object.hasOwn(missions,requested) ? requested : ids.find(id=>agentBench.progress(id)<2) || ids[0];
    const spec = missions[task], roles = Object.keys(spec.roles);
    const key = scope()+"engineering:v1:"+task;
    let seed=1, commands=[], busy=false, stored=true, guided=false, lab=false;
    const slot=()=>key+(lab?":lab":"");
    const limit=()=>spec.limit+(lab?4:0);
    function loadCase() {
      seed=1; commands=[]; guided=false;
      try {
        const saved = JSON.parse(localStorage.getItem(slot()));
        if (saved && Number.isInteger(saved.seed) && saved.seed>=1 && saved.seed<=999999 &&
            Array.isArray(saved.commands) && saved.commands.length<=limit() &&
            saved.commands.every(c=>typeof c==="string" && /^[a-z0-9 -]{1,60}$/.test(c))) {
          seed=saved.seed;
          commands=saved.commands;
          guided=saved.guided===true;
        }
      } catch { stored=false; }
    }
    try { lab=localStorage.getItem(key+":mode")==="lab"; } catch { stored=false; }
    loadCase();
    setCrumbs([["Practice","#/tasks"],["AI Engineering Gym",null]]);
    view.innerHTML = `<div class="studio eng">
      <header class="studio-head"><h1>AI Engineering Gym</h1>${task==="prefix"?'<a href="#/tasks/engineering/prefix">Guided walkthrough →</a>':""}<a href="#/tasks/review/${task}">Compare solo and team runs →</a><a href="#/tasks">← Practice</a></header>
      <nav aria-label="Missions"></nav>
      <section class="eng-brief">
        <div class="studio-kicker">Mission 0${ids.indexOf(task)+1} · ${esc(spec.track)}</div>
        <h2>${esc(spec.title)}</h2><p>${esc(spec.summary)}</p>
        <div class="eng-line"><span>2 simulated agents</span><span data-limit></span><span>Free practice</span></div>
      </section>
      <div role="status" class="eng-status"></div>
      <div data-content></div>
      <footer><span data-storage></span> Pass two different cases to mark this mission solved.
        <details><summary>Run the same mission with your agent</summary>
          <p>Download the <a href="/browser/agent_bench.py" download="agent_bench.py">standalone runner</a>.
          Start it in your MCP client and use the brief and act tools. Your own model provider may charge for inference.</p>
          <code data-cli></code></details>
      </footer>
    </div>`;
    const root=view.querySelector(".eng"), get=sel=>root.querySelector(sel);
    const status=get("[role=status]"), content=get("[data-content]");
    const evaluate=agentBench.practiceRunner(status);
    function nav() {
      get("[data-limit]").textContent=limit()+" turns";
      get("nav").innerHTML=tabs(task);
      pathPanel(root,task);
      get("[data-cli]").textContent="python3 agent_bench.py --mcp --task "+task+" --seed "+seed;
      get("[data-storage]").textContent=stored ? "Progress stays in this browser." : "Browser storage unavailable.";
    }
    function intro() {
      content.innerHTML=`<section class="eng-start panel">
        <div class="eng-modes"><button data-mode="preset" aria-pressed="${!lab}">Preset tests</button>
        <button data-mode="lab" aria-pressed="${lab}">Design your own tests</button></div>
        <h2>${lab?"Which input will expose the defect?":"Build the release together"}</h2>
        ${lab?"<p>Choose the input yourself. A pass can hide a bug. Reproduce a failure, then run the same example on a corrected revision. Each mode saves its own progress.</p>":""}
        <ol><li>Give Iris and Theo one part each. Run tests to expose a defect.</li>
        <li>Ask for a specific code change. Check the new revision and replay the combined result.</li>
        <li>Approve both final patches and submit. Each action uses one turn.</li></ol>
        ${task==="buzzer"?"":"<p>The client will change one requirement after your first integration test.</p>"}
        <div class="eng-controls"><button class="primary" data-start>${commands.length || guided?"Resume case":"Start case"} ${seed}</button>
        ${commands.length || guided?'<button data-reset>Start over</button>':""}
        <small>${state.guest?"First use downloads browser Python. ":""}No model calls or workspace charges.</small></div>
      </section>`;
    }
    function draw({team,trace,result}) {
      const remaining=limit()-trace.length;
      const last=trace.at(-1);
      const changed=last?.changed_role;
      const ready=Object.keys(team.owner).length===2;
      content.innerHTML=`${guided?'<p class="eng-guided">Guided retry · Retry the whole case for independent credit.</p>':""}
        ${task==="prefix" && lab && !result ? `<p class="eng-objective"><b>Your team’s goal</b> · Make cache reuse and memory eviction work together. Reproduce a failure, fix it and rerun the same input. After integration, adapt to the client’s new requirement and pass the unseen tests.</p>` : ""}
        ${lab?`<div class="eng-labline"><b>Test design</b><span>${team.retested?"✓ Failing input passed after revision":team.reproduced?"Failure found · Retest after revision":"Find a counterexample"}</span>
          ${!result&&trace.length?'<button data-rewind="'+(trace.length-1)+'">Undo · guided retry</button>':""}</div>`:""}
        ${result?report(task,result,team):""}
        <section class="eng-contract ${changed?"eng-change":""}"><div>
          <b>${team.changed?"Updated requirements":"Requirements"}</b>
          <p>${esc(team.contract)}</p></div>
          <div><strong>${remaining} / ${limit()}</strong><small>turns left · case ${seed}</small>
          <meter min="0" max="${limit()}" value="${remaining}" aria-label="Remaining turns"></meter></div></section>
        <div class="eng-body"><div>
          <div class="eng-pair">${roles.map(role=>card(spec,team,role,!!result,lab,trace)).join("")}</div>
          <section class="eng-release panel">
            <div class="eng-line"><h3>Integration</h3>
              <b class="${team.integrated===true?"eng-ok":team.integrated===false?"eng-fail":""}">${team.integrated===true?"Passed":team.integrated===false?"Failed":"Pending"}</b></div>
            ${!result?`<p>${remaining===1?"Last turn. Submit now to score this case.":esc(advice(team,spec))}</p>
              <div class="eng-controls"><button data-command="integrate" ${!ready?"disabled":""}>Run integration</button>
              <button class="primary" data-command="submit">Submit release</button><button data-mode="${lab?"lab":"preset"}">Save &amp; switch mode</button></div>`:""}
          </section>
        </div>
        <section class="eng-log panel"><div class="eng-line"><h3>Decision log</h3><small>Latest first</small></div>
          ${result ? "<p>Return to a decision and try another approach with the turns you had left.</p>" : ""}
          <ol reversed>${[...trace].reverse().map((step,i)=>`<li><code>${esc(step.command)}</code><p>${esc(step.observation)}</p>
            ${result ? `<button class="small-button" data-rewind="${trace.length-1-i}">Retry from turn ${trace.length-i}</button>` : ""}</li>`).join("")}</ol>
          ${trace.length?"":"<p>Agent proposals and test results will appear here.</p>"}
        </section></div>`;
      if (result) get(".eng-result").focus();
      else if (changed) get(".eng-contract").scrollIntoView({block:"center"});
      else if (last) {
        const target = get('[data-role="'+last.command.split(" ").at(-1)+'"]') ||
          get('[data-role="'+last.command.split(" ")[1]+'"]') || get(".eng-release");
        target.tabIndex=-1;
        target.focus({preventScroll:true});
      }
      return result?"Trial complete.":last?.observation||"Assign one part to each agent.";
    }
    async function play(next, number, rehearsal=guided) {
      if (busy) return;
      const rewinding = rehearsal && next.length<commands.length;
      busy=content.inert=true;
      status.textContent="Checking…";
      try {
        const data=await evaluate({task,seed:number,commands:next});
        if (!root.isConnected) return;
        seed=number;
        commands=next;
        guided=rehearsal;
        try { localStorage.setItem(slot(),JSON.stringify({seed,commands,guided})); }
        catch { stored=false; }
        if (!guided && data.result?.passed) agentBench.progress(task,data.result);
        reviewProgress(task,seed,data,guided,lab);
        nav();
        content.inert=false;
        status.textContent=draw(data);
        pathPanel(root,task);
        if (rewinding) get(".eng-contract").scrollIntoView({block:"center"});
      } catch (err) {
        status.textContent=err.message+" No turn was used.";
      } finally { busy=content.inert=false; }
    }
    content.onsubmit=e=>{
      e.preventDefault();
      const role=e.target.dataset.probe;
      if (!role || busy) return;
      const args=Array.from(e.target.querySelectorAll("input,select"),field=>Number(field.value));
      play([...commands,["probe",role,...args].join(" ")],seed);
    };
    content.onclick=e=>{
      const button=e.target.closest("button");
      if (!button || button.disabled || busy) return;
      if (button.dataset.mode) {
        lab=button.dataset.mode==="lab";
        try { localStorage.setItem(key+":mode",lab?"lab":"preset"); } catch { stored=false; }
        loadCase(); nav(); intro();
        get('[data-mode="'+button.dataset.mode+'"]').focus();
      }
      else if (button.dataset.command) play([...commands,button.dataset.command+(lab&&!commands.length&&button.dataset.command.startsWith("assign ")?" lab":"")],seed);
      else if (button.hasAttribute("data-rewind")) play(commands.slice(0,Number(button.dataset.rewind)),seed,true);
      else if (button.hasAttribute("data-next")) play([],seed%999999+1,false);
      else if (button.hasAttribute("data-start")) play(commands,seed);
      else if (button.hasAttribute("data-retry") || button.hasAttribute("data-reset")) play([],seed,false);
    };
    nav();
    intro();
  }
  return {render, items, record, pathPanel};
})();
