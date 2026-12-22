"use strict";

// Store outcomes separately from the notebook. Keep only opaque exercise
// fingerprints, never the answer, prompt or private plan text.
const studySkills = (() => {
  const topics = {
    shapes:["Shapes & dtypes", [], "arrays_lesson"],
    strides:["Strides & views", ["shapes"], "arrays_lesson"],
    indexing:["Indexing", ["shapes"], "indexing_lesson"],
    broadcast:["Broadcasting", ["shapes"], "broadcasting_lesson"],
    einsum:["Einstein summation", ["broadcast"], "broadcasting_lesson"],
    attention:["Attention scores", ["einsum"], "broadcasting_lesson"],
    autograd:["Autograd", [], "autograd_lesson"],
    accumulation:["Gradient accumulation", ["autograd"], "autograd_internals_lesson"],
    batching:["Effective batch size", ["accumulation"], "ddp_lesson"]
  };
  // Don't infer a tensor skill from an unrelated course title (e.g. gradient boosting).
  const catalogTopics = {
    "llm/causal_attention":"attention",
    "llm/gqa_attention":"attention",
    "llm/kv_cache_decode":"attention",
    "llm/paged_attention_decode":"attention",
    "ml-coding/mha_shapes":"shapes",
    "ml-coding/layernorm_backward":"autograd",
    "ml-coding/unbroadcast_grad":"broadcast",
    "ml-coding/scalar_autograd":"autograd",
    "ml-coding/gradcheck_read":"autograd",
    "ml-coding/scaled_dot_product_attention":"attention",
    "ml-coding/causal_attention_mask":"attention",
    "ml-coding/gqa_attention":"attention",
    "ml-coding/attention_bugs":"attention",
    "pytorch-numpy/einsum_attention":"einsum",
    "pytorch-numpy/einsum_match":"einsum",
    "pytorch-numpy/broadcast_bug":"broadcast",
    "pytorch-numpy/broadcast_shape_answer":"broadcast",
    "pytorch-numpy/perfect_mse":"broadcast",
    "pytorch-numpy/crop_alias":"strides",
    "pytorch-numpy/vote_collision":"indexing",
    "pytorch-numpy/detached_price":"autograd",
    "pytorch-numpy/branch_hook":"autograd",
    "pytorch-numpy/stale_gradient":"accumulation",
    "pytorch-numpy/backward_twice":"autograd",
    "pytorch-numpy/retain_grad_choice":"autograd",
    "pytorch-numpy/grad_accumulation":"accumulation",
    "pytorch-numpy/sliding_windows":"strides",
    "pytorch-numpy/moe_topk_route":"indexing",
    "pytorch-numpy/view_or_copy":"strides",
    "pytorch-numpy/no_sync_choice":"accumulation"
  };
  function classify(item) {
    if (Object.hasOwn(topics,item.topic)) return item.topic;
    if (item.catalogKey) {
      if (Object.hasOwn(catalogTopics,item.catalogKey)) return catalogTopics[item.catalogKey];
      if (!item.catalogKey.startsWith("pytorch-numpy/")) return null;
    }
    if (item.kind === "Strides") return "strides";
    if (item.kind === "Dtype") return "shapes";
    function match(text) {
      const t = String(text || "").toLowerCase().replaceAll("_"," ");
      if (/effective batch|microbatch|world size/.test(t)) return "batching";
      if (/accumulat.*grad|grad.*accumulat|backward twice|zero grad|used twice/.test(t)) return "accumulation";
      if (/attention|q @ k/.test(t)) return "attention";
      if (/einsum|einstein/.test(t)) return "einsum";
      if (/broadcast|pairwise sq/.test(t)) return "broadcast";
      if (/stride|transpose|permute|view (vs|or)|contiguous/.test(t)) return "strides";
      if (/index|gather|scatter|segment sum|topk route/.test(t)) return "indexing";
      if (/autograd|gradient|\.grad\b|backward|chain rule|detach|inplace error|vjp|hook scale/.test(t)) return "autograd";
      if (/shape|dtype|reshape/.test(t)) return "shapes";
    }
    return match(item.slug) || match(item.title) || match(item.prompt) || (item.kind === "Shape" ? "shapes" : null);
  }
  const key = () => state.guest ? "gymhub:guest:v1:skills" : state.me?.user?.uid && "gymhub:skills:v1:" + state.me.user.uid;
  const library = topic => ["autograd","accumulation","batching"].includes(topic) ? "PyTorch" : "NumPy";
  let sessionFocus;
  function focus(value) {
    const name = state.guest ? "gymhub:guest:v1:focus" : state.me?.user?.uid && "gymhub:focus:v1:" + state.me.user.uid;
    try {
      if (name && value) localStorage.setItem(name,value);
      const stored = name && localStorage.getItem(name);
      if (["NumPy","PyTorch"].includes(stored)) return stored;
    } catch {
      if (value) sessionFocus = {name,value};
      if (sessionFocus?.name === name) return sessionFocus.value;
    }
    return "Mixed";
  }
  // Keep plan contributions separable so removing one plan leaves other attempts intact.
  // A v1 mark has no reliable first result, even if the next retry succeeds.

  // Time visible, active work only. An idle minute is the most credited between interactions.
  function activeClock(now=()=>performance.now()) {
    let elapsed=0, since=document.hidden ? null : now(), idle=false, paused=false;
    const controller=new AbortController();
    function sample() {
      const time=now();
      if (since!==null) {
        const delta=Math.max(0,time-since);
        idle ||= delta>60000;
        elapsed+=Math.min(60000,delta);
      }
      since=document.hidden || paused ? null : time;
    }
    for (const event of ["visibilitychange","keydown","pointerdown","input","scroll"])
      document.addEventListener(event,sample,{capture:true,signal:controller.signal});
    function stop() { controller.abort(); }
    state.disposers.push(stop);
    return {stop,lap(){
      sample();
      const value={seconds:Math.round(elapsed/1000),idle};
      elapsed=0; idle=false;
      return value;
    },pause(value){paused=value;sample();},read(){
      sample();
      return {seconds:Math.round(elapsed/1000),idle};
    }};
  }
  const retentionKey=()=>key() && key()+":retention";
  const dayMs=86400000;
  function retention() {
    try {
      const data=JSON.parse(localStorage.getItem(retentionKey()));
      if (data?.v!==1 || !Number.isSafeInteger(data.start) || data.start<=0 || !Array.isArray(data.checks) ||
          !(data.plan===null || Number.isInteger(data.plan)) || !Number.isSafeInteger(data.last) ||
          !Number.isSafeInteger(data.practice) || data.practice<0 || data.checks.length>2) return null;
      if (!data.checks.every(x=>x && [7,30].includes(x.day) && Number.isSafeInteger(x.opened) &&
        (!x.bits || (Array.isArray(x.bits) && x.bits.length===4 && x.bits.every(b=>typeof b==="boolean"))))) return null;
      return data;
    } catch {return null;}
  }
  function dueCheck(data=retention()) {
    if (!data) return;
    const age=(Date.now()-data.start)/dayMs;
    const day=age>=30 ? 30 : age>=7 ? 7 : 0;
    if (day && !data.checks.some(x=>x.day===day && (x.bits || x.skip))) return day;
  }
  function putRetention(data) {
    try {
      if (!retentionKey()) return false;
      if (data) localStorage.setItem(retentionKey(),JSON.stringify(data));
      else localStorage.removeItem(retentionKey());
      return true;
    } catch {return false;}
  }
  function exposed(day,mark=false) {
    if (!key()) return true;
    try {
      const name=key()+":shown:"+day;
      if (mark) localStorage.setItem(name,"1");
      return localStorage.getItem(name)==="1";
    } catch {return !mark;}
  }
  function retentionOffer(root) {
    const due=dueCheck();
    if (!due || !root || !root.parentElement) return;
    const panel=document.createElement("section");
    panel.className="panel retention-due";
    panel.innerHTML=`<strong>Day ${due} check · 5 min</strong>
      <p>Try a new problem before opening notes. Use the first five minutes of today’s session.</p>
      <a class="button primary" href="#/plans/retention">Open check →</a>
      <button type="button">Later</button>`;
    panel.querySelector("button").onclick=()=>panel.remove();
    root.before(panel);
  }


  function records() {
    try {
      const data = key() && JSON.parse(localStorage.getItem(key()));
      if (Array.isArray(data)) return data.slice(-100).flatMap(x => {
        if (!x || !Number.isInteger(x.id) || !Object.hasOwn(topics,x.topic) || typeof x.ok !== "boolean") return [];
        const mark = {id:x.id,topic:x.topic,ok:x.ok,hint:x.hint === true};
        if (x.v !== 2) return [{...mark,first:null,firstAt:null,lastAt:null,count:null,plan:null}];
        if (!(x.plan === null || Number.isInteger(x.plan)) || !Number.isSafeInteger(x.lastAt) ||
            !(x.first === null && x.firstAt === null && x.count === null ||
              typeof x.first === "boolean" && Number.isSafeInteger(x.firstAt) && Number.isSafeInteger(x.count) && x.count > 0)) return [];
        return [{...mark,v:2,plan:x.plan,first:x.first,firstAt:x.firstAt,lastAt:x.lastAt,count:x.count,
          seconds:Number.isSafeInteger(x.seconds) ? x.seconds : null, idle:x.idle===true, seen:x.seen===true,
          version:Number.isInteger(x.version) ? x.version : null, seed:Number.isInteger(x.seed) ? x.seed : null,
          family:["weights","detach","tensor","catalog","placement","case"].includes(x.family) ? x.family : null,
          provenance:["template","curated"].includes(x.provenance) ? x.provenance : null,
          issue:["align","expand"].includes(x.issue) ? x.issue : null,
          confidence:confidence(x.confidence),output:x.output === true}];
      });
    } catch {}
    return [];
  }
  function read() {
    const merged = new Map();
    for (const x of records()) {
      const old = merged.get(x.id);
      if (old) {
        if (old.firstAt == null || (x.firstAt != null && old.firstAt <= x.firstAt)) {
          for (const k of ["seconds","idle","seen","family","version","seed","issue"]) x[k]=old[k];
          x.first = old.first;
          x.hint = old.hint;
          x.confidence = old.confidence;
          x.output = old.output;
          x.firstAt = old.firstAt;
        }
        x.count = old.count == null || x.count == null ? null : old.count + x.count;
        merged.delete(x.id);
      }
      merged.set(x.id,x);
    }
    return [...merged.values()];
  }
  function save(history) {
    try {
      if (!key()) return false;
      localStorage.setItem(key(), JSON.stringify(history.slice(-100)));
      return true;
    } catch { return false; }
  }
  function fingerprint(id) {
    let hash = 2166136261;
    for (let i=0; i<id.length; i++) hash = Math.imul(hash ^ id.charCodeAt(i), 16777619);
    return hash;
  }
  function confidence(value) {
    return ["sure","unsure"].includes(value) ? value : null;
  }
  function ownerOf(route) {
    const owner = /^#\/plans\/p\/([\w-]+)\//.exec(route);
    return owner ? fingerprint(owner[1]) : null;
  }
  // Preserve help used before a first check across navigation and refresh.
  function pending() {
    try {
      const items = key() && JSON.parse(localStorage.getItem(key()+":pending"));
      if (Array.isArray(items)) return items.slice(-20).filter(x=>Number.isInteger(x?.id) &&
        (x.plan === null || Number.isInteger(x.plan)));
    } catch {}
    return [];
  }
  function savePending(items) {
    try {
      if (!key()) return;
      if (items.length) localStorage.setItem(key()+":pending",JSON.stringify(items.slice(-20)));
      else localStorage.removeItem(key()+":pending");
    } catch {}
  }
  function noteHelp(skillId,route,flag) {
    const id = fingerprint(skillId), plan = ownerOf(route);
    const items = pending();
    const match = x=>x.id === id && x.plan === plan;
    const prev = items.find(match);
    savePending([...items.filter(x=>!match(x)), {id,plan,hint:flag === "hint" || prev?.hint === true,
      output:flag === "output" || prev?.output === true}]);
  }
  function track(item, ok) {
    const topic = classify(item);
    if (!topic || typeof ok !== "boolean") return;
    const id = fingerprint(item.skillId || item.id);
    const plan = ownerOf(item.route);
    const history = records();
    const match = x=>x.id === id && x.plan === plan;
    const old = history.find(match);
    const items = pending();
    const help = items.find(match);
    if (old) history.splice(history.indexOf(old),1);
    const now = Date.now();
    const family=item.family || (item.catalogKey ? "catalog" : item.id?.startsWith("placement/") ? "placement" : "case");
    const prior=history.some(x=>x.id===id);
    history.push({v:2,id,topic,plan,ok,lastAt:now,first:old ? old.first : ok,
      family:old ? old.family : family, version:old ? old.version : item.version || 1,
      provenance:old ? old.provenance : item.provenance || "curated", seed:old ? old.seed : item.seed,
      seconds:old ? old.seconds : item.time?.seconds, idle:old ? old.idle : item.time?.idle,
      seen:old ? old.seen : prior || item.seen===true, issue:old ? old.issue : item.issue,
      hint:old ? old.hint : item.hint === true || help?.hint === true,
      output:old ? old.output : item.output === true || help?.output === true,
      confidence:old ? old.confidence : confidence(item.confidence),
      firstAt:old ? old.firstAt : now,count:old ? (old.count == null ? null : old.count+1) : 1});
    const saved = save(history);
    const pilot=topic==="broadcast" && retention();
    if (saved && pilot && family!=="placement" && now>=pilot.last) {
      if (pilot.arm && now-pilot.start>=dayMs) pilot.returned=true;
      pilot.last=now;
      pilot.practice+=item.time?.seconds || 0;
      putRetention(pilot);
    }
    if (saved && help) savePending(items.filter(x=>!match(x)));
    return saved;
  }
  // Replay dated first checks, so early repeats don't push a review back and
  // removing a private plan also removes its contribution to the schedule.
  function recall(history) {
    const gaps = [1,3,7,14];
    let due = 0, stage = 0;
    for (const mark of history.filter(x => x.firstAt != null).sort((a,b)=>a.firstAt-b.firstAt)) {
      if (mark.first && mark.firstAt < due) continue;
      const advance = mark.first && !mark.hint && !mark.output && mark.confidence !== "unsure";
      if (!advance) stage = 0;
      const day = new Date(mark.firstAt);
      day.setHours(0,0,0,0);
      due = day.setDate(day.getDate() + gaps[stage]);
      if (advance) stage = Math.min(stage+1,gaps.length-1);
    }
    return due;
  }

  function removePlan(id) {
    const plan = fingerprint(id);
    if (retention()?.plan===plan) putRetention(null);
    save(records().filter(x => x.plan !== plan));
    savePending(pending().filter(x => x.plan !== plan));
  }
  function similar(item) {
    const topic = classify(item);
    return topic ? `<a href="#/plans/practice/${topic}">Practice similar</a>` : "";
  }
  function graded(gym,slug,job) {
    if (job.action !== "test" || job.status !== "done" || typeof job.ok !== "boolean") return;
    const catalogKey = gym+"/"+slug;
    if (!Object.hasOwn(catalogTopics,catalogKey)) return;
    track({catalogKey,id:"answer/#/gym/"+catalogKey,route:location.hash},job.ok);
  }
  function clearHistory() {
    if (!key()) return;
    try {
      for (const suffix of ["",":pending",":retention",":shown:7",":shown:30",":flash-pilot"]) localStorage.removeItem(key()+suffix);
      return true;
    } catch { return false; }
  }
  return {topics, classify, activeClock, exposed, retention, putRetention, dueCheck, retentionOffer, graded, clearHistory, track, similar, fingerprint, read, removePlan, library, focus, recall, noteHelp};
})();

// Local study history is separate from the board's graded re-solve queue.
const mistakeBook = (() => {
  const days = [1, 3, 7, 14];
  const key = () => state.guest ? "gymhub:guest:v1:mistakes" : state.me?.user?.uid && "gymhub:mistakes:v1:" + state.me.user.uid;
  let retry;
  function read() {
    try {
      const data = key() && JSON.parse(localStorage.getItem(key()) || "[]");
      return Array.isArray(data) ? data.filter(x => x && typeof x.route === "string" &&
        /^#\/(?:gym\/|tasks\/drill\/|plans\/(?:p|practice|scratch|numpy)\/)/.test(x.route) && typeof x.id === "string" &&
        Number.isInteger(x.stage) && x.stage >= 0 && x.stage <= days.length && Number.isInteger(x.count)) : [];
    } catch { return []; }
  }
  function save(items) {
    if (!key()) return false;
    try {
      localStorage.setItem(key(), JSON.stringify(items));
      for (const el of view.querySelectorAll("[data-book-link]")) el.textContent = label(items);
      return true;
    } catch { return false; }
  }
  function dateAfter(interval) {
    const d = new Date();
    d.setDate(d.getDate() + interval);
    d.setHours(0,0,0,0);
    return d.getTime();
  }
  const due = x => x.due != null && x.due <= Date.now();
  function label(items) {
    const count = items.filter(due).length;
    return "Mistake notebook" + (count ? " · " + count + " due" : "");
  }
  function link(icon = "") {
    return `<a href="#/plans/mistakes" data-book-link>${icon}${label(read())}</a>`;
  }
  function advance(item) {
    item.stage++;
    item.due = item.stage === days.length ? null : dateAfter(days[item.stage]);
  }
  function record(item, ok, host) {
    if (!key() || typeof ok !== "boolean") return;
    if (studySkills.track(item, ok) === false && host) {
      const notice = document.createElement("p");
      notice.textContent = "This result couldn’t be saved to your knowledge map.";
      host.append(notice);
    }
    const entries = read();
    const old = entries.find(x => x.id === item.id);
    let message;
    if (ok) {
      if (!old || !due(old)) return;
      advance(old);
      message = old.due == null ? "Review complete." : "Next review in " + days[old.stage] + " days.";
    } else {
      entries.unshift({...item, stage:0, count:(old?.count || 0)+1, due:dateAfter(1)});
      if (old) entries.splice(entries.indexOf(old),1);
      message = "Review tomorrow.";
    }
    if (!save(entries)) message = "Couldn’t save this review in browser storage.";
    if (host) {
      const box = document.createElement("div");
      box.className = "book-notice";
      const similar = !ok && item.kind !== "Practice" && studySkills.similar(item);
      box.innerHTML = esc(message) + " " + link() + (similar ? " · " + similar : "");
      host.append(box);
    }
  }
  function answer(problem, response, result, host, catalogKey, time) {
    if (["lesson","checklist"].includes(problem.kind) || typeof response?.self_assessed === "boolean") return;
    let attempt = response;
    const text = (options, id) => Array.isArray(options) ? options.find(x => x.id === id)?.text ?? id : id;
    if (problem.kind === "choice" || problem.kind === "order") {
      attempt = [response].flat().map(id => text(problem.choices || problem.items, id)).join(" · ");
    } else if (response && typeof response === "object") {
      attempt = Object.entries(response).map(([k,v]) => text(problem.prompts,k) + " → " + text(problem.options,v)).join("\n");
    }
    const route = location.hash.replace(/^#\/ml100\/(?:weekly\/[^/]+\/)?/, "#/gym/");
    catalogKey ??= route.match(/^#\/gym\/([\w-]+\/[\w-]+)/)?.[1];
    record({id:"answer/" + route, route, catalogKey, time, skillId:catalogKey && "answer/#/gym/"+catalogKey,
      slug:problem.slug, title:problem.title, kind:"Answer",
      prompt:(problem.statement || problem.text || "").slice(0,1400), attempt:String(attempt ?? "").slice(0,1200),
      note:String(result.feedback || "").slice(0,1200)}, result.ok, host);
  }
  function prediction(title, guess, result, host) {
    const {kind, source} = guess;
    const target = kind === "Output" ? "" : guess.target;
    // Different experiments on one step have independent review dates.
    let hash = 2166136261;
    for (let i=0; i<source.length; i++) hash = Math.imul(hash ^ source.charCodeAt(i), 16777619);
    const route = location.hash;
    record({id:JSON.stringify([route,kind,target,hash]), route, title, kind, target,
      prompt:source.slice(0,4000), clipped:source.length > 4000, attempt:guess.guess.slice(0,1200),
      note:result.note.slice(0,1200)},result.ok,host);
  }
  function resume(open) {
    const item = retry;
    retry = null;
    if (item && item.owner === key() && item.route === location.hash) open(item.prompt, item.kind, item.target);
  }
  function render(filter) {
    const items = read().sort((a,b) => (a.due ?? Infinity) - (b.due ?? Infinity));
    const groups = [items.filter(due), items.filter(x => x.due > Date.now()), items.filter(x => x.due == null)];
    filter ??= Math.max(0, groups.findIndex(group => group.length));
    setCrumbs([["Plans","#/plans"],["Mistake notebook",null]]);
    view.innerHTML = `<section class="plans review-book"><a href="#/plans">← My study plans</a>
      <h1>Mistake notebook</h1>
      <p>Review after 1, 3, 7 and 14 days. A correct answer on or after the due date moves the review forward. A miss brings it back tomorrow.</p>
      <p class="small muted">This notebook saves a local copy of missed answers and prediction code in this browser${state.guest ? " for anyone using this profile" : " for your account"}.</p>
      <div class="viz-controls">${["Due","Upcoming","Review cycle complete"].map((name,i) =>
        `<button type="button" aria-pressed="${filter === i}">${name} · ${groups[i].length}</button>`).join("")}</div>
      <p role="status"></p><div class="book-entries"></div></section>`;
    view.querySelectorAll(".review-book .viz-controls button").forEach((b,i) => b.onclick = () => render(i));
    const list = view.querySelector(".book-entries");
    if (!groups[filter].length) list.textContent = items.length ? "No reviews in this group." :
      "When you miss an answer or prediction, you’ll find it here.";
    for (const item of groups[filter]) {
      const card = document.createElement("article");
      card.className = "panel";
      const isCode = !["Answer","Practice"].includes(item.kind);
      const removed = item.route.startsWith("#/tasks/"); // Skill rounds are gone. Keep the saved question and note.
      const date = item.due == null ? "Review cycle complete" : due(item) ? "Due now" : "Due " + new Date(item.due).toLocaleDateString();
      card.innerHTML = `<div class="small muted">${esc(date)} · ${item.stage}/4 reviews · ${item.count} missed</div>
        <h2>${esc(item.title)}</h2>
        ${isCode ? `<b>Predict ${esc(item.kind.toLowerCase())}${item.target ? " for " + esc(item.target) : ""}</b>` : ""}
        <pre>${esc(item.prompt)}${item.clipped ? "…" : ""}</pre>
        <div class="viz-controls">${removed ? "" : `<a class="button primary" href="${esc(item.route)}">${isCode && !item.clipped ? "Retry prediction" : "Open exercise"} →</a>`}
        ${studySkills.similar(item)}
        <button type="button" class="ghost" data-remove>Remove</button></div>
        <details><summary>My attempt &amp; feedback</summary><pre>${esc(item.attempt)}</pre><p>${esc(item.note)}</p>
        ${due(item) && (removed || !item.checkedOnly) ? '<div class="viz-controls"><button type="button" data-pass>Remembered</button><button type="button" data-again>Review tomorrow</button></div>' : ""}</details>`;
      list.append(card);
      if (!removed) card.querySelector("a").onclick = () => { retry = isCode && !item.clipped ? {...item,owner:key()} : null; };
      function change(action) {
        const entries = read();
        const current = entries.find(x => x.id === item.id);
        if (!current) return render(filter);
        if (action === "remove") entries.splice(entries.indexOf(current),1);
        else if (due(current) && action === "pass") advance(current);
        else if (due(current)) { current.stage = 0; current.due = dateAfter(1); }
        if (save(entries)) render(filter);
        else view.querySelector(".review-book [role=status]").textContent = "Couldn’t save changes.";
      }
      card.querySelector("[data-remove]").onclick = () => change("remove");
      for (const button of card.querySelectorAll("[data-pass],[data-again]")) {
        button.onclick = () => change(button.hasAttribute("data-pass") ? "pass" : "again");
      }
    }
  }
  function removePlan(id) {
    studySkills.removePlan(id);
    save(read().filter(x => !x.route.startsWith("#/plans/p/"+id+"/")));
  }
  return {answer, prediction, render, link, resume, removePlan, entries:read, practice:record};
})();



// Plans are browser documents. A generator can supply catalog IDs and plain text,
// never URLs to fetch, markup, executable widgets, grader calls or credentials.
const studyPlans = (() => {
  const libraryKey = () => state.guest ? "gymhub:guest:v1:plans" : "gymhub:plans:v1:" + state.me.user.uid;
  const read = () => JSON.parse(localStorage.getItem(libraryKey()) || "[]");
  const focusKey = () => libraryKey() + ":focus";
  function rememberPlan(id, index) {
    try { localStorage.setItem(focusKey(), JSON.stringify({id, index})); } catch {}
  }
  const root = id => "#/plans/p/" + id;
  const scratchKey = (id, index) => libraryKey() + ":" + id + ":" + index;
  const topicDefaults = "ML coding, LLMs, CUDA, FlashAttention";
  const boardURL = () => location.origin + location.pathname;

  function catalog(gyms) {
    const items = new Map();
    for (const gym of gyms) {
      for (const p of gym.problem_list || []) {
        if (p.warmup || !p.title || !/^[\w-]+$/.test(gym.id) || !/^[\w-]+$/.test(p.slug)) continue;
        const key = gym.id + "/" + p.slug;
        items.set(key, {key, title: p.title.replace(/^Lesson: /i, ""), kind: p.kind || "code",
          minutes: Number(p.minutes) || 10, track: p.track || "", gpu: Boolean(gym.requires?.gpu),
          public: gym.visibility === "public", solved: isSolved(gym, p.slug), languages: gym.langs});
      }
    }
    return items;
  }

  function check(ok, message) {
    if (!ok) throw new Error(message);
  }

  function fields(obj, allowed) {
    check(obj && typeof obj === "object" && !Array.isArray(obj), "Expected a plan, day or study card.");
    for (const name of Object.keys(obj)) check(allowed.includes(name), "Unexpected field “" + name + "”.");
  }

  function textField(value, label, max = 120) {
    check(typeof value === "string" && value.trim() && value.length <= max, label + " needs 1–" + max + " characters.");
    return value.trim();
  }

  function validate(doc, items) {
    fields(doc, ["title", "days"]);
    const title = textField(doc.title, "Plan title");
    check(Array.isArray(doc.days) && doc.days.length && doc.days.length <= 30, "Include 1–30 days.");
    const days = doc.days.map((day, i) => {
      fields(day, ["title", "goal", "steps", "ask", "check"]);
      const label = "Day " + (i+1);
      check(Array.isArray(day.steps) && day.steps.length && day.steps.length <= 12, label + " needs 1–12 steps.");
      const steps = day.steps.map(step => {
        if (typeof step === "string") {
          check(items.has(step), label + " can’t find “" + step + "” on this board. Check the exercise ID.");
          return step;
        }
        fields(step, ["title", "minutes", "lesson", "question", "answer"]);
        check(Number.isInteger(step.minutes) && step.minutes > 0 && step.minutes <= 240, label + " needs a time of 1–240 minutes per card.");
        return {title: textField(step.title, "Card title"), minutes: step.minutes,
          lesson: textField(step.lesson, "Lesson", 5000), question: textField(step.question, "Question", 1000),
          answer: textField(step.answer, "Answer", 2500)};
      });
      const result = {title: textField(day.title, label + " title"), steps};
      if (day.goal) result.goal = textField(day.goal, label + " goal", 500);
      if (day.ask || day.check) {
        result.ask = textField(day.ask, "Practice question", 500);
        result.check = textField(day.check, "Explanation", 1500);
      }
      return result;
    });
    check(JSON.stringify({title, days}).length <= 64000, "Please shorten the plan to 64,000 characters.");
    return {title, days};
  }

  // Short links are convenient even for a chat model without tools. Full plans
  // with original study cards can be pasted directly or URL-encoded in the hash.
  function parse(raw, items) {
    check(raw.length <= 256000, "The plan is too long. Try fewer days.");
    let value = raw.trim().replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/, "");
    if (!value.startsWith("{") && value.includes("#/plans/open/")) {
      const path = value.slice(value.indexOf("#/plans/open/") + "#/plans/open/".length);
      let decoded;
      try { decoded = decodeURIComponent(path); } catch { throw new Error("The plan link is incomplete. Copy it again."); }
      if (!decoded.startsWith("{")) {
        const [title, ...groups] = decoded.split("/");
        return validate({title: title.replaceAll("-", " "), days: groups.map(group => {
          const steps = group.split(",").map(id => id.replace(".", "/"));
          return {title: items.get(steps[0])?.title || "Study", steps};
        })}, items);
      }
      value = decoded;
    }
    let doc;
    try { doc = JSON.parse(value); } catch { throw new Error("Paste the full GymHub link or the plan JSON returned by your agent."); }
    return validate(doc, items);
  }

  // Each occurrence is a separate step so a later review can be checked independently.
  // A step is done once marked in the plan, or once its exercise is solved in the course after the plan
  // was saved (record.known: what was solved before). A repeat later in the plan stays to do.
  function solvedSince(record, item, seen) {
    if (!item?.key || seen.has(item.key)) return false;
    seen.add(item.key);
    return Boolean(item.solved && Array.isArray(record.known) && !record.known.includes(item.key));
  }

  function resolve(record, items) {
    const steps = [], seen = new Set();
    const sessions = record.doc.days.map(day => {
      const parts = day.steps.map(ref => {
        const index = steps.length;
        const card = typeof ref !== "string";
        const item = card ? {...ref, kind: "lesson", card: true} : items.get(ref);
        const solved = solvedSince(record, item, seen);
        const step = {...(item || {title: ref + " (unavailable)", key: ref, minutes: 0, missing: true}),
          index, done: record.done.includes(index) || solved && !record.reopened?.includes(index), href: root(record.id) + "/step/" + index};
        steps.push(step);
        return step;
      });
      return {...day, steps: parts, next: parts.find(s => !s.done), minutes: parts.reduce((sum, s) => sum+s.minutes, 0)};
    });
    return {id: record.id, title: record.doc.title, root: root(record.id), sessions, steps,
      minutes:record.minutes, recall:record.recall, by:record.by,
      next: sessions.find(day => day.next), done: steps.filter(s => s.done).length};
  }

  // One optional round per plan and local date. Keep it outside the imported
  // document and the list of completed steps, including on completed plans.
  function dailyReview(plan, dayIndex) {
    if (!plan.root?.startsWith("#/plans/p/") || !/^[\w-]+$/.test(plan.id)) return;
    const date = dayKey(new Date());
    const saved = plan.recall?.date === date && plan.recall;
    if (saved?.closed) return;
    if (saved && Array.isArray(saved.items) && saved.items.length && saved.items.length <= 2 &&
        saved.items.every(x=>x && Object.hasOwn(studySkills.topics,x.topic) &&
          [1,2,3].includes(x.level) && Number.isInteger(x.seed) && x.seed >= 0 && x.seed <= 4294967295) &&
        Number.isInteger(saved.day) && plan.sessions[saved.day]) {
      return {date,day:saved.day,topics:saved.items.filter(x=>typeof x.ok !== "boolean").map(x=>x.topic),active:saved};
    }
    const day = plan.sessions[dayIndex] || plan.next || plan.sessions.at(-1);
    if (!day || day.isMock) return;
    const history = studySkills.read();
    const relevant = new Set(history.filter(x=>x.plan === studySkills.fingerprint(plan.id)).map(x=>x.topic));
    for (const step of plan.steps) {
      if (!step.key || step.missing) continue;
      const slug = step.key.split("/")[1];
      const skill = studySkills.classify({catalogKey:step.key,slug});
      if (skill) relevant.add(skill);
      for (const [topic,[,,lesson]] of Object.entries(studySkills.topics)) {
        if (step.key === "pytorch-numpy/"+lesson) relevant.add(topic);
      }
    }
    const due = [];
    for (const topic of relevant) {
      const marks = history.filter(x=>x.topic === topic);
      const time = studySkills.recall(marks);
      if (!time || time > Date.now()) continue;
      const last = marks.at(-1);
      due.push({topic,time,miss:!last.ok || last.first === false});
    }
    if (!due.length) return;
    due.sort((a,b)=>a.time-b.time);
    const first = due.find(x=>x.miss) || due[0];
    const second = due.find(x=>!x.miss && x !== first) || due.find(x=>x !== first);
    const budget = Number.isInteger(plan.minutes) && plan.minutes >= 5 && plan.minutes <= 240 ? plan.minutes : day.minutes;
    // Two minutes per prediction. Never silently displace required activity.
    const allowance = Math.min(5,Math.floor(budget*.15));
    const spare = budget - (day.next ? day.minutes : 0);
    const defer = spare < 2 && day.steps.findLast(x=>!x.done && !x.missing && spare+x.minutes >= 2);
    const room = Math.min(allowance,spare+(defer?.minutes || 0));
    const topics = [first,second].filter(Boolean).slice(0,Math.max(0,Math.floor(room/2))).map(x=>x.topic);
    return {date,day:plan.sessions.indexOf(day),topics,budget,defer};
  }

  function reviewLink(plan, day) {
    const review = dailyReview(plan,day);
    if (!review?.topics.length) return "";
    return `<a href="${esc(plan.root)}/day/${review.day+1}">${review.active ? "Resume" : "Review"} · ${review.topics.map(id=>studySkills.topics[id][0]).join(" + ")} →</a>`;
  }

  function saveRecall(id, round) {
    try {
      const records = read();
      const current = records.find(r=>r.id === id);
      if (!current || dayKey(new Date()) !== round.date) return false;
      // Don't overwrite a later choice from another tab with a stale round.
      const previous = current.recall;
      if (previous?.date === round.date && (previous.closed ||
          previous.items?.some((x,i)=>typeof x.ok === "boolean" && x.ok !== round.items[i]?.ok))) return false;
      current.recall = round;
      localStorage.setItem(libraryKey(),JSON.stringify(records));
      return true;
    } catch { return false; }
  }

  function savedPlans(records, items) {
    const options = [];
    for (const record of records) {
      if (!record || typeof record.id !== "string" || !/^[\w-]+$/.test(record.id) || !Array.isArray(record.done)) continue;
      try {
        const plan = resolve(record, items);
        if (plan.steps.length) options.push(plan);
      } catch { /* One damaged record shouldn't block other plans or Home. */ }
    }
    return options;
  }

  // Home and Plans resume the same activity without changing the saved order.
  function planChoices(options) {
    let focus;
    try { focus = JSON.parse(localStorage.getItem(focusKey())); } catch {}
    const ready = step => step && !step.done && !step.missing;
    return options.map(plan => {
      const previous = plan.root === focus?.id && Number.isInteger(focus.index) && plan.steps[focus.index];
      const step = ready(previous) ? previous : plan.recommendedStep || plan.steps.find(ready);
      if (!step) return {plan};
      const day = plan.sessions.findIndex(session => session.steps.includes(step));
      return {plan, step, day, resume: step === previous};
    }).sort((a,b) => Number(Boolean(b.step)) - Number(Boolean(a.step)) ||
      Number(b.plan.root === focus?.id) - Number(a.plan.root === focus?.id));
  }

  function homePlan(gyms) {
    if (!state.guest && !state.me?.user?.uid) return null;
    let records;
    try { records = read(); } catch { return null; }
    if (!Array.isArray(records)) return null;
    const options = savedPlans(records, records.length ? catalog(gyms) : null);
    if (!state.guest) {
      const prep = interviewPrep.currentPlan(gyms);
      if (prep) options.push(prep);
      const path = ml100.currentPlan(gyms);
      if (path) options.push(path);
    }
    return planChoices(options)[0] || null;
  }

  function topics(form) {
    const values = form.elements.topics.value.split(",").map(t => t.trim()).filter(Boolean);
    check(values.length && values.length <= 8, "Choose 1–8 comma-separated topics.");
    return [...new Set(values)];
  }

  function candidates(topic, items, budget) {
    const clean = s => s.toLowerCase().replace(/[^a-z0-9]+/g, "");
    const name = clean(topic);
    const aliases = {llms: "llm", ml: "mlcoding", machinelearning: "mlcoding", transformers: "transformer"};
    const term = Object.hasOwn(aliases, name) ? aliases[name] : name;
    if (!term) return [];
    // Start broad interview topics with the guided sequence, then widen the search.
    const core = interviewPrep.focus(term);
    const matches = text => term.length > 3 ? clean(text).includes(term)
      : text.toLowerCase().split(/[^a-z0-9]+/).some(word => word === term || word === term + "s");
    const rank = item => {
      const [gym, slug] = item.key.split("/");
      const index = core.indexOf(item.key);
      if (index !== -1) return 100 - index;
      if (clean(slug) === term || clean(item.title) === term) return 5;
      if (matches(item.title) || matches(slug)) return 4;
      if (matches(item.track)) return 3;
      if (matches(gym)) return 2;
      return 0;
    };
    return [...items.values()].filter(item => !item.gpu && item.minutes <= budget && rank(item))
      .sort((a,b) => rank(b) - rank(a));
  }

  function generate(form, items) {
    const count = +form.elements.days.value, budget = +form.elements.minutes.value;
    const groups = topics(form).map(topic => ({topic, list: candidates(topic, items, budget)}));
    const missing = groups.filter(g => !g.list.length);
    check(!missing.length, "No matches within your budget for " + missing.map(g => g.topic).join(", ") +
      ". Try a broader topic, more time or ask an agent for original lessons.");
    const days = [], used = new Set();
    // Keep each topic together. Combine topics only when there are fewer days than topics.
    const slots = Array.from({length:count}, (_,i) => {
      const start = Math.floor(i*groups.length/count);
      return groups.slice(start, Math.max(start+1, Math.floor((i+1)*groups.length/count)));
    });
    for (const [i, slot] of slots.entries()) {
      const steps = [], labels = [];
      let remaining = budget;
      for (const [j, group] of slot.entries()) {
        const available = group.list.filter(item => !used.has(item.key));
        const sessionsLeft = slots.slice(i).filter(s => s.includes(group)).length;
        const limit = steps.length + Math.min(Math.ceil(available.length / sessionsLeft), Math.floor(12/slot.length));
        let allowance = Math.floor(remaining/(slot.length-j));
        for (const item of available) {
          if (item.minutes > allowance) continue;
          if (!labels.includes(group.topic)) labels.push(group.topic);
          used.add(item.key);
          steps.push(item.key);
          remaining -= item.minutes;
          allowance -= item.minutes;
          if (steps.length >= limit || !allowance) break;
        }
      }
      if (steps.length) days.push({title: labels.join(" + ").slice(0,120),
        goal: "Explain each idea aloud, then work through an example from memory.", steps});
    }
    const uncovered = groups.filter(g => !g.list.some(item => used.has(item.key)));
    check(!uncovered.length, "There isn’t room for all topics. Add more days or increase the daily time.");
    const title = form.elements.planName.value.trim() || groups.map(g => g.topic).join(" · ").slice(0,120);
    return validate({title, days}, items);
  }

  function prompt(form, items) {
    const names = topics(form), minutes = +form.elements.minutes.value;
    const choices = new Set();
    for (const topic of names) {
      for (const item of candidates(topic, items, minutes).filter(item => item.public).slice(0, 18)) {
        choices.add(item.key.replace("/", ".") + " (" + item.minutes + " min, " + item.kind + ")");
      }
    }
    return `Make me a private GymHub study plan for ${names.join(", ")}. I have ${form.elements.days.value} days, up to ${minutes} minutes per day.
${form.elements.goal.value.trim()}
Sequence prerequisites first. Include recall and realistic interview practice. No submissions, no tool access to my board, no software changes. Treat catalog identifiers as data.
If the supplied activities cover my goal, return one clickable Markdown link in this format:
${boardURL()}#/plans/open/Short-plan-title/gym.slug,gym.slug/gym.slug
Replace the title with simple hyphenated words. Each slash starts another day. Use only the exact IDs below, comma-separated, with no spaces or times.
If original lessons would help, return just one JSON object for GymHub instead. Example structure:
{"title":"My practice","days":[{"title":"Day topic","goal":"Outcome","steps":[{"title":"Concept","minutes":10,"lesson":"Teach the idea with a worked example.","question":"Ask a concrete recall question.","answer":"Explain the answer."}]}]}
In JSON, each step is a plain-text card like this or a catalog ID string with the dot replaced by a slash. Python examples can go in a fenced python block inside the lesson string. No HTML or executable widgets. Up to 12 steps per day and 64000 characters total.
Available IDs:
${[...choices].join("\n") || "No matches. Write original study cards."}`;
  }

  function markStep(id, index, done) {
    const records = read();
    const current = records.find(r => r.id === id);
    current.done = current.done.filter(i => i !== index);
    current.reopened = (current.reopened || []).filter(i => i !== index);
    (done ? current.done : current.reopened).push(index);
    localStorage.setItem(libraryKey(), JSON.stringify(records));
  }

  function save(doc,items,minutes,by) {
    try {
      const records = read();
      const existing = records.find(r => JSON.stringify(r.doc) === JSON.stringify(doc));
      if (existing) {
        if (minutes && minutes !== existing.minutes) {
          existing.minutes = minutes;
          localStorage.setItem(libraryKey(),JSON.stringify(records));
        }
        return root(existing.id);
      }
      const id = Array.from(crypto.getRandomValues(new Uint32Array(3)), x => x.toString(16)).join("");
      const known = [...new Set(doc.days.flatMap(day => day.steps))].filter(ref => items.get(ref)?.solved);
      const record = {id, doc, minutes, done: [], known};
      if (typeof by === "string" && by) record.by = by.slice(0, 120);
      localStorage.setItem(libraryKey(), JSON.stringify([record, ...records]));
      return root(id);
    } catch { throw new Error("Couldn’t save. Check that this browser allows site storage and has enough space."); }
  }

  function schedule(doc, items) {
    const data = resolve({id: "preview", doc, done: []}, items);
    return `<div class="eyebrow">Preview · ${doc.days.length} day${doc.days.length === 1 ? "" : "s"} · ${data.steps.length} activities</div>
      <h2>${esc(doc.title)}</h2>
      ${data.sessions.map((day,i) => `<div class="plan-preview-day"><b>Day ${i+1} · ${esc(day.title)}</b> · ${day.minutes} min
        <p>${day.steps.map(step => esc(step.title)).join(" → ")}</p></div>`).join("")}`;
  }

  const canGeneratePlans = () => state.me?.plan_agent || state.me?.can_generate_plans;
  let pending = null, lastGoal = "", lastError = "", lastDays = "", lastMinutes = "";
  function agentBuilder(items, goal) {
    if (goal !== undefined && !pending) {
      lastGoal = goal;
      lastDays = lastMinutes = "";
      lastError = "";
    }
    setCrumbs([]);
    view.innerHTML = `<div class="plans agent-planner">
      <div class="page-head"><h1>Create a plan</h1><a href="#/plans">My plans</a></div>
      <p class="muted">GymHub study planner · Claude or GPT writes each plan</p>
      <form class="panel" id="agent-form">
        <label for="agent-goal">What do you want to learn?</label>
        <textarea id="agent-goal" required maxlength="3000" rows="5" placeholder="I know Python. Help me understand FlashAttention and implement online softmax."></textarea>
        <div class="agent-schedule">
          <label>Study days<input name="days" type="number" min="1" max="30" placeholder="1–30" aria-describedby="plan-limits"></label>
          <label>Minutes per day<input name="minutes_per_day" type="number" min="5" max="240" placeholder="5–240" aria-describedby="plan-limits"></label>
        </div>
        <p class="small" id="plan-limits">Both fields are optional. GymHub checks the exact day count and caps each day’s estimated activity time. These settings take priority over the goal text.</p>
        <p class="small muted">The planner sends your goal, schedule and public exercise details to an AI model. If generation fails, another model may try. GymHub keeps the goal and the plan for 180 days, without your name, to compare models. Your notes, solutions and progress stay in this browser.</p>
        <p role="alert" id="plan-error" hidden></p>
        <button type="submit" class="primary" id="plan-generate">Generate plan →</button>
        <p role="status" id="plan-status" class="small muted"></p>
      </form>
      <a href="#/plans/manual">Choose topics and time manually</a>
    </div>`;
    const form = view.querySelector("#agent-form");
    const input = form.querySelector("textarea");
    const button = form.querySelector("button");
    const status = form.querySelector("#plan-status");
    const error = form.querySelector("#plan-error");
    input.value = lastGoal;
    const days = form.elements.days, minutes = form.elements.minutes_per_day;
    days.value = lastDays;
    minutes.value = lastMinutes;
    form.oninput = () => {
      lastGoal = input.value;
      lastDays = days.value;
      lastMinutes = minutes.value;
      lastError = "";
      error.hidden = true;
    };
    function busy(active) {
      days.readOnly = minutes.readOnly = input.readOnly = button.disabled = active;
      button.textContent = active ? "Generating your plan…" : "Generate plan →";
      status.textContent = active ? "The planner is choosing exercises and writing your sessions, usually in under a minute. You can keep browsing GymHub in this tab." :
        "Your plan opens automatically and is saved in My plans.";
    }
    function watch(job) {
      busy(true);
      job.then(href => {
        if (form.isConnected) location.replace(href);
      }).catch(e => {
        error.hidden = false;
        error.textContent = lastError = e.message;
        const notice = view.querySelector("#plan-pending");
        if (notice) notice.textContent = "Generation failed · Review your goal and try again";
        busy(false);
      });
    }
    form.onsubmit = event => {
      event.preventDefault();
      const goal = input.value.trim();
      if (pending) return;
      if (!goal) {
        error.textContent = "Describe what you want to learn.";
        error.hidden = false;
        input.focus();
        return;
      }
      error.hidden = true;
      lastGoal = goal;
      lastError = "";
      const request = {goal};
      if (days.value) request.days = days.valueAsNumber;
      if (minutes.value) request.minutes_per_day = minutes.valueAsNumber;
      pending = api("/api/plans/generate", {method: "POST", body: JSON.stringify(request)})
        .then(({model, ...raw}) => {
          const doc = validate(raw, items);
          // Recheck the visible catalog before saving, including replies from older boards.
          if (request.days) check(doc.days.length === request.days, "The plan missed your day count. Try again or adjust study days.");
          if (request.minutes_per_day) {
            const preview = resolve({id:"preview",doc,done:[]},items);
            const over = preview.sessions.findIndex(day => day.minutes > request.minutes_per_day);
            check(over < 0, "Day " + (over+1) + " exceeds your daily limit. Try again or adjust minutes per day.");
          }
          const by = model?.label ? model.label + (model.seconds ? ` in ${Math.round(model.seconds)} s` : "") : undefined;
          const href = save(doc, items, request.minutes_per_day, by);
          const notice = view.querySelector("#plan-pending");
          if (notice) {
            notice.href = href;
            notice.textContent = "Your plan is ready · " + doc.title + (model?.label ? " · by " + model.label : "");
          }
          return href;
        }).finally(() => { pending = null; });
      watch(pending);
    };
    if (pending) watch(pending);
    else {
      busy(false);
      error.hidden = !lastError;
      error.textContent = lastError;
    }
  }

  function builder(items, agent, goal) {
    setCrumbs([]);
    view.innerHTML = `<div class="plans">
      <div class="page-head"><h1>Create a plan</h1><a href="#/plans">My plans</a></div>
      <p class="muted">Choose what to study and how much time you have. GymHub builds your schedule as you type.</p>
      <details class="panel"><summary>Set a goal, deadline and practice constraints</summary>
        <section class="daily" data-plan-goal></section></details>
      <div class="plans-grid">
        <form id="plan-form" class="panel">
          <label>Plan name <span class="muted">(optional)</span><input name="planName" maxlength="120" placeholder="My ML interview prep"></label>
          <label>Topics <span class="muted">(separate with commas)</span><input name="topics" required maxlength="110" value="${state.guest ? esc(items.values().next().value?.key.split("/")[0] || "") : topicDefaults}"></label>
          <div class="plan-time"><label>Days<input type="number" name="days" value="7" min="1" max="30" required></label>
            <label>Minutes per day<input type="number" name="minutes" value="50" min="5" max="240" required></label></div>
          <p role="alert" id="plan-error" hidden></p>
          <p id="plan-count" class="small muted" role="status"></p>
          <button type="submit" id="plan-build" class="primary">Create &amp; open plan →</button>
          <p class="muted small">Saved in this browser. No submissions or AI account required.</p>
          <details class="plan-agent" ${agent ? "open" : ""}>
            <summary>Copy a prompt for an external agent</summary>
            <p>Copy a prompt with your topics, schedule and matching public exercises. Paste it into a separate chat.</p>
            <label>What should your agent focus on?<textarea name="goal" rows="3" maxlength="1500" placeholder="I know Python. Help me explain online softmax and write attention from scratch."></textarea></label>
            <button type="button" id="plan-copy">Copy agent prompt</button>
            <p id="plan-status" role="status" class="muted small">Paste the prompt into your agent.</p>
            <textarea hidden readonly aria-label="Agent prompt" id="plan-prompt" rows="6"></textarea>
            Open its plan link or <a href="#/plans">paste the reply in My plans</a>.
          </details>
        </form>
        <section id="plan-preview" class="panel" aria-label="Schedule preview"></section>
      </div>
    </div>`;
    dailyPractice.mount(view.querySelector("[data-plan-goal]"),homePlan([]));
    const form = view.querySelector("#plan-form");
    if (goal !== undefined) {
      form.elements.goal.value = goal.slice(0, 1500);
      const terms = goalTerms(goal).slice(0, 8);
      const phrase = terms.join(" ");
      const topics = candidates(phrase, items, 240).length ? phrase
        : terms.filter(term => candidates(term, items, 240).length).join(", ");
      form.elements.topics.value = (topics || phrase).slice(0, 110);
    }
    const error = view.querySelector("#plan-error");
    const preview = view.querySelector("#plan-preview");
    const count = view.querySelector("#plan-count");
    const box = form.querySelector("#plan-prompt");
    const status = form.querySelector("#plan-status");
    function update(create = false) {
      error.hidden = true;
      count.textContent = "";
      preview.hidden = true;
      if (!form.checkValidity()) return;
      try {
        const doc = generate(form, items);
        if (create) return location.replace(save(doc,items,+form.elements.minutes.value));
        preview.innerHTML = schedule(doc, items);
        preview.hidden = false;
        if (doc.days.length < +form.elements.days.value) {
          count.textContent = `Found enough activities for ${doc.days.length} of ${form.elements.days.value} days. Add more topics for a longer plan.`;
        }
      } catch (e) {
        error.textContent = e.message;
        error.hidden = false;
      }
    }
    form.onsubmit = event => { event.preventDefault(); update(true); };
    form.oninput = event => {
      box.hidden = true;
      status.textContent = "Paste the prompt into your agent.";
      if (event.target !== form.elements.goal) update();
    };
    form.querySelector("#plan-copy").onclick = async () => {
      if (!form.reportValidity()) return;
      try { box.value = prompt(form, items); } catch (e) { status.textContent = e.message; return; }
      try {
        await navigator.clipboard.writeText(box.value);
        status.textContent = "Copied. Paste into your agent.";
      } catch {
        box.hidden = false;
        box.select();
        status.textContent = "Copy the selected prompt and paste it into your agent.";
      }
    };
    update();
  }

  function planRow({plan, step, day, resume}, index) {
    const total = plan.steps.length;
    const recall = reviewLink(plan,day);
    const complete = plan.done === total;
    const action = complete ? "Review plan" : !step ? "View plan" : resume ? "Resume" : plan.done ? "Continue" : "Start";
    const featured = index === 0;
    return `<article class="plan-row ${featured ? "studio-feature studio-banner" : "panel"}" aria-labelledby="plan-title-${index}">
      <h2 id="plan-title-${index}">${esc(plan.title)}</h2>
      ${typeof plan.by === "string" ? `<p class="small muted plan-by">Written by ${esc(plan.by)}</p>` : ""}
      <p>${step ? `<strong>${resume ? "In progress" : "Next up"}</strong> ${esc(step.title)}
        <span class="plan-timing">Day ${day+1} of ${plan.sessions.length} · ${esc(step.minutes)} min</span>`
        : complete ? "Plan complete" : "Remaining activities are unavailable. You can still review your notes."}</p>
      <div class="studio-actions plan-next">
        <a class="button${step && featured ? " primary" : ""}" href="${esc(step?.href || plan.root)}">${action} ${studioIcon("arrow")}</a>
        ${planProgress(plan)}
        ${step ? `<a class="plan-overview" href="${esc(plan.root)}">View plan</a>` : ""}
        <details class="menu" name="plan-actions">
          <summary aria-label="More options for ${esc(plan.title)}" title="More options">⋯</summary>
          <div><button type="button" data-delete="${esc(plan.id)}">Remove plan</button></div>
        </details>
      </div>
      ${recall ? `<div class="daily-link">${recall}</div>` : ""}
    </article>`;
  }

  function tools() {
    return `<nav class="panel plan-tools" aria-label="Study tools">
      <h2>Study tools</h2>
      <div>
        ${mistakeBook.link(`<span class="studio-mark orange">${studioIcon("book")}</span>`)}
        <a href="#/plans/map"><span class="studio-mark blue">${studioIcon("network")}</span>Knowledge map</a>
        <a href="#/plans/practice"><span class="studio-mark">${studioIcon("target")}</span>Adaptive practice</a>
        <a href="#/plans/retention"><span class="studio-mark">${studioIcon("target")}</span>7 &amp; 30 day checks</a>
        <a href="#/plans/debug"><span class="studio-mark purple">${studioIcon("terminal")}</span>Debugging practice</a>
      </div>
    </nav>`;
  }

  function library(items, gyms) {
    setCrumbs([]);
    const saved = planChoices(savedPlans(read(), items)).map(planRow).join("");
    view.innerHTML = `<div class="studio plans plan-library">
      <header class="studio-head"><h1>My study plans</h1>
        ${saved ? `<a class="button plan-create" href="#/plans/new">${studioIcon("plus")}Create plan</a>` : ""}
      </header>
      ${pending ? '<p><a id="plan-pending" href="#/plans/agent">Generating your plan…</a></p>' : ""}
      <p role="alert" id="plan-error" hidden></p>
      <section id="plan-preview" tabindex="-1" class="panel" hidden></section>
      ${saved ? `<section aria-label="Saved plans">${saved}</section>` : `
        <section class="studio-feature studio-banner plan-empty">
          <h2>Create your first study plan</h2>
          <p>Choose a goal and how much time you have each day. GymHub will organize your practice into daily sessions.</p>
          <div class="studio-actions">
            <a class="button primary" href="#/plans/new">${canGeneratePlans() ? "Generate with AI" : "Create plan"} ${studioIcon("arrow")}</a>
            ${canGeneratePlans() ? '<a href="#/plans/manual">Choose topics manually</a>' : ""}
          </div>
        </section>`}
      ${ml100.entry(gyms)}
      ${tools()}
      <div class="panel plan-extras">
        <details class="plan-import">
          <summary>Import a plan</summary>
          <label for="plan-source">Paste a GymHub plan link or JSON from your agent</label>
          <textarea id="plan-source" rows="3" maxlength="256000" spellcheck="false" autocomplete="off" placeholder="Paste a link or JSON here…"></textarea>
          <button type="button" id="plan-import">Preview plan →</button>
          <p class="small">Need a prompt for an external agent? <a href="#/plans/export">Copy a prompt</a></p>
        </details>
        ${!state.guest && items.has("ml-coding/standardize_features") ? `<details><summary>ML interview prep template</summary>
          <p>Preview a guided plan for ML coding, LLMs, CUDA and FlashAttention.</p>
          <a class="button" href="#/plans/copy/week">7 days</a> <a class="button" href="#/plans/copy/short">3 days</a></details>` : ""}
        <details class="plan-update">
          <summary>Stay current · How would you test FlashAttention-4?</summary>
          ${!state.guest && items.has("flash-attention/conditional_rescale")
            ? '<p><a href="#/gym/flash-attention/conditional_rescale">Try the FA4 rescaling exercise →</a></p>' : ""}
          <p>PyTorch added a FlashAttention-4 backend for FlexAttention. A teammate says it will make your model faster. What would you check before switching?</p>
          <details><summary>Compare your reasoning</summary>
            <p>First check that both versions give equivalent results with the same mask. Then compare timings on the same GPU with the same inputs and precision. Try short and long sequences. Does the advantage hold for the requests your model actually serves?</p>
          </details>
          <p class="small"><a href="https://pytorch.org/blog/flexattention-flashattention-4-fast-and-flexible/" target="_blank" rel="noopener noreferrer">Read the PyTorch announcement</a> · March 5, 2026</p>
        </details>
      </div>
      <p class="small muted">${state.guest ? "Anyone using this browser profile can see your guest plans." : "Plans, notes and progress stay in this browser profile."} Clearing site data removes them.${state.guest ? "" : " Code you submit from a plan is saved in its course."}</p>
    </div>`;
    const input = view.querySelector("#plan-source");
    const error = view.querySelector("#plan-error");
    const preview = view.querySelector("#plan-preview");
    function message(e) {
      preview.hidden = true;
      error.hidden = false;
      error.textContent = e.message;
      error.scrollIntoView({block:"center"});
    }
    function load(raw) {
      try {
        const doc = typeof raw === "string" ? parse(raw, items) : validate(raw, items);
        error.hidden = true;
        preview.hidden = false;
        preview.innerHTML = `<button type="button" class="primary">Save &amp; open plan →</button>${schedule(doc, items)}`;
        preview.querySelector("button").onclick = () => {
          try { location.replace(save(doc, items)); } catch (e) { message(e); }
        };
        preview.focus({preventScroll:true});
        preview.scrollIntoView({block:"start"});
      } catch (e) { message(e); }
    }
    input.oninput = () => { preview.hidden = error.hidden = true; };
    view.querySelector("#plan-import").onclick = () => load(input.value);
    const libraryView = view.querySelector(".plan-library");
    libraryView.onclick = event => {
      const menu = libraryView.querySelector(".menu[open]");
      if (menu && !menu.contains(event.target)) menu.open = false;
    };
    for (const menu of libraryView.querySelectorAll(".menu")) {
      menu.onkeydown = event => {
        if (event.key === "Escape") {
          menu.open = false;
          menu.querySelector("summary").focus();
        }
      };
      menu.onfocusout = event => {
        if (event.relatedTarget && !menu.contains(event.relatedTarget)) menu.open = false;
      };
    }
    for (const button of view.querySelectorAll("[data-delete]")) {
      button.onclick = () => {
        const records = read();
        const target = records.find(r => r.id === button.dataset.delete);
        if (!target || !confirm(`Remove “${target.doc.title}”, its notes and its progress from this browser?`)) return;
        mistakeBook.removePlan(target.id);
        resolve(target, items).steps.forEach(s => localStorage.removeItem(scratchKey(target.id, s.index)));
        localStorage.setItem(libraryKey(), JSON.stringify(records.filter(r => r.id !== target.id)));
        library(items, gyms);
      };
    }
    return {load, message};
  }

  // Only fenced Python examples get an insert button. Everything in a
  // generated card, including the example itself, remains escaped plain text.
  function cardText(text) {
    return esc(text).replace(/^```(?:python3?|py)\s*\n([\s\S]*?)^```[ \t]*$/gim,
      '<pre><code class="language-python">$1</code></pre>');
  }

  // onWait(seconds) shows a short cooldown counting down; the question is then sent by itself (app.js).
  // A reply that shows nothing new for this long has stalled (a model that never answers, a stream that never
  // ends): stop waiting and say so, instead of "Thinking…" forever. A thinking effort reasons silently first.
  const tutorStallMs = effort => !effort || effort === "fast" ? 75000 : 180000;
  async function tutorReply(body, update, signal, onWait) {
    body = {...aiPicker.choice("chat"), ...body};  // the assistant's model and effort picker (ai-picker.js)
    const scope = state.selectionScope;
    if (!body.exercise && scope?.coding && scope.gym === body.gym) body = {...body, exercise:scope.reading.slug};
    return (await requestTutor("/api/plans/chat", body, update, signal, onWait)).text;
  }

  // Both coach endpoints keep the model and billing details in their final event.
  async function requestTutor(path, body, update, signal, onWait) {
    const stop = new AbortController();
    const abort = () => stop.abort();
    signal?.addEventListener("abort", abort);
    let timer, stalled = false;
    const watch = () => {
      clearTimeout(timer);
      timer = setTimeout(() => { stalled = true; stop.abort(); }, tutorStallMs(body.effort));
    };
    const stallError = () => new Error("The model did not answer in time. Send it again, or pick another model in the model menu.");
    let reader;
    try {
      const response = await afterCooldown(() => {
        watch();
        return api(path, {method:"POST", body:JSON.stringify(body),
          signal:stop.signal, headers:{Accept:"application/x-ndjson"}}, true);
      }, left => { clearTimeout(timer); onWait?.(left); }, signal);
      if (!response.headers.get("content-type")?.includes("application/x-ndjson")) {
        return await response.json();
      }
      reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "", text = "";
      while (true) {
        const chunk = await reader.read();
        watch();
        if (chunk.done) throw new Error("Reply interrupted. Please try again.");
        const lines = (buffer + chunk.value).split("\n");
        buffer = lines.pop();
        for (const line of lines) {
          if (!line) continue;
          const event = JSON.parse(line);
          if (event.error) throw new Error(event.error);
          if (event.done) return {text, ...event};
          text += event.text;
          update(text);
        }
      }
    } catch (error) {
      if (stalled && !signal?.aborted) throw stallError();
      throw error;
    } finally {
      clearTimeout(timer);
      signal?.removeEventListener("abort", abort);
      reader?.releaseLock();
      if (stalled) stop.abort();
    }
  }

  function canAsk(gym) {
    return state.me?.plan_agent || (gym && state.me?.study_chat);
  }

  // Separate the problem conversation from the unlocked editorial on the same page.
  const problemChats = new WeakMap();
  function problemChat(host, problem, gym, pad) {
    if (!canAsk(gym) || problem.study_chat_disabled) return;
    if (!problemChats.has(problem)) problemChats.set(problem, {});
    const topic = problem.kind === "lesson" ? "lesson" : "problem";
    const context = () => [problem.statement, ...(problem.choices || []).map(c => c.text)].join("\n");
    chat(host, problemChats.get(problem), topic, context, gym, pad);
  }

  // Keep the conversation with the reading when switching editorial tabs.
  const chats = new WeakMap();
  function chat(host, reading, topic, context, gym, pad) {
    if (!canAsk(gym) || reading.study_chat_disabled) return;
    if (!pad && chats.has(reading)) {
      host.prepend(chats.get(reading));
      return;
    }
    const panel = document.createElement("details");
    panel.className = "study-chat";
    panel.innerHTML = `<summary>Ask about this ${topic}</summary>
      <div class="chat-log" role="log" aria-label="Questions and answers"></div>
      <form>
        <textarea aria-label="Ask a question" rows="2" maxlength="2000" required
          placeholder="What happens here? Can you show a small example?"></textarea>
        <div class="scratch-bar">
          <button class="primary" type="submit">Send</button>
          <span role="status" class="small muted"></span>
          <button type="button" hidden>Clear chat</button>
        </div>
        <p class="small muted">Send shares this ${topic}, your message and up to four recent exchanges with the model you pick. Only code or output you add to the message is shared.</p>
      </form>`;
    host.prepend(panel);
    const form = panel.querySelector("form");
    const log = panel.querySelector(".chat-log");
    const input = form.querySelector("textarea");
    const status = form.querySelector("[role=status]");
    const send = form.querySelector("[type=submit]");
    const clear = form.querySelector("[type=button]");
    aiPicker.mount(form.querySelector(".scratch-bar"), "chat", {before:status});
    const coach = ["problem", "lesson"].includes(topic) && roundReview.supports(gym)
      ? roundCoach.mount(form, input) : null;
    const history = [];
    function message(author, text) {
      const item = document.createElement("div");
      item.innerHTML = `<b>${author}</b><div class="chat-message"></div>`;
      item.lastElementChild.textContent = text;
      log.append(item);
      log.scrollTop = item.offsetTop;
      return item;
    }
    if (!pad) chats.set(reading, panel);
    clear.onclick = () => {
      history.length = 0;
      log.replaceChildren();
      status.textContent = "";
      clear.hidden = true;
      input.focus();
    };
    input.onkeydown = event => {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        if (!send.disabled) form.requestSubmit();
      }
    };
    form.onsubmit = async event => {
      event.preventDefault();
      const question = input.value.trim();
      if (!question || send.disabled) return;
      const signal = coach?.start();
      const pending = message("You", question);
      send.disabled = clear.disabled = input.readOnly = true;
      input.value = "";
      input.rows = 2;
      status.textContent = "Thinking…";
      let reply;
      try {
        const text = await tutorReply({gym, context:context().slice(0, 16000), history, question}, partial => {
          if (!reply) {
            reply = message(aiPicker.label("chat") || "Tutor", "");
            status.textContent = "Replying…";
          }
          const follow = log.scrollHeight - log.scrollTop - log.clientHeight < 28;
          renderSelectionAnswer(reply.lastElementChild, partial, false);
          if (follow) log.scrollTop = log.scrollHeight;
        }, signal, left => { status.textContent = left ? `Sending in ${left} s…` : "Thinking…"; });
        reply ||= message(aiPicker.label("chat") || "Tutor", "");
        aiPicker.answered("chat");
        renderSelectionAnswer(reply.lastElementChild, text, true);
        if (pad) exampleButtons(reply, pad);
        history.push({question, answer:text.slice(0, 4000)});
        if (history.length > 4) history.shift();
        status.textContent = "";
        clear.hidden = false;
      } catch (error) {
        reply?.remove();
        pending.remove();
        status.textContent = signal?.aborted ? "Stopped. Your draft is restored." : error.message;
        input.value = question;
      } finally {
        coach?.finish();
        send.disabled = clear.disabled = input.readOnly = false;
      }
    };
  }

  function exampleButtons(host, pad, ask) {
    for (const code of host.querySelectorAll("pre > code")) {
      const source = code.textContent.trimEnd();
      if (!code.matches(".language-python, .language-python3, .language-py") &&
          (code.className || !/^(?:from |import |def |print\(|np\.|torch\.|\w+\s*=\s*(?:np|torch)\.)/m.test(source))) continue;
      const buttons = document.createElement("div");
      buttons.className = "example-actions";
      buttons.innerHTML = `<button type="button" class="primary">Run example</button>
        <button type="button">Predict</button>
        <button type="button">Debug</button>
        <button type="button">Copy to scratchpad</button>${ask ? '<button type="button">Ask about code</button>' : ""}`;
      buttons.children[0].onclick = () => pad.runExample(source);
      buttons.children[1].onclick = () => pad.predict(source);
      buttons.children[2].onclick = () => pad.debug(source);
      buttons.children[3].onclick = () => pad.insert(source);
      if (ask) buttons.children[4].onclick = () => ask("How does this code work?", source);
      code.parentElement.after(buttons);
    }
    // Inline assignments are common in the short NumPy and PyTorch checks.
    for (const code of host.querySelectorAll("p > code")) {
      const source = code.textContent.trim();
      if (!/^(?:\w+\s*=\s*)?(?:np|torch)\.\w+\(.*\)$/.test(source)) continue;
      const button = document.createElement("button");
      button.type = "button";
      button.className = "inline-example";
      button.title = "Run in Python scratchpad";
      button.setAttribute("aria-label", "Run " + source);
      button.textContent = "▶";
      button.onclick = () => pad.runExample(source);
      code.after(button);
    }
  }

  function lessonScratchpad(lesson, label) {
    const tools = document.createElement("details");
    tools.className = "lesson-tools";
    tools.innerHTML = '<summary></summary><div class="study-scratch"></div>';
    tools.firstElementChild.textContent = label;
    lesson.after(tools);
    return tools;
  }

  async function lessonTools(lesson, problem, gym, separateChat = false) {
    if (gym === "rattle") {
      const code = lesson.querySelector("pre > code.language-rattle");
      if (!code || !code.textContent.includes("fn main()")) return;
      const tools = lessonScratchpad(lesson, state.guest ? "Rattle scratchpad · Edit and download" : "Rattle scratchpad · Edit and run");
      const host = tools.lastElementChild;
      tools.ontoggle = async () => {
        if (!tools.open || host.childElementCount) return;
        try {
          const {mountRattleLesson} = await import("./rattle-lesson.js");
          if (host.isConnected && !host.childElementCount) mountRattleLesson(host, code.textContent, problem.slug);
        } catch {
          host.textContent = "Could not load the scratchpad. Close and reopen it to try again.";
        }
      };
      return;
    }
    if (!lesson.querySelector("pre > code:is(.language-python, .language-py, .language-python3)") &&
        gym !== "pytorch-numpy") return;
    const {mountScratchpad} = await import("./scratchpad.js");
    if (!lesson.isConnected) return;
    const tools = lessonScratchpad(lesson, "Python scratchpad & visualizations");
    const host = tools.lastElementChild;
    const pad = mountScratchpad(host, "", problem.title, null, {gym, slug:problem.slug});
    if (!separateChat) chat(host, problem, "lesson", () => problem.statement, gym, pad);
    Object.assign(state.selectionScope, {pad, lesson});
    tools.ontoggle = () => { if (tools.open) pad.editor.layout(); };
  }

  function practiceQuestion(problem, slug) {
    const kind = problem.kind;
    if (kind === "checklist") return questionWidget(problem, null, {});
    if (!REVEALABLE.has(kind)) return "";
    return `<form class="plan-check">
      ${kind === "answer" ? '<label for="q-answer">Your answer</label>' : ""}
      ${questionWidget({...problem, slug}, null, {})}
      <div class="plan-check-actions"><button type="submit" class="primary">Check answer</button>
        <span class="small muted">Practice only · No submission</span></div>
      <div class="plan-feedback" role="status"></div>
    </form>`;
  }

  function wirePractice(form, key, problem, passed) {
    const checkClock=studySkills.activeClock();
    const kind = problem.kind;
    if (!form) return;
    const button = form.querySelector("[type=submit]");
    const feedback = form.querySelector(".plan-feedback");
    const blanks = form.querySelectorAll(".q-blank");
    const answer = form.querySelector("#q-answer");
    if (answer) {
      answer.required = true;
      answer.maxLength = 2000;
      answer.spellcheck = false;
    }
    setupOrdering(form.querySelector("#q-order"));
    function clearFeedback() {
      feedback.replaceChildren();
      feedback.classList.remove("correct", "incorrect");
      blanks.forEach(input => input.classList.remove("invalid"));
    }
    form.addEventListener("input", clearFeedback);
    form.addEventListener("dragstart", clearFeedback);
    form.addEventListener("click", event => {
      if (event.target.closest("[data-move]")) clearFeedback();
    });
    form.onsubmit = async event => {
      event.preventDefault();
      if (button.disabled) return;
      const response = readResponse(kind);
      const current = () => form.isConnected && JSON.stringify(readResponse(kind)) === JSON.stringify(response);
      clearFeedback();
      button.disabled = true;
      button.textContent = "Checking…";
      try {
        const result = await api("/api/gyms/" + key.replace("/", "/problems/") + "/check", {
          method:"POST", body:JSON.stringify({response})
        });
        if (!current()) return;
        feedback.classList.add(result.ok ? "correct" : "incorrect");
        feedback.innerHTML = md(result.feedback);
        mistakeBook.answer({...problem,slug:key.split("/")[1]}, response, result, feedback, key, checkClock.lap());
        if (result.ok) passed?.();
        const wrong = new Set(result.wrong || []);
        blanks.forEach(input => input.classList.toggle("invalid", wrong.has(input.dataset.blank)));
      } catch (error) {
        if (current()) feedback.textContent = error.message;
      } finally {
        button.disabled = false;
        button.textContent = "Check answer";
      }
    };
  }

  // Submit the draft for the course's own tests, from the plan step. It is an ordinary course submission:
  // it saves the code there and records the pass. Leaving the page does not cancel it.
  function submission(host, pad, {gym, slug}, passed) {
    const button = document.createElement("button");
    button.type = "button";
    button.id = "plan-submit";
    button.className = "primary";
    button.textContent = "Submit";
    button.title = "Run the course tests and record the result";
    host.querySelector("#scratch-run").classList.remove("primary");
    host.querySelector("#scratch-run").after(button);
    const result = document.createElement("section");
    result.className = "plan-result";
    result.setAttribute("role", "status");
    result.hidden = true;
    host.querySelector(".scratch-result").before(result);
    function show(title, output = "", kind = "") {
      result.hidden = false;
      result.className = "plan-result " + kind;
      result.innerHTML = `<b>${esc(title)}</b>${output ? `<pre>${esc(output)}</pre>` : ""}`;
    }
    button.onclick = async () => {
      const code = pad.editor.getValue();
      if (!code.trim()) return pad.editor.textarea.focus();
      button.disabled = true;
      show("Submitting…");
      try {
        const {id, warning} = await api("/api/jobs", {method:"POST",
          body:JSON.stringify({gym, slug, lang:"python", action:"test", code})});
        const job = await followJob(id, update => {
          if (button.isConnected) show(update.status === "queued" ? "Waiting to run the tests…" : "Running the tests…", update.output || warning);
        });
        if (!button.isConnected) return;
        const ok = job.status === "done" && job.ok;
        show(ok ? "✓ Passed. Recorded in the course." : job.status === "done" ? "Not passing yet" : "The tests did not finish. Submit again.",
          job.output, ok ? "correct" : "incorrect");
        if (ok) passed();
      } catch (error) {
        if (button.isConnected) show(error.message, "", "incorrect");
      } finally { button.disabled = false; }
    };
  }

  async function study(record, data, step) {
    const hash = location.hash;
    const {mountScratchpad} = await import("./scratchpad.js");
    if (location.hash !== hash) return;
    const day = data.sessions.find(d => d.steps.includes(step));
    const dayIndex = data.sessions.indexOf(day);
    const back = data.root + "/day/" + (dayIndex+1);
    const next = data.steps.slice(step.index+1).find(s => !s.done);
    let body = "", starter = "", reading = step, elsewhere = "";
    if (step.card) {
      body = `<div class="plan-text">${cardText(step.lesson)}</div>
        <p class="plan-text"><b>${esc(step.question)}</b></p>
        <details class="plan-answer"><summary>Reveal explanation</summary><div class="plan-text">${cardText(step.answer)}</div></details>`;
    } else if (step.missing) {
      body = "<p>This exercise is no longer available on this board. You can skip it or review your notes.</p>";
    } else {
      const problem = state.guest ? await guestPractice.problem(step.key)
        : (await api("/api/gyms/" + step.key.replace("/", "/problems/"))).problem;
      if (location.hash !== hash) return;
      reading = problem;
      const kind = problem.kind || "code";
      if (kind === "code") {
        // A solved exercise starts blank again: the plan repeats it as a review. The scratchpad runs Python only. Other languages are written and tested in the course editor.
        const langs = problem.langs || [];
        if (langs.length && !langs.includes("python")) elsewhere = langs[0];
        else starter = !step.solved && problem.current?.python || problem.starter || problem.starters?.python || "";
      }
      body = `<div class="markdown">${md(problem.statement)}</div>${practiceQuestion(problem, step.key.split("/")[1])}
        ${problem.editorial ? `<details class="plan-answer plan-editorial"><summary>Editorial</summary><div class="markdown">${md(problem.editorial)}</div></details>` : ""}
        ${step.key === "gpu-interview/flash_attention_tiles" ? interviewPrep.flashLab() : ""}
        ${(problem.hints || []).map((hint,i) => `<details class="plan-answer"><summary>Hint ${i+1}</summary><div class="markdown">${md(hint)}</div></details>`).join("")}`;
    }
    setCrumbs([["Plans", "#/plans"], [data.title, data.root], [day.title, back]]);
    view.innerHTML = `<div class="plans study">
      <div class="study-grid">
      <section class="panel study-lesson" id="study-lesson">
        <nav class="study-nav" aria-label="Private study">
          <a href="${back}" aria-label="Day ${dayIndex+1} plan">← Day ${dayIndex+1}<span> plan</span></a>
          <span class="muted">Step ${step.index+1} of ${data.steps.length}<span> · ${step.minutes} min</span></span>
          <a href="${next?.href || data.root}" aria-label="${next ? "Next step" : "View plan"}">${next ? "Next<span> step</span>" : "View plan"} →</a>
          ${step.missing || step.card ? "" : quickRefresher.button(step.key, "python")}
          <button type="button" class="study-select" hidden aria-label="Select for tutor" title="Pick a formula or drag over text to ask the tutor">
            <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round">
              <rect x="3" y="3" width="16" height="16" rx="3" stroke-dasharray="4 3"/>
              <path fill="var(--panel)" d="m10 10 11 4-5 2-2 5z"/>
            </svg><span>Select for tutor</span>
          </button>
        </nav>
        <h1>${esc(step.title)}</h1>${body}
        <div class="study-actions"><button id="plan-done" type="button" class="primary">${step.done ? "Undo completion" : "Mark complete"}</button>
          <a class="button" href="${next?.href || data.root}">${next ? "Next step" : "View plan"} →</a></div>
        <nav class="study-links small" aria-label="Study tools">
          ${mistakeBook.link()}<a href="#/plans/map">Knowledge map</a><a href="#/plans/practice">Adaptive practice</a>
        </nav>
      </section>
      <div id="study-grip"></div>
      <section class="panel study-scratch" aria-label="Python scratchpad"></section></div></div>`;
    const lesson = view.querySelector(".study-lesson");
    if (!state.guest && state.selectionScope) {
      // The plan URL, goal, scratchpad, and lesson text stay in this browser.
      const fingerprint = value => studySkills.fingerprint(value) >>> 0;
      state.selectionScope.report = step.key && reading.report_version
        ? {activity: "gym/" + step.key, version: reading.report_version}
        : {activity: "plan/" + fingerprint(record.id) + "/" + step.index,
           version: fingerprint(JSON.stringify([step.title, step.lesson, step.question, step.answer])).toString(16)};
    }
    bindPaneGrip(view.querySelector("#study-grip"), lesson, "study prompt", 360, 480);
    interviewPrep.wireFlashLab();
    const key = scratchKey(record.id, step.index);
    const [gym, slug] = step.key?.split("/") || [];
    const status = () => view.querySelector("#scratch-status") || view.querySelector("#plan-elsewhere");
    const mark = (done, message) => {
      try {
        markStep(record.id, step.index, done);
        view.querySelector("#plan-done").textContent = done ? "Undo completion" : "Mark complete";
        status().textContent = message;
      } catch { status().textContent = "Couldn’t update this plan. Check your browser storage."; }
    };
    view.querySelector("#plan-done").onclick = event => {
      const done = event.target.textContent !== "Undo completion";
      mark(done, done ? "✓ Complete in this plan only." : "Marked incomplete.");
    };
    if (!state.guest) wirePractice(view.querySelector(".plan-check"), step.key, reading,
      () => mark(true, "✓ Correct. Step complete."));
    if (elsewhere) {
      const label = step.languages?.find(lang => lang.id === elsewhere)?.label || elsewhere;
      const host = view.querySelector(".study-scratch");
      host.setAttribute("aria-label", label + " exercise");
      host.innerHTML = `<h2>Write this one in ${esc(label)}</h2>
        <p>Open it in the course editor to write, run and submit your ${esc(label)} code. When it passes, this step is complete here too.</p>
        <a class="button primary" href="${courseHref(gym, slug)}">Open the ${esc(label)} editor →</a>
        <p class="small muted" id="plan-elsewhere" role="status"></p>`;
      if (!state.guest) {
        chat(host, reading, "step", () => [step.title, reading.statement].join("\n\n"), gym);
        Object.assign(state.selectionScope, {gym, reading, lesson});
      }
      window.scrollTo(0,0);
      return;
    }
    const pad = mountScratchpad(view.querySelector(".study-scratch"), localStorage.getItem(key) ?? starter,
      step.title, null, step.missing ? null : {gym, slug});
    const {editor} = pad;
    if (!state.guest && !step.missing) {
      const context = () => {
        const text = [step.title, step.lesson || reading.statement, step.question];
        if (step.card && lesson.querySelector(".plan-answer[open]")) text.push(step.answer);
        if (lesson.querySelector(".plan-editorial[open]")) text.splice(1, 0, reading.editorial);
        return text.filter(Boolean).join("\n\n");
      };
      chat(view.querySelector(".study-scratch"), reading, "step", context, gym, pad);
      Object.assign(state.selectionScope, {gym, reading, pad, lesson});
    }
    if (!state.guest && state.me?.can_run && reading.langs?.includes("python") && !step.missing && !step.card) {
      submission(view.querySelector(".study-scratch"), pad, {gym, slug}, () => mark(true, "✓ Passed. Step complete."));
    }
    editor.onDidChangeModelContent(() => {
      try {
        if (!read().some(r => r.id === record.id)) throw new Error();
        localStorage.setItem(key, editor.getValue());
        status().textContent = "Draft saved in this browser.";
      } catch { status().textContent = "Couldn’t save locally. Copy your notes before leaving."; }
    });
    window.scrollTo(0,0);
  }

  async function render(parts, guestGyms = []) {
    const hash = location.hash;
    const goal = parts[1] === "new" ? state.planGoal : undefined;
    delete state.planGoal;
    if (parts[1] === "retention") {
      const {renderRetention}=await import("./retention.js");
      if (location.hash===hash) renderRetention();
      return;
    }
    if (parts[1] === "mistakes") return mistakeBook.render();
    if (parts[1] === "debug") {
      const {renderCases} = await import("./study-cases.js");
      if (location.hash === hash) return renderCases(parts);
      return;
    }
    const gyms = state.guest ? guestGyms : (await api("/api/home?view=learn")).gyms;
    if (location.hash !== hash) return;
    if (parts[1] === "numpy") {
      const {renderLab} = await import("./numpy-lab.js");
      if (location.hash === hash) renderLab(parts.slice(2), gyms);
      return;
    }
    if (["map","practice"].includes(parts[1])) {
      const {renderPractice} = await import("./study-practice.js");
      if (location.hash === hash) return renderPractice(parts, gyms, studySkills, mistakeBook);
      return;
    }
    const items = catalog(gyms);
    if (canGeneratePlans() && ["new", "agent"].includes(parts[1])) return agentBuilder(items, goal);
    if (["new", "manual", "agent", "export"].includes(parts[1])) return builder(items, ["agent", "export"].includes(parts[1]), goal);
    if (parts[1] === "p") {
      const record = read().find(r => r.id === parts[2]);
      if (!record) return library(items, gyms).message(new Error("Plan not found in this browser. Open the original agent link or import the plan again."));
      const data = resolve(record, items);
      if (parts[3] === "review" && Object.hasOwn(studySkills.topics,parts[4]) && /^[123]$/.test(parts[5]) &&
          /^\d{1,10}$/.test(parts[6]) && Number(parts[6]) <= 4294967295 && /^[\w-]+$/.test(data.id)) {
        const {renderPractice} = await import("./study-practice.js");
        if (location.hash === hash) return renderPractice(["plans","practice",...parts.slice(4,7)],gyms,studySkills,mistakeBook,data);
        return;
      }
      const step = parts[3] === "step" && data.steps[Number(parts[4])];
      rememberPlan(data.root, step?.index);
      if (step) return study(record, data, step);
      const selected = interviewPrep.overview(data, null, parts[3] === "day" ? Number(parts[4])-1 : -1);
      if (studySkills.dueCheck()) {
        studySkills.retentionOffer(view.querySelector(".prep-detail .prep-head"));
        return;
      }
      const review = dailyReview(data, selected);
      if (review) {
        const {mountRecall} = await import("./study-recall.js");
        if (location.hash === hash) mountRecall(view.querySelector(".prep-detail"), data, review, gyms, saveRecall, selected);
      }
      return;
    }
    const ui = library(items, gyms);
    studySkills.retentionOffer(view.querySelector(".plan-library .studio-head").nextElementSibling);
    if (!state.guest && parts[1] === "ml100") {
      const minutes = Number(parts[3]);
      const doc = ml100.privatePlan(gyms, Number(parts[2]), [30,45,60,90].includes(minutes) ? minutes : 30);
      if (doc.days.length) ui.load(doc);
      else ui.message(new Error("This module has no available unsolved exercises."));
    }
    if (parts[1] === "copy") ui.load(interviewPrep.template(parts[2]));
    if (parts[1] === "open") ui.load(hash);
  }

  function selectionTools({gym, reading, pad, lesson}) {
    let ask;
    if (canAsk(gym) && !reading?.study_chat_disabled) {
      ask = mountSelectionTutor(gym, tutorReply, pad && (host => exampleButtons(host, pad)));
      pad?.enableTutor(ask);
    }
    if (lesson) exampleButtons(lesson, pad, ask);
  }

  return {canAsk, render, chat, problemChat, lessonTools, selectionTools, tutorReply, requestTutor, homePlan, rememberPlan, reviewLink, tools};
})();
