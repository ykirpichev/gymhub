import {progress, generate, check, recommend} from "./study-practice.js";
import {playground, slicePuzzle} from "./numpy-visual.js";
import {activities, guide} from "./numpy-tasks.js";
import {coding} from "./numpy-code.js";
import "./numpy-windows.js";

const root = "#/plans/numpy";
const href = id => root + "/" + id;
// Show new challenges before repeating the steps already visible in the lesson.
const library = Object.entries(activities).sort(([a],[b]) => {
  const featured = id => id==="slice" || guide.some(([slug]) => id===slug);
  return Number(featured(a))-Number(featured(b));
});
const key = () => state.guest ? "gymhub:guest:v1:numpy" : "gymhub:numpy:v1:"+state.me.user.uid;
const nowDay = () => dayKey(new Date());
const seconds = ms => (ms/1000).toFixed(1)+" s";
const random = () => crypto.getRandomValues(new Uint32Array(1))[0];

function records() {
  try {
    const data = JSON.parse(localStorage.getItem(key()));
    if (data && !Array.isArray(data) && typeof data === "object") return data;
  } catch {}
  return {};
}
function save(data) {
  try { localStorage.setItem(key(),JSON.stringify(data)); }
  catch {
    const status = view.querySelector("[data-storage]");
    if (status) status.textContent = "Storage unavailable. This result won’t persist.";
  }
}
function personal(mark) {
  if (!mark?.done) return "";
  const stats = ["✓ Complete"];
  if (mark.time>0) stats.push("Best "+seconds(mark.time));
  if (Number.isFinite(mark.speed)) stats.push(mark.speed.toFixed(2)+"× speed");
  if (mark.rounds) stats.push(Math.round(100*mark.clean/mark.rounds)+"% first try");
  return stats.join(" · ");
}

function daily(rows) {
  const data = records();
  const date = nowDay();
  const today = data.daily;
  if (today?.date === date && Object.hasOwn(rows,today.topic) && rows[today.topic].library === "NumPy" &&
      [1,2,3].includes(today.level) && Number.isInteger(today.seed) && today.seed>=0 && today.seed<=4294967295) return today;
  const row = recommend(rows,"NumPy");
  const entry = {date, topic:row.topic, level:row.level, seed:studySkills.fingerprint(date+row.topic) >>> 0,
    reason:row.gap || row.corrected ? "Revisit a miss" : row.due && row.due <= Date.now() ? "Spaced review" : "Next skill"};
  save({...data,daily:entry});
  return entry;
}

function illustration() {
  return `<div class="np-art" aria-hidden="true">${["+",1,2,3,4,10,11,12,13,14,20,21,22,23,24,30,31,32,33,34]
    .map(n=>`<span>${n}</span>`).join("")}</div>`;
}

function dashboard(rows) {
  const day = daily(rows), data = records();
  const done = guide.filter(([id])=>data[id]?.done).length;
  const next = guide.find(([id])=>!data[id]?.done) || guide[0];
  const dailyLink = href(`daily/${day.topic}/${day.level}/${day.seed}`);
  const modes = [...new Set(library.map(([,t])=>t.mode))];
  view.innerHTML = `<div class="studio np-lab">
    <header class="studio-head"><h1>NumPy lab</h1>
      <nav class="practice-links"><a href="#/plans/map">Knowledge map</a>${mistakeBook.link()}<a href="#/plans/scratch">Python scratchpad</a></nav>
    </header>
    <section class="np-hero">
      <div><small>Guided lesson · 15 min</small><h2>Broadcasting</h2>
        <p>Turn seven numbers into twelve sums. Then use the same trick to compare every pair of points and beat a Python loop.</p>
        <a class="button" href="${href(next[0])}">${done===6 ? "Replay lesson" : done ? "Continue" : "Start lesson"} →</a>
        <span>${done} of 6 complete</span></div>
      ${illustration()}
    </section>
    <nav class="np-path" aria-label="Broadcasting lesson">${guide.map(([id,label,title],i)=>
      `<a class="${data[id]?.done ? "np-done" : id===next[0] ? "np-next" : ""}" href="${href(id)}">
        <i>${data[id]?.done?"✓":i+1}</i><b>${label}</b><small>${title}</small></a>`).join("")}</nav>
    <div class="np-today">
      <a class="panel" href="${dailyLink}">${studioIcon("target")}<span><small>Daily challenge · ${day.done?"Complete":esc(day.reason)}</small>
        <b>${esc(rows[day.topic].title)} · Level ${day.level}</b></span>${studioIcon("arrow")}</a>
      <a class="panel" href="${href("slice")}">${studioIcon("layers")}<span><small>Visual puzzle · 2 min</small><b>Match the slice</b></span>${studioIcon("arrow")}</a>
    </div>
    <header class="studio-head"><h2>Practice library</h2><select aria-label="Practice format"><option>All formats</option>${modes.map(m=>`<option>${m}</option>`).join("")}</select></header>
    <div class="np-library">${library.map(([id,t])=>
      `<a data-mode="${t.mode}" href="${href(id)}"><small>${t.mode} · ${t.minutes} min</small>
        <b>${t.title}</b><span>${personal(data[id]) || esc(rows[t.topic].title)}</span>${studioIcon("arrow")}</a>`).join("")}</div>
    <div class="studio-head"><h2>Skill progress</h2><a href="#/plans/map">View knowledge map →</a></div>
    <div class="np-skills">${Object.values(rows).filter(row=>row.library==="NumPy").map(row=>
      `<a href="#/plans/practice/${row.topic}"><b>${esc(row.title)}</b><progress value="${row.right}" max="5"></progress>
        <small>Level ${row.level} · ${row.count ? row.right+" of "+row.count+" recent checks correct" : "New"}${row.due && row.due<=Date.now()?" · Due":""}</small></a>`).join("")}</div>
    <p class="muted" data-storage>Lab records and drafts stay in this browser${state.guest?" profile for all guests":" for your account"}. The map also includes course and drill results.</p>
  </div>`;
  const select = view.querySelector(".np-lab select");
  select.onchange = () => {
    for (const link of view.querySelectorAll(".np-library a")) link.hidden = select.selectedIndex>0 && link.dataset.mode!==select.value;
  };
}

function prediction(host, id, topic, level, seed, grade) {
  const q = generate(topic,level,seed,id==="mastery"?"weights":"");
  host.innerHTML = `<p>${esc(q.question)}</p><pre>${esc(q.code)}</pre>
    <form class="np-actions"><input aria-label="Prediction" required autocomplete="off" maxlength="80"
      placeholder="${typeof q.answer==="number" ? "Number" : "e.g. (2, 3)"}">
      <button class="primary">Check prediction</button></form><p role="status"></p>`;
  const field = host.querySelector("input");
  host.querySelector("form").onsubmit = e => {
    e.preventDefault();
    const ok = check(field.value,q.answer,topic==="broadcast");
    const error = host.querySelector('[role="status"]');
    error.textContent = "";
    if (ok===null) {
      error.textContent = typeof q.answer==="number" ? "Enter a number." : "Separate dimensions with commas.";
      return;
    }
    if (ok) field.disabled = host.querySelector("button").disabled = true;
    const answer = Array.isArray(q.answer) ? "("+q.answer.join(", ")+")" : q.answer;
    grade(ok,field.value,`${answer} · ${q.why}`,q.question+"\n"+q.code,{fresh:true,skillId:"drill/"+q.code});
  };
}

export function renderLab(parts, gyms) {
  const {rows} = progress(gyms,studySkills,mistakeBook);
  window.scrollTo(0,0);
  const [id,topicArg,levelArg,seedArg] = parts;
  const valid = Object.hasOwn(rows,topicArg) && rows[topicArg].library==="NumPy" &&
    /^[123]$/.test(levelArg) && /^\d{1,10}$/.test(seedArg) && +seedArg<=4294967295;
  const isDaily = id==="daily" && valid;
  setCrumbs([["Plans","#/plans"],["NumPy lab",root]]);
  if (!isDaily && !Object.hasOwn(activities,id)) return dashboard(rows);
  const item = isDaily ? {mode:"Daily challenge",title:rows[topicArg].title,topic:topicArg,minutes:2} : activities[id];
  const row = rows[item.topic];
  const generated = id==="slice" || id==="predict" || id==="mastery" || isDaily;
  const level = valid ? +levelArg : row.level;
  const seed = valid ? +seedArg : random();
  const route = generated ? href(`${id}/${item.topic}/${level}/${seed}`) : href(id);
  if (location.hash!==route) history.replaceState(history.state,"",route);
  const index = guide.findIndex(([key])=>key===id);
  const next = guide[index+1];
  const mark = records()[id];
  const title = item.title;
  view.innerHTML = `<div class="studio np-lab np-detail">
    <header class="studio-head"><a href="${root}">← NumPy lab</a>${quickRefresher.button("pytorch-numpy")}
      ${index>=0?`<nav class="np-steps" aria-label="Broadcasting lesson">${guide.map(([slug,label],i)=>
        `<a href="${href(slug)}" aria-label="${label}" ${id===slug?'aria-current="step"':""}>${i+1}</a>`).join("")}</nav>`:""}
    </header>
    <article class="panel">
      <small class="np-tag">${item.mode} · ${item.minutes} min${generated && id!=="mastery"?" · Level "+level:""}</small>
      <h1>${esc(title)}</h1>
      ${id==="explore"?"<p>Change the dimensions to add a column of three values to a row of four. Watch which numbers repeat.</p>":""}
      <div class="np-task"></div>
      ${item.hint?`<details><summary>Get a hint</summary>${esc(item.hint)}</details>`:""}
      <div class="np-feedback" role="status"></div>
    </article>
    <footer class="studio-head"><span data-storage>${isDaily?"Daily practice":esc(personal(mark))}</span>
      <a href="#/plans/map/${item.topic}">${esc(row.title)} on the map →</a></footer>
  </div>`;
  const host = view.querySelector(".np-task"), feedback = view.querySelector(".np-feedback");
  if (id === "sliding-windows") {
    host.innerHTML = `<numpy-windows embedded></numpy-windows>
      <a class="button" href="${href("image")}">Practice with a blur filter →</a>`;
    return;
  }
  const start = Date.now();
  let tried = false, helped = false, finished = false;
  const hint = view.querySelector(".np-detail details");
  if (hint) hint.ontoggle = () => {
    if (!hint.open) return;
    helped = true;
    studySkills.noteHelp(route,route,"hint");
  };
  function grade(ok, attempt, note, prompt, options={}) {
    const data = records();
    const previous = data[id] || {};
    const elapsed = Math.max(1, Date.now()-(options.started ?? start));
    const record = {...previous};
    if (!tried) {
      record.rounds = (Number(record.rounds)||0)+1;
      record.clean = (Number(record.clean)||0)+Number(ok && !helped);
      tried = true;
    }
    if (ok) {
      record.done = true;
      if (!finished && !helped) record.time = Math.min(record.time || Infinity,elapsed);
      if (options.speed) record.speed = Math.max(record.speed || 0,options.speed);
      finished = true;
    }
    const sameDay = isDaily && previous.seed===seed && previous.topic===item.topic && previous.level===level;
    if (!isDaily || sameDay) {
      data[id] = record;
      view.querySelector("[data-storage]").textContent = personal(record);
      save(data);
    }
    feedback.className = "np-feedback "+(ok?"np-pass":"np-miss");
    feedback.innerHTML = `<b>${ok ? "Correct" : "Try again"}</b><p>${esc(note)}</p>`;
    mistakeBook.practice({id:"lab/"+route,skillId:options.skillId || route,topic:item.topic,route,
      title,kind:"Practice",prompt,attempt,note,hint:helped},ok,feedback);
    const updated = progress(gyms,studySkills,mistakeBook).rows[item.topic];
    const another = id==="slice" || options.fresh;
    const retry = isDaily ? "#/plans/practice/"+item.topic : href(id);
    const onward = index>=0 && next ? `<a class="button primary" href="${href(next[0])}">Next · ${next[1]} →</a>` :
      `<a class="button primary" href="${root}">Back to lab →</a>`;
    feedback.insertAdjacentHTML("beforeend",`<div class="np-actions">${ok?onward:""}
      ${another ? `<a href="${retry}">New variation · Level ${updated.level} →</a>`:""}</div>`);
    feedback.scrollIntoView({block:"nearest"});
  }
  if (id==="explore") {
    playground(host, () => {
      const data = records();
      data.explore = {done:true};
      save(data);
      location.hash = href("predict");
    });
  } else if (id==="slice") slicePuzzle(host,level,seed,grade);
  else if (generated) prediction(host,id,item.topic,level,seed,grade);
  else coding(host,id,item,grade,key());
}
