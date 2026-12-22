"use strict";

// Placement is separate from exercise attempts. Only the latest outcomes persist here.
const courseDiagnostic = (() => {
  const root = gym => "#/gym/" + encodeURIComponent(gym);
  const storageKey = (gym, version) => `gymhub:diagnostic:${state.me.user.uid}:${gym}:v${version}`;
  function saved(gym, version, count) {
    try {
      const data = JSON.parse(localStorage.getItem(storageKey(gym, version)));
      if (Array.isArray(data) && data.length === count && data.every(v => v === null || typeof v === "boolean")
          && data.some(v => v !== null)) return data;
    } catch {}
    return null;
  }

  function entry(gym, {version, count, mock, labs, sharing}) {
    const report = saved(gym, version, count);
    const url = root(gym) + "/diagnostic/";
    return `<div class="diagnostic-entry">
      <a class="button" href="${url}${report ? "results" : "start"}">${report ? "My diagnostic results" : "Find my starting point"} →</a>
      ${report ? `<a href="${url}start">Retake</a>` : `<span class="muted small">${count} questions · Untimed · Optional</span>`}
      ${mock ? `<a class="button" href="${url}mock">Timed mock papers →</a>` : ""}
      ${labs ? `<a href="${url}labs">Interactive experiments</a>` : ""}
      <details class="diagnostic-more"><summary>More practice tools</summary>
        ${mock ? `<a href="${url}plan">My mock study plan</a> <a href="${url}quiz">10-minute quiz</a>` : ""}
        <a href="${url}readiness">Readiness &amp; daily drill</a>
        ${sharing ? `<a href="${url}share">Share progress</a>` : ""}
      </details>
    </div>`;
  }

  function recommendations(topics, marks, course) {
    const activities = new Map(course.problems.map(p => [p.slug, p]));
    return topics.map(topic => {
      const outcomes = topic.questions.map(q => marks.get(q.id));
      const right = outcomes.filter(v => v === true).length;
      const missed = outcomes.filter(v => v === false).length;
      const skipped = outcomes.length - right - missed;
      const {lesson, drill, challenge} = topic;
      const review = topic.questions.filter(q => marks.get(q.id) === false).map(q => q.review || lesson);
      const path = missed || !right ? [...review, lesson, drill, challenge] : skipped ? [drill, lesson, challenge] : [challenge];
      const choices = [...new Set([...path, lesson, drill, challenge])].map(id => activities.get(id)).filter(Boolean);
      const checked = p => exerciseState(course.progress, course.tests_changed, p).solved;
      const next = choices.find(p => !checked(p)) || choices[0];
      const reason = missed ? "Review the missed idea" : !right ? "Not assessed" :
        skipped ? "Try another example" : "Try a harder problem";
      return {topic, right, missed, skipped, next, reason, choices, checked};
    }).sort((a, b) => b.missed - a.missed || b.skipped - a.skipped);
  }

  async function render(gym, mode) {
    if (mode === "mock" || /^mock-[a-z]$/.test(mode)) return courseMock.render(gym, mode.split("-")[1]);
    const scope = state.selectionScope;
    const endpoint = "/api/gyms/" + encodeURIComponent(gym);
    const [course, form] = await Promise.all([api(endpoint + "?view=course"), api(endpoint + "/diagnostic")]);
    if (scope !== state.selectionScope) return;
    const {version, topics} = form;
    if (course.diagnostic?.sharing && (mode === "share" || mode.startsWith("view-"))) return roundFamily.render(gym, course, form, mode);
    if (course.diagnostic?.labs && mode === "labs") return roundLabs.render(gym);
    if (mode === "plan" && course.diagnostic?.mock) return mockPlan.render(gym,course,form);
    if (mode === "quiz" && course.diagnostic?.mock) return mockQuiz.render(gym,course,form);
    if (mode === "readiness") return readiness.render(gym, course, form);
    const weekly = mode === "weekly";
    const base = root(gym), url = base + "/diagnostic/";
    const all = topics.flatMap(t => t.questions.map(q => ({...q, topic:t.title})));
    const retry = !weekly && mode !== "start" && mode !== "results";
    const questions = weekly ? topics.map(t => ({...t.questions.at(-1), topic:t.title})) :
      retry ? all.filter(q => mode === `v${version}-${q.id}`) : all;
    const answers = new Map();
    const $ = selector => view.querySelector(selector);
    const key = storageKey(gym, version);
    setCrumbs([["Learn", "#/gyms"], [course.gym.title, base], ["Diagnostic", null]]);
    const back = `<a href="${base}">← ${esc(course.gym.title)}</a>`;
    function show(html) {
      view.innerHTML = `<div class="question-page diagnostic">${back}${html}</div>`;
      window.scrollTo(0, 0);
      $("h1").focus({preventScroll:true});
    }
    if (!questions.length) {
      show('<h1 tabindex="-1">This review has changed</h1><p>Return to the course to take the latest diagnostic.</p>');
      return;
    }

    function report(outcomes, results, notice = "") {
      const marks = new Map(all.map((q,i) => [q.id, outcomes[i]]));
      const rows = recommendations(topics, marks, course);
      const prefsKey = key + ":session";
      let prefs = {minutes:20, choices:{}};
      try {
        const raw = JSON.parse(localStorage.getItem(prefsKey));
        if ([10,20,30].includes(raw?.minutes) && raw.choices && typeof raw.choices === "object") prefs = raw;
      } catch {}
      const right = outcomes.filter(v => v === true).length;
      const skipped = outcomes.filter(v => v === null).length;
      const missed = outcomes.length - right - skipped;
      const link = p => `<a href="${base}/${encodeURIComponent(p.slug)}">${esc(p.title)} →</a>`;
      show(`<section class="panel">
        <h1 tabindex="-1">Your starting point</h1>
        <p class="diagnostic-score">${right} correct · ${missed} missed · ${skipped} skipped</p>
        <p>This short check suggests where to practice. Skips stay unassessed. Your course progress is unchanged.</p>
        <div class="diagnostic-actions"><label>Practice for
          <select id="diag-budget">${[10,20,30].map(n => `<option value="${n}" ${n === prefs.minutes ? "selected" : ""}>${n} minutes</option>`).join("")}</select>
        </label></div>
        <details><summary>Customize my session</summary>
          <p class="small muted">Pick an activity or skip a topic. Your picks go first. Automatic choices adapt as you finish activities.</p>
          ${rows.map(({topic, choices, checked}, i) => `<p><label>${esc(topic.title)}<br>
            <select style="max-width:100%" data-topic="${i}">
              <option value="">Automatic</option><option value="skip">Skip topic</option>
              ${choices.map(p => `<option value="${esc(p.slug)}">${checked(p) ? "✓ " : ""}${esc(p.title)} · ${p.minutes} min</option>`).join("")}
            </select></label></p>`).join("")}
          <button id="diag-auto" class="small-button">Use automatic choices</button>
        </details>
        <div id="diag-session" aria-live="polite"></div>
        <p class="muted small">Missed topics come first. Choose any other activity below to change focus.</p>
        <div class="diagnostic-actions"><a href="${url}start">Retake diagnostic</a>${mistakeBook.link()}
          <button class="ghost small-button" id="diag-clear">Clear saved result</button></div>
        <p class="muted small" id="diag-status" role="status">${esc(notice || "This browser keeps your latest checkmarks for this account. Notebook reviews are separate.")}</p>
      </section>
      ${rows.map(({topic, right, missed, skipped, reason, next}) => `<section class="panel diagnostic-topic">
        <h2>${esc(topic.title)}</h2>
        <div class="muted small">${right} correct · ${missed} missed · ${skipped} skipped</div>
        <p>${esc(reason)}${next ? " · " + link(next) : ""}</p>
        ${topic.questions.map(q => {
          const mark = marks.get(q.id);
          const status = mark === null ? "Skipped" : mark ? "Correct" : "Missed";
          const heading = `<span class="badge ${mark === null ? "" : mark ? "good" : "bad"}">${status}</span> ${esc(q.title)}`;
          const result = results?.[q.id];
          if (!result) return `<p>${heading} · <a href="${url}v${version}-${q.id}">Try question</a></p>`;
          return `<details><summary>${heading}</summary>${feedback(q, result)}</details>`;
        }).join("")}
      </section>`).join("")}`);
      function session() {
        let left = Number($("#diag-budget").value);
        const tasks = [], deferred = [];
        const prioritized = rows.map(row => ({...row, pick:prefs.choices[row.topic.lesson]}))
          .sort((a,b) => Number(Boolean(b.pick)) - Number(Boolean(a.pick)));
        for (const {topic, next, choices, checked, pick} of prioritized) {
          if (pick === "skip") continue;
          const activity = choices.find(p => p.slug === pick) || next;
          if (!activity?.minutes) continue;
          if (activity.minutes > left) {
            if (pick) deferred.push(topic.title);
            continue;
          }
          tasks.push(`<li>${link(activity)} <span class="muted small">${activity.minutes} min${checked(activity) ? " · revisit" : ""}</span></li>`);
          left -= activity.minutes;
        }
        $("#diag-session").innerHTML = (tasks.length ?
          `<strong>Suggested session · ${prefs.minutes-left} min</strong><ol>${tasks.join("")}</ol>` :
          "<p>Choose a topic or try a longer session.</p>") +
          (deferred.length ? `<p>Outside the time budget · ${esc(deferred.join(", "))}</p>` : "");
      }
      function customize() {
        prefs.minutes = Number($("#diag-budget").value);
        try { localStorage.setItem(prefsKey, JSON.stringify(prefs)); }
        catch { $("#diag-status").textContent = "Session changes apply only on this page."; }
        session();
      }
      const controls = view.querySelectorAll("[data-topic]");
      for (const select of controls) {
        const id = rows[Number(select.dataset.topic)].topic.lesson;
        select.value = prefs.choices[id] || "";
        select.onchange = () => { prefs.choices[id] = select.value; customize(); };
      }
      $("#diag-auto").onclick = () => {
        prefs.choices = {};
        controls.forEach(el => el.value = "");
        customize();
      };
      $("#diag-budget").onchange = customize;
      session();
      $("#diag-clear").onclick = () => {
        try {
          localStorage.removeItem(key);
          localStorage.removeItem(prefsKey);
          $("#diag-status").textContent = "Saved result cleared. This page will stay open until you leave.";
          $("#diag-clear").hidden = true;
        } catch { $("#diag-status").textContent = "Browser storage is unavailable."; }
      };
    }

    function feedback(q, result) {
      const label = v => q.choices.find(c => c.id === v)?.text || v;
      return `<p>${esc(q.statement)}</p>
        ${result.ok ? "" : `<p>Your answer · <code>${esc(label(answers.get(q.id)))}</code></p>`}
        <p>Correct answer · <code>${esc(label(result.answer))}</code></p><p>${esc(result.why)}</p>`;
    }

    if (mode === "results") {
      const previous = saved(gym, version, all.length);
      if (previous) report(previous);
      else show(`<h1 tabindex="-1">No saved result here</h1><a href="${url}start">Take the diagnostic</a>`);
      return;
    }

    function question(index, editing = false) {
      const q = questions[index];
      const last = answers.get(q.id);
      const final = editing || index === questions.length - 1;
      show(`<section class="panel q-panel">
        <div class="muted small">${retry ? "Review" : `Question ${index+1} of ${questions.length}`} · ${esc(q.topic)}</div>
        <div class="bar"><span style="width:${100*(index+1)/questions.length}%"></span></div>
        <h1 tabindex="-1">${esc(q.title)}</h1>
        ${index === 0 && !retry ? '<p class="muted small">Try without hints. You can skip and return before finishing. Answers stay on this page until you finish or leave. Misses go to your local mistake notebook.</p>' : ""}
        <form id="diag-form">
          <p id="diag-prompt">${esc(q.statement)}</p>
          ${q.kind === "choice" ? `<div class="q-choices" role="radiogroup" aria-labelledby="diag-prompt">
            ${q.choices.map(c => `<label class="q-choice"><input type="radio" name="pick" value="${c.id}" ${last === c.id ? "checked" : ""}>
              <span>${c.id}. <code>${esc(c.text)}</code></span></label>`).join("")}</div>` :
            `<label>Enter three digits, including leading zeros.
              <input class="q-input" name="pick" inputmode="numeric" pattern="[0-9]{3}" autocomplete="off" placeholder="e.g. 007" value="${esc(last)}"></label>`}
          <div class="diagnostic-actions">
            ${index && !editing ? '<button type="button" id="diag-back">Back</button>' : ""}
            ${retry ? "" : '<button type="button" id="diag-skip">Skip</button>'}
            <button class="primary" type="submit">${retry ? "Check answer" : final ? "Review answers" : "Next"}</button>
          </div>
          <div role="alert"></div>
        </form>
      </section>`);
      const el = $("#diag-form");
      const advance = () => final ? review() : question(index + 1);
      if (index && !editing) $("#diag-back").onclick = () => {
        const value = new FormData(el).get("pick");
        if (value && el.checkValidity()) answers.set(q.id, value);
        else answers.delete(q.id);
        question(index - 1);
      };
      if (!retry) $("#diag-skip").onclick = () => { answers.delete(q.id); advance(); };
      el.onsubmit = event => {
        event.preventDefault();
        const value = new FormData(el).get("pick");
        if (!value) {
          el.querySelector("[role=alert]").textContent = retry ? "Choose an answer first." : "Answer or select Skip.";
          return;
        }
        answers.set(q.id, value);
        if (retry) finish();
        else advance();
      };
    }

    function review() {
      show(`<section class="panel q-panel"><h1 tabindex="-1">Review your answers</h1>
        <p>${answers.size} answered · ${questions.length - answers.size} skipped. Select any question to edit it.</p>
        ${questions.map((q,i) => `<button class="diag-edit" data-index="${i}">${i+1}. ${esc(q.title)} · ${esc(answers.get(q.id) || "Skipped")}</button>`).join("")}
        <button class="primary" id="diag-finish" ${answers.size ? "" : "disabled"}>${weekly ? "Finish weekly check" : "Finish diagnostic"}</button>
        <div role="alert">${answers.size ? "" : "Answer at least one question to get a recommendation."}</div>
      </section>`);
      for (const button of view.querySelectorAll(".diag-edit")) button.onclick = () => question(Number(button.dataset.index), true);
      $("#diag-finish").onclick = finish;
    }

    async function finish() {
      const controls = view.querySelectorAll("button,input");
      controls.forEach(el => el.disabled = true);
      let results;
      try {
        results = await api(endpoint + "/diagnostic", {
          method:"POST", body:JSON.stringify({version, answers:Object.fromEntries(answers)})
        });
      } catch (e) {
        if (scope !== state.selectionScope) return;
        controls.forEach(el => el.disabled = false);
        $("[role=alert]").textContent = e.message;
        return;
      }
      if (scope !== state.selectionScope || !state.me) return;
      for (const q of questions) {
        const result = results[q.id];
        if (!result) continue;
        const route = url + "v" + version + "-" + q.id;
        mistakeBook.practice({id:route, route, kind:"Practice", checkedOnly:true, catalogKey:gym + "/diagnostic/" + q.id,
          title:q.topic + " · " + q.title, prompt:q.statement, attempt:"Diagnostic", note:result.why}, result.ok);
      }
      if (weekly) {
        const right = Object.values(results).filter(r => r.ok).length;
        const notice = readiness.weekly(gym, version, right);
        show(`<section class="panel"><h1 tabindex="-1">Weekly check · ${right} / ${questions.length}</h1>
          <p>${esc(notice)} Skipped questions earn no points.</p><a href="${url}readiness">Back to readiness →</a>
          ${questions.map(q => `<details><summary>${esc(q.title)} · ${!results[q.id] ? "Skipped" : results[q.id].ok ? "Correct" : "Missed"}</summary>
            ${results[q.id] ? feedback(q,results[q.id]) : esc(q.statement)}</details>`).join("")}</section>`);
        return;
      }
      if (retry) {
        const q = questions[0], result = results[q.id];
        show(`<section class="panel"><h1 tabindex="-1">${result.ok ? "Correct" : "Review this idea"}</h1>
          ${feedback(q, result)}${mistakeBook.link()}</section>`);
        return;
      }
      const outcomes = all.map(q => results[q.id]?.ok ?? null);
      let notice = "";
      try {
        localStorage.removeItem(key + ":session");
        localStorage.setItem(key, JSON.stringify(outcomes));
        history.replaceState(null, "", url + "results");
      } catch { notice = "Storage unavailable. Keep this page open to see your results."; }
      report(outcomes, results, notice);
    }
    question(0);
  }

  return {entry, render};
})();
