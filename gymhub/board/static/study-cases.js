import {cases,sourceFor} from "./tensor-cases.js";
import {mountScratchpad} from "./scratchpad.js";
import {check} from "./study-practice.js";

const stages = ["Predict","Explain","Repair","Test"];
const advice = [
  "Trace the values one operation at a time before predicting the output.",
  "Name the operation that breaks the requirement and explain what it actually does.",
  "Compare the original and patched lines. Identify the one property that has to change.",
  "Choose inputs where the original and corrected programs disagree."
];
const url = id => "#/plans/debug"+(id ? "/"+id : "");
const storageKey = () => state.guest ? "gymhub:guest:v1:debug" : state.me?.user?.uid && "gymhub:debug:v1:"+state.me.user.uid;
const missed = (record,i) => !!(record.misses & (1 << i));
const helped = (record,i) => !!(record.hints & (1 << i));
const clean = (record,i) => !missed(record,i) && !helped(record,i);
const score = record => stages.filter((_,i)=>record.step > i && clean(record,i)).length;
const fresh = () => ({step:0,misses:0,hints:0,at:0});

// Store only the stage reached and which stages needed a retry or hint.
// Resuming a case never needs the learner's answers or scratchpad.
function read() {
  const records = {};
  try {
    const data = JSON.parse(localStorage.getItem(storageKey()));
    for (const {id} of cases) {
      const r = data?.[id];
      if (r && Number.isInteger(r.step) && r.step >= 0 && r.step <= stages.length &&
          [r.misses,r.hints].every(n=>Number.isInteger(n) && n >= 0 && n < 16) &&
          Number.isSafeInteger(r.at)) records[id] = {step:r.step,misses:r.misses,hints:r.hints,at:r.at};
    }
  } catch {}
  return records;
}

function save(item,record) {
  try {
    const key = storageKey();
    if (!key) return false;
    const records = read();
    const prior = records[item.id];
    if (prior && prior.step > record.step) return false;
    record.at = Date.now();
    records[item.id] = record;
    localStorage.setItem(key,JSON.stringify(records));
    return true;
  } catch { return false; }
}

function ranked(records) {
  const focus = studySkills.focus();
  const recent = studySkills.read().reverse();
  const priority = item => {
    const record = records[item.id];
    if (record?.step === stages.length) return 5;
    if (record) return 0;
    const last = recent.find(x=>x.topic === item.topic);
    const weak = last && (!last.ok || last.first === false || last.hint || last.confidence === "unsure");
    return (focus === "Mixed" || studySkills.library(item.topic) === focus ? 1 : 3) + (weak ? 0 : 1);
  };
  return [...cases].sort((a,b)=>priority(a)-priority(b) || (records[b.id]?.at || 0)-(records[a.id]?.at || 0));
}

function library() {
  setCrumbs([["Plans","#/plans"],["Debugging practice",null]]);
  const records = read();
  const list = ranked(records);
  const finished = list.filter(x=>records[x.id]?.step === stages.length);
  const stats = stages.map((name,i)=>{
    const tried = Object.values(records).filter(r=>r.step > i || missed(r,i));
    const right = tried.filter(r=>clean(r,i)).length;
    return {name,i,total:tried.length,right};
  });
  const lowest = stats.filter(x=>x.total && x.right < x.total).sort((a,b)=>a.right/a.total-b.right/b.total)[0];
  const next = list[0];
  const row = item=>{
    const record = records[item.id];
    const complete = record?.step === stages.length;
    const status = complete ? "Compare fixes" : record ? "Resume · "+stages[record.step] : "Start case";
    return `<a href="${url(item.id)}" class="case-row">
      <span class="eyebrow">${studySkills.library(item.topic)}${next === item && !complete ? " · Recommended" : ""}</span>
      <h2>${item.title}</h2><p>${item.task}</p>
      <div><span>${status} →</span>${complete ? `<small>${score(record)}/4 first try without hints</small>` : ""}</div></a>`;
  };
  view.innerHTML = `<div class="plans bug-lab">
    <nav class="prep-bar course-nav"><a href="#/plans/map">← Knowledge map</a><span class="spacer"></span>${mistakeBook.link()}</nav>
    <div class="studio-head"><h1>Debugging practice</h1><strong>${finished.length} of ${cases.length} cases complete</strong></div>
    <p>Predict the output, explain the bug, fix one line and choose a test that catches it.</p>
    <section class="panel case-stats"><h2>First tries without case hints</h2>
      <div>${stats.map(({name,total,right})=>`<div>${name}<b>${total ? right+" / "+total : "—"}</b>
        <progress value="${right}" max="${total || 1}"></progress></div>`).join("")}</div>
      <p>${lowest ? `<b>${["Prediction","Explanation","Repair","Testing"][lowest.i]} needs practice.</b> ${advice[lowest.i]}` :
        finished.length === cases.length ? "All six cases complete. Compare the fixes or try fresh examples on your knowledge map." :
        "Your score for each step stays fixed after the first check. You can always retry."}</p></section>
    <section class="case-list">${list.map(row).join("")}</section>
    <p class="muted small">Progress stays in this browser. These guided cases count as practice on your map.</p></div>`;
}

function steps(record) {
  return `<ol class="case-progress">${stages.map((name,i)=>
    `<li ${i === record.step ? 'aria-current="step"' : ""} class="${i < record.step ? "done" : ""}"><span>${i < record.step ? "✓" : i+1}</span>${name}</li>`).join("")}</ol>`;
}

function code(item, fixture=0, patch=-1) {
  const lines = sourceFor(item,fixture,patch).split("\n");
  const position = item.source.split("\n").indexOf("PATCH");
  return `<pre>${lines.map((line,i)=>`<span class="${i === position ? "case-line" : ""}">${esc(line)}</span>`).join("\n")}</pre>`;
}

function choices(item,i) {
  const options = i === 1 ? item.cause : i === 2 ? item.patches :
    item.tests.slice(1).map(([input,[before,after]])=>[input,
      before === after ? `Both versions print ${before}. ${item.rule}` : `The original prints ${before} and the fix prints ${after}. ${item.rule}`]);
  const correct = i === 3 ? 2 : 0;
  return options.map(([label,why],index)=>({label,why,ok:index === correct}))
    .sort((a,b)=>(studySkills.fingerprint(item.id+a.label)>>>0)-(studySkills.fingerprint(item.id+b.label)>>>0));
}

function play(item,record,replay=false) {
  const libraryName = studySkills.library(item.topic);
  setCrumbs([["Plans","#/plans"],["Debugging practice",url()],[item.title,null]]);
  view.innerHTML = `<div class="plans bug-lab">
    <nav class="prep-bar course-nav"><a href="${url()}">← All cases</a><span class="spacer"></span>${quickRefresher.button("pytorch-numpy")}<span>${libraryName} · ${replay ? "Replay" : "Guided debugging"}</span></nav>
    <section class="panel case-main"><h1>${item.title}</h1><p>${item.task}</p>
      <div class="case-stage"></div><p class="case-save muted small" role="status"></p></section></div>`;
  const host = view.querySelector(".case-stage");
  const notice = view.querySelector(".case-save");
  let unsaved = false;
  function persist(ok) {
    if (replay) return;
    if (!save(item,record)) unsaved = true;
    if (typeof ok === "boolean" && !unsaved) {
      const tracked = studySkills.track({id:"debug/v1/"+item.id,topic:item.topic,hint:!!record.hints},ok);
      if (tracked === false) unsaved = true;
    }
    if (unsaved) notice.textContent = "Couldn’t save all progress. You can still finish this case.";
  }
  function draw(focus) {
    const i = record.step;
    if (i === stages.length) return compare(host,item,record,replay);
    const question = ["What number does the original code print?", "What causes this result?",
      "Which line should replace the highlighted one?", "Which new input gives different results before and after the fix?"][i];
    const options = i ? choices(item,i) : [];
    host.innerHTML = steps(record)+`<div class="case-columns">
      <div class="case-source"><div class="case-caption">${i === 3 ? "Fixed code" : "Original code"}</div>${code(item,0,i === 3 ? 0 : -1)}
        ${i === 3 ? `<p>Original line</p><code>${esc(item.original)}</code>` : i > 0 ? `<p>Printed value · <b>${item.tests[0][1][0]}</b></p>` : ""}
      </div>
      <form><fieldset><legend tabindex="-1">${question}</legend>
        ${i ? options.map(({label},j)=>`<label><input type="radio" name="answer" value="${j}" required>
          ${i === 1 ? esc(label) : `<code>${esc(label)}</code>`}</label>`).join("") :
          '<input class="case-guess" aria-label="Predicted output" placeholder="Enter a number" autocomplete="off" maxlength="50" required>'}
      </fieldset>
      <div class="case-actions"><button type="submit" class="primary">Check ${["prediction","reason","fix","test"][i]}</button>
      <button type="button" data-hint>Get a hint</button></div>
      <p class="case-hint" role="status" hidden></p>
      <div role="status" class="plan-feedback"></div></form></div>`;
    const form = host.querySelector("form");
    const result = form.querySelector(".plan-feedback");
    const hint = form.querySelector("[data-hint]");
    const note = form.querySelector(".case-hint");
    const field = form.querySelector(".case-guess");
    if (focus) form.querySelector("legend").focus({preventScroll:true});
    function showHint() {
      hint.hidden = true;
      note.hidden = false;
      note.textContent = item.hints[i];
    }
    if (helped(record,i)) showHint();
    hint.onclick = ()=>{
      record.hints |= 1 << i;
      showHint();
      persist();
    };
    form.oninput = ()=>{
      result.replaceChildren();
      result.className = "plan-feedback";
    };
    form.onsubmit = event=>{
      event.preventDefault();
      if (record.step !== i || result.classList.contains("incorrect")) return;
      const option = i ? options[Number(form.querySelector("input:checked").value)] : null;
      const ok = option ? option.ok : check(field.value,item.tests[0][1][0],false);
      if (ok == null) {
        result.textContent = "Enter a number to check your prediction.";
        return;
      }
      result.className = "plan-feedback "+(ok ? "correct" : "incorrect");
      if (!ok) {
        const firstMiss = record.misses === 0;
        const again = missed(record,i);
        record.misses |= 1 << i;
        persist(firstMiss ? false : undefined);
        result.innerHTML = `<b>Try again</b><p>${esc(option ? option.why : item.hints[0])}</p>`;
        if (again) result.insertAdjacentHTML("beforeend",`<details><summary>Show this step</summary>
          <p>${esc(option ? options.find(x=>x.ok).label : String(item.tests[0][1][0]))}</p></details>`);
        return;
      }
      record.step++;
      persist(record.step === stages.length ? true : undefined);
      form.querySelector("fieldset").disabled = true;
      form.querySelector(".case-actions").hidden = true;
      result.innerHTML = `<b>Correct${missed(record,i) ? " on retry" : helped(record,i) ? " with a hint" : ""}</b>
        <p>${esc(option ? option.why : item.prediction)}</p>
        <button type="button" data-next>${stages[record.step] || "Compare fixes"} →</button>`;
      const next = result.querySelector("button");
      next.onclick = ()=>draw(true);
      next.focus({preventScroll:true});
      result.scrollIntoView({block:"nearest"});
    };
  }
  draw(false);
}

function compare(host,item,record,replay) {
  const records = read();
  const next = ranked(records).find(x=>x !== item && records[x.id]?.step !== stages.length);
  const weak = stages.findIndex((_,i)=>!clean(record,i));
  const topic = studySkills.topics[item.topic][0];
  host.innerHTML = steps(record)+`<section class="case-result">
    <h2 tabindex="-1">${score(record)} of 4 steps right on the first try without hints${replay ? " · Replay" : ""}</h2>
    <p>${weak === -1 ? item.rule : advice[weak]}</p>
    <div class="case-actions"><a class="button primary" href="#/plans/practice/${item.topic}">Practice ${topic} →</a>
      ${next ? `<a href="${url(next.id)}">Next case · ${next.title} →</a>` : ""}
      <button data-replay>Replay case</button></div></section>
    <h2>Compare the fixes</h2><p>Choose a replacement line, then select a test input to inspect the result.</p>
    <div class="case-columns">
      <div class="case-compare">
        <fieldset><legend>Replacement line</legend>
          ${item.patches.map(([line],i)=>`<label><input type="radio" name="patch" value="${i}" ${i === 0 ? "checked" : ""}>
            <code>${esc(line)}</code></label>`).join("")}
        </fieldset>
        <table class="case-tests">
          <caption aria-live="polite"></caption>
          <thead><tr><th>Test input</th><th>Expected</th><th>Got</th><th>Result</th></tr></thead>
          <tbody>${item.tests.map(([input,values],i)=>`<tr>
            <th scope="row"><button type="button" data-input="${i}">${esc(input)}</button></th>
            <td>${values[1]}</td><td data-actual></td><td data-verdict></td></tr>`).join("")}</tbody>
        </table>
      </div>
      <div>
        <div class="case-source"></div>
        <div class="case-values" role="status"></div>
        <button data-copy>Copy to scratchpad ↓</button>
      </div>
    </div>
    <section class="study-scratch" aria-label="Python scratchpad"></section>`;
  const rows = host.querySelectorAll(".case-tests tbody tr");
  let patch = 0, selected = 0;
  const pad = mountScratchpad(host.querySelector(".study-scratch"),sourceFor(item,0),item.title);
  host.querySelector("#scratch-status").textContent = "Scratchpad changes last until you leave the case.";
  if (state.selectionScope) state.selectionScope.pad = pad;
  function refresh() {
    let passed = 0;
    rows.forEach((row,i)=>{
      const [,values] = item.tests[i];
      const actual = values[patch+1];
      const ok = actual === values[1];
      if (ok) passed++;
      row.querySelector("button").setAttribute("aria-pressed",String(i === selected));
      row.querySelector("[data-actual]").textContent = actual;
      row.querySelector("[data-verdict]").textContent = ok ? "Pass" : "Fail";
      row.classList.toggle("fail",!ok);
    });
    host.querySelector(".case-tests caption").textContent = passed+" of "+rows.length+" tests pass";
    const values = item.tests[selected][1];
    const result = values[patch+1];
    host.querySelector(".case-source").innerHTML = code(item,selected,patch);
    host.querySelector(".case-values").innerHTML = `<div>${["Original","Selected","Expected"].map((name,i)=>
      `<span>${name}<b>${[values[0],result,values[1]][i]}</b></span>`).join("")}</div>
      <p>${values[0] === values[1] ? "This input hides the original bug." : "This input catches the original bug."}
      ${result !== values[1] ? "The selected fix fails here." : passed < rows.length ? "The selected fix passes here but fails on another input." : "The fix passes all four inputs."}</p>
      <p>${esc(item.patches[patch][1])}</p>`;
  }
  host.querySelector(".case-compare fieldset").onchange = event=>{ patch = Number(event.target.value); refresh(); };
  rows.forEach((row,i)=>row.querySelector("button").onclick = ()=>{ selected = i; refresh(); });
  refresh();
  host.querySelector("[data-copy]").onclick = ()=>pad.insert(sourceFor(item,selected,patch));
  const again = host.querySelector("[data-replay]");
  if (replay) again.textContent = "Return to saved case";
  again.onclick = ()=>{ location.hash = url(item.id)+(replay ? "" : "/replay"); };
  host.querySelector("h2").focus({preventScroll:true});
  window.scrollTo(0,0);
}

export function renderCases(parts) {
  const item = cases.find(item=>item.id === parts[2]);
  if (!item) return library();
  const replay = parts[3] === "replay";
  play(item,replay ? fresh() : read()[item.id] || fresh(),replay);
}
