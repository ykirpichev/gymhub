"use strict";

const boxOffice = (() => {
  const modes = {solo:"Solo", pair:"Pair", team:"Team lead", agent:"Scripted lead"};
  const labels = {queue:"Queue", holds:"Seat holds", checkout:"Checkout", release:"Release"};
  const roles = ["queue","holds","checkout"];
  const peer = {queue:"checkout",holds:"queue",checkout:"holds"};
  const score = n => (n/100).toFixed(2);
  const units = n => `${n} capacity unit${n===1?"":"s"}`;
  const track = (seed=1, mode="team") => `#/tasks/boxoffice/${seed}/${mode}`;
  const endpoint = "/api/arena/boxoffice";
  const msg = (author, note, role, turn="") => `<div class="bo-msg">
    <span class="bo-avatar bo-${role}">${esc(author[0])}</span><div>
    <b>${esc(author)}</b> <small>${labels[role]} ${turn}</small><p>${esc(note)}</p></div></div>`;
  const command = (key, title, enabled, primary=false) =>
    `<button type="button" data-command="${key}" ${enabled?"":"disabled"} class="${primary?"primary":""}">${esc(title)}</button>`;
  const options = (s, config) => roles.map(r=>s.options[r][config[r]]).join(" · ");

  function banner(s) {
    const preview = s.done ? s.drops.at(-1)?.metrics : s.preview;
    const count = preview?.sold ?? 0;
    const seats = Array.from({length:100},(_,i)=>`<i class="${i<count?"sold":""}"></i>`).join("");
    return `<section class="bo-banner">
      <div><div class="bo-kicker">${s.done?"Final result":`Drop ${s.drops.length+1} / 2 · ${esc(s.name)}`}</div>
        <h2>${s.done?`${score(s.points)} / 100 points`:s.drops.length?"The encore just opened":"The show goes on sale"}</h2>
        <p>${s.done?`${s.drops.length} of 2 drops released · ${s.history.length} decisions used`:
          s.drops.length?"The crowd has changed. Recheck the settings you carried over.":"Sell 100 seats in eight simulated seconds without charging anyone twice."}</p>
        <div class="bo-stats">
          <span><b>${s.limit-s.history.length}</b> turns left</span>
          <span class="${s.cost>s.cap?"bo-excess":""}"><b>${s.cost} / ${s.cap}</b> capacity</span>
          <span><b>${score(s.points)}</b> pts locked</span>
        </div></div>
      <div class="bo-inventory"><div class="bo-seats" aria-hidden="true">${seats}</div>
        ${preview?`${s.done?"Last drop":"Replay"} · ${count} sold`:"100 seats available"}</div></section>`;
  }

  function graph(s, selected) {
    const verified = s.preview && s.traced.length===3;
    const nodes = roles.map((r,i)=>`<button data-role="${r}" aria-pressed="${selected===r}" class="bo-${r}">
      <span class="bo-who"><span class="bo-avatar">${s.owners[r][0]}</span>${s.owners[r]}</span>
      <strong>${labels[r]}</strong><span>${esc(s.options[r][s.settings[r]])}</span>
      <small>${s.traced.includes(r)?"✓ Traced":"No trace"} · ${s.settings[r]+1}u</small></button>`).join("");
    const p = s.preview;
    return `<div class="bo-map panel">
      <div class="bo-line"><h3>Release plan</h3><small>Select a service to direct it</small></div>
      <div class="bo-nodes">${nodes}</div>
      <svg viewBox="0 0 300 30" preserveAspectRatio="none" aria-hidden="true"><path d="M48 0V14H252V0 M150 0V28 m-4 -5 4 5 4 -5"/></svg>
      <button class="bo-join" data-role="release" aria-pressed="${selected==="release"}">
        <b>Full replay</b> · ${p?`${p.sold} sold, ${p.duplicates} duplicates`:s.cost>s.cap?"Over capacity":`${s.traced.length}/3 traces`}
        ${p?`<div class="bo-chart" aria-label="Cumulative sales by second">${p.ticks.map((v,i)=>`<span style="--fill:${v}%" title="Second ${i+1}">${v}</span>`).join("")}</div>`:""}
      </button>
      <svg viewBox="0 0 300 24" preserveAspectRatio="none" aria-hidden="true"><path d="M150 0V22 m-4 -5 4 5 4 -5"/></svg>
      <div class="bo-line bo-lock"><strong>Drop ${s.drops.length+1}</strong>
        <span>${verified?"✓ Evidence bonus ready":"Trace all three, then replay for +5"}</span></div>
      <div class="bo-actions">
        ${command("replay","Run replay · 1",s.actions.includes("replay"))}
        ${command("ship","Release drop · 1",s.actions.includes("ship"),true)}
      </div>
      ${s.cost>s.cap?`<p class="bo-warn" role="alert">Free ${units(s.cost-s.cap)} before replay or release.</p>`:""}
      ${s.limit-s.history.length<=2?'<p class="bo-warn">Save a turn to release. Unreleased drops score zero.</p>':""}
      <details><summary>Rules & scoring</summary><p>${esc(s.rules)}</p>
      <p>Trace a service to get measurements. Delegate to trace and apply the agent’s preferred setting in one turn. Each manual change also takes one turn. New traces and edits clear the replay.</p></details>
    </div>`;
  }

  function history(s) {
    return s.history.map((e,i)=>msg(e.actor,e.note,e.role,`· ${i+1}`)).join("");
  }

  function thread(s, r, reply) {
    const owner=s.owners[r], agent=owner && owner!=="You";
    const traced=s.traced.includes(r), first=s.history.length===0;
    const intro=first?msg("Box office",s.mode==="solo"?
      "Inspect each service, fit all three within the shared cap, then replay before you release.":
      "Start with a trace or let an agent tune a service. Each agent optimizes locally. You own the shared capacity and both releases.","release"):"";
    const advice=s.suggestions[r];
    const controls=owner?`<div class="bo-line"><h3>${labels[r]} · ${owner}</h3><small>${traced?"Trace collected":"Awaiting trace"}</small></div>
      <p>${esc(s.briefs[r])}</p>
      <div class="bo-actions">
        ${!traced?command("trace "+r,agent?`Ask ${owner} for a trace · 1`:"Inspect trace · 1",true,true):""}
        ${s.actions.includes("delegate "+r)?command("delegate "+r,traced?`Use ${owner}’s plan · 1`:`Delegate to ${owner} · 1`,true):""}
        ${agent && traced?'<button data-question>Check fit · free</button>':""}
        ${s.reviews[r]?`<button data-review>Ask ${s.owners[peer[r]]} to review · free</button>`:""}
      </div>
      <small>Set manually · 1 turn per change</small>
      <div class="bo-choices">${s.options[r].map((v,i)=>`<button data-command="set ${r} ${i}" ${i===s.settings[r]?'disabled aria-pressed="true"':""}>
        <span>${i===s.settings[r]?"✓ ":""}${esc(v)} ${i===advice?`<small>· ${owner}’s pick</small>`:""}</span><small>${i+1}u</small></button>`).join("")}</div>`:
      `<h3>Release checklist</h3><p>${s.traced.length}/3 current traces · ${s.preview?"Replay ready":"Replay missing"} · ${s.cap-s.cost} units spare.</p>
        <p>${s.preview?`${s.preview.held} seats still held when sales close. ${s.preview.waiting} people remain in line.`:"Run a replay to predict the outcome. Releasing makes it final."}</p>`;
    return `<section class="bo-thread panel">
      <div class="bo-line"><h3>${s.mode==="solo"?"Decision log":"Team chat"}</h3><small>${s.mode==="solo"?"Telemetry":"Scripted agents"}</small></div>
      <div class="bo-log" role="log">${intro}${history(s)}${reply}</div>
      <div class="bo-controls">${controls}</div></section>`;
  }

  function race(s,i,second=8) {
    const series = [["You",s.drops[i]],["Scripted lead",s.control.drops[i]]];
    return series.map(([name,drop])=>{
      const count = drop?.metrics.ticks[second-1]||0;
      return `<div class="bo-lane"><span>${name}</span><meter min="0" max="100" value="${count}" aria-label="${name} seats"></meter><b>${count}</b></div>`;
    }).join("");
  }

  function debrief(s, matched) {
    const diff = s.points-(s.control?.points||0);
    const rows=s.drops.map((d,i)=>{
      const alt=s.alternatives?.[i];
      const m=d.metrics;
      return `<section class="panel"><div class="bo-line"><h3>${i+1} · ${esc(d.name)}</h3><b>${score(d.points)} / 50</b></div>
        <p>${esc(options(s,d.settings))}</p>
        <p>${m.sold} sold · ${m.duplicates} duplicate charges · ${m.expired} timed out · ${d.verified?"+5 evidence":"No evidence bonus"}</p>
        ${s.control?`<div data-race>${race(s,i)}</div>
          <label class="bo-line">Seats sold by second <output>8</output>
          <input type="range" min="1" max="8" value="8" step="1" data-second="${i}"></label>`:""}
        ${alt?`<details><summary>Best settings in hindsight · ${score(alt.points)}</summary>
          <p>${esc(options(s,alt.settings))}</p><p>${alt.metrics.sold} sold and ${alt.metrics.duplicates} duplicates. Assumes enough turns for changes, all traces and a replay.</p></details>`:""}
        </section>`;
    }).join("");
    return `<h2 tabindex="-1" data-result>${s.drops.length===2?"Both drops released":"Out of turns · unreleased drops scored zero"}</h2>
      ${s.control?`<p><b>${diff>0?"+":""}${score(diff)} points vs. scripted lead</b> · Same case and budget · Control scored ${score(s.control.points)}</p>`:""}
      <div class="bo-results">${rows}</div>
      ${matched?`<section class="panel"><h3>Case ${s.seed} · Practice comparison</h3>
        <p>Last completed run in each mode on this browser. Repeating a case can help.</p>
        <div class="bo-boards">${Object.keys(modes).slice(0,3).map(k=>`<div><a href="${track(s.seed,k)}">${modes[k]} →</a>
          <div>${matched[k]?`${score(matched[k].points)} pts · ${matched[k].history.length} turns`:"Try this mode"}</div></div>`).join("")}</div></section>`:""}
      <details><summary>${s.mode==="agent"&&!matched?"Scripted":"Full"} decision history</summary>${history(s)}</details>
      ${s.control?`<details><summary>How the scripted lead played</summary>${history(s.control)}</details>`:""}
      <div class="bo-actions">${s.seed?'<button data-export>Export run</button>':'<span>Replay, comparison and export unlock after the cup closes.</span>'}
      ${!matched?'<a href="#/tasks/boxoffice">Standard practice</a>':""}</div>`;
  }

  function standings(board) {
    return `<section class="panel bo-stand"><div class="bo-line"><h3>Weekly standings</h3>
      <a href="#/arena/boxoffice${board.edition.closed?"":"/previous"}">${board.edition.closed?"Current":"Previous"} week →</a></div>
      <p>Equal scores share rank. ${board.edition.closed?"Unfinished entries count as zero.":"Pending entries appear when complete or at close."}</p>
      <div class="bo-boards">${Object.entries(board.standings).map(([mode,groups])=>{
        let rank=1;
        return `<div><b>${modes[mode]}</b> · ${board.starts[mode]} entered${groups.map(g=>{
          const pos=rank; rank+=g.count;
          return `<div class="bo-line"><span>#${pos} · ${g.count} player${g.count===1?"":"s"}${g.mine?" · you":""}</span><strong>${score(g.points)}</strong></div>`;
        }).join("")||"<p>No scores yet</p>"}</div>`;
      }).join("")}</div>
      ${board.edition.commitment?`<details><summary>Verify the weekly case</summary>
        <p>Everyone plays the same case. After closing, compare the case fingerprint below with the one in your export.</p>
        <code>${esc(board.edition.commitment)}</code>
        ${board.edition.closed?`<p>Revealed seed <code>${esc(board.edition.seed)}</code></p>`:""}</details>`:""}</section>`;
  }

  async function render([area,,id,which]) {
    const arena=area==="arena", previous=arena && id==="previous";
    let mode=Object.hasOwn(modes,which)?which:"team";
    const seed=["1","2","3"].includes(id)?Number(id):1;
    const keyFor=m=>(state.guest?"gymhub:guest:v1:":"gymhub:"+state.me.user.uid+":")+"box-office-1:"+m+":"+seed;
    const key=keyFor(mode);
    setCrumbs([arena ? ["Arena","#/arena"] : activityCrumb(),["Last 100 Seats",null]]);
    view.innerHTML=`<div class="studio bo">
      <header class="studio-head"><h1>Last 100 Seats</h1>
        <div class="practice-links"><a href="#/${area}/review">Release reviews</a>
        <a href="${arena?track():"#/arena/boxoffice"}">${arena?"Practice →":"Weekly cup →"}</a></div></header>
      <div role="status"></div><div data-body></div></div>`;
    const root=view.querySelector(".bo"), status=root.querySelector('[role="status"]'), body=root.querySelector("[data-body]");
    if (arena && state.guest) {
      body.innerHTML=`<section class="panel"><h2>Weekly cup</h2><p>One attempt, two drops, 15 decisions. A new case opens every Monday at 00:00 UTC.</p>
        <div class="bo-actions"><a class="button primary" href="/#/arena/boxoffice">Sign in to compete</a><a href="${track()}">Practice as a guest →</a></div></section>`;
      return;
    }
    const evaluate=agentBench.practiceRunner(status,false,true);
    let s=null, board=null, selected="queue", busy=false, reply="", persistence=true, matched=null;
    function draw() {
      const top=arena?`<div class="bo-line bo-week"><b>Weekly cup · ${board.edition.opens.slice(0,10)}</b>
        <span>${previous?"Closed":"Closes"} ${board.edition.closes.slice(0,10)} at 00:00 UTC</span></div>`:
        `<div class="bo-line bo-select"><nav aria-label="Mode">${Object.entries(modes).map(([k,v])=>
          `<a href="${track(seed,k)}" ${k===mode?'aria-current="page"':""}>${v}</a>`).join("")}</nav>
        <nav aria-label="Practice case">${[1,2,3].map(n=>`<a href="${track(n,mode)}" ${n===seed?'aria-current="page"':""}>Case ${n}</a>`).join("")}</nav></div>`;
      const lobby = `<section class="panel bo-lobby"><div class="bo-kicker">Weekly simulation · One attempt per account</div>
        <h2>Two ticket drops. One team to lead.</h2>
        <p>Balance the queue, seat holds and checkout. You have 15 decisions across two drops. A clean release earns up to 50 points per drop.</p>
        <p>Pick one division. Solo gives you the controls, Pair adds a checkout agent, and Team lead gives you three scripted specialists. Everyone faces the same case.</p>
        <p>Entering saves your decisions on the board and publishes your score anonymously. You can resume until closing time. There are no resets. Unfinished entries score zero.</p>
        <div class="bo-actions">${Object.keys(modes).slice(0,3).map(m=>`<button data-enter="${m}">Enter · ${modes[m]}</button>`).join("")}</div>
        <a href="${track()}">Try a practice round first →</a></section>`;
      let content="";
      if (s) {
        const ended=s.done || previous;
        content=(ended&&!s.done?"":banner(s))+(ended? s.done?debrief(s,matched):'<p>Time expired. This entry earned zero points.</p>':
          `<div class="bo-work">${graph(s,selected)}${thread(s,selected,reply)}</div>`);
        if (!arena && mode!=="agent") content+=`<div class="bo-line bo-foot"><small>${persistence?"Practice saves in this browser.":"Storage unavailable."} No Arena score.</small>
          <div class="bo-actions"><button data-reset>Start over</button>${s.done?`<a href="${track(seed%3+1,mode)}">Next case →</a>`:""}</div></div>`;
      }
      body.innerHTML=top+(content||(!previous?lobby:""))+(arena?standings(board):"");
      const log=body.querySelector(".bo-log");
      if (log) log.scrollTop=log.scrollHeight;
      if (s?.done) body.querySelector("[data-result]").focus();
      else if (s && !previous && s.history.length) body.querySelector(`[data-role="${selected}"]`).focus({preventScroll:true});
    }

    async function run(fn) {
      if (busy) return;
      busy=true;
      root.setAttribute("aria-busy","true");
      status.textContent="Loading…";
      try {
        await fn();
        if (root.isConnected) {
          status.textContent="";
          draw();
        }
      } catch (error) {
        status.textContent=error.message+" ";
        const reload=document.createElement("button");
        reload.textContent="Reload";
        reload.onclick=()=>location.reload();
        status.append(reload);
      } finally {
        busy=false;
        root.removeAttribute("aria-busy");
      }
    }
    async function train(commands) {
      s=await evaluate({mode,seed,commands});
      matched=null;
      if (mode!=="agent" && root.isConnected) {
        try {
          localStorage.setItem(key,JSON.stringify(commands));
          if (s.done) localStorage.setItem(key+":last",JSON.stringify(commands));
        } catch { persistence=false; }
      }
      if (s.done && mode!=="agent") {
        matched={[mode]:s};
        for (const k of Object.keys(modes).slice(0,3)) {
          if (!root.isConnected || k===mode) continue;
          try {
            const history=JSON.parse(localStorage.getItem(keyFor(k)+":last"));
            if (!Array.isArray(history) || history.length>15) continue;
            const other=await evaluate({mode:k,seed,commands:history});
            if (other.done) matched[k]=other;
          } catch { /* A bad comparison cannot invalidate the current attempt. */ }
        }
      }
    }
    async function decision(cmd) {
      if (arena) {
        s=await api(endpoint,{method:"POST",body:JSON.stringify({edition:board.edition.id,turn:s?.history.length||0,mode,command:cmd})});
        if (s.done || cmd==="enter") board=await api(endpoint);
      } else {
        await train([...s.history.map(e=>e.command),cmd]);
      }
      reply="";
      selected=cmd==="ship"?"queue":cmd==="replay"?"release":selected;
    }
    root.oninput=e=>{
      if (!e.target.matches("[data-second]")) return;
      const panel=e.target.closest("section");
      panel.querySelector("output").textContent=e.target.value;
      panel.querySelector("[data-race]").innerHTML=race(s,Number(e.target.dataset.second),Number(e.target.value));
    };
    root.onclick=e=>{
      const btn=e.target.closest("button");
      if (!btn || busy || btn.disabled) return;
      const d=btn.dataset;
      if (d.enter) {
        mode=d.enter;
        if (confirm(`Enter ${modes[mode]}? This uses your only attempt this week and shares your score.`)) run(()=>decision("enter"));
      } else if (d.role) {
        selected=d.role; reply=""; draw();
        body.querySelector(".bo-controls h3").setAttribute("tabindex","-1");
        body.querySelector(".bo-controls h3").focus({preventScroll:true});
        if (matchMedia("(max-width:800px)").matches) body.querySelector(".bo-thread").scrollIntoView({block:"nearest"});
      } else if ("review" in d) {
        const reviewer=peer[selected];
        reply=msg(s.owners[reviewer],s.reviews[selected],reviewer,"· Peer review");
        draw();
      } else if ("question" in d) {
        const over=s.cost+s.suggestions[selected]-s.settings[selected]-s.cap;
        const others=roles.filter(r=>r!==selected && s.settings[r]>0).map(r=>labels[r]).join(" or ");
        reply=msg(s.owners[selected],over>0?`My setting puts us over capacity by ${units(over)}. ${others?`Trim ${others} or use a smaller setting here.`:"Choose a smaller setting here."}`:
          `My setting fits with ${units(-over)} left. ${s.traced.length<3?"Check the other services before releasing.":"Replay the combination to check for timeouts and duplicate charges."}`,selected);
        draw();
      } else if (d.command) {
        if (d.command==="ship" && !confirm(`Lock drop ${s.drops.length+1} with these settings? ${s.preview&&s.traced.length===3?"The evidence bonus is ready.":"You will miss the 5-point evidence bonus."}`)) return;
        run(()=>decision(d.command));
      } else if ("reset" in d) {
        if (!s.history.length || s.done || confirm("Clear this practice attempt?")) {
          selected="queue"; reply=""; run(()=>train([]));
        }
      } else if ("export" in d) {
        const record={version:s.version,seed:s.seed,mode:s.mode,commands:s.history.map(e=>e.command),
          points:s.points,source:arena?board.edition.id:mode==="agent"?"control":"practice",commitment:board?.edition.commitment};
        const a=document.createElement("a");
        a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:"application/json"}));
        a.download=`last-100-seats-${s.seed}-${mode}.json`;
        a.click();
        setTimeout(()=>URL.revokeObjectURL(a.href),1000);
      }
    };
    await run(async()=>{
      if (arena) {
        board=await api(endpoint+(previous?"?previous=true":""));
        s=board.mine;
        if (s) mode=s.mode;
      } else {
        let commands=[];
        try {
          const saved=JSON.parse(localStorage.getItem(key));
          if (mode!=="agent" && Array.isArray(saved) && saved.length<=15 && saved.every(x=>typeof x==="string" && x.length<=25)) commands=saved;
        } catch { persistence=false; }
        await train(commands);
      }
    });
  }
  return {render};
})();
