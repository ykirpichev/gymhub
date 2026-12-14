"use strict";

// Mini quizzes draw only from practice. Neither their drafts nor their scores
// enter the full-paper history or cross-device sync.
const mockQuiz = (() => {
  function choose(pool, track, recent, course) {
    const picked = [];
    const rank = {easy:0,medium:1,hard:2};
    const candidates = pool.map(p=>({
      p, age:recent.indexOf(p.slug), random:Math.random(),
      solved:exerciseState(course.progress,course.tests_changed,p).solved
    }));
    for (let i=0;i<3;i++) {
      // Prefer unused questions in the requested topic. Mixed sets vary topics.
      const used = new Set(picked.map(p=>p.track));
      const cost = ({p,age,solved,random})=>
        (track ? p.track!==track : used.has(p.track))*1000 +
        (age<0 ? 0 : 100+age) + (solved?10:0) + Math.abs(rank[p.difficulty]-i)*2 + random;
      candidates.sort((a,b)=>cost(a)-cost(b));
      picked.push(candidates.shift().p);
    }
    return picked.map(p=>p.slug);
  }

  async function render(gym,course,form) {
    const base = "#/gym/"+encodeURIComponent(gym);
    const scope = state.selectionScope;
    const uid = state.me.user.uid;
    const current = ()=>state.selectionScope===scope && state.me?.user?.uid===uid;
    const version = course.gym.version || 1;
    const storage = roundReview.key(gym)+":quiz";
    const reserved = new Set(Object.values(form.papers).flatMap(x=>x.questions.concat(x.coding)));
    const pool = course.problems.filter(p=>["answer","choice"].includes(p.kind) && !reserved.has(p.slug));
    const tracks = form.topics.map(t=>course.problems.find(p=>p.slug===t.lesson)?.track);
    const suggested = mockPlan.quizTopic(gym,course,form);
    const $ = selector=>view.querySelector(selector);
    let run, questions, timer, recent = [];
    try {
      const saved = JSON.parse(localStorage.getItem(storage));
      if (saved?.version===version) {
        recent = Array.isArray(saved.recent)?saved.recent.slice(-18):[];
        const r = saved.run;
        if (r?.slugs?.length===3 && r.slugs.every(id=>pool.some(p=>p.slug===id)) &&
            r.answers && Number.isFinite(r.until) && [0,1,2].includes(r.pos)) run = r;
      }
    } catch {}
    const stop = ()=>clearInterval(timer);
    state.disposers.push(stop);
    setCrumbs([["Learn","#/gyms"],[course.gym.title,base],["10-minute quiz",null]]);
    function show(content) {
      view.innerHTML = `<div class="question-page diagnostic">
        <a href="${base}">← Course</a><section class="panel q-panel">
        <h1>10-minute quiz</h1>${content}<p role="alert"></p>
        </section></div>`;
      window.scrollTo(0,0);
    }
    function save() {
      try { localStorage.setItem(storage,JSON.stringify({version,recent,run})); }
      catch { $("[role=alert]").textContent="Could not save locally. Keep this tab open."; }
    }
    function reset() {
      stop();
      run = null;
      intro();
      save();
    }
    function intro() {
      const index = form.topics.findIndex(t=>t.lesson===suggested?.lesson);
      show(`<p>Three questions from regular practice. The four full papers stay untouched.</p>
        <p>${index>=0?"Your study plan suggests "+esc(form.topics[index].title)+" based on recent gaps.":
          "Try a mix of topics or focus on one skill."}</p>
        <label>Focus <select id="quiz-focus" style="max-width:100%"><option value="-1">Mixed topics</option>
          ${form.topics.map((t,i)=>`<option value="${i}">${esc(t.title)}</option>`).join("")}</select></label>
        <p id="quiz-mix" class="small"></p>
        <p>Use three digits for numeric answers. The clock runs even if you leave. Your latest quiz stays in this browser.
        Checked attempts count toward practice review. Full mock scores stay separate.</p>
        <div class="diagnostic-actions"><button class="primary" id="quiz-start">Start quiz</button>
        <a href="${mockPlan.url(gym)}">My mock study plan</a></div>`);
      const select = $("#quiz-focus");
      select.value = String(index);
      select.onchange = ()=>{
        const track = tracks[Number(select.value)];
        const count = pool.filter(p=>p.track===track).length;
        $("#quiz-mix").textContent = track && count<3 ?
          "This topic has "+count+" available questions. The remaining tasks will come from other topics." :
          "The quiz favors recent gaps and rotates questions you’ve already seen.";
      };
      select.onchange();
      $("#quiz-start").onclick = ()=>load(choose(pool,tracks[Number(select.value)],recent,course));
    }
    function request(slugs, answers) {
      return api("/api/gyms/"+encodeURIComponent(gym)+"/mock-quiz",
        {method:"POST",body:JSON.stringify({version,slugs,answers})});
    }
    async function load(slugs) {
      show("<p>Loading questions…</p>");
      try {
        const res = await request(slugs);
        if (!current()) return;
        questions = res.questions;
        if (!run) {
          const started = Date.now();
          run = {started,until:started+600000,pos:0,slugs,answers:{}};
        }
        if (run.score) return report();
        if (run.locked || !seconds()) return lock();
        draw();
        save();
        if (!run.locked) timer = setInterval(tick,500);
      } catch (e) {
        if (!current()) return;
        show(`<p>${esc(e.message)}</p><button id="quiz-reload">Try again</button>
          <button id="quiz-new">Discard and start over</button>`);
        $("#quiz-reload").onclick = ()=>load(slugs);
        $("#quiz-new").onclick = ()=>{ if (confirm("Discard this quiz?")) reset(); };
      }
    }
    const seconds = ()=>Math.max(0,Math.ceil((run.until-Date.now())/1000));
    function tick() {
      if (!current()) return stop();
      const n = seconds();
      if (!n) return lock();
      $("#quiz-time").textContent = Math.floor(n/60)+":"+String(n%60).padStart(2,"0")+" left";
    }
    function draw() {
      if (!seconds()) return lock();
      const item = questions[run.pos];
      show(`<div class="diagnostic-actions"><strong id="quiz-time"></strong>
        <span>Question ${run.pos+1} of 3</span><span id="quiz-remaining"></span></div>
        <p class="muted small">${esc(item.track)}</p>
        <div class="markdown">${md(item.statement.replace(/^# /,"## "))}</div>
        <div id="quiz-response">${questionWidget(item,run.answers[item.slug],{})}</div>
        <div class="diagnostic-actions"><button id="quiz-prev" ${run.pos===0?"disabled":""}>Previous</button>
          <button id="quiz-next" ${run.pos===2?"disabled":""}>Next</button>
          <button id="quiz-clear">Clear</button><button id="quiz-finish">Finish quiz</button></div>`);
      const count = ()=>$("#quiz-remaining").textContent = (3-Object.keys(run.answers).length)+" blank";
      $("#quiz-response").oninput = ()=>{
        if (!seconds()) return lock();
        const v = readResponse(item.kind)?.trim();
        if (v) run.answers[item.slug] = v;
        else delete run.answers[item.slug];
        count();
        $("[role=alert]").textContent = item.kind==="answer" && v && !/^\d{3}$/.test(v) ?
          "Use three digits. Other entries score zero." : "";
        save();
      };
      function move(offset) {
        if (!seconds()) return lock();
        run.pos += offset;
        draw(); save();
      }
      $("#quiz-prev").onclick = ()=>move(-1);
      $("#quiz-next").onclick = ()=>move(1);
      $("#quiz-clear").onclick = ()=>{
        if (!seconds()) return lock();
        delete run.answers[item.slug];
        move(0);
      };
      $("#quiz-finish").onclick = ()=>{
        if (confirm($("#quiz-remaining").textContent+". Lock this quiz for grading?")) lock();
      };
      count(); tick();
    }
    function lock() {
      stop();
      run.locked = true;
      show(`<p>Time is up or you finished early. Your responses are locked.</p>
        <button class="primary" id="quiz-grade">Grade quiz</button>`);
      save();
      $("#quiz-grade").onclick = async ()=>{
        $("#quiz-grade").disabled = true;
        try {
          const score = await request(run.slugs,run.answers);
          if (!current()) return;
          run.score = score;
          recent = [...recent.filter(s=>!run.slugs.includes(s)),...run.slugs].slice(-18);
          save();
          for (const q of questions) {
            roundReview.record(gym,q,score.marks[q.slug],"quiz/"+run.started+"/"+q.slug,"quiz");
          }
          report();
        } catch (e) {
          if (!current()) return;
          $("[role=alert]").textContent = e.message;
          $("#quiz-grade").disabled = false;
        }
      };
    }
    function report() {
      const {marks,explanations} = run.score;
      const correct = Object.values(marks).filter(Boolean).length;
      const review = questions.find(q=>marks[q.slug]===false) || questions.find(q=>!(q.slug in marks));
      const link = q=>`<a href="${base}/${encodeURIComponent(q.slug)}">${esc(q.title)}</a>`;
      show(`<h2 id="quiz-score">${correct} of 3 correct · ${3-Object.keys(marks).length} blank</h2>
        <p>${review?"Practice next · "+link(review):"All three correct. Try a new topic or a full paper."}</p>
        <ol>${questions.map(q=>`<li>${marks[q.slug]===true?"Correct":marks[q.slug]===false?"Missed":"Blank"} · ${link(q)}
          ${explanations[q.slug]?`<details><summary>Why it works</summary><div class="markdown">${md(explanations[q.slug])}</div></details>`:""}</li>`).join("")}</ol>
        <div class="diagnostic-actions"><button id="quiz-new">New quiz</button><a href="${mockPlan.url(gym)}">My mock study plan</a></div>`);
      $("#quiz-new").onclick = reset;
    }
    if (pool.length<3) return show("<p>This course needs at least three available practice questions.</p>");
    if (run) return load(run.slugs);
    intro();
  }
  return {render};
})();
