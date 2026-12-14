import {sites,home,rounds,charge,pilots,orders,x,y,roads,start,tally,plan,step,finished,won,unattended,bestRoute,bestFrom,target,negotiate} from "./sunset-sim.js";

const coord=id=>[72+144*x(id),162+112*y(id)];
const repeat=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join("");
const channel=["#ddaaff","#5ff4ff"];
const count=(n,unit)=>n+" "+unit+(n===1?"":"s");

function terrain(s,p) {
  const night=s.round/rounds;
  const road=r=>{
    const [a,b]=[...r].map(coord), shut=r===s.closed;
    return `<path d="M${a} L${b}" stroke="${shut?"#f96755":"#fbcbad"}" opacity="${shut?1:.5}" stroke-width="3" stroke-dasharray="5 6"/>
      ${shut?`<g transform="translate(${(a[0]+b[0])/2},${(a[1]+b[1])/2})"><circle r="16" fill="#9b2129"/><path d="M-7 -7L7 7M-7 7L7 -7" stroke="white" stroke-width="4"/></g>`:""}`;
  };
  const paths=p?p.agents.map((a,i)=>{
    const route=[s.team[i].pos,...a.path].map(coord), lines=route.slice(0,2);
    if (route.length===1) return "";
    return `<g stroke="${channel[i]}" fill="none" stroke-linejoin="round" transform="translate(${i?4:-4},${i?4:-4})">
      <polyline points="${route.join(" ")}" stroke-width="5" opacity=".64" stroke-dasharray="10 6"/>
      <polyline class="sun-move" points="${lines.join(" ")}" stroke-width="7" stroke-dasharray="14 4"/></g>`;
  }).join(""):"";
  return `<svg viewBox="0 0 720 456" preserveAspectRatio="none" aria-hidden="true">
    <defs>
      <linearGradient id="dusk" x2="0" y2="1"><stop stop-color="#352051"/><stop offset=".65" stop-color="#e86354"/><stop offset="1" stop-color="#ffb557"/></linearGradient>
      <linearGradient id="rust" x2=".2" y2="1"><stop stop-color="#ae4b3e"/><stop offset="1" stop-color="#421e33"/></linearGradient>
    </defs>
    <path fill="url(#dusk)" d="M0 0h720v112H0z"/>
    <circle cx="${568+night*44}" cy="${64+night*60}" r="43" fill="#ffbd65" opacity=".4"/>
    <circle cx="${568+night*44}" cy="${64+night*60}" r="35" fill="#ffdf8d"/>
    <path fill="#c85142" d="M0 69l108-31 38 15 64 8 60 32 134-45 42 4 46 29 175-26 59-26v106H0Z"/>
    <path fill="#763044" d="M0 52l76-17 60 36 41 2 48 22 112-37 60 1 45 20 143 8 90-36 45-3v94H0Z"/>
    <path fill="url(#rust)" d="M0 79L225 99 420 81 652 94 720 73V456H0z"/>
    <path fill="#532438" opacity=".5" d="M0 350l123-61 67 22 155-51 83 48 136-65 156 41v-80l-178-8-183 33-123-11L0 274Zm0 53 120-37 63 24 49-8 104 74H0Z"/>
    ${repeat(32,i=>`<g transform="translate(${i*227%720},${110+i*i*47%348}) scale(${.3+i%5/4})"><ellipse rx="19" ry="6" fill="#f38565" opacity=".37"/><ellipse cy="-2" rx="18" ry="6" fill="#491e31" opacity=".55"/></g>`)}
    <path fill="#100f35" opacity="${.72*night}" d="M0 0h720v456H0z"/>
    ${repeat(48,i=>`<circle cx="${i*131%720}" cy="${i*i*37%61}" r="${i%3?.9:1.7}" fill="#fff" opacity="${.35+night*.65}"/>`)}
    ${roads.map(road).join("")}${paths}
  </svg>`;
}

function roverIcon(i) {
  return `<svg viewBox="0 0 48 28" aria-hidden="true" class="sun-bot">
    <path d="M12 19L5 7m20 8V5m-16 14h30" stroke="#29192c" stroke-width="3"/>
    <rect x="19" y="1" width="17" height="8" rx="3" fill="${channel[i]}" stroke="#251b33" stroke-width="2"/>
    <path d="M22 5h3m4 0h3" stroke="#251b33" stroke-width="2"/>
    <path d="M4 12h30l9 7-6 4H9Z" fill="${channel[i]}" stroke="#251b33" stroke-width="2"/>
    ${[10,23,36].map(x=>`<circle cx="${x}" cy="23" r="4" fill="#2c1931" stroke="${channel[i]}" stroke-width="1.5"/>`).join("")}
  </svg>`;
}

function mapHTML(s,p,selected) {
  const tiles=sites.map(id=>{
    const [cx,cy]=coord(id);
    const present=s.team.map((t,i)=>t.pos===id?pilots[i]:"").filter(Boolean);
    const sample=s.samples[id], used=sample && (s.used & (1<<sites.indexOf(id)));
    const type=id===home?"base":used?"empty":sample.type;
    const text=id===home?"Base H":used?id+" collected":id+" · "+type+" · "+sample.value+" points";
    const tags=s.team.map((t,i)=>t.pos===id?`<span class="sun-rover rover${i}">${roverIcon(i)}${pilots[i]}</span>`:"").join("");
    const intent=p?p.agents.map((a,i)=>a.next===id&&s.team[i].pos!==id?`<i style="background:${channel[i]}"></i>`:"").join(""):"";
    return `<button class="sun-site sun-${type}" data-site="${id}" style="left:${cx/7.2}%;top:${cy/4.56}%" ${p?"":"disabled"}
      aria-label="${text} ${present.join(" ")}" title="${text}" aria-pressed="${p?.agents[selected].goal===id}">
      <span class="sun-tags">${tags}</span>${id===home?"⌂ H":`<b>${id}</b> ${used?"✓":(type==="rock"?"◆":"❄")+sample.value}`}
      <span class="sun-next">${intent}</span></button>`;
  }).join("");
  return `<div class="sun-map">${terrain(s,p)}<span class="sun-area">ARES VALLEY &nbsp; / &nbsp; ${s.round===rounds?"SUNSET":"SOL "+s.world.seed}</span>${tiles}</div>`;
}

function command(s,p,i,selected) {
  const a=p.agents[i], rover=s.team[i], name=pilots[i];
  const path=a.path, cargo=tally(s,rover.cargo);
  const note=a.order==="wait"?"I’ll hold here and save power.":
    a.goal===home?(path.length?(a.returning?"I’m turning back. ":"Returning as ordered. ")+count(path.length,"move")+" to base.":"At base. I’ll stay here."):
    a.goal===rover.pos?"Already here. I’ll hold for one round.":
    (sites.includes(a.order)?"Redirecting to ":a.order==="near"?"Closest pick is ":a.order==="rich"?"Best reading is ":"I found "+a.order+" at ")+
    a.goal+". "+(path.length>1?"I’ll go via "+a.next+".":count(path.length,"move")+" away.");
  return `<article class="sun-agent ${selected===i?"sun-selected":""}">
    <div class="eng-line"><button class="sun-pick" data-pick="${i}" aria-pressed="${selected===i}"><b class="eng-agent ${name.toLowerCase()}">${name[0]}</b>${name}</button>
      <small>${rover.pos} · ${cargo.points} pts aboard</small></div>
    <p>${note}</p>
    <select aria-label="${name} priority" data-order="${i}">
      ${sites.includes(a.order)?`<option value="${a.order}">Go to ${a.order} once</option>`:""}
      ${Object.entries(orders).map(([id,label])=>`<option value="${id}" ${a.order===id?"selected":""}>${label}</option>`).join("")}
    </select></article>`;
}

function turningPoint(states) {
  const seed=states[0].world.seed, goal=target(seed);
  let before=bestRoute(seed);
  for (let i=1;i<states.length;i++) {
    const after=bestFrom(states[i]);
    if (after.points<goal) {
      const moves=before.paths.map((path,j)=>pilots[j]+" → "+(path[0]||home));
      return `<div class="sun-rescue"><b>Revisit round ${i}</b>
        <p>You could still deliver ${before.points} points before this call. ${after.points?"After it, the most you could bring home with both samples was "+after.points+".":"After it, no route could bring both rovers and both sample types home."}</p>
        <p>One option in hindsight · ${moves.join(", ")}</p>
        <button data-rewind="${i-1}">Replay this decision</button></div>`;
    }
    before=after;
  }
  return "";
}

function report(s,previous,states) {
  const delivered=tally(s,s.bank), lost=tally(s,s.used).points-delivered.points;
  const solo=unattended(s.world.seed), other=tally(solo,solo.bank).points;
  const best=bestRoute(s.world.seed);
  const stranded=s.team.flatMap((t,i)=>t.pos===home?[]:[pilots[i]]);
  const reason=stranded.length?stranded.join(" and ")+" didn’t reach base. "+lost+" points stayed on the surface.":
    !delivered.ice||!delivered.rock?"The lab needed both ice and rock. Check the sample symbols on your next trip.":
    won(s)?"Both rovers are home with ice and rock. "+(delivered.points===best.points?"You matched the best possible haul.":"Can you bring home "+(best.points-delivered.points)+" more points?"):
    "Both rovers are safe. The lab still needs "+(target(s.world.seed)-delivered.points)+" more points.";
  return `<section class="panel sun-report">
    <h2>${won(s)?"Mission accomplished":"Mission review"}</h2><p>${reason}</p>
    <div class="sun-compare">${[["Your team",delivered.points],["Agents alone",other],["Best route",best.points]].map(([label,value])=>
      `<div><span>${label}</span><strong>${value}</strong></div>`).join("")}</div>
    <small>Delivered points · The agents alone started with their default priorities. The best route uses hindsight.</small>
    ${previous!==null?`<p>Previous attempt on this map · ${previous} pts</p>`:""}
    ${won(s)?"":turningPoint(states)}
    <details><summary>Show the best route</summary>
      ${best.paths.map((path,i)=>`<p>${pilots[i]} · H → ${[...path].join(" → ")}</p>`).join("")}
      <small>Move one site per round. Stay at H after returning. A repeated letter means hold.</small></details>
    <div class="eng-controls"><button data-retry>Retry map</button><button class="primary" data-next>New map →</button></div>
  </section>`;
}

function huddle(s,draft,meeting,p) {
  if (!meeting) {
    if (!p.warnings.length) return '<button class="sun-discuss" data-discuss>Ask the team for alternatives</button>';
    const {offers}=negotiate(s,draft);
    if (!offers.length) return '<small>Theo · I can’t find another safe split. Check the route home or retry a round.</small>';
    return `<button class="sun-discuss" data-discuss>${offers.length===2?"Iris and Theo disagree · Compare plans":"Iris has a counteroffer · Review it"}</button>`;
  }
  const {original,offers,index}=meeting;
  const route=p=>p.moves.map((id,i)=>pilots[i]+(s.team[i].pos===id?" holds":" → "+id)).join(" · ");
  const metrics=p=>`${p.points} pts picked up · ${p.delivered} delivered · ${p.cost} power`;
  return `<section class="sun-huddle"><div class="eng-line"><b>Team discussion</b>
    <button data-discuss>Keep original</button></div>
    <small>${route(original)} · ${metrics(original)}</small>
    ${offers.map((p,i)=>{
      const peer=i?offers[0]:original;
      const reason=i?(p.spare>peer.spare?"Iris, I’d leave "+(p.spare-peer.spare)+" more power for detours.":p.delivered>peer.delivered?"Iris, we can deliver more now.":"I’d split the work differently."):
        p.variety===2?"Theo, we can scan both materials in one round.":p.points>original.points?"Theo, we can pick up more this round.":"Let’s split up and keep a way home.";
      return `<article><b>${pilots[i]}</b> · ${reason}
        <div>${route(p)}</div><small>${metrics(p)}</small>
        <div class="eng-line"><button data-offer="${i}" aria-pressed="${index===i}">${index===i?"On map":"Preview "+pilots[i]+"’s plan"}</button>
        <details><summary>What’s the risk?</summary><p>${p.spare===0?"No spare power. A detour could strand us.":p.spare+" power to spare after the shortest return."} ${p.points<peer.points?"We’d collect "+(peer.points-p.points)+" fewer points this round.":""} This only accounts for roads we can see.</p></details></div>
      </article>`;
    }).join("")||"<p>No different move keeps both rovers on separate sites with enough power and time to return. Recheck your route or retry an earlier round.</p>"}
    <small>${index==null?"Preview a plan, then run the round to commit.":"Using "+pilots[index]+"’s suggestion for one round. The rovers then resume their usual priorities."}</small>
  </section>`;
}

export function renderSunset(tabs) {
  setCrumbs([["Practice","#/tasks"],["AI Engineering Gym",null]]);
  const key=(state.guest?"gymhub:guest:v1:":"gymhub:"+state.me.user.uid+":")+"sunset:v1";
  let history=[], states=[start(1)], selected=0, draft, previous=null, stored=true;
  let meeting=null, decisions=[], guided=false;
  const current=()=>states.at(-1);
  function restore(seed,commands) {
    const stack=[start(seed)];
    for (const cmd of commands) stack.push(step(stack.at(-1),cmd));
    history=commands;
    meeting=null;
    decisions=decisions.slice(0,commands.length);
    states=stack;
    draft=current().team.map(t=>t.order);
  }
  try {
    const saved=JSON.parse(localStorage.getItem(key));
    if (Number.isInteger(saved?.seed)&&saved.seed>=1&&saved.seed<=999999 && Array.isArray(saved.history) &&
        saved.history.length<=rounds && saved.history.every(row=>Array.isArray(row)&&row.every(v=>typeof v==="string"))) {
      restore(saved.seed,saved.history);
      guided=saved.guided===true;
      decisions=history.map((cmd,i)=>[0,1].includes(saved.decisions?.[i])?saved.decisions[i]:null);
      if (Number.isInteger(saved.previous)&&saved.previous>=0&&saved.previous<200) previous=saved.previous;
    }
  } catch { stored=false; }
  draft=current().team.map(t=>t.order);
  view.innerHTML=`<div class="studio eng sun">
    <header class="studio-head"><h1>AI Engineering Gym</h1><a href="#/tasks">← Practice</a></header>
    <nav aria-label="Missions">${tabs}</nav>
    <div data-field></div>
    <footer>Free browser simulation · Two rule-based agents · No model calls <span data-save></span></footer></div>`;
  const root=view.querySelector(".sun"), field=root.querySelector("[data-field]");
  function save() {
    const s=current(), done=finished(s), score=tally(s,s.bank).points;
    const rank=decisions.findIndex(v=>v!=null);
    const note=!done?"Resume round "+(s.round+1)+" with "+s.energy+" power.":
      !won(s)?(s.team.some(t=>t.pos!==home)?"Power or time ran out away from base. Compare return costs in the team discussion.":"Both made it home. Try splitting the first scans across ice and rock."):
      guided?"You recovered on a replay. Try a map without rewinding.":
      (rank>=0?"You backed "+pilots[decisions[rank]]+" in round "+(rank+1)+". ":"")+"You delivered "+score+" points. The unattended team delivered "+tally(s,unattended(s.world.seed).bank).points+".";
    engineeringGym.record("sunset",{seed:s.world.seed,note,ongoing:!done,cleared:won(s)&&done&&!guided,
      practice:done&&!won(s)?"prefix":null,
      status:!done?"In progress":won(s)?guided?"Replay passed":"Skill verified":"Review needed"});
    try { localStorage.setItem(key,JSON.stringify({seed:s.world.seed,history,previous,decisions,guided})); stored=true; }
    catch { stored=false; }
    root.querySelector("[data-save]").textContent=stored?"· Progress saved on this browser":"· Storage unavailable";
  }
  function advice(s,p) {
    const remaining=rounds-s.round;
    if (p.warnings.length) return p.warnings.join(" ");
    if (won(s)) return "The samples are safe. Hold at base to finish, or risk another trip.";
    if (s.energy-p.cost===p.reserve && p.reserve>0) return "Every remaining unit will be needed for the trip home.";
    if (s.round===0) return "Split up to scan both minerals early. Confirm a move when you’re ready.";
    if (remaining<=2) return "Sunset is close. Only samples at H count.";
    return "After this move you’ll need "+p.reserve+" power to bring both home on the current roads.";
  }
  function draw(focus) {
    const s=current(), done=finished(s), p=done?null:plan(s,draft);
    const bank=tally(s,s.bank), all=tally(s,s.used), remaining=rounds-s.round;
    const nextSteps=states.slice(1).map((t,i)=>`<li><strong>Round ${i+1}</strong>
      <div>${decisions[i]!=null?`<b>You chose ${pilots[decisions[i]]}’s plan</b><br>`:""}${t.events.join(" · ")}${t.news?`<small>${t.news}</small>`:""}</div>
      <button data-rewind="${i}">Retry round ${i+1}</button></li>`).reverse().join("");
    field.innerHTML=`<div class="sun-heading"><div><h2>Race the Sunset</h2>
      <p>Deliver <b>${target(s.world.seed)} points</b> with both ice and rock. Get both rovers back to H before dark.</p></div>
      <details><summary>How to lead</summary><p>Both rovers move one road per round. Each move costs one shared power unit. Holding costs nothing. Samples are picked up once and delivered automatically at H.</p>
        <p>Iris plans using the full battery. Theo tries to leave half for Iris. Neither checks the other’s plan. Change their priorities or select an agent and tap a site. On arrival they resume their usual priority. Return home and Hold stay on until you change them.</p>
        <p>Ice and rock scans correct two uncertain values. A storm closes one road after round three. The mission ends after seven rounds or when power runs out. Retry a decision from the log.</p></details></div>
      <div class="sun-board">
        <div><div class="sun-stats">
          <div><small>Delivered</small><b>${bank.points} / ${target(s.world.seed)}</b></div>
          <div><small>In transit</small><b>${all.points-bank.points} pts</b></div>
          <div><small>Power</small><b>${s.energy} / ${charge}</b></div>
          <div><small>Rounds left</small><b>${remaining} / ${rounds}</b></div>
        </div>
        ${mapHTML(s,p,selected)}
        <div class="sun-key"><span>❄ Ice ${bank.ice?"✓":""}</span><span>◆ Rock ${bank.rock?"✓":""}</span><span>✓ Collected</span><span>⌂ Base</span></div>
        ${done?"":`<div class="sun-assign"><span>Set destination for</span>${pilots.map((name,i)=>`<button data-choose="${i}" aria-pressed="${selected===i}">${name}</button>`).join("")}
          <small>Select a site on the map.</small></div>`}
        </div>
        ${done?report(s,previous,states):`<div class="sun-plans">
          <section aria-live="polite" class="sun-radio">
            <strong>${s.news?"Incoming transmission":s.round?"Field report · Round "+s.round:"Mission control"}</strong>
            <p>${s.news||(!s.round?"Iris is chasing the richest reading. Theo wants the closest sample. They share one battery.":s.events.join(" · "))}</p>
            ${s.news?`<small>${s.events.join(" · ")}</small>`:""}
          </section>
          <div class="sun-agents">${pilots.map((_,i)=>command(s,p,i,selected)).join("")}</div>
          <div class="sun-warning ${p.warnings.length?"risk":""}" role="status">${advice(s,p)}</div>
          ${huddle(s,draft,meeting,p)}
          <div class="sun-actions">
            <button class="primary" data-move ${p.cost>s.energy?"disabled":""}>Run round ${s.round+1} · ${p.cost} power</button>
            <button data-auto ${p.cost>s.energy?"disabled":""}>Run until alert</button>
          </div>
          <small>Run until alert commits this round, then pauses at new readings, route conflicts or return risks.</small>
        </div>`}
      </div>
      ${nextSteps?`<details class="sun-log" ${done?"open":""}><summary>Decision log · ${history.length} of ${rounds} rounds</summary><ol>${nextSteps}</ol></details>`:""}`;
    engineeringGym.pathPanel(root,"sunset");
    if (focus==="round") {
      const el=field.querySelector(done?".sun-report":".sun-stats");
      el.tabIndex=-1;
      el.focus({preventScroll:true});
      el.scrollIntoView({block:"nearest"});
    } else if (focus) field.querySelector(focus)?.focus({preventScroll:true});
  }
  field.onchange=e=>{
    if (!e.target.matches("[data-order]")) return;
    meeting=null;
    selected=Number(e.target.dataset.order);
    draft[selected]=e.target.value;
    draw('[data-order="'+selected+'"]');
  };
  field.onclick=e=>{
    const b=e.target.closest("button");
    if (!b || b.disabled) return;
    const d=b.dataset, s=current(), seed=s.world.seed;
    if ("discuss" in d) {
      if (meeting) { draft=meeting.originalDraft; meeting=null; }
      else meeting={...negotiate(s,draft),originalDraft:draft.slice()};
      draw("[data-discuss]");
      field.querySelector(".sun-huddle")?.scrollIntoView({block:"nearest"});
    } else if ("offer" in d) {
      meeting.index=Number(d.offer);
      draft=meeting.offers[meeting.index].moves.slice();
      draw('[data-offer="'+d.offer+'"]');
      field.querySelector(".sun-map").scrollIntoView({block:"nearest"});
    } else if ("choose" in d || "pick" in d) {
      selected=Number(d.choose??d.pick);
      draw('[data-'+("choose" in d?"choose":"pick")+'="'+selected+'"]');
    } else if ("site" in d) {
      meeting=null;
      draft[selected]=d.site===home?"home":d.site;
      draw('[data-site="'+d.site+'"]');
    } else if ("move" in d || "auto" in d) {
      do {
        const after=step(current(),draft);
        decisions.push(meeting?.index??null);
        meeting=null;
        history.push(draft.slice());
        states.push(after);
        draft=after.team.map(t=>t.order);
        if ("move" in d || after.news || finished(after) || won(after)) break;
        const next=plan(after);
        if (!next.cost || next.warnings.length || after.energy-next.cost<=next.reserve) break;
      } while (true);
      save();
      draw("round");
    } else if ("rewind" in d || "retry" in d || "next" in d) {
      if (finished(s)) previous=tally(s,s.bank).points;
      if ("next" in d) previous=null;
      guided="rewind" in d;
      restore("next" in d?seed%999999+1:seed,"rewind" in d?history.slice(0,Number(d.rewind)):[]);
      selected=0;
      save();
      draw("round");
    }
  };
  draw();
  if (!stored) root.querySelector("[data-save]").textContent="· Couldn’t load saved progress";
}
