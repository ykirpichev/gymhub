"use strict";

// A practice clock, not a proctor. Never load a learner's saved solution or reveal hints in the mock.
const courseMock = (() => {
  function storageKey(gym, paper, version) {
    // Keep existing Paper A drafts and deadlines at their original address.
    return `gymhub:mock:${state.me.user.uid}:${gym}:v${version}${paper === "a" ? "" : ":" + paper}`;
  }

  function route(gym, paper) {
    return "#/gym/" + encodeURIComponent(gym) + "/diagnostic/mock" + (paper === "a" ? "" : "-" + paper);
  }

  function load(key) {
    try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
  }

  function picker(gym, form) {
    const options = Object.entries(form.papers).map(([id, version]) => {
      const saved = load(storageKey(gym, id, version));
      let status = "New";
      if (saved?.section === "finished") status = saved.score ? "Report" : "Grade";
      else if (saved?.section === "break") status = "Start coding";
      else if (saved) status = saved.until > Date.now() ? "Resume" : "Time up";
      const label = "Paper " + id.toUpperCase();
      return id === form.paper ? `<strong aria-current="page">${label}</strong>` :
        `<a class="button" href="${route(gym,id)}">${label} · ${status}</a>`;
    });
    return `<nav class="diagnostic-actions" aria-label="Mock papers">${options.join("")}</nav>`;
  }

  async function render(gym, paper = "a") {
    const scope = state.selectionScope;
    const endpoint = "/api/gyms/" + encodeURIComponent(gym) + "/mock?paper=" + encodeURIComponent(paper);
    const form = await api(endpoint);
    const current = () => state.selectionScope === scope && state.me;
    if (!current()) return;
    const {questions, coding, minutes, version} = form;
    const base = "#/gym/" + encodeURIComponent(gym);
    const key = storageKey(gym, paper, version);
    const title = "Paper " + paper.toUpperCase();
    const $ = s => view.querySelector(s);
    const wrap = html => {
      view.innerHTML = `<div class="question-page diagnostic"><a href="${base}">← Course</a>
        <section class="panel q-panel">${html}<div role="alert"></div></section></div>`;
      window.scrollTo(0, 0);
    };
    setCrumbs([["Learn","#/gyms"],["Course",base],[title,null]]);
    let run = load(key), timer, openCount = 0;
    const stop = () => clearInterval(timer);
    state.disposers.push(stop);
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
      draw();
      save();
      if (typeof run.section === "number") timer = setInterval(tick, 500);
    }
    function intro() {
      wrap(`<h1>Timed practice · ${title}</h1>
        ${picker(gym,form)}
        <p>Each paper has its own tasks, timer and saved attempt. The tasks also appear in regular practice.</p>
        <p>Flag tricky tasks and return to them before locking each section. The pace estimate divides the remaining time among unanswered tasks.</p>
        ${gym==="usaaio-round-2" ? "<p>Start with A. B, C and D ask for more steps per question. Paper D includes three Expert questions.</p>" : ""}
        <p>${questions.length} questions · ${minutes[0]} minutes. Each correct answer earns ${form.correct} points, each blank earns ${form.blank}, and a mistake earns zero. Enter exactly three digits for numeric answers.</p>
        <p>Then take a break before ${coding.length} Python tasks · ${minutes[1]} minutes. Your coding score is the number of tasks that pass all tests. Submit frozen solutions for ${form.gpu ? "GPU" : "CPU"} grading after the clock stops. Regular machine limits apply.</p>
        <p>Use one tab. The clock runs even if you leave. Your answers and Python drafts stay in this browser until you clear or replace the attempt. Scratch submissions leave your saved solutions intact.</p>
        <button class="primary" id="begin">Start questions</button>
        <a href="${mockPlan.url(gym)}">My mock study plan</a>`);
      $("#begin").onclick = () => start(0);
    }
    function tick() {
      if (!current()) return stop();
      const seconds = clock();
      if (!seconds) return freeze();
      $("#time").textContent = `${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,"0")} left`;
      const share = Math.floor(seconds/Math.max(1,openCount));
      $("#pace").textContent = openCount ?
        `About ${Math.floor(share/60)} min ${share%60} sec per unanswered task` : "All tasks have entries. Check your work.";
    }
    function freeze() {
      stop();
      run.section = run.section === 0 ? "break" : "finished";
      if (run.section === "finished") run.finished = Date.now();
      save();
      if (run.section === "break") pause();
      else report();
    }
    function pause() {
      wrap(`<h1>${title} · Questions locked</h1>${picker(gym,form)}<p>${Object.keys(run.answers).length} of ${questions.length} answered. Take a break. Scores appear after both sections.</p>
        <button class="primary" id="continue">Start coding · ${minutes[1]} min</button>`);
      $("#continue").onclick = () => start(1);
    }
    function draw() {
      if (!clock()) return freeze();
      const code = run.section === 1;
      const set = code ? coding : questions;
      const item = set[run.pos], values = code ? run.code : run.answers;
      const flags = run.flags ||= {};
      const invalid = p=>p.kind==="answer" && values[p.slug] && !/^[0-9]{3}$/.test(values[p.slug]);
      wrap(`<div class="diagnostic-actions"><b>${title}</b><strong id="time"></strong><span id="remaining"></span></div>
        <p id="pace" class="small muted"></p>
        <details><summary>Other papers · this clock keeps running</summary>${picker(gym,form)}</details>
        <label>${code ? "Coding" : "Questions"} <select style="max-width:100%" id="jump">${set.map((p,i) =>
          `<option value="${i}" ${i===run.pos?"selected":""}>${i+1}. ${esc(p.title)}</option>`).join("")}</select></label>
        <div class="diagnostic-actions">
          <button id="flag"></button><button id="flag-next">Next flagged</button>
          <button id="blank-next">Next unanswered</button>
        </div>
        <details><summary id="mock-summary"></summary>
          <div class="diagnostic-actions" id="mock-map">${set.map((_,i)=>`<button data-index="${i}"${run.pos===i?' aria-current="step"':""}></button>`).join("")}</div>
          <p class="small">✓ Entered · ⚑ Flagged · ! Needs three digits · A number alone means blank.</p>
        </details>
        <div class="markdown">${md(item.statement)}</div>
        <div id="mock-response">${code ? `<textarea class="q-input mono" rows="14" spellcheck="false" aria-label="Python solution">${esc(values[item.slug] ?? item.starter)}</textarea>` :
          questionWidget(item, values[item.slug], {})}</div>
        <div class="diagnostic-actions"><button id="prev" ${!run.pos?"disabled":""}>Previous</button>
          <button id="next" class="primary" ${run.pos===set.length-1?"disabled":""}>Next</button>
          <button id="erase">${code?"Restore starter":"Clear"}</button><button id="finish">Finish section</button></div>`);
      function summary() {
        const needs = set.filter(invalid).length;
        return openCount+" blank · "+set.filter(p=>flags[p.slug]).length+" flagged"+
          (needs?" · "+needs+" invalid (zero points)":"");
      }
      function count() {
        openCount = set.filter(p=>!values[p.slug]).length;
        $("#remaining").textContent = openCount+" unanswered";
        $("#flag").textContent = flags[item.slug] ? "⚑ Remove flag" : "Flag for review";
        $("#flag").setAttribute("aria-pressed",String(!!flags[item.slug]));
        $("#flag-next").disabled = !set.some(p=>p!==item && flags[p.slug]);
        $("#blank-next").disabled = !set.some(p=>p!==item && !values[p.slug]);
        $("#mock-summary").textContent = "Review section · "+summary();
        for (const [i,p] of set.entries()) {
          const symbol = (flags[p.slug]?"⚑ ":"")+(invalid(p)?"! ":values[p.slug]?"✓ ":"");
          $("#jump").options[i].textContent = symbol+(i+1)+". "+p.title;
          const button = $("#mock-map").children[i];
          button.textContent = symbol+(i+1);
          button.setAttribute("aria-label",(i+1)+". "+p.title+(flags[p.slug]?", flagged":"")+
            (invalid(p)?", needs three digits":values[p.slug]?", entered":", blank"));
        }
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
      const move = i => {
        if (!clock()) return freeze();
        run.pos = i; save(); draw();
        $("#jump")?.focus({preventScroll:true});
      };
      function next(match) {
        for (let d=1;d<set.length;d++) {
          const i = (run.pos+d)%set.length;
          if (match(set[i])) return move(i);
        }
      }
      $("#flag").onclick = ()=>{
        if (!clock()) return freeze();
        if (flags[item.slug]) delete flags[item.slug];
        else flags[item.slug] = true;
        count(); save();
      };
      $("#flag-next").onclick = ()=>next(p=>flags[p.slug]);
      $("#blank-next").onclick = ()=>next(p=>!values[p.slug]);
      $("#mock-map").onclick = e=>{
        const button = e.target.closest("button[data-index]");
        if (button) move(Number(button.dataset.index));
      };
      $("#jump").onchange = e => move(Number(e.target.value));
      $("#prev").onclick = () => move(run.pos-1);
      $("#next").onclick = () => move(run.pos+1);
      $("#erase").onclick = () => {
        if (code && !confirm("Replace this draft with the starter?")) return;
        if (!clock()) return freeze();
        delete values[item.slug]; save(); draw();
      };
      $("#finish").onclick = () => {
        if (confirm(summary()+"\nLock this section? You cannot edit it afterward.") && typeof run.section === "number") freeze();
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
        if (run.score) report();
        $("[role=alert]").textContent = "Grading paused. " + e.message + " Retry to continue with the same answers.";
        button.disabled = false;
      }
    }
    function bindReview() {
      const list = $("#mock-items");
      const filter = $("#result-filter");
      let open = null;
      function close() {
        if (!open) return;
        open.host.remove();
        open.button.setAttribute("aria-expanded","false");
        open = null;
      }
      filter.onchange = ()=>{
        close();
        let visible = 0;
        for (const li of list.children) {
          li.hidden = filter.value==="flagged" ? li.dataset.flagged!=="true" :
            filter.value!=="all" && li.dataset.result!==filter.value;
          if (!li.hidden) visible++;
        }
        $("#result-count").textContent = visible+" of "+list.children.length+" tasks";
      };
      filter.onchange();
      for (const button of list.querySelectorAll("[data-retry]")) {
        button.onclick = ()=>{
          const same = open?.button===button;
          close();
          if (same) return;
          const item = questions[Number(button.dataset.retry)];
          const host = document.createElement("div");
          button.parentNode.append(host);
          open = {button,host};
          button.setAttribute("aria-expanded","true");
          host.innerHTML = `<div class="markdown">${md(item.statement)}</div>
            ${questionWidget(item,null,{})}
            <button class="primary" id="retry-check">Check retry</button>
            <div id="retry-feedback" role="status"></div>`;
          const submit = host.querySelector("#retry-check");
          const feedback = host.querySelector("#retry-feedback");
          host.querySelector("input").focus();
          submit.onclick = async ()=>{
            const value = readResponse(item.kind)?.trim();
            if (!value || (item.kind==="answer" && !/^[0-9]{3}$/.test(value))) {
              feedback.textContent = item.kind==="answer"?"Use three digits, including leading zeros.":"Choose an answer first.";
              return;
            }
            const fields = host.querySelectorAll("input");
            for (const field of fields) field.disabled = true;
            submit.disabled = true;
            feedback.textContent = "Checking…";
            let ok = false;
            try {
              const result = await api(endpoint,{method:"POST",body:JSON.stringify({version,answers:{[item.slug]:value}})});
              if (!current() || !host.isConnected) return;
              ok = result.marks[item.slug]===true;
              feedback.innerHTML = ok ?
                `<p><strong>Correct on retry.</strong> Your timed score stays the same.</p>
                  <div class="markdown">${md(result.explanations?.[item.slug] || "")}</div>` :
                "<p>Try again. Open the activity title for hints if you need them.</p>";
              roundReview.record(gym,item,ok,"retry/"+run.started+"/"+item.slug+"/"+Date.now(),"question",feedback);
              if (ok) submit.hidden = true;
            } catch (e) {
              feedback.textContent = "Could not check this retry. "+e.message;
            } finally {
              if (!ok) {
                submit.disabled = false;
                for (const field of fields) field.disabled = false;
              }
            }
          };
        };
      }
    }
    function report() {
      roundReview.mock(gym, run, form);
      const pending = Object.keys(run.code).length - Object.keys(run.outcomes).length;
      const score = run.score;
      const recorded = !score || mockPlan.remember(gym,form,run);
      const correct = Object.values(run.outcomes).filter(Boolean).length;
      const rows = (items, marks) => items.map((p,i) => {
        const mark = marks?.[p.slug];
        const label = typeof mark === "boolean" ? (mark ? "Correct" : "Missed") :
          (run.answers[p.slug] || run.code[p.slug]) ? "Pending" : "Blank";
        const flagged = !!run.flags?.[p.slug];
        const code = p.kind==="code";
        const why = score?.explanations?.[p.slug];
        const answer = run.answers[p.slug];
        const original = code ? run.code[p.slug] : p.choices?.find(c=>c.id===answer)?.text || answer;
        return `<li value="${i+1+(code?questions.length:0)}" data-result="${label}" data-flagged="${flagged}">
          ${flagged?"⚑ ":""}${label} · <a href="${base}/${encodeURIComponent(p.slug)}">${esc(p.title)}</a>
          ${score && !code && !mark?`<button data-retry="${i}" aria-expanded="false">Retry</button>`:""}
          ${score && original ? `<details><summary>${code?"Your frozen code":"Your timed answer"}</summary>
            <pre style="white-space:pre-wrap;overflow-wrap:anywhere">${esc(original)}</pre>
            ${why?`<div class="markdown">${md(why)}</div>`:""}</details>`:""}
          </li>`;
      }).join("");
      wrap(`<h1>Mock report · ${title}</h1>${picker(gym,form)}
        <p>Questions · ${score ? score.points+" / "+questions.length*form.correct : "Awaiting grading"} · ${questions.length-Object.keys(run.answers).length} blank</p>
        <p>Coding · ${correct} of ${coding.length} passed · ${pending} pending</p>
        ${pending || !score ? `<button class="primary" id="grade">${score ? "Refresh or retry grading" : "Grade frozen answers and submit code"}</button>` : ""}
        ${score ? `<p><a class="button primary" href="${mockPlan.url(gym)}">Study from these results →</a></p>` : ""}
        ${recorded ? "" : "<p>Could not save this result to your study plan. Check browser storage.</p>"}
        <p>Open any activity to practice with hints. Your mock answers are locked.</p>
        ${score?`<p>Retry a question here without hints. A correct retry updates your study plan and leaves the timed score intact. For Python, open the activity title to run a new solution.</p>
          <label>Show <select id="result-filter"><option value="all">All tasks</option>
          <option value="Missed">Missed</option><option value="Blank">Blank</option><option value="flagged">Flagged</option>
          <option value="Pending">Pending</option><option value="Correct">Correct</option></select></label>
          <span id="result-count" role="status"></span>`:""}
        <ol id="mock-items">${rows(questions, score?.marks)}${rows(coding, run.outcomes)}</ol>
        <button id="reset">Clear attempt and start over</button>`);
      if (score) bindReview();
      if ($("#grade")) $("#grade").onclick = grade;
      $("#reset").onclick = () => {
        if (!confirm("Clear this attempt and its drafts? The study plan keeps up to 12 graded summaries. Jobs already sent will still finish.")) return;
        try { localStorage.removeItem(key); } catch { $("[role=alert]").textContent = "Unable to clear saved data."; return; }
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
  return {render, route, saved:(gym,paper,version)=>load(storageKey(gym,paper,version))};
})();
