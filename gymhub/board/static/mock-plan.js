"use strict";

// Keep only task outcomes here. Drafts and submissions belong to the timed mock.
const mockPlan = (() => {
  const key = gym => roundReview.key(gym) + ":mock-plan";
  const url = gym => "#/gym/" + encodeURIComponent(gym) + "/diagnostic/plan";
  function read(gym) {
    try {
      const saved = JSON.parse(localStorage.getItem(key(gym)));
      if (Array.isArray(saved?.history)) {
        saved.history = saved.history.filter(x=>x && typeof x.paper==="string" &&
          Number.isFinite(x.started) && Number.isFinite(x.at) && x.results && typeof x.results==="object").slice(0,12);
        if (!/^[a-f0-9]{32}$/.test(saved.sync?.epoch)) delete saved.sync;
        return saved;
      }
    } catch {}
    return {history:[], cleared:0};
  }
  function snapshot(paper, spec, run) {
    if (!run?.score?.marks || run.section !== "finished" || !Number.isFinite(run.started)) return null;
    const results = {};
    for (const slug of spec.questions) {
      const mark = run.score.marks[slug];
      results[slug] = typeof mark === "boolean" ? (mark ? "pass" : "miss") : "blank";
    }
    for (const slug of spec.coding) {
      const mark = run.outcomes?.[slug];
      results[slug] = typeof mark === "boolean" ? (mark ? "pass" : "miss") : run.code?.[slug] ? "pending" : "blank";
    }
    return {paper,version:spec.version,started:run.started,at:run.finished || run.started,results,
      points:run.score.points,passed:spec.coding.filter(slug=>results[slug]==="pass").length};
  }
  function merge(data, entry) {
    if (!entry || entry.at <= data.cleared) return;
    const previous = data.history.find(x=>x.paper===entry.paper && x.version===entry.version && x.started===entry.started);
    if (previous) {
      for (const [slug,mark] of Object.entries(previous.results)) {
        if (entry.results[slug]==="pending" && typeof mark==="string" && ["pass","miss"].includes(mark)) {
          entry.results[slug] = mark;
          if (mark==="pass") entry.passed++;
        }
      }
    }
    data.history = [entry,...data.history.filter(x => x.paper !== entry.paper || x.started !== entry.started)]
      .sort((a,b)=>b.at-a.at).slice(0,12);
  }
  function remember(gym, form, run) {
    const data = read(gym);
    const ids = items => items.map(p=>p.slug);
    merge(data,snapshot(form.paper,{version:form.version,questions:ids(form.questions),coding:ids(form.coding)},run));
    try { localStorage.setItem(key(gym), JSON.stringify(data)); return true; }
    catch { return false; }
  }

  // A newer attempt on the same task supersedes old evidence. A clean retry
  // retires that task, while an assisted pass still needs independent practice.
  function curriculum(course, form, exams, rows) {
    const bySlug = new Map(course.problems.map(p=>[p.slug,p]));
    const reserved = new Set(Object.values(form.papers).flatMap(p=>p.questions.concat(p.coding)));
    const independent = new Map();
    for (const row of rows) {
      if (row.source !== "mock" && (!row.assisted || !row.ok)) independent.set(row.slug,row);
    }
    const evidence = new Map();
    exams.slice(0,3).forEach((exam,i)=>{
      for (const [slug,result] of Object.entries(exam.results)) {
        const p = bySlug.get(slug);
        if (!p || result === "pending" || evidence.has(slug)) continue;
        const retry = independent.get(slug);
        const fixed = result !== "pass" && retry?.at > exam.at && retry.ok;
        evidence.set(slug,{p,result,fixed,weight:3-i,paper:exam.paper,at:exam.at});
      }
    });
    function fresh(p) {
      const status = exerciseState(course.progress,course.tests_changed,p);
      const retry = independent.get(p.slug);
      return !reserved.has(p.slug) && (!retry || !retry.ok) && (!status.solved || status.changed || retry?.ok === false);
    }
    return form.topics.map(topic=>{
      const lesson = bySlug.get(topic.lesson);
      if (!lesson) return null;
      const group = [...evidence.values()].filter(e=>e.p.track === lesson.track);
      if (!group.length) return null;
      const misses = group.filter(e=>!e.fixed && e.result === "miss");
      const blanks = group.filter(e=>!e.fixed && e.result === "blank");
      const fixed = group.filter(e=>e.fixed).length;
      const right = group.filter(e=>e.result === "pass").length;
      const total = group.reduce((s,e)=>s+e.weight,0);
      const rank = list => list.reduce((s,e)=>s+e.weight*(e.p.kind==="code"?1.25:1),0)/total;
      const priority = misses.length ? 3+rank(misses) : blanks.length ? 1+rank(blanks) : fixed ? 0.5 : 0;
      const pool = course.problems.filter(p=>p.track===lesson.track && fresh(p));
      const candidates = [];
      function add(p,reason,phase=0,result=null) {
        if (p && !candidates.some(c=>c.p.slug===p.slug)) candidates.push({p,reason,phase,result});
      }
      const reason = e => "Paper "+e.paper.toUpperCase()+" · "+(e.result==="miss" ? "Retry without help" : "Try the skipped task");
      const weak = misses.length + blanks.length > 0;
      if (misses.length && fresh(lesson) && !fixed) add(lesson,"Review the idea");
      if (misses.length) add(misses[0].p,reason(misses[0]),0,"miss");
      if (!misses.length && blanks.length) add(blanks[0].p,reason(blanks[0]),1,"blank");
      if (weak && !fixed && !right) {
        const drill = bySlug.get(topic.drill);
        add(drill && fresh(drill) ? drill : pool.find(p=>p.difficulty==="easy" && p.kind!=="lesson"),"Build fluency",misses.length?0:1);
      }
      const transfer = pool.find(p=>p.slug.startsWith("transfer_"));
      const challenge = pool.find(p=>p.difficulty==="hard" && p.kind!=="lesson");
      const next = pool.find(p=>p.difficulty==="medium" && p.kind!=="lesson");
      if (!weak) add(transfer || challenge || next,"Apply it in a new setting",2);
      for (const item of misses) add(item.p,reason(item),0,"miss");
      for (const item of blanks) add(item.p,reason(item),1,"blank");
      if (weak) add(next || challenge,"Check your understanding",2);
      return {topic,candidates,priority,misses:misses.length,blanks:blanks.length,fixed,right};
    }).filter(Boolean).sort((a,b)=>b.priority-a.priority || b.misses-a.misses);
  }

  // Practice suggestions only. A repeat replaces earlier evidence on the same
  // task. The charts keep the original scores, even when a gap has been closed.
  function recommendation(gym, form, exams, groups, drafts, link) {
    const names = Object.keys(form.papers);
    const paperLink = (id,verb)=>`<a class="button" href="${courseMock.route(gym,id)}">${verb} Paper ${id.toUpperCase()} →</a>`;
    const panel = (kind,title,why,action)=>`<section class="panel" id="mock-next" data-step="${kind}">
      <h2>${esc(title)}</h2><p>${esc(why)}</p>${action}
      <details><summary>Why this step?</summary>
        <p>We check for unfinished papers and pending grades, then look at the last three graded mocks and your independent retries.
        A coding mistake, two mistakes in one topic or three overall suggest focused practice.
        Four or more skipped tasks suggest a pacing drill. Smaller gaps get a quick warm-up.</p>
        <p>Paper difficulty varies. These practice suggestions do not predict qualification.</p>
      </details></section>`;
    const active = names.filter(id=>[0,1].includes(drafts[id]?.section))
      .sort((a,b)=>drafts[a].until-drafts[b].until)[0] || names.find(id=>drafts[id]?.section==="break");
    if (active) {
      const paused = drafts[active].section==="break";
      return panel("resume","Continue your paper",paused?
        "Your questions are locked. The coding timer starts when you choose Start coding.":
        "This browser has an unfinished timed section. Its clock keeps running while you are away.",paperLink(active,"Open"));
    }
    const locked = names.find(id=>drafts[id]?.section==="finished" && !drafts[id].score);
    if (locked) return panel("grade","Grade your finished paper",
      "Both sections are locked. Grade your answers to include this attempt in your plan.",paperLink(locked,"Grade"));
    if (!exams.length) return "";
    const pending = exams.slice(0,3).find((x,i)=>Object.values(x.results).includes("pending") &&
      exams.findIndex(y=>y.paper===x.paper)===i);
    if (pending) {
      const local = drafts[pending.paper]?.started===pending.started;
      return panel("pending","Check the coding results",
        "Paper "+pending.paper.toUpperCase()+" still has code awaiting a grade. Refresh grading on the original device if its report is available. You can practice the graded tasks below now.",
        local ? paperLink(pending.paper,"Open") : "");
    }
    const nMiss = groups.reduce((n,g)=>n+g.misses,0);
    const nSkip = groups.reduce((n,g)=>n+g.blanks,0);
    const code = groups.find(g=>g.misses && g.candidates.some(s=>s.result==="miss" && s.p.kind==="code"));
    const focus = groups.find(g=>g.misses>=2) || code || groups.find(g=>g.misses);
    const skipped = groups.filter(g=>g.blanks).sort((a,b)=>b.blanks-a.blanks)[0];
    const remaining = nMiss+" missed · "+nSkip+" skipped";
    if (focus && (code || focus.misses>=2 || nMiss>=3)) {
      const retry = focus.candidates.find(s=>s.result==="miss" && s.p.kind==="code") || focus.candidates.find(s=>s.result==="miss");
      return panel("review","Review "+focus.topic.title+" first",
        remaining+" across recent tasks. Try this "+(retry.p.kind==="code"?"program":"question")+" without help, then reopen the plan.",
        link(retry.p));
    }
    if (skipped && nSkip>=4) {
      const step = skipped.candidates.find(s=>s.result==="blank");
      return panel("pace","Practice pacing in "+skipped.topic.title,
        remaining+" across recent tasks. Set a "+(step.p.minutes || 5)+"-minute timer for this skipped task. If you get stuck, note the first step you could explain.",
        link(step.p));
    }
    const unused = names.find(id=>!drafts[id] && !exams.some(x=>x.paper===id));
    const next = unused || [...new Set(exams.map(x=>x.paper))].at(-1);
    if (focus || skipped) {
      const first = (focus || skipped).candidates.find(s=>s.result==="miss" || s.result==="blank");
      return panel("warmup","One quick warm-up",
        remaining+" across recent tasks. Try this one independently, then check your progress with Paper "+next.toUpperCase()+".",
        link(first.p));
    }
    return panel(unused?"fresh":"repeat",unused?"Try a fresh paper":"Revisit an earlier paper",
      unused?"You have no unresolved mistakes or skips in the latest practice set. Try another timed paper to test the same skills on new tasks.":
        "Use the least recently attempted paper in your history. If its report opens, review it and choose Clear attempt and start over. Familiar tasks may feel easier on a retake.",
      paperLink(next,unused?"Try":"Open"));
  }

  function session(groups, minutes) {
    const steps = [];
    let left = minutes;
    // Visit every weak topic before filling spare time with skipped work and challenges.
    for (const phase of [0,1,2]) {
      for (const group of groups) {
        for (const step of group.candidates) {
          if (step.phase !== phase) continue;
          const cost = step.p.minutes || 5;
          if (cost>left) continue;
          steps.push({...step,cost,topic:group.topic.title});
          left -= cost;
          if (steps.length===6) return steps;
        }
      }
    }
    return steps;
  }

  // Sync only on plan visits in a browser that opted in. Send a strict subset
  // of local state. The server recomputes the score from these marks.
  function submission(uid, data, form, rows) {
    const history = data.history.filter(x=>Object.hasOwn(form.papers,x.paper) &&
      form.papers[x.paper].version===x.version).map(({paper,version,started,at,results})=>{
        const spec = form.papers[paper];
        return {paper,version,started,at,results:Object.fromEntries(
          spec.questions.concat(spec.coding).map(s=>[s,results[s]]))};
      });
    const practice = {};
    const seen = new Set(history.flatMap(x=>Object.keys(x.results)));
    for (const r of rows) {
      if (seen.has(r.slug) && r.source!=="mock" && !(r.assisted && r.ok) &&
          history.some(x=>x.at<r.at && Object.hasOwn(x.results,r.slug))) {
        practice[r.slug] = {at:r.at,ok:r.ok};
      }
    }
    return {uid,epoch:data.sync?.epoch || null,history,practice};
  }

  function syncPanel(data, message) {
    const enabled = !!data.sync;
    return `<section class="panel">
      <h2>Continue on another device</h2>
      <p id="sync-message" role="status">${esc(message || (enabled?"Sync is on.":"Sync is off in this browser."))}</p>
      <p class="small">Turn on sync here and on your other device using the same account.
        Each visit to this plan merges up to 12 graded summaries and related retry outcomes for this round.
        Answers, code, timers and drafts stay on the original device.</p>
      <button id="sync-plan">${enabled?"Sync now":"Turn on sync"}</button>
      ${enabled?'<button id="pause-sync">Turn off here</button>':""}
      <details><summary>Manage saved results</summary>
        <p>Turning off sync keeps saved copies. Deleting the account copy stops automatic sync on other devices.
          Each browser keeps its local results until you clear them. Turning sync back on uploads those results again.</p>
        <button id="erase-sync">Delete account copy</button>
      </details>
    </section>`;
  }

  function evidence(data,rows,form) {
    for (const [slug,record] of Object.entries(data.sync?.practice || {})) {
      rows.push({slug,...record,source:"sync"});
    }
    const exams = data.history.filter(x=>Object.hasOwn(form.papers,x.paper) && form.papers[x.paper].version===x.version);
    return {exams,practice:rows.sort((a,b)=>a.at-b.at)};
  }

  function quizTopic(gym,course,form) {
    const {exams,practice} = evidence(read(gym),roundReview.read(gym),form);
    return curriculum(course,form,exams,practice).find(g=>g.misses || g.blanks)?.topic;
  }

  async function render(gym, course, form, action="visit") {
    const base = "#/gym/"+encodeURIComponent(gym);
    const data = read(gym);
    const drafts = {};
    // Import a graded Paper A saved before the plan was introduced, too.
    for (const [paper,spec] of Object.entries(form.papers)) {
      drafts[paper] = courseMock.saved(gym,paper,spec.version);
      merge(data,snapshot(paper,spec,drafts[paper]));
    }
    const uid = state.me.user.uid, scope = state.selectionScope;
    const current = ()=>state.selectionScope===scope && state.me?.user?.uid===uid;
    const path = "/api/gyms/"+encodeURIComponent(gym)+"/mock-plan";
    const storage = key(gym);
    const save = ()=>localStorage.setItem(storage,JSON.stringify(data));
    const rows = roundReview.read(gym);
    let message = "";
    if (action==="off") {
      delete data.sync;
      try { save(); } catch { message="Could not save the setting. Check browser storage."; }
    } else if (action==="erase" || action==="enable" || (action==="visit" && data.sync)) {
      view.innerHTML = '<p role="status">Updating your study plan…</p>';
      const controller = new AbortController();
      const timeout = setTimeout(()=>controller.abort(),10000);
      try {
        const before = localStorage.getItem(storage);
        const erase = action==="erase";
        const payload = erase ? {uid} : submission(uid,data,form,rows);
        const result = await api(path,{method:erase?"DELETE":"POST",body:JSON.stringify(payload),signal:controller.signal});
        if (!current()) return;
        // A different tab may have turned off sync, cleared history or graded
        // a paper during the request. Never overwrite its newer local state.
        if (localStorage.getItem(storage)!==before) {
          return render(gym,course,form,erase?"off":"local");
        }
        if (erase) {
          delete data.sync;
          message="Account copy deleted. Sync is off. Local results are still here.";
        } else {
          data.history = result.history;
          data.sync = {epoch:result.epoch,practice:result.practice};
          message="Synced with your account. Open the plan again after practice.";
        }
        save();
      } catch (e) {
        if (!current()) return;
        if (e.status===409) {
          const latest = read(gym);
          if (latest.sync?.epoch!==data.sync?.epoch) return render(gym,course,form,"local");
          delete latest.sync;
          Object.assign(data,latest);
          delete data.sync;
          try { save(); } catch {}
          message="Sync ended on another device. Your local results are still here.";
        } else {
          message=action==="erase" ? "Could not confirm deletion. Please try again." :
            "Could not finish syncing. Showing available results. Check your connection and browser storage, then retry.";
        }
      } finally { clearTimeout(timeout); }
    }
    function bindSync() {
      const jump = view.querySelector("#sync-jump");
      if (jump) jump.onclick = event=>{
        event.preventDefault();
        view.querySelector("#sync-message").scrollIntoView({block:"center"});
      };
      view.querySelector("#sync-plan").onclick = ()=>render(gym,course,form,"enable");
      const stop = view.querySelector("#pause-sync");
      if (stop) stop.onclick = ()=>render(gym,course,form,"off");
      view.querySelector("#erase-sync").onclick = ()=>{
        if (confirm("Delete this round’s synced history from your account? Local copies stay on each device.")) {
          render(gym,course,form,"erase");
        }
      };
    }
    const {exams,practice} = evidence(data,rows,form);
    const pending = exam=>Object.values(exam.results).filter(x=>x==="pending").length;
    const link = p => `<a href="${base}/${encodeURIComponent(p.slug)}">${esc(p.title)}</a>`;
    const heading = `<a href="${base}">← Course</a><h1>My mock study plan</h1>
      <p><a href="${base}/diagnostic/quiz">Try a 10-minute quiz →</a></p>`;
    setCrumbs([["Learn","#/gyms"],[course.gym.title,base],["Mock study plan",null]]);
    if (!exams.length) {
      view.innerHTML = `<div class="question-page diagnostic">${heading}${recommendation(gym,form,exams,[],drafts,link)}<section class="panel">
        <h2>Start with a graded mock</h2>
        <p>Finish both sections and grade your work. Your results will shape what to study next in this browser.</p>
        ${Object.keys(form.papers).map(id=>`<a class="button" href="${courseMock.route(gym,id)}">Paper ${id.toUpperCase()}${drafts[id]?" · Open":""}</a>`).join(" ")}
        </section>${syncPanel(data,message)}</div>`;
      bindSync();
      return;
    }
    const groups = curriculum(course,form,exams,practice);
    const recent = exams.slice(0,3);
    const cards = groups.map(g=>`<section class="panel">
        <h2>${esc(g.topic.title)}</h2>
        <p>${g.right} correct · ${g.misses} missed · ${g.blanks} blank · ${g.fixed} corrected</p>
        ${g.candidates.length ? `<p>${esc(g.candidates[0].reason)} · ${link(g.candidates[0].p)}</p>` : "<p>Ready for another mock.</p>"}
      </section>`).join("");
    view.innerHTML = `<div class="question-page diagnostic">${heading}
      ${recommendation(gym,form,exams,groups,drafts,link)}
      <section class="panel">
        <h2>Your next session</h2>
        ${message ? `<p class="small"><a href="#sync-message" id="sync-jump">${esc(message)}</a></p>` : ""}
        <p>Based on ${recent.map(x=>"Paper "+x.paper.toUpperCase()).join(", ")} and your later practice. Newest first.</p>
        ${recent.some(pending)?'<p role="status">Pending code is excluded. Reopen its paper on the original device and refresh grading to include it.</p>':""}
        <label>Time available <select id="plan-minutes">${[15,30,45,60].map(m=>`<option value="${m}">${m} minutes</option>`).join("")}</select></label>
        <div id="plan-steps" aria-live="polite"></div>
        <p class="muted small">Come back after practice. Solve missed tasks without hints or the tutor to move on. Unfinished work stays in your plan.</p>
        <details><summary>How the plan changes</summary>
          <p>We use the last three graded mocks here. Recent mistakes and coding errors get extra weight. Mistakes come before blanks. A new result for the same task replaces the older one. Clean retries count as corrections. After you close a gap, try a new challenge.</p>
          <p>Practice history uses this account’s last 500 graded activities here, plus synced retries when enabled. Completed lessons and skills from your course progress help us choose fresh material.</p>
        </details>
      </section>
      <section class="panel mock-progress" aria-label="Mock progress"></section>
      <section class="panel"><h2>Mock history</h2>
        <ol>${exams.map(x=>{
          const report = drafts[x.paper]?.started === x.started;
          const label = "Paper "+x.paper.toUpperCase();
          const paper = report?`<a href="${courseMock.route(gym,x.paper)}">${label}</a>`:label;
          const spec = form.papers[x.paper];
          return `<li>${paper} · ${esc(new Date(x.at).toLocaleDateString())} · ${Number(x.points)} / ${spec.max} points · ${Number(x.passed)} / ${spec.coding.length} coding tasks passed${pending(x)?" · "+pending(x)+" pending":""}</li>`;
        }).join("")}</ol>
        <p><a href="${courseMock.route(gym,"a")}">Browse all timed papers →</a></p>
        <details><summary>Data in this browser</summary>
          <p>Up to 12 summaries are saved separately from drafts. Clearing this history leaves individual paper reports, course progress and mistake reviews intact.</p>
          <button id="clear-plan">Clear mock history</button><p role="alert"></p>
        </details>
      </section>
      ${syncPanel(data,message)}
      <h2>Topic priorities</h2>${cards}</div>`;
    bindSync();
    mockProgress.mount(view.querySelector(".mock-progress"),course,form,exams);
    const select = view.querySelector("#plan-minutes");
    select.value = String([15,30,45,60].includes(data.minutes)?data.minutes:30);
    function refresh() {
      const steps = session(groups,Number(select.value));
      view.querySelector("#plan-steps").innerHTML = steps.length ?
        `<p><strong>${steps.reduce((s,t)=>s+t.cost,0)} minutes</strong></p><ol>${steps.map(s=>`<li>${link(s.p)} · ${s.cost} min<br>
           <span class="muted small">${esc(s.topic)} · ${esc(s.reason)}</span></li>`).join("")}</ol>` :
        "<p>No remaining activity fits this session. Try a longer session or another paper.</p>";
    }
    select.onchange = ()=>{
      refresh();
      try { localStorage.setItem(key(gym),JSON.stringify({...read(gym),minutes:Number(select.value)})); } catch {}
    };
    refresh();
    view.querySelector("#clear-plan").onclick = ()=>{
      if (!confirm("Clear this round’s local mock history and turn off sync here? The account copy stays available.")) return;
      try {
        localStorage.setItem(key(gym),JSON.stringify({history:[],cleared:Date.now()}));
        render(gym,course,form);
      } catch { view.querySelector("[role=alert]").textContent = "Could not clear history."; }
    };
  }
  return {remember, render, url, curriculum, session, quizTopic};
})();
