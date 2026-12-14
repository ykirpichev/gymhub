// A deterministic, local two-agent environment. The UI and the unattended
// comparison both call plan() and step(). Only the debrief uses hindsight.
export const sites = [..."ABCDEFGHIJKLMNO"];
export const home = "H", rounds = 7, charge = 10;
export const pilots = ["Iris","Theo"];
export const orders = {rich:"Highest value",near:"Nearest sample",ice:"Seek ice",rock:"Seek rock",home:"Return home",wait:"Hold position"};
export const x = id => sites.indexOf(id)%5, y = id => Math.floor(sites.indexOf(id)/5);
const distance = (a,b)=>Math.abs(x(a)-x(b))+Math.abs(y(a)-y(b));
const neighbors = Object.fromEntries(sites.map(a=>[a,sites.filter(b=>distance(a,b)===1)]));
export const roads = sites.flatMap(a=>neighbors[a].filter(b=>a<b).map(b=>a+b));
const edge = (a,b)=>a<b?a+b:b+a;
const bit = id=>id===home?0:1<<sites.indexOf(id);
const initial = ["rich","near"];

export function landscape(seed) {
  let n=seed;
  function draw(len) {
    n=(Math.imul(1664525,n)+1013904223)>>>0;
    return Math.floor((n/4294967296)*len);
  }
  // Mix neighboring case numbers before placing the two uncertain readings.
  for (let i=0;i<4;i++) draw(1);
  const take=list=>list.splice(draw(list.length),1)[0];
  const corners=[..."AEKO"];
  const falsePeak=take(corners), vent=take(corners);
  const samples={};
  const types=Array(7).fill("ice").concat(Array(7).fill("rock"));
  for (const id of sites) {
    if (id===home) continue;
    const value=id===falsePeak?10:id===vent?2:distance(id,home)===3?7+draw(3):
      distance(id,home)===2?3+draw(3):1+draw(3);
    samples[id]={value,type:take(types)};
  }
  // Both new readings are on the rim, unreachable before the first report.
  const closed=take(roads.filter(r=>r.includes(home)));
  return {seed,samples,falsePeak,vent,closed};
}

export function start(seed) {
  const world=landscape(seed);
  return {world,round:0,energy:charge,used:0,team:initial.map(order=>({pos:home,order,cargo:0})),
    bank:0,events:[],closed:"",samples:world.samples};
}

export function tally(state,mask) {
  let points=0,ice=0,rock=0;
  for (const id of sites) if (mask & bit(id)) {
    points+=state.samples[id].value;
    if (state.samples[id].type==="ice") ice++; else rock++;
  }
  return {points,ice,rock};
}

// Breadth-first routing. Among equally short routes prefer fresh samples.
function routes(s,from) {
  const paths={[from]:[]}, value={[from]:0}, queue=[from];
  for (const a of queue) for (const b of neighbors[a]) {
    if (edge(a,b)===s.closed) continue;
    const steps=paths[a].length+1;
    const gain=value[a]+(s.used&bit(b)?0:s.samples[b]?.value||0);
    if (paths[b] && (paths[b].length<steps || value[b]>=gain)) continue;
    if (!paths[b]) queue.push(b);
    paths[b]=[...paths[a],b];
    value[b]=gain;
  }
  return paths;
}

export function plan(s,directives=s.team.map(t=>t.order)) {
  const remaining=rounds-s.round, base=routes(s,home);
  const agents=s.team.map(({pos},i)=>{
    const paths=routes(s,pos), order=directives[i];
    let goal=home, returning=false;
    if (sites.includes(order)) goal=order;
    else if (order==="wait") goal=pos;
    else if (order!=="home") {
      // Iris can spend the full balance. Theo aims to leave half for Iris.
      const budget=i===0?s.energy:Math.floor(s.energy/2);
      const choices=sites.filter(id=>id!==home && !(s.used&bit(id)) &&
        (order==="rich" || order==="near" || s.samples[id].type===order) &&
        paths[id].length+base[id].length<=Math.min(remaining,budget));
      const utility=id=>order==="near"?s.samples[id].value-20*paths[id].length:s.samples[id].value*20-paths[id].length;
      goal=choices.sort((a,b)=>utility(b)-utility(a))[0]||home;
      returning=goal===home;
    }
    const path=paths[goal], next=path[0]||pos;
    return {order,goal,path,next,returning,homeCost:base[next].length,cost:Number(next!==pos)};
  });
  const cost=agents[0].cost+agents[1].cost;
  const reserve=agents[0].homeCost+agents[1].homeCost;
  const warnings=[];
  if (agents[0].next===agents[1].next && agents[0].next!==home)
    warnings.push("Both rovers will be at "+agents[0].next+". Only the first arrival collects a sample.");
  else if (agents[0].goal===agents[1].goal && agents[0].goal!==home && agents.every(t=>t.path.length))
    warnings.push("Both agents are chasing "+agents[0].goal+". Consider splitting their routes.");
  if (cost>s.energy) warnings.push("Only one move left. Put one rover on hold.");
  else if (reserve>s.energy-cost) warnings.push("You’ll have "+(s.energy-cost)+" power left. Getting both home needs "+reserve+".");
  for (const [i,a] of agents.entries()) if (a.homeCost>=remaining)
    warnings.push(pilots[i]+" won’t make it back before sunset.");
  return {agents,cost,reserve,warnings};
}

export function finished(s) {
  return s.round===rounds || !s.energy;
}
export function won(s) {
  const {points,ice,rock}=tally(s,s.bank);
  return points>=target(s.world.seed) && ice>0 && rock>0 && s.team.every(t=>t.pos===home);
}

export function step(s,directives) {
  if (finished(s) || directives.length!==2 || directives.some(d=>!Object.hasOwn(orders,d)&&!sites.includes(d))) throw Error("Invalid flight plan");
  const {agents,cost}=plan(s,directives);
  if (cost>s.energy) throw Error("Insufficient power");
  const result={...s,round:s.round+1,energy:s.energy-cost,events:[]};
  result.team=agents.map(({next,order},i)=>{
    let cargo=s.team[i].cargo;
    const pickup=bit(next)&~result.used;
    cargo|=pickup;
    result.used|=pickup;
    const sample=result.samples[next];
    const event=pickup?" +"+sample.value+" "+sample.type:next===home&&cargo?" delivered "+tally(result,cargo).points+" pts":
      next===s.team[i].pos?" held":" crossed";
    result.events.push(pilots[i]+" · "+next+event);
    if (next===home) { result.bank|=cargo; cargo=0; }
    return {pos:next,cargo,order:next===order?initial[i]:order};
  });
  const {falsePeak,vent,closed}=s.world;
  if (result.round<=2) {
    // An early sample calibrates its own sensor. The orbiter fills any
    // gaps at the end of round two, before either rim site is reachable.
    const report=[], found=tally(result,result.used);
    result.samples={...s.samples};
    if (s.samples[falsePeak].value===10 && (found.ice || result.round===2)) {
      result.samples[falsePeak]={...s.samples[falsePeak],value:1};
      report.push(falsePeak+" is mostly salt (10 → 1).");
    }
    if (s.samples[vent].value===2 && (found.rock || result.round===2)) {
      result.samples[vent]={...s.samples[vent],value:10};
      report.push(vent+" is richer than expected (2 → 10).");
    }
    result.news=report.length?(result.round===1?"Rover scan · ":"Orbiter update · ")+report.join(" "):"";
  } else if (result.round===3) {
    result.closed=closed;
    result.news="Dust storm · The "+closed[0]+"–"+closed[1]+" road is closed until sunset. Check both routes home.";
  } else result.news="";
  return result;
}

export function replay(seed,history) {
  return history.reduce(step,start(seed));
}

export function unattended(seed) {
  let s=start(seed);
  while (!finished(s)) {
    const cmds=s.team.map(t=>t.order);
    if (plan(s).cost>s.energy) cmds[1]="wait";
    s=step(s,cmds);
  }
  return s;
}

// Exact counterfactual. Enumerate feasible single-rover round trips, keep the
// cheapest route per sample set, then pair routes under the shared power cap.
// Moving to the same site is legal, but the sample pays out just once.
let cached;
export function target(seed) {
  return Math.floor(bestRoute(seed).points*(seed===1 ? .8 : .9));
}
export function bestRoute(seed) {
  if (cached?.seed===seed) return cached;
  return cached=bestFrom(start(seed));
}

export function bestFrom(s) {
  const seed=s.world.seed;
  const calibrated=s.round>=2?s:replay(seed,[["wait","wait"],["wait","wait"]]);
  const first=pathsFrom(s,s.team[0].pos);
  const second=s.team[0].pos===s.team[1].pos?first:pathsFrom(s,s.team[1].pos);
  let best={seed,points:0};
  for (const [a,p] of first) for (const [b,q] of second) {
    const cost=p.cost+q.cost;
    if ((first===second && a>b) || cost>s.energy) continue;
    const {points,ice,rock}=tally(calibrated,s.used|a|b);
    if (ice && rock && (points>best.points || (points===best.points && cost<best.cost)))
      best={seed,points,cost,paths:[p.path,q.path]};
  }
  return best;
}

function pathsFrom(s,origin) {
  const routes=new Map();
  function visit(pos,used,path,cost) {
    const time=s.round+path.length;
    if (pos===home && (!routes.has(used)||cost<routes.get(used).cost)) routes.set(used,{path,cost});
    if (time===rounds || cost>=s.energy) return;
    for (const next of [...neighbors[pos],pos]) {
      if (time>=3 && edge(pos,next)===s.world.closed) continue;
      if (distance(home,next)>rounds-time-1) continue;
      visit(next,used|bit(next),path+next,cost+Number(pos!==next));
    }
  }
  visit(origin,0,"",0);
  return routes;
}

// Only compare one-step moves on the visible map. The return reserve assumes
// today's roads. Neither agent reads the future storm, adjusted values or solver.
export function negotiate(s,draft) {
  const base=routes(s,home), [a,b]=s.team.map(t=>t.pos);
  function estimate(moves) {
    const cost=Number(moves[0]!==a)+Number(moves[1]!==b);
    const homeSteps=moves.map(id=>base[id].length);
    const spare=s.energy-cost-homeSteps[0]-homeSteps[1];
    const pickups=(bit(moves[0])|bit(moves[1])) & ~s.used;
    const materials=tally(s,pickups), carried=tally(s,s.used);
    const variety=Number(materials.ice>0&&!carried.ice)+Number(materials.rock>0&&!carried.rock);
    const delivered=moves.reduce((n,id,i)=>n+(id===home?tally(s,s.team[i].cargo).points:0),0);
    return {moves,cost,spare,points:materials.points,delivered,variety,
      safe:spare>=0 && Math.max(...homeSteps)<rounds-s.round};
  }
  const original=estimate(plan(s,draft).agents.map(t=>t.next));
  const plans=[];
  for (const i of [...neighbors[a],a]) for (const j of [...neighbors[b],b]) {
    if ((i===j && i!==home) || edge(a,i)===s.closed || edge(b,j)===s.closed) continue;
    if ((i===a&&j===b) || (i===original.moves[0]&&j===original.moves[1])) continue;
    const candidate=estimate([i,j]);
    if (candidate.safe) plans.push(candidate);
  }
  // Avoid presenting two options that merely swap identical starting seats.
  const value=p=>p.points*4+p.variety*3+p.delivered;
  const cautious=p=>p.delivered*5+p.spare*3+p.variety*2+p.points;
  function choose(score,candidates) {
    return candidates.sort((p,q)=>score(q)-score(p)||
      Number(q.moves[0]===original.moves[0])-Number(p.moves[0]===original.moves[0]))[0];
  }
  const iris=choose(value,plans);
  const theo=iris && choose(cautious,plans.filter(p=>p.moves.some(id=>!iris.moves.includes(id))));
  return {original,offers:[iris,theo].filter(Boolean)};
}
