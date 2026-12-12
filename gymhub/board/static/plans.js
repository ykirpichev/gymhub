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
    "ml-coding/unbroadcast_grad":"broadcast",
    "ml-coding/scalar_autograd":"autograd",
    "ml-coding/gradcheck_read":"autograd",
    "ml-coding/scaled_dot_product_attention":"attention",
    "ml-coding/causal_attention_mask":"attention",
    "ml-coding/gqa_attention":"attention",
    "ml-coding/attention_bugs":"attention",
    "pytorch-numpy/einsum_attention":"einsum",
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
  // Keep plan contributions separable so removing one plan leaves other attempts intact.
  // A v1 mark has no reliable first result, even if the next retry succeeds.
  function records() {
    try {
      const data = key() && JSON.parse(localStorage.getItem(key()));
      if (Array.isArray(data)) return data.slice(-100).flatMap(x => {
        if (!x || !Number.isInteger(x.id) || !Object.hasOwn(topics,x.topic) || typeof x.ok !== "boolean") return [];
        const mark = {id:x.id,topic:x.topic,ok:x.ok};
        if (x.v !== 2) return [{...mark,first:null,firstAt:null,lastAt:null,count:null,plan:null}];
        if (!(x.plan === null || Number.isInteger(x.plan)) || !Number.isSafeInteger(x.lastAt) ||
            !(x.first === null && x.firstAt === null && x.count === null ||
              typeof x.first === "boolean" && Number.isSafeInteger(x.firstAt) && Number.isSafeInteger(x.count) && x.count > 0)) return [];
        return [{...mark,v:2,plan:x.plan,first:x.first,firstAt:x.firstAt,lastAt:x.lastAt,count:x.count}];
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
          x.first = old.first;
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
  function track(item, ok) {
    const topic = classify(item);
    if (!topic || typeof ok !== "boolean") return;
    const id = fingerprint(item.skillId || item.id);
    const owner = /^#\/plans\/p\/([\w-]+)\//.exec(item.route);
    const plan = owner ? fingerprint(owner[1]) : null;
    const history = records();
    const old = history.find(x => x.id === id && x.plan === plan);
    if (old) history.splice(history.indexOf(old),1);
    const now = Date.now();
    history.push({v:2,id,topic,plan,ok,lastAt:now,first:old ? old.first : ok,
      firstAt:old ? old.firstAt : now,count:old ? (old.count == null ? null : old.count+1) : 1});
    return save(history);
  }
  function removePlan(id) {
    const plan = fingerprint(id);
    save(records().filter(x => x.plan !== plan));
  }
  function similar(item) {
    const topic = classify(item);
    return topic ? `<a href="#/plans/practice/${topic}">Practice similar</a>` : "";
  }
  return {topics, classify, track, similar, fingerprint, read, removePlan};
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
        /^#\/(?:gym\/|plans\/(?:p|practice|scratch)\/)/.test(x.route) && typeof x.id === "string" &&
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
  function link() {
    return `<a href="#/plans/mistakes" data-book-link>${label(read())}</a>`;
  }
  function links() {
    return link() + ' · <a href="#/plans/map">Knowledge map</a> · <a href="#/plans/practice">Adaptive practice</a>';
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
  function answer(problem, response, result, host, catalogKey) {
    if (["lesson","checklist"].includes(problem.kind) || typeof response?.self_assessed === "boolean") return;
    let attempt = response;
    const text = (options, id) => Array.isArray(options) ? options.find(x => x.id === id)?.text ?? id : id;
    if (problem.kind === "choice" || problem.kind === "order") {
      attempt = [response].flat().map(id => text(problem.choices || problem.items, id)).join(" · ");
    } else if (response && typeof response === "object") {
      attempt = Object.entries(response).map(([k,v]) => text(problem.prompts,k) + " → " + text(problem.options,v)).join("\n");
    }
    const route = location.hash;
    catalogKey ??= route.match(/^#\/gym\/([\w-]+\/[\w-]+)/)?.[1];
    record({id:"answer/" + route, route, catalogKey, skillId:catalogKey && "answer/#/gym/"+catalogKey,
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
      const date = item.due == null ? "Review cycle complete" : due(item) ? "Due now" : "Due " + new Date(item.due).toLocaleDateString();
      card.innerHTML = `<div class="small muted">${esc(date)} · ${item.stage}/4 reviews · ${item.count} missed</div>
        <h2>${esc(item.title)}</h2>
        ${isCode ? `<b>Predict ${esc(item.kind.toLowerCase())}${item.target ? " for " + esc(item.target) : ""}</b>` : ""}
        <pre>${esc(item.prompt)}${item.clipped ? "…" : ""}</pre>
        <div class="viz-controls"><a class="button primary" href="${esc(item.route)}">${isCode && !item.clipped ? "Retry prediction" : "Open exercise"} →</a>
        ${studySkills.similar(item)}
        <button type="button" class="ghost" data-remove>Remove</button></div>
        <details><summary>My attempt &amp; feedback</summary><pre>${esc(item.attempt)}</pre><p>${esc(item.note)}</p>
        ${due(item) && !item.checkedOnly ? '<div class="viz-controls"><button type="button" data-pass>Remembered</button><button type="button" data-again>Review tomorrow</button></div>' : ""}</details>`;
      list.append(card);
      card.querySelector("a").onclick = () => { retry = isCode && !item.clipped ? {...item,owner:key()} : null; };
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
  return {answer, prediction, render, link, links, resume, removePlan, entries:read, practice:record};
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
          public: gym.visibility === "public"});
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
  function resolve(record, items) {
    const steps = [];
    const sessions = record.doc.days.map(day => {
      const parts = day.steps.map(ref => {
        const index = steps.length;
        const card = typeof ref !== "string";
        const item = card ? {...ref, kind: "lesson", card: true} : items.get(ref);
        const step = {...(item || {title: ref + " (unavailable)", key: ref, minutes: 0, missing: true}),
          index, done: record.done.includes(index), href: root(record.id) + "/step/" + index};
        steps.push(step);
        return step;
      });
      return {...day, steps: parts, next: parts.find(s => !s.done), minutes: parts.reduce((sum, s) => sum+s.minutes, 0)};
    });
    return {title: record.doc.title, root: root(record.id), sessions, steps,
      next: sessions.find(day => day.next), done: steps.filter(s => s.done).length};
  }

  // Select from this browser's plans without changing their progress or order.
  // Keep the choice separate from the UI so a future recommender can rank them.
  function homePlan(gyms) {
    if (!state.guest && !state.me?.user?.uid) return null;
    let records, focus;
    try { records = read(); } catch { return null; }
    if (!Array.isArray(records)) return null;
    try { focus = JSON.parse(localStorage.getItem(focusKey())); } catch {}
    const items = records.length ? catalog(gyms) : null;
    const options = [];
    for (const record of records) {
      if (!record || typeof record.id !== "string" || !/^[\w-]+$/.test(record.id) || !Array.isArray(record.done)) continue;
      try {
        const plan = resolve(record, items);
        if (plan.steps.length) options.push(plan);
      } catch { /* One damaged record shouldn't block other plans or Home. */ }
    }
    if (!state.guest) {
      const prep = interviewPrep.currentPlan(gyms);
      if (prep) options.push(prep);
    }
    options.sort((a,b) => Number(b.root === focus?.id) - Number(a.root === focus?.id));
    for (const plan of options) {
      const previous = plan.root === focus?.id && Number.isInteger(focus.index) && plan.steps[focus.index];
      const ready = step => step && !step.done && !step.missing;
      const step = ready(previous) ? previous : plan.steps.find(ready);
      if (!step) continue;
      const day = plan.sessions.findIndex(session => session.steps.includes(step));
      return {plan, step, day, resume: step === previous};
    }
    return options.length ? {plan: options[0]} : null;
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

  function save(doc) {
    try {
      const records = read();
      const existing = records.find(r => JSON.stringify(r.doc) === JSON.stringify(doc));
      if (existing) return root(existing.id);
      const id = Array.from(crypto.getRandomValues(new Uint32Array(3)), x => x.toString(16)).join("");
      localStorage.setItem(libraryKey(), JSON.stringify([{id, doc, done: []}, ...records]));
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
  let pending = null, lastGoal = "", lastError = "";
  function agentBuilder(items, goal) {
    if (goal !== undefined && !pending) {
      lastGoal = goal;
      lastError = "";
    }
    setCrumbs([]);
    view.innerHTML = `<div class="plans agent-planner">
      <div class="page-head"><h1>Create a plan</h1><a href="#/plans">My plans</a></div>
      <p class="muted">DeepSeek via OpenCode · GymHub study planner</p>
      <form class="panel" id="agent-form">
        <label for="agent-goal">What do you want to learn?</label>
        <textarea id="agent-goal" required maxlength="3000" rows="5" placeholder="Describe your goal, what you already know and how much time you have."></textarea>
        <p class="small muted">DeepSeek uses your goal and public exercise details to build daily sessions. Your notes, solutions and progress stay in this browser.</p>
        <p role="alert" id="plan-error" hidden></p>
        <button type="submit" class="primary" id="plan-generate">Generate plan with DeepSeek →</button>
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
    input.oninput = () => { lastGoal = input.value; lastError = ""; error.hidden = true; };
    function busy(active) {
      input.readOnly = button.disabled = active;
      button.textContent = active ? "Generating your plan…" : "Generate plan with DeepSeek →";
      status.textContent = active ? "DeepSeek is choosing exercises and writing your sessions. You can keep browsing GymHub in this tab." :
        "Uses paid Modal inference. Your plan opens automatically and is saved in My plans.";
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
      pending = api("/api/plans/generate", {method: "POST", body: JSON.stringify({goal})})
        .then(raw => {
          const doc = validate(raw, items);
          const href = save(doc);
          const notice = view.querySelector("#plan-pending");
          if (notice) {
            notice.href = href;
            notice.textContent = "Your plan is ready · " + doc.title;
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
        if (create) return location.replace(save(doc));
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

  function library(items) {
    setCrumbs([]);
    const saved = read().map(record => {
      const data = resolve(record, items);
      return `<div class="plan-row"><a href="${data.root}"><b>${esc(data.title)}</b>
        <small>${data.done} of ${data.steps.length} complete · ${data.sessions.length} days</small></a>
        <button type="button" class="ghost" data-delete="${esc(record.id)}">Remove</button></div>`;
    }).join("");
    view.innerHTML = `<div class="plans">
      <div class="page-head"><h1>My study plans</h1><a class="button primary" href="#/plans/new">+ Create plan</a></div>
      <p class="muted">${canGeneratePlans() ? '<a href="#/plans/agent">Generate with DeepSeek</a> from a goal, or <a href="#/plans/manual">choose topics manually</a>.' : "Choose a skill and the time you have each day."} Start with a short drill or revisit a mistake from memory.</p>
      <p>${mistakeBook.links()}</p>
      ${state.guest ? '<p class="small muted">Guest plans are visible to anyone using this browser profile.</p>' : ""}
      ${pending ? '<p><a id="plan-pending" href="#/plans/agent">Generating your plan…</a></p>' : ""}
      <p role="alert" id="plan-error" hidden></p>
      <section id="plan-preview" tabindex="-1" class="panel" hidden></section>
      ${saved ? `<section class="panel" aria-label="Saved plans">${saved}</section>` : ""}
      <details class="plan-update">
        <summary>Stay current · How would you test FlashAttention-4?</summary>
        <p>PyTorch added a FlashAttention-4 backend for FlexAttention. A teammate says it will make your model faster. What would you check before switching?</p>
        <details><summary>Compare your reasoning</summary>
          <p>First check that both versions give equivalent results with the same mask. Then compare timings on the same GPU with the same inputs and precision. Try short and long sequences. Does the advantage hold for the requests your model actually serves?</p>
        </details>
        <p class="small"><a href="https://pytorch.org/blog/flexattention-flashattention-4-fast-and-flexible/" target="_blank" rel="noopener noreferrer">Read the PyTorch announcement</a> · March 5, 2026</p>
      </details>
      <div class="plans-grid">
        <section class="panel">
          <h2>Import a plan</h2>
          <label for="plan-source">Paste a GymHub plan link or the full JSON reply</label>
          <textarea id="plan-source" rows="3" maxlength="256000" spellcheck="false" autocomplete="off" placeholder="Paste the reply here…"></textarea>
          <button type="button" id="plan-import">Preview plan →</button>
          <p class="small">Need a prompt for an external agent? <a href="#/plans/export">Copy a prompt</a></p>
        </section>
        ${!state.guest && items.has("ml-coding/standardize_features") ? `<section class="panel"><h2>ML interview prep</h2>
          <p>Start with a private copy of the guided plan for ML coding, LLMs, CUDA and FlashAttention.</p>
          <a class="button" href="#/plans/copy/week">7 days</a> <a class="button" href="#/plans/copy/short">3 days</a></section>` : ""}
      </div>
      <p class="small muted">No submissions. Plans, notes and progress stay in this browser profile. Clearing this site’s data removes them.</p>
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
          try { location.replace(save(doc)); } catch (e) { message(e); }
        };
        preview.focus({preventScroll:true});
        preview.scrollIntoView({block:"start"});
      } catch (e) { message(e); }
    }
    input.oninput = () => { preview.hidden = error.hidden = true; };
    view.querySelector("#plan-import").onclick = () => load(input.value);
    for (const button of view.querySelectorAll("[data-delete]")) {
      button.onclick = () => {
        const records = read();
        const target = records.find(r => r.id === button.dataset.delete);
        if (!target || !confirm("Remove this plan, its notes and its progress from this browser?")) return;
        mistakeBook.removePlan(target.id);
        resolve(target, items).steps.forEach(s => localStorage.removeItem(scratchKey(target.id, s.index)));
        localStorage.setItem(libraryKey(), JSON.stringify(records.filter(r => r.id !== target.id)));
        library(items);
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

  async function tutorReply(body, update, signal) {
    const response = await api("/api/plans/chat", {method:"POST", body:JSON.stringify(body),
      signal, headers:{Accept:"application/x-ndjson"}}, true);
    if (!response.headers.get("content-type")?.includes("application/x-ndjson")) {
      return (await response.json()).text;
    }
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "", text = "";
    try {
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) throw new Error("Reply interrupted. Please try again.");
        const lines = (buffer + chunk.value).split("\n");
        buffer = lines.pop();
        for (const line of lines) {
          if (!line) continue;
          const event = JSON.parse(line);
          if (event.error) throw new Error(event.error);
          if (event.done) return text;
          text += event.text;
          update(text);
        }
      }
    } finally { reader.releaseLock(); }
  }

  function canAsk(gym) {
    return state.me?.plan_agent || (gym && state.me?.study_chat_gyms?.includes(gym));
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
        <p class="small muted">Send shares this ${topic}, your message and up to four recent exchanges with DeepSeek. Only code or output you add to the message is shared. Uses paid Modal inference.</p>
      </form>`;
    host.prepend(panel);
    const form = panel.querySelector("form");
    const log = panel.querySelector(".chat-log");
    const input = form.querySelector("textarea");
    const status = form.querySelector("[role=status]");
    const send = form.querySelector("[type=submit]");
    const clear = form.querySelector("[type=button]");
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
            reply = message("DeepSeek", "");
            status.textContent = "Replying…";
          }
          const follow = log.scrollHeight - log.scrollTop - log.clientHeight < 28;
          reply.lastElementChild.textContent = partial;
          if (follow) log.scrollTop = log.scrollHeight;
        }, signal);
        reply ||= message("DeepSeek", "");
        reply.lastElementChild.innerHTML = cardText(text);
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

  async function lessonTools(lesson, problem, gym, separateChat = false) {
    if (!lesson.querySelector("pre > code:is(.language-python, .language-py, .language-python3)") &&
        gym !== "pytorch-numpy") return;
    const {mountScratchpad} = await import("./scratchpad.js");
    if (!lesson.isConnected) return;
    const tools = document.createElement("details");
    tools.className = "lesson-tools";
    tools.innerHTML = '<summary>Python scratchpad &amp; visualizations</summary><div class="study-scratch"></div>';
    lesson.after(tools);
    const host = tools.lastElementChild;
    const pad = mountScratchpad(host, "", problem.title);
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

  function wirePractice(form, key, problem) {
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
        mistakeBook.answer({...problem,slug:key.split("/")[1]}, response, result, feedback, key);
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

  async function study(record, data, step) {
    const hash = location.hash;
    const {mountScratchpad} = await import("./scratchpad.js");
    if (location.hash !== hash) return;
    const day = data.sessions.find(d => d.steps.includes(step));
    const dayIndex = data.sessions.indexOf(day);
    const back = data.root + "/day/" + (dayIndex+1);
    const next = data.steps.slice(step.index+1).find(s => !s.done);
    let body = "", starter = "", reading = step;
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
      if (kind === "code") starter = problem.starter || problem.starters?.python || Object.values(problem.starters || {})[0] || "";
      body = `<div class="markdown">${md(problem.statement)}</div>${practiceQuestion(problem, step.key.split("/")[1])}
        ${problem.editorial ? `<details class="plan-answer plan-editorial"><summary>Editorial</summary><div class="markdown">${md(problem.editorial)}</div></details>` : ""}
        ${step.key === "gpu-interview/flash_attention_tiles" ? interviewPrep.flashLab() : ""}
        ${(problem.hints || []).map((hint,i) => `<details class="plan-answer"><summary>Hint ${i+1}</summary><div class="markdown">${md(hint)}</div></details>`).join("")}`;
    }
    setCrumbs([["Plans", "#/plans"], [data.title, data.root], [day.title, back]]);
    view.innerHTML = `<div class="plans study">
      <nav class="prep-bar course-nav"><a href="${back}">← Day ${dayIndex+1} plan</a>
        <span class="spacer"></span><a class="button" href="${next?.href || data.root}">${next ? "Next step" : "View plan"} →</a></nav>
      <div class="study-grid">
      <section class="panel study-lesson">
        <span class="eyebrow">Private study · ${step.minutes} min · Step ${step.index+1} of ${data.steps.length}</span>
        <h1>${esc(step.title)}</h1>${body}
        <div class="study-actions"><button id="plan-done" type="button" class="primary">${step.done ? "Undo completion" : "Mark complete"}</button>
          <a class="button" href="${next?.href || data.root}">${next ? "Next step" : "View plan"} →</a></div>
      </section>
      <section class="panel study-scratch" aria-label="Python scratchpad"></section></div></div>`;
    if (!state.guest) wirePractice(view.querySelector(".plan-check"), step.key, reading);
    interviewPrep.wireFlashLab();
    const key = scratchKey(record.id, step.index);
    const pad = mountScratchpad(view.querySelector(".study-scratch"), localStorage.getItem(key) ?? starter, step.title);
    const {editor} = pad;
    const lesson = view.querySelector(".study-lesson");
    if (!state.guest && !step.missing) {
      const context = () => {
        const text = [step.title, step.lesson || reading.statement, step.question];
        if (step.card && lesson.querySelector(".plan-answer[open]")) text.push(step.answer);
        if (lesson.querySelector(".plan-editorial[open]")) text.splice(1, 0, reading.editorial);
        return text.filter(Boolean).join("\n\n");
      };
      const gym = step.key?.split("/")[0];
      chat(view.querySelector(".study-scratch"), reading, "step", context, gym, pad);
      Object.assign(state.selectionScope, {gym, reading, pad, lesson});
    }
    const status = view.querySelector("#scratch-status");
    editor.onDidChangeModelContent(() => {
      try {
        if (!read().some(r => r.id === record.id)) throw new Error();
        localStorage.setItem(key, editor.getValue());
        status.textContent = "Saved in this browser only.";
      } catch { status.textContent = "Couldn’t save locally. Copy your notes before leaving."; }
    });
    view.querySelector("#plan-done").onclick = event => {
      try {
        const records = read();
        const current = records.find(r => r.id === record.id);
        if (current.done.includes(step.index)) current.done = current.done.filter(i => i !== step.index);
        else current.done.push(step.index);
        localStorage.setItem(libraryKey(), JSON.stringify(records));
        const done = current.done.includes(step.index);
        event.target.textContent = done ? "Undo completion" : "Mark complete";
        status.textContent = done ? "✓ Complete in this plan only." : "Marked incomplete.";
      } catch { status.textContent = "Couldn’t update this plan. Check your browser storage."; }
    };
    window.scrollTo(0,0);
  }

  async function render(parts, guestGyms = []) {
    const hash = location.hash;
    const goal = parts[1] === "new" ? state.planGoal : undefined;
    delete state.planGoal;
    if (parts[1] === "mistakes") return mistakeBook.render();
    const gyms = state.guest ? guestGyms : (await api("/api/home?view=learn")).gyms;
    if (location.hash !== hash) return;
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
      if (!record) return library(items).message(new Error("Plan not found in this browser. Open the original agent link or import the plan again."));
      const data = resolve(record, items);
      const step = parts[3] === "step" && data.steps[Number(parts[4])];
      rememberPlan(data.root, step?.index);
      if (step) return study(record, data, step);
      interviewPrep.overview(data, null, parts[3] === "day" ? Number(parts[4])-1 : -1);
      return;
    }
    const ui = library(items);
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

  return {render, chat, problemChat, lessonTools, selectionTools, tutorReply, homePlan, rememberPlan};
})();
