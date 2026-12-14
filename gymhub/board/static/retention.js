// Structured, private exercises. Delayed families are never returned by the practice generator.
const DAY=86400000;
const criteria=["Prediction","Reason","Correction","Regression test"];
export const tasks={
  7:{
    family:"calibration-v1",title:"Calibrate a sensor table",
    intro:"Each row is a sensor and each column is a reading. Add one calibration offset to every reading of the corresponding sensor. The current code runs.",
    code:`readings = np.array([[2, 4, 6],
                     [1, 3, 5],
                     [5, 7, 9]])
offset = np.array([10, 20, 30])
out = readings + offset`,
    q:"What value does the current code give for out[1, 2] (zero-based)?",
    answer:35,
    choices:[
      ["Offsets are selected by row.","The offset axis lines up with the columns.","NumPy flattens the table before addition."],
      ["readings + offset[:, None]","readings + offset[None, :]","readings + offset.sum()"],
      ["Check only the output shape.","Use identical offsets and check a diagonal value.","Use a zero table and distinct offsets. Check every row is constant and equals its offset."]
    ],
    correct:[1,0,2],
    hint:"Track which index changes when you move one cell to the right.",
    why:"The last axis selects 30, so 5 becomes 35. The intended value is 25. Adding a singleton column makes each row use its own offset. A square fixture with distinct offsets catches the silent error."
  },
  30:{
    family:"video-v1",title:"Filter a video batch",
    intro:"Two clips each contain three frames of two rows and four pixels. Each clip has its own four-column keep mask. Every frame and row in that clip should use the same mask. Zero means hidden.",
    code:`# axes: clip, frame, row, column
pixels = np.full((2, 3, 2, 4), 9)
keep = np.array([[1, 0, 1, 0],
                 [0, 1, 0, 1]])
out = np.where(keep, pixels, 0)`,
    q:"What is out[1, 0, 0, 0] in the current output (zero-based)?",
    answer:9,
    choices:[
      ["The first mask axis selects frames.","Each clip selects its own mask.","The first mask axis selects rows, which happen to equal the clip count."],
      ["keep[:, :, None, None]","keep[:, None, None, :]","keep[None, None, :, :]"],
      ["Check both clips and every row with opposite masks, then repeat with five rows.","Check only the output dimensions.","Use one shared mask for every clip and compare the sums."]
    ],
    correct:[2,1,0],
    hint:"Write the four axis names above the array. Which two are aligned to the keep array?",
    why:"Row zero uses the first mask even in clip one. The first column therefore keeps 9 instead of 0. A (clip, 1, 1, column) mask keeps the clip axis in place. Different masks and a different row count expose both failure modes."
  }
};
const date=ms=>new Date(ms).toLocaleString(undefined,{month:"short",day:"numeric",hour:"numeric",minute:"2-digit"});
const delay=ms=>(ms/DAY).toFixed(1)+" days";
function verdict(x) {
  if (!x) return "";
  if (x.skip) return "Skipped";
  if (!x.bits) return "Opened · practice only on return";
  if (x.help) return "With hint";
  if (x.reported) return "Reported prior exposure or help";
  if (x.seen) return "Previously seen";
  return x.bits.every(Boolean) ? "Independent first pass" : "Unassisted first attempt";
}

export function pilotSnapshot(data,now=Date.now()){
  // Explicit allowlist. Never include account, plan, tokens, calendar dates or learner input.
  if (!["same","spaced"].includes(data.arm)) return null;
  const age=Math.floor((now-data.start)/DAY);
  const seconds=n=>Number.isSafeInteger(n) && n>=0 ? n : null;
  return {v:1,arm:data.arm,age,baseline:data.baseline===true,initial:seconds(data.initial),
    practice:data.practice,returned:data.returned===true,visits:[0,1].map(day=>{
      const v=data.visits?.[day];
      return {status:v ? v.skip?"skip":"submitted" : age>day?"missed":"pending",
        help:!!v?.help,seconds:seconds(v?.seconds),correct:v?.ok===true};
    }),
    checks:[7,30].map(day=>{
      const c=data.checks.find(x=>x.day===day);
      const helped=!!(c?.help || c?.reported);
      const status=c?.skip?"skip":c?.bits ? helped?"assisted":c.seen?"seen":c.bits.every(Boolean)?"pass":"miss" :
        age>=(day===7?30:37)?"missed":"pending";
      return {day,status,helped,score:c?.bits ? c.bits.filter(Boolean).length : null,seen:!!c?.seen,seconds:seconds(c?.seconds),
        delay:c?.bits ? (c.at-data.start)/DAY:null,sincePractice:c?.bits ? (c.at-c.prior)/DAY:null};
    })};
}

export function renderRetention(){
  const skills=studySkills;
  const account=state.guest ? "guest" : state.me?.user?.uid;
  const here=location.hash;
  setCrumbs([["Plans","#/plans"],["Delayed checks",null]]);
  view.innerHTML='<div class="plans retention"></div>';
  const root=view.firstElementChild;
  const el=selector=>root.querySelector(selector);
  let clock;
  const valid=()=>root.isConnected && here===location.hash && (state.guest?"guest":state.me?.user?.uid)===account;
  function show(body) {
    clock?.stop();
    root.innerHTML=`<div class="studio-head"><h1 tabindex="-1">Delayed checks</h1><a href="#/plans">My plans</a></div>
      <p role="alert" hidden></p>${body}`;
    el("h1").focus({preventScroll:true});
  }
  function warn() {
    const status=el('[role="alert"]');
    status.hidden=false;
    status.textContent="Couldn’t save on this device. Enable browser storage to record a check.";
  }
  function stale() {
    if (valid()) show('<p role="status">This check changed in another tab or its time window ended. <a href="#/plans">Return to plans</a> to refresh.</p>');
    return false;
  }
  function trialPanel(data){
    // The same two items and time allowance, with the target item in opposite visits.
    if (!["same","spaced"].includes(data.arm)) return;
    const host=el("[data-trial]");
    const visits=Array.isArray(data.visits)?data.visits:[];
    const now=Date.now();
    const day=Math.floor((now-data.start)/DAY);
    const available=(day===0 || day===1) && !visits[day];
    const target=day===Number(data.arm==="spaced");
    host.innerHTML=`<h2>Spacing pilot · ${data.arm==="same"?"Same day":"Next day"}</h2>
      <p>Two visits with a two-minute allowance each. Return tomorrow for the second practice.</p>
      ${[0,1].map(i=>`<p>Visit ${i+1} · ${visits[i] ? (visits[i].skip?"Skipped":visits[i].ok?"Correct":"Missed")+
        " · "+Number(visits[i].seconds)+" s"+(visits[i].help?" · hint used":"") : day>i?"No follow-up":day===i?"Ready":"Upcoming"}</p>`).join("")}
      ${available?'<button data-visit>Open practice</button>':""}`;
    host.insertAdjacentHTML("beforeend",'<button data-export>Download pilot summary</button> <small>Local JSON with timing, assignment, help and outcomes. No account or answers.</small>');
    el("[data-export]").onclick=()=>{
      if (!valid()) return;
      const latest=skills.retention();
      if (!latest || latest.start!==data.start || latest.arm!==data.arm) return stale();
      const a=document.createElement("a");
      a.href=URL.createObjectURL(new Blob([JSON.stringify(pilotSnapshot(latest))],{type:"application/json"}));
      a.download="gymhub-pilot.json";
      a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),1000);
    };
    if (!available) return;
    el("[data-visit]").onclick=()=>{
      host.innerHTML=`<form><h3>Predict the result</h3>
        <pre>${target ? "a = np.ones((2, 1))\nb = np.ones((1, 5))\n(a * b).size" : "x = np.arange(12)\nx[1:10:2].size"}</pre>
        <label>How many values?<input name="count" type="text" inputmode="numeric" pattern="[0-9]+" required maxlength="6"></label>
        <button type="button" data-guide>Hint</button><p role="status"></p>
        <button class="primary">Check prediction</button> <button type="button" data-pass>Skip</button></form>`;
      const form=host.querySelector("form");
      const timing=skills.activeClock();
      const hint=target?"Match the final dimensions and expand singleton axes.":"Begin at 1, take every second value and stop before 10.";
      const reason=target?"Two rows times five columns gives 10 values.":"The selected indices are 1, 3, 5, 7 and 9.";
      function save(fn){
        const current=skills.retention();
        if (!valid() || current?.start!==data.start || current.arm!==data.arm ||
            Math.floor((Date.now()-current.start)/DAY)!==day || current.visits?.[day]) return stale();
        fn(current);
        if (!skills.putRetention(current)) {warn();return false;}
        return true;
      }
      el("[data-guide]").onclick=()=>{
        if (save(c=>c.hintedVisit=day)) host.querySelector("p").textContent=hint;
      };
      function finish(skip){
        const time=timing.read();
        const ok=Number(form.elements.count.value)===(target?10:5);
        if (!save(c=>{
          c.visits??=[];
          c.visits[day]={...time,ok:!skip && ok,skip,help:c.hintedVisit===day,at:Date.now()};
          c.practice+=time.seconds;
          if (target && !skip) c.last=Date.now();
        })) return;
        timing.stop();
        host.innerHTML=`<p role="status">${skip?"Skipped":(ok?"Correct. ":"Review. ")+reason}</p><button>Back to results</button>`;
        host.querySelector("button").onclick=dashboard;
      }
      form.onsubmit=e=>{e.preventDefault();finish(false);};
      el("[data-pass]").onclick=()=>finish(true);
    };
  }
  function dashboard() {
    const data=skills.retention();
    if (!data) {
      const marks=skills.read().filter(x=>x.topic==="broadcast" && x.firstAt>0 && x.family!=="placement" && x.firstAt<=Date.now())
        .sort((a,b)=>a.firstAt-b.firstAt);
      const first=marks[0];
      const eligible=first && Date.now()-first.firstAt<DAY;
      show(`<section class="panel">
        <span class="eyebrow">Optional · NumPy broadcasting</span>
        <h2>Can you use the idea a month later?</h2>
        <p>Take two five-minute checks in new settings, 7 and 30 days after your first recorded practice. Each asks you to predict, explain, fix and test.</p>
        <p>First attempts, use of help and active time stay in this browser. No grade, model call or account upload. You can remove your results at any time.</p>
        ${first ? `<p>First recorded practice · ${date(first.firstAt)}</p>${eligible ? '<p><label><input type="checkbox" data-compare> Join a private spacing comparison</label> Add two two-minute practices today and tomorrow. A random draw chooses which visit repeats the target skill. Also record whether you check another broadcasting exercise after 24 hours. Results stay on this browser.</p>' : ""}<button class="primary" data-enroll>Schedule my checks</button>` :
          '<p>Start with a shape prediction. Check an answer, then come back here to schedule your follow-ups.</p><a class="button primary" href="#/plans/practice/broadcast/1">Practice first →</a>'}
        </section>`);
      if (first) el("[data-enroll]").onclick=()=>{
        if (!valid() || skills.retention()) return stale();
        if (!skills.putRetention({v:1,start:first.firstAt,last:Math.max(...marks.map(x=>x.lastAt||x.firstAt)),
          arm:el("[data-compare]")?.checked ? (crypto.getRandomValues(new Uint8Array(1))[0]%2?"same":"spaced") : null,
          baseline:first.first,initial:first.seconds,plan:first.plan,practice:0,checks:[]})) return warn();
        dashboard();
      };
      return;
    }
    const due=skills.dueCheck(data);
    const card=day=>{
      const x=data.checks.find(c=>c.day===day);
      const deadline=data.start+day*DAY;
      const missed=day===7 && Date.now()>=data.start+30*DAY && !x?.bits && !x?.skip;
      const label=missed ? "Missed follow-up" : verdict(x) || (due===day ? "Due now" : "Upcoming");
      return `<section class="panel">
        <span class="eyebrow">Day ${day} · ${date(deadline)}</span>
        <h2>${label}</h2>
        ${due===day ? `<p>Allow five minutes. Open before reviewing notes. Leaving or reloading after opening marks the next attempt as previously seen.</p>
          <button class="primary" data-start>${x ? "Continue as practice" : "Start check"}</button>
          <button data-skip>Skip this check</button>` : ""}
        ${x?.bits ? `<p><strong>${x.bits.filter(Boolean).length} of 4</strong> · ${Number(x.seconds)} s active${x.idle?" · idle time excluded":""}</p>
          <ul>${criteria.map((c,i)=>`<li>${c} · ${x.bits[i]?"Correct":"Review"}</li>`).join("")}</ul>
          <p>${delay(x.at-data.start)} since initial practice · ${delay(x.at-x.prior)} since last practice</p>
          <details><summary>See the reasoning</summary><p>${tasks[day].why}</p></details>` : ""}
        </section>`;
    };
    show(`<p>First practice · ${date(data.start)}. Recorded practice since scheduling · ${data.practice} s active. Assessment time is reported separately.</p>
      <div class="retention-grid">${card(7)}${card(30)}</div>
      <div data-trial></div>
      <p>Only a fresh first attempt with all four parts correct and no recorded help counts as an independent pass. These structured checks do not certify code writing. Skips and missed follow-ups are separate from incorrect answers.</p>
      <a href="#/plans/map">Knowledge map →</a> <button data-remove>Remove delayed checks</button>`);
    trialPanel(data);
    el("[data-remove]").onclick=()=>{
      if (valid() && confirm("Remove both results and their schedule from this browser? Your practice and which tasks you already opened stay on the map. Clearing local check history removes those too.")) {
        if (!skills.putRetention(null)) return warn();
        dashboard();
      }
    };
    if (!due) return;
    function begin(skip) {
      const current=skills.retention();
      if (!valid() || !current || current.start!==data.start || skills.dueCheck(current)!==due) return stale();
      let x=current.checks.find(c=>c.day===due);
      if (x) x.seen=true;
      else {
        x={day:due,family:tasks[due].family,opened:Date.now(),prior:current.last,seen:skills.exposed(due)};
        current.checks.push(x);
      }
      x.token=crypto.randomUUID();
      if (skip) x.skip=true;
      if (!skills.putRetention(current)) return warn();
      if (!skip && !skills.exposed(due,true)) return warn();
      if (skip) dashboard();
      else assessment(due,x.token);
    }
    el("[data-start]").onclick=()=>begin(false);
    el("[data-skip]").onclick=()=>begin(true);
  }
  function assessment(day,token) {
    const task=tasks[day];
    function update(action) {
      const data=skills.retention();
      const x=data?.checks.find(c=>c.day===day);
      if (!valid() || !x || x.token!==token || skills.dueCheck(data)!==day) return stale();
      action(x,data);
      if (!skills.putRetention(data)) {warn();return false;}
      return true;
    }
    show(`<section class="panel"><span class="eyebrow">Day ${day} · NumPy</span><h2>${task.title}</h2>
      <button data-pause>Pause</button> <button data-help>Show hint</button>
      <p role="status"></p>
      <form>
        <p>${task.intro}</p><pre>${esc(task.code)}</pre>
        <label>${task.q}<input name="predict" required type="text" inputmode="numeric" pattern="-?[0-9]+" maxlength="10" autocomplete="off"></label>
        ${task.choices.map((group,i)=>`<fieldset><legend>${["Why does this happen?",day===7?"Which expression gives the intended output?":"What should replace keep in np.where?","Which test catches the error?"][i]}</legend>
          ${group.map((option,j)=>`<label><input required type="radio" name="q${i}" value="${j}"> ${esc(option)}</label>`).join("")}</fieldset>`).join("")}
        <label><input type="checkbox" name="known"> I’ve seen this task or used outside help</label>
        <button class="primary">Check all four parts</button> <button type="button" data-skip>Skip</button>
      </form></section>`);
    clock=skills.activeClock();
    const form=el("form"),status=el('[role="status"]');
    const current=skills.retention().checks.find(c=>c.day===day);
    status.textContent=current.help ? "Hint used · "+task.hint : current.seen ? "Previously seen · practice only" : "First attempt · hints are always available";
    el("[data-help]").onclick=()=>{
      if (update(x=>x.help=true)) status.textContent="Hint used · "+task.hint;
    };
    el("[data-pause]").onclick=e=>{
      form.hidden=!form.hidden;
      clock.pause(form.hidden);
      e.target.textContent=form.hidden ? "Resume" : "Pause";
      el("[data-help]").disabled=form.hidden;
      status.hidden=form.hidden;
    };
    el("[data-skip]").onclick=()=>{
      if (update(x=>Object.assign(x,clock.read(),{skip:true}))) dashboard();
    };
    form.onsubmit=e=>{
      e.preventDefault();
      if (form.hidden || !form.checkValidity()) return;
      const fields=new FormData(form);
      const bits=[Number(fields.get("predict"))===task.answer,...task.correct.map((n,i)=>Number(fields.get("q"+i))===n)];
      if (update((x,d)=>{
        x.prior=d.last;
        Object.assign(x,clock.read(),{bits,at:Date.now(),reported:fields.has("known")});
        d.last=x.at;
      })) dashboard();
    };
  }
  dashboard();
}
