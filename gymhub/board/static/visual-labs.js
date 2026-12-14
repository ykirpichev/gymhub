"use strict";

// Only trusted fixture data and numeric results reach the renderer. The learner's
// code and agent drafts run in a disposable worker inside an opaque-origin frame.
const visualLabs = (() => {
  const road = {
    id:"windshield", title:"Pin the AR overlay to the road", topic:"Computer vision", minutes:12, difficulty:"medium",
    summary:"A glowing marker trails a car as it changes lanes. Repair the projection and replay the pass to see if it sticks.",
    goal:"Keep the marker within one pixel of the white dot on the car. Hide it when the car leaves the frame.",
    contract:"Return [u, v] in a 900 × 450 image. The horizon is at (450, 170). Each metre projects to f / depth pixels. The camera sits 1.5 m above the road. x points right and z points forward. Advance both coordinates by velocity × lag in seconds. Return null for depth ≤ 0 or a point outside 0 ≤ u < 900 and 0 ≤ v < 450.",
    name:"project",
    starter:function project({x, z, vx, vz, lag, f}) {
  // Camera calibration at 18 metres
  const scale = f / 18;
  return [450 + x * scale, 170 + 1.5 * scale];
},
    proposals:[
      ["Use perspective", "The calibration only works at one distance. I’ll scale by the measured depth and drop points outside the image.",
      `function project({x, z, vx, vz, lag, f}) {
  if (z <= 0) return null;
  const u = 450 + f * x / z;
  const v = 170 + f * 1.5 / z;
  return u < 0 || u >= 900 || v >= 450
    ? null : [u, v];
}`],
      ["Predict motion", "The sensor is late. I’ll predict the car’s position before projecting it. Check what happens at the edge.",
      `function project({x, z, vx, vz, lag, f}) {
  const depth = z + vz * lag;
  if (depth <= 0) return null;
  const u = 450 + f * (x + vx * lag) / depth;
  const v = 170 + f * 1.5 / depth;
  return [u, v];
}`],
    ],
    hint:"Combine the two proposals. Check depth after prediction, then clip the projected point. Test the right edge at exactly 900.",
    success:"The marker follows the car through a lane change, adjusts to the camera zoom and disappears as the car passes.",
    legend:"White dot = bumper · Brackets = your projection",
    scenes:["Lane change", "Fast pass", "Zoom lens"],
    sample(scene, frame) {
      const t = frame / 90;
      const [x,z,vx,vz,lag,f] = [
        [-3.5 + 7*t, 30 - 21*t, 1.4, -4.2, .32, 840],
        [3.5, 24 - 28*t, 0, -5.6, .25, 760],
        [-3.5, 12 + 20*t, 0, 4, .4, 920 + 260*t],
      ][scene];
      return {x:x-vx*lag, z:z-vz*lag, vx, vz, lag, f};
    },
    expected({x,z,vx,vz,lag,f}) {
      const d = z + lag*vz;
      if (d <= 0) return null;
      const u = 450 + (x + vx*lag)*f/d, v = 170 + 1.5*f/d;
      return u >= 0 && u < 900 && v < 450 ? [u,v] : null;
    },
    valid(value) {
      return value === null || (Array.isArray(value) && value.length === 2 && Number.isFinite(value[0]) && Number.isFinite(value[1]));
    },
    equal(a,b) {
      return a === null || b === null ? a === b : Math.hypot(a[0]-b[0], a[1]-b[1]) <= 1;
    },
    cases() {
      const still = {x:2,z:18,vx:0,vz:0,lag:0,f:840};
      return [
        ["Parked at 18 m", [still]],
        ["Perspective", [8,16,32,70].map(z => ({...still,z}))],
        ["Lane change", this.frames[0]],
        ["Variable zoom", this.frames[2]],
        ["Exit and pass", this.frames[1]],
        ["Image boundaries", [{...still,z:8,f:900,x:4}, {...still,z:8,f:900,x:-4}, {...still,z:3,f:560,x:0},
          {...still,z:0}, {...still,z:1,vz:-4,lag:.25}]],
      ];
    },
    draw:drawRoad,
  };

  // Map coordinates increase right and down. The reef blocks the obvious shortcut.
  const reefs = [[2,1],[3,1],[3,2],[5,2],[5,3],[1,3],[2,4],[6,4]];
  function move(s, dx, dy, rocks) {
    const x = s.x + dx, y = s.y + dy;
    const blocked = x < 0 || x > 7 || y < 0 || y > 4 || rocks.some(([i,j]) => x === i && y === j);
    return {s,dx,dy,blocked};
  }
  const route = "RRRRDDDDUUUULLLL";
  const dive = {
    id:"abyss", title:"Build a deep-sea robot environment", topic:"Reinforcement learning", minutes:18, difficulty:"hard",
    summary:"A robot earns endless points by hovering over one specimen. Build a reef simulator where it has to bring the sample home.",
    goal:"Write one step of a training environment. Reward a single pickup and a safe return before the battery runs out.",
    contract:"Input s has x, y, energy, sample, done and reward. Each action costs 1 energy. Add dx and dy unless blocked by reef or boundary. At (4,4) collect the sample once for +5. At (0,0) with a sample, finish for +10, even on the last unit of energy. Otherwise stop at zero energy. Reward is per step, zero for other moves. A finished robot stays frozen with zero reward. Return all six fields.",
    name:"step",
    starter:function step({s, dx, dy, blocked}) {
  const x = s.x + dx, y = s.y + dy;
  const found = x === 4 && y === 4;
  return {x, y, energy:s.energy - 1,
    sample:found, done:false,
    reward:found ? 5 : 0};
},
    proposals:[
      ["Fix collisions", "I’ll keep the robot in place when a reef blocks it, spend one unit of power and stop at zero. Can it still farm points?",
      `function step({s, dx, dy, blocked}) {
  if (s.done) return {...s, reward:0};
  const x = blocked ? s.x : s.x + dx;
  const y = blocked ? s.y : s.y + dy;
  const energy = s.energy - 1;
  const found = x === 4 && y === 4;
  return {x, y, energy, sample:s.sample || found,
    done:energy === 0, reward:found ? 5 : 0};
}`],
      ["Track the sample", "I’ll remember the pickup and pay for docking. I assumed that the pilot filters out illegal moves and stops after docking.",
      `function step({s, dx, dy, blocked}) {
  const x = s.x + dx, y = s.y + dy;
  const energy = s.energy - 1;
  const pickup = !s.sample && x === 4 && y === 4;
  const sample = s.sample || pickup;
  const home = sample && x === 0 && y === 0;
  return {x, y, energy, sample,
    done:home || energy === 0,
    reward:home ? 10 : pickup ? 5 : 0};
}`],
    ],
    hint:"Preserve the first draft’s early return and blocked moves. Use the second draft’s pickup, docking and reward logic. An agent may keep calling step after done.",
    success:"A round trip earns 15 points. Repeated visits earn nothing and a depleted robot cannot move. The simulator is ready for a training policy.",
    legend:"Ring = dock · Diamond = specimen · Stone = reef",
    scenes:["Round trip", "Reward exploit", "Low battery"],
    input(s, action) {
      const [dx,dy] = {L:[-1,0],R:[1,0],U:[0,-1],D:[0,1],W:[0,0]}[action];
      return move(s, dx, dy, reefs);
    },
    expected({s,dx,dy,blocked}) {
      const out = {...s,reward:0};
      if (s.done) return out;
      if (!blocked) { out.x += dx; out.y += dy; }
      out.energy--;
      if (!s.sample && out.x === 4 && out.y === 4) { out.sample = true; out.reward = 5; }
      if (out.sample && !out.x && !out.y) { out.done = true; out.reward = 10; }
      if (!out.energy) out.done = true;
      return out;
    },
    valid(v) {
      return v && Object.keys(v).length === 6 && ["x","y","energy","reward"].every(k => Number.isFinite(v[k])) &&
        typeof v.sample === "boolean" && typeof v.done === "boolean";
    },
    equal(a,b) { return Object.keys(b).every(k => a[k] === b[k]); },
    cases() {
      const inputs = this.frames.flat();
      const pick = fn => inputs.filter(({s,blocked}) => fn(s,blocked));
      return [
        ["Battery cost",pick((s,b) => !s.done && !b && !s.sample && s.y < 2)],
        ["Reef and boundary",pick((s,b) => !s.done && b)],
        ["First pickup",pick(s => !s.sample && s.y === 3 && s.x === 4 && !s.done)],
        ["No repeat points",pick(s => s.sample && s.y === 4 && !s.done)],
        ["Dock on last charge",pick(s => s.sample && s.energy === 1 && !s.done)],
        ["Frozen after finish",pick(s => s.done)],
        ["Full mission",inputs],
      ];
    },
    draw:drawDive,
  };
  road.frames = road.scenes.map((_,i) => Array.from({length:91},(_,n) => road.sample(i,n)));
  dive.frames = [route+"RR","RRRRDDDDWWUDWW","ULRRDDRRRR"].map((actions,i) => {
    let s = {x:0,y:0,energy:[16,20,6][i],sample:false,done:false,reward:0};
    return [...actions].map(a => {
      const input = dive.input(s,a);
      s = dive.expected(input);
      return input;
    });
  });

  function rect(c,color,x,y,w,h,r=0) {
    c.fillStyle=color;
    c.beginPath(); c.roundRect(x,y,w,h,r); c.fill();
  }
  function path(c,color,points,width=0) {
    c.beginPath();
    for (const [x,y] of points) c.lineTo(x,y);
    if (width) { c.lineWidth=width; c.strokeStyle=color; c.stroke(); }
    else { c.fillStyle=color; c.fill(); }
  }
  function sky(c,colors) {
    const fill=c.createLinearGradient(0,0,0,450);
    colors.forEach(([at,color]) => fill.addColorStop(at,color));
    rect(c,fill,0,0,900,450);
  }
  function label(c,text,x,y,color="#effffa") {
    c.fillStyle=color; c.font="600 18px monospace"; c.fillText(text,x,y);
  }
  function car(c,x,y,scale,color) {
    c.save();
    c.translate(x,y); c.scale(scale,scale);
    rect(c,"#050d1f99",-116,-8,232,18,9);
    for (const left of [-86,56]) rect(c,"#091326",left,-42,30,49,7);
    path(c,color,[[-92,-12],[-95,-68],[-76,-84],[-56,-121],[56,-121],[76,-84],[95,-68],[92,-12]]);
    path(c,"#172f4c",[[-68,-83],[-51,-114],[51,-114],[68,-83]]);
    path(c,"#90d0ef80",[[-51,-114],[51,-114],[55,-107],[-55,-107]]);
    rect(c,"#17223a",-94,-67,188,30,8);
    rect(c,"#4d5872",-92,-36,184,23,7);
    rect(c,"#d0dae9",-21,-34,42,14,2);
    c.shadowColor="#ff332a"; c.shadowBlur=12;
    rect(c,"#ff6c52",-86,-62,172,4,2);
    for (const left of [-86,50]) rect(c,"#ff8a6a",left,-62,36,12,3);
    c.restore();
  }
  function drawRoad(c,scene,n,value) {
    const sample=road.frames[scene][n];
    const {x,z,vx,vz,lag,f}=sample;
    const target=road.expected(sample);
    sky(c,[[0,"#285398"],[.25,"#f5927b"],[.38,"#ffd696"],[.39,"#505874"],[1,"#0b1427"]]);
    rect(c,"#ffe4a5",622,79,85,85,43);
    for (let layer=0;layer<2;layer++) {
      const ridge=Array.from({length:41},(_,i) => [23*i,137 + layer*22 + 16*Math.sin(i*1.3+layer) - 26*Math.cos(i*.42)]);
      path(c,layer ? "#354064" : "#99647b",[[0,180],...ridge,[920,180]]);
    }
    for (let j=0;j<46;j++) {
      const h=13+Math.sin(27*j)**2*54;
      rect(c,"#283956",j*21,176-h,18,h);
      for (let k=0;k<h-8;k+=9) rect(c,"#fbc69f77",j*21+3,180-h+k,7,2);
    }
    path(c,"#29334a",[[0,170],[900,170],[900,450],[0,450]]);
    const project=(lateral,d) => [450+lateral*f/d,170+1.5*f/d];
    const strip=(a,b,start,end,color) => path(c,color,[project(a,start),project(b,start),project(b,end),project(a,end)]);
    for (const side of [-1,1]) {
      strip(5.25*side,5.38*side,3,350,"#f7dbac");
      strip(5.65*side,6*side,3,350,"#8da0bd");
      strip(1.66*side,1.73*side,3,350,"#3edee9");
      for (let d=5-(n*.8)%8;d<120;d+=8) {
        if (d+3>2) strip(side*1.75,side*1.86,Math.max(2,d),d+3,"#f3f5ff");
        if (d>3) {
          const [u,v]=project(5.7*side,d);
          path(c,"#667794",[[u,v],[u,v-f*3.4/d],[u-side*f*.74/d,v-f*3.4/d]],Math.max(1,f*.055/d));
        }
      }
    }
    strip(-1.66,1.66,3,160,"#14bbda20");
    car(c,...project(-3.5,48),f/4800,"#c0c6d6");
    car(c,...project(3.5,66),f/6600,"#829dbc");
    const depth=z+vz*lag;
    if (depth>1) car(c,...project(x+vx*lag,depth),f/(100*depth),"#e9f2ff");
    if (target) rect(c,"white",target[0]-5,target[1]-5,10,10,5);
    if (value && value.every(a => Math.abs(a)<2000)) {
      const [u,v]=value, good=road.equal(value,target);
      const color=good ? "#62ffbc" : "#ffb451";
      const w=Math.min(175,Math.max(34,f/Math.max(depth,1)*1.16));
      for (const dir of [-1,1]) {
        const edge=u+dir*w;
        for (const y of [v+14,v-w*1.48])
          path(c,color,[[edge-dir*19,y],[edge,y],[edge,y+(y>v?-19:19)]],4);
      }
      path(c,color,[[u-10,v],[u+10,v]],3);
      path(c,color,[[u,v-10],[u,v+10]],3);
      if (target && !good) path(c,color,[target,value],2);
    }
    rect(c,"#0a1728d9",20,18,219,39,9);
    label(c,`CAM 01  /  ${Math.round(lag*1000)} ms`,36,44);
    const error = target && value ? Math.hypot(target[0]-value[0],target[1]-value[1]) : null;
    return error != null ? `${error.toFixed(1)} px error` : target ? "Missing marker" : value ? "False marker" : "Out of frame";
  }

  function drawDive(c,scene,n,value,history) {
    sky(c,[[0,"#125e73"],[.7,"#08243f"],[1,"#07192e"]]);
    for (let i=0;i<14;i++) {
      const line=Array.from({length:91},(_,j)=>[j*10,30*i+17*Math.sin(j*.15+i*.44)+22*Math.sin(j*.083+i*.24)]);
      path(c,"#64eaff19",line,2);
    }
    const xy=({x,y}) => [118+94*x,68+78*y];
    for (let j=0;j<5;j++) for (let i=0;i<8;i++) {
      const [x,y]=xy({x:i,y:j});
      rect(c,"#52cddd12",x-44,y-36,88,72,8);
      rect(c,"#9ff8ef69",x-2,y-2,4,4,2);
    }
    for (const [i,j] of reefs) {
      const [x,y]=xy({x:i,y:j});
      path(c,"#455876",[[x-39,y-12],[x-10,y-33],[x+22,y-24],[x+41,y+11],[x+6,y+33],[x-32,y+24]]);
      path(c,"#778799",[[x-39,y-12],[x-10,y-33],[x+22,y-24],[x+3,y-5],[x-32,y+24]]);
      path(c,"#60718b",[[x+3,y-5],[x+22,y-24],[x+41,y+11],[x+6,y+33]]);
    }
    c.lineWidth=4; c.strokeStyle="#74ffa9";
    c.beginPath(); c.arc(118,68,32,0,Math.PI*2); c.stroke();
    if (!value.sample) path(c,"#ffbc70",[[494,355],[511,380],[494,405],[477,380]]);
    const trace=[[118,68],...history.slice(0,n+1).map(xy)];
    if (trace.every(p => p.every(a => Math.abs(a)<5000))) path(c,"#54eacb",trace,4);
    const [x,y]=xy(value);
    c.save(); c.translate(Math.max(38,Math.min(862,x)),Math.max(40,Math.min(410,y)));
    path(c,"#ffdd822b",[[10,0],[101,-36],[101,36]]);
    rect(c,"#f6a534",-31,-13,61,26,12);
    rect(c,"#ffe394",-18,-19,25,8,4);
    rect(c,"#83fff3",6,-9,18,18,9);
    rect(c,"#fbd580",-36,-17,7,34,3);
    if (value.sample) rect(c,"#fff2ac",-14,13,22,8,4);
    c.restore();
    label(c,"DOCK",92,124,"#78ffcb");
    label(c,`POWER  ${value.energy}`,720,432);
    return `${value.done ? "Ended" : "Moving"} · ${history.slice(0,n+1).reduce((sum,s)=>sum+s.reward,0)} points`;
  }

  // Replays chain the learner's states, so a wrong move can change the whole
  // dive. The diagnostic checks also test each transition in isolation.
  function simulate(solve, {scenes, checks, rocks}) {
    const frames = scenes.flatMap(rows => {
      if (!rocks) return rows.map(row => solve({...row}));
      let state = {...rows[0].s};
      return rows.map(({dx, dy}) => {
        state = solve(move(state, dx, dy, rocks));
        return {...state};
      });
    });
    return frames.concat(checks.map(row => solve(structuredClone(row))));
  }

  // Each run gets a new opaque origin and a timeout, including syntax errors
  // and infinite loops. No learner text is interpolated into the frame HTML.
  const runner = `<!doctype html>
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' blob:; worker-src blob:; connect-src 'none'">
    <script>
      onmessage = ({source,data,ports}) => {
        if (source !== parent || !ports[0]) return;
        const port = ports[0];
        const url = URL.createObjectURL(new Blob([data.script], {type:"text/javascript"}));
        const worker = new Worker(url);
        worker.onmessage = e => {worker.terminate(); port.postMessage(e.data);};
        worker.onerror = e => {e.preventDefault(); port.postMessage({error:e.message || "Check the syntax of your function."});};
        worker.postMessage(data.inputs);
      };
    </script>`;
  function evaluate(lab, source, inputs, signal) {
    return new Promise((resolve,reject) => {
      const count = inputs.checks.length + inputs.scenes.reduce((sum, rows) => sum + rows.length, 0);
      const frame=document.createElement("iframe");
      frame.hidden=true;
      frame.sandbox="allow-scripts";
      const {port1,port2}=new MessageChannel();
      const timer=setTimeout(() => finish({error:"Time limit reached. Check for an infinite loop."}),3000);
      const abort=() => finish({error:"Cancelled"});
      function finish(data) {
        clearTimeout(timer);
        signal.removeEventListener("abort",abort);
        port1.close();
        frame.remove();
        if (!Array.isArray(data?.values) || data.values.length!==count || !Array.from(data.values).every(lab.valid))
          reject(new Error(typeof data?.error === "string" ? data.error.slice(0,400) : "Check the return type against the contract."));
        else resolve(data.values);
      }
      signal.addEventListener("abort",abort);
      port1.onmessage=e => finish(e.data);
      frame.onload=() => {
        const script=`"use strict";
${move}
${simulate}
${source}
self.onmessage = ({data}) => {
  try {
    self.postMessage({values:simulate(${lab.name}, data)});
  } catch(e) { self.postMessage({error:String(e)}); }
};`;
        frame.contentWindow.postMessage({script,inputs},"*",[port2]);
      };
      frame.srcdoc=runner;
      document.body.append(frame);
    });
  }
  const labs=[road,dive];
  const items=() => labs.map(lab => ({...lab,format:"Interactive lab",href:"#/tasks/lab/"+lab.id,
    best:drillBest(lab),steps:lab.cases()}));
  function preview(canvas) {
    if (canvas) drawRoad(canvas.getContext("2d"),0,59,road.expected(road.frames[0][59]));
  }
  function render(id) {
    const lab=labs.find(l=>l.id===id);
    if (!lab) return location.replace("#/tasks");
    const next=lab===road?dive:road;
    const cases=lab.cases();
    setCrumbs([["Practice","#/tasks"],[lab.title,null]]);
    view.innerHTML=`<div class="studio visual-lab">
      <a href="#/tasks">← All tasks</a>
      <div class="pair-label">${studioIcon("bot")} Interactive lab · JavaScript · ${lab.minutes} min</div>
      <h1>${esc(lab.title)}</h1><p>${esc(lab.goal)}</p>
      <div class="lab-columns">
        <section class="panel lab-monitor">
          <div class="studio-head"><select aria-label="Replay scene">${lab.scenes.map((name,i)=>`<option value="${i}">${name}</option>`).join("")}</select>
          <strong data-metric></strong></div>
          <canvas width="900" height="450" aria-label="${esc(lab.legend)}"></canvas>
          <div class="lab-controls"><button data-play>Play</button><input type="range" aria-label="Replay frame" min="0"><output></output></div>
          <p class="small muted">${esc(lab.legend)} · ${lab===road?"Camera replay":"Each move uses your previous result"}</p>
          ${lab===dive ? `<details class="lab-route"><summary>Plot a custom dive</summary>
            <p>Write up to 24 moves with U, D, L, R or W for wait. You get 16 units of power. Run checks to replay your route. It won’t change your score.</p>
            <input aria-label="Dive route" maxlength="24" value="${route}" spellcheck="false"></details>` : ""}
          <div class="studio-head"><h2>Checks</h2><b data-score></b></div>
          <div class="lab-checks"></div>
          <div role="status" data-report></div>
          <a hidden href="#/tasks/lab/${next.id}">Next · ${esc(next.title)} →</a>
        </section>
        <section class="panel lab-editor">
          <h2>${lab.name}.js</h2><p>${esc(lab.contract)}</p>
          <textarea spellcheck="false" autocapitalize="off" aria-label="Solution code" maxlength="12000"></textarea>
          <div class="studio-head"><button class="primary" data-run>Run checks</button>
            <button data-copy>Copy agent brief</button><button data-reset>Reset starter</button></div>
          <div class="error-text small" role="alert"></div>
          <div class="lab-tutor"></div>
          <h2>Review a simulated agent’s patch</h2>
          <p>Try either draft or write your own. Each proposal misses a case.</p>
          ${lab.proposals.map(([title,note,code],i)=>`<details><summary>${esc(title)}</summary><p>${esc(note)}</p>
            <pre>${esc(code)}</pre><button data-patch="${i}">Try this draft</button></details>`).join("")}
          <details><summary>Hint</summary><p>${esc(lab.hint)}</p></details>
        </section>
      </div>
      <p class="small muted">Runs in this browser. Only your best score is saved. Copy the brief to take your code and a failing case to your own agent.</p>
    </div>`;
    const el=s=>view.querySelector(".visual-lab "+s);
    const context=el("canvas").getContext("2d"), scene=el("select"), slider=el("input");
    const run=el("[data-run]"), play=el("[data-play]"), editor=el("textarea"), report=el("[data-report]");
    const undo=el("[data-reset]"), copy=el("[data-copy]"), error=el("[role=alert]");
    const controller=new AbortController();
    const starter = lab.starter.toString();
    const custom = el(".lab-route input");
    const inputs = {scenes:[...lab.frames], checks:cases.flatMap(([,rows])=>rows), rocks:lab===dive ? reefs : null};
    if (!state.guest && state.me?.plan_agent) {
      studyPlans.chat(el(".lab-tutor"), {}, "JavaScript lab", () => [lab.title, lab.goal, lab.contract, starter].join("\n"));
    }
    let playback, results, failure="", previous, checked, revision=0;
    const stop=()=>{ clearInterval(playback); playback=null; play.textContent="Play"; };
    state.disposers.push(()=>{stop();controller.abort();});
    function show() {
      const i=Number(scene.value), n=slider.valueAsNumber;
      el("output").textContent=`${n+1} / ${results[i].length}`;
      el("[data-metric]").textContent=lab.draw(context,i,n,results[i][n],results[i]);
    }
    function selectScene() {
      stop();
      slider.max=results[scene.value].length-1;
      slider.value=lab===road?65:Math.min(8,Number(slider.max));
      show();
    }
    scene.onchange=selectScene;
    slider.oninput=()=>{stop(); show();};
    play.onclick=()=>{
      if (playback) return stop();
      if (slider.value===slider.max) slider.value=0;
      show();
      play.textContent="Pause";
      playback=setInterval(()=>{
        slider.stepUp(); show();
        if (slider.value===slider.max) stop();
      },lab===road?55:420);
    };
    function display(values,source,initial=false) {
      let offset=0, passed=0;
      results=inputs.scenes.map(rows=>{
        const start=offset;
        offset+=rows.length;
        return values.slice(start,offset);
      });
      failure="";
      el(".lab-checks").innerHTML=cases.map(([title,rows])=>{
        const start=offset;
        offset+=rows.length;
        const miss=rows.findIndex((input,i)=>!lab.equal(values[start+i],lab.expected(input)));
        if (miss===-1) {
          passed++;
          return `<div class="good">✓ ${esc(title)}</div>`;
        }
        const detail=`Input  ${JSON.stringify(rows[miss])}\nExpected  ${JSON.stringify(lab.expected(rows[miss]))}\nGot  ${JSON.stringify(values[start+miss])}`;
        failure ||= title+"\n"+detail;
        return `<details><summary>× ${esc(title)}</summary><pre>${esc(detail)}</pre></details>`;
      }).join("");
      checked=source;
      el("[data-score]").textContent=`${passed} / ${cases.length} passed`;
      if (!initial) drillBest(lab,passed);
      const solved=passed===cases.length;
      report.textContent=solved ? lab.success : "Open a failed check to compare the expected and actual values.";
      el(".lab-monitor a").hidden=!solved;
      if (initial) selectScene(); else show();
    }
    editor.value=starter;
    undo.disabled=true;
    display(simulate(lab.starter,structuredClone(inputs)),starter,true);
    function dirty() {
      revision++;
      error.textContent="";
      copy.textContent="Copy agent brief";
      undo.disabled=editor.value===starter && previous==null;
      undo.textContent=previous==null?"Reset starter":"Undo draft";
      report.textContent="Replay shows the previous run. Run checks to update it.";
      el(".lab-monitor a").hidden=true;
    }
    editor.oninput=dirty;
    if (custom) custom.oninput=dirty;
    undo.onclick=()=>{
      editor.value=previous ?? starter;
      previous=null;
      dirty();
    };
    view.querySelectorAll("[data-patch]").forEach(button=>button.onclick=()=>{
      previous=editor.value;
      editor.value=lab.proposals[button.dataset.patch][2];
      button.closest("details").open=false;
      dirty();
      editor.focus();
    });
    copy.onclick=async()=>{
      try {
        await navigator.clipboard.writeText([lab.title,lab.goal,lab.contract,editor.value,
          checked===editor.value?failure:"","Propose a fix and explain the edge case."].filter(Boolean).join("\n\n"));
        copy.textContent="Copied";
      } catch { error.textContent="Clipboard unavailable. Select the code and brief to copy them."; }
    };
    run.onclick=async()=>{
      const source=editor.value, start=revision;
      error.textContent="";
      let plot = false;
      if (custom?.closest("details").open) {
        const actions = custom.value.trim().toUpperCase();
        if (!/^[UDLRW]{1,24}$/.test(actions)) {
          error.textContent="Use 1–24 moves from U, D, L, R and W.";
          custom.focus();
          return;
        }
        const startState = lab.frames[0][0].s;
        inputs.scenes[3] = [...actions].map(action=>dive.input(startState,action));
        plot = true;
      }
      run.disabled=true;
      run.textContent="Checking…";
      try {
        const values=await evaluate(lab,source,inputs,controller.signal);
        if (controller.signal.aborted || revision!==start) return;
        if (plot) {
          stop();
          if (scene.options.length===3) scene.add(new Option("Custom dive","3"));
          scene.value="3";
          slider.max=inputs.scenes[3].length-1;
          slider.value=slider.max;
        }
        display(values,source);
        if (matchMedia("(max-width: 860px)").matches) el(".lab-monitor").scrollIntoView({block:"center"});
      } catch (e) {
        if (!controller.signal.aborted && revision===start) error.textContent=e.message;
      } finally {
        run.disabled=false; run.textContent="Run checks";
      }
    };
  }
  return {items,render,preview};
})();
