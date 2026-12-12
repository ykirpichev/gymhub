"use strict";

// A practice clock, not a proctor. Never load a learner's saved solution or reveal hints in the mock.
const courseMock = (() => {
  async function render(gym) {
    const scope = state.selectionScope;
    const endpoint = "/api/gyms/" + encodeURIComponent(gym) + "/mock";
    const form = await api(endpoint);
    const current = () => state.selectionScope === scope && state.me;
    if (!current()) return;
    const {questions, coding, minutes, version} = form;
    const base = "#/gym/" + encodeURIComponent(gym);
    const key = `gymhub:mock:${state.me.user.uid}:${gym}:v${version}`;
    const $ = s => view.querySelector(s);
    const wrap = html => {
      view.innerHTML = `<div class="question-page diagnostic"><a href="${base}">← Course</a>
        <section class="panel q-panel">${html}<div role="alert"></div></section></div>`;
      window.scrollTo(0, 0);
    };
    setCrumbs([["Learn","#/gyms"],["Course",base],["Timed mock",null]]);
    let run, timer;
    const stop = () => clearInterval(timer);
    state.disposers.push(stop);
    try {
      run = JSON.parse(localStorage.getItem(key));
    } catch {}
    function save() {
      try {
        localStorage.setItem(key, JSON.stringify(run));
        return true;
      } catch {
        $("[role=alert]").textContent = "Couldn’t save locally. Keep this tab open and check browser storage.";
        return false;
      }
    }
    const clock = () => Math.max(0, Math.ceil((run.until - Date.now()) / 1000));
    function start(section) {
      if (section === 0) run = {answers:{}, code:{}, jobs:{}, outcomes:{}, started:Date.now()};
      Object.assign(run, {section, pos:0, until:Date.now() + minutes[section]*60000});
      save();
      draw();
      timer = setInterval(tick, 500);
    }
    function intro() {
      wrap(`<h1>Timed practice</h1>
        <p>${questions.length} questions · ${minutes[0]} minutes. Each correct answer earns ${form.correct} points, each blank earns ${form.blank}, and a mistake earns zero. Enter exactly three digits for numeric answers.</p>
        <p>Then take a break before ${coding.length} Python tasks · ${minutes[1]} minutes. Your coding score is the number of tasks that pass all tests. Submit frozen solutions for ${form.gpu ? "GPU" : "CPU"} grading after the clock stops. Regular machine limits apply.</p>
        <p>Use one tab. The clock runs even if you leave. Your answers and Python drafts stay in this browser until you clear or replace the attempt. Scratch submissions leave your saved solutions intact.</p>
        <button class="primary" id="begin">Start questions</button>`);
      $("#begin").onclick = () => start(0);
    }
    function tick() {
      if (!current()) return stop();
      const seconds = clock();
      if (!seconds) return freeze();
      $("#time").textContent = `${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,"0")} left`;
    }
    function freeze() {
      stop();
      run.section = run.section === 0 ? "break" : "finished";
      save();
      if (run.section === "break") pause();
      else report();
    }
    function pause() {
      wrap(`<h1>Questions locked</h1><p>${Object.keys(run.answers).length} of ${questions.length} answered. Take a break. Scores appear after both sections.</p>
        <button class="primary" id="continue">Start coding · ${minutes[1]} min</button>`);
      $("#continue").onclick = () => start(1);
    }
    function draw() {
      if (!clock()) return freeze();
      const code = run.section === 1;
      const set = code ? coding : questions;
      const item = set[run.pos], values = code ? run.code : run.answers;
      wrap(`<div class="diagnostic-actions"><strong id="time"></strong><span id="remaining"></span></div>
        <label>${code ? "Coding" : "Questions"} <select style="max-width:100%" id="jump">${set.map((p,i) =>
          `<option value="${i}" ${i===run.pos?"selected":""}>${i+1}. ${esc(p.title)}</option>`).join("")}</select></label>
        <div class="markdown">${md(item.statement)}</div>
        <div id="mock-response">${code ? `<textarea class="q-input mono" rows="14" spellcheck="false" aria-label="Python solution">${esc(values[item.slug] ?? item.starter)}</textarea>` :
          questionWidget(item, values[item.slug], {})}</div>
        <div class="diagnostic-actions"><button id="prev" ${!run.pos?"disabled":""}>Previous</button>
          <button id="next" class="primary" ${run.pos===set.length-1?"disabled":""}>Next</button>
          <button id="erase">${code?"Restore starter":"Clear"}</button><button id="finish">Finish section</button></div>`);
      function count() {
        $("#remaining").textContent = `${set.length - Object.keys(values).length} unanswered`;
        for (const [i,p] of set.entries()) $("#jump").options[i].textContent = `${values[p.slug] ? "✓ " : ""}${i+1}. ${p.title}`;
      }
      const input = $("#mock-response");
      input.oninput = () => {
        if (!clock()) return freeze();
        const v = code ? $("textarea").value : readResponse(item.kind)?.trim();
        if (!v?.trim() || (code && v === item.starter)) delete values[item.slug];
        else values[item.slug] = v;
        count();
        $("[role=alert]").textContent = item.kind === "answer" && v && !/^\d{3}$/.test(v) ? "Use three digits. Other entries score zero." : "";
        save();
      };
      const move = i => { run.pos = i; save(); draw(); };
      $("#jump").onchange = e => move(Number(e.target.value));
      $("#prev").onclick = () => move(run.pos-1);
      $("#next").onclick = () => move(run.pos+1);
      $("#erase").onclick = () => {
        if (code && !confirm("Replace this draft with the starter?")) return;
        if (!clock()) return freeze();
        delete values[item.slug]; save(); draw();
      };
      $("#finish").onclick = () => {
        if (confirm("Lock this section? You cannot edit it afterward.") && typeof run.section === "number") freeze();
      };
      count(); tick();
    }
    async function grade() {
      const button = $("#grade");
      button.disabled = true;
      try {
        if (!run.score) {
          run.score = await api(endpoint, {method:"POST", body:JSON.stringify({version,answers:run.answers})});
          if (!current()) return;
          save();
        }
        for (const {slug} of coding) {
          if (!current()) return;
          if (!run.code[slug] || slug in run.outcomes) continue;
          if (!run.jobs[slug]) {
            const {id} = await api("/api/jobs", {method:"POST",body:JSON.stringify({
              gym, slug, action:"test", lang:"python", code:run.code[slug], options:{review:true}
            })});
            run.jobs[slug] = id;
            save();
          }
          const job = await api("/api/jobs/" + encodeURIComponent(run.jobs[slug]));
          if (job.status === "done" && typeof job.ok === "boolean") run.outcomes[slug] = job.ok;
          else if (["cancelled","error"].includes(job.status)) delete run.jobs[slug];
          save();
        }
        if (current()) report();
      } catch (e) {
        if (!current()) return;
        $("[role=alert]").textContent = "Grading paused. " + e.message + " Retry to continue with the same answers.";
        button.disabled = false;
      }
    }
    function report() {
      roundReview.mock(gym, run, form);
      const pending = Object.keys(run.code).length - Object.keys(run.outcomes).length;
      const score = run.score;
      const correct = Object.values(run.outcomes).filter(Boolean).length;
      const rows = (items, marks) => items.map(p => {
        const mark = marks?.[p.slug];
        const label = typeof mark === "boolean" ? (mark ? "Correct" : "Missed") :
          (run.answers[p.slug] || run.code[p.slug]) ? "Pending" : "Blank";
        return `<li>${label} · <a href="${base}/${encodeURIComponent(p.slug)}">${esc(p.title)}</a></li>`;
      }).join("");
      wrap(`<h1>Mock report</h1>
        <p>Questions · ${score ? score.points+" / "+questions.length*form.correct : "Awaiting grading"} · ${questions.length-Object.keys(run.answers).length} blank</p>
        <p>Coding · ${correct} of ${coding.length} passed · ${pending} pending</p>
        ${pending || !score ? `<button class="primary" id="grade">${score ? "Refresh or retry grading" : "Grade frozen answers and submit code"}</button>` : ""}
        <p>Open any activity to practice with hints. Your mock answers are locked.</p>
        <ol>${rows(questions, score?.marks)}${rows(coding, run.outcomes)}</ol>
        <button id="reset">Clear attempt and start over</button>`);
      if ($("#grade")) $("#grade").onclick = grade;
      $("#reset").onclick = () => {
        if (!confirm("Clear this local attempt, including drafts? Jobs already sent will still finish.")) return;
        localStorage.removeItem(key);
        intro();
      };
    }
    if (!run?.answers || !run.code || !run.outcomes || !run.jobs) return intro();
    if (run.section === "break") return pause();
    if (run.section === "finished") return report();
    if (![0,1].includes(run.section) || !Number.isFinite(run.until) ||
        !(run.section ? coding : questions)[run.pos]) return intro();
    if (!clock()) return freeze();
    draw();
    timer = setInterval(tick, 500);
  }
  return {render};
})();
