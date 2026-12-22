"use strict";

// One read-only coach for both editors. Each file keeps its own composer and
// conversation in memory, including while a reply is in flight in another tab.
const exerciseCoach = (() => {
  const path = (gym, slug) => `#/review/${encodeURIComponent(gym)}/${encodeURIComponent(slug)}`;
  const level = m => m?.mastered_at ? "Mastered" : m?.independent_at ? "Independent" : "";
  const canChat = (gym, problem) => !problem.study_chat_disabled && !!(gym.tutor || studyPlans.canAsk(gym.id));
  function attempted(p, lang, code) {
    const draft = code.trim();
    return draft.length > 0 && draft !== p.starters?.[lang]?.trim();
  }

  // Opening the offer leaves the paid request and any unsent question to the learner.
  function reviewOffer(gym, problem, attempt, openCoach) {
    if (problem.warmup || !canChat(gym, problem)
        || !attempted(problem, attempt.lang, attempt.code)) return null;
    return {label:"Review with Coach", run() {
      const controls = openCoach().querySelector(".coach-controls");
      controls.querySelector('[data-ai="review"]').focus({preventScroll:true});
      controls.scrollIntoView({block:"center"});
    }};
  }

  const date = stamp => new Date(stamp * 1000).toLocaleString(undefined, {month:"short", day:"numeric", hour:"numeric", minute:"2-digit"});
  function overview(gym, problems, records = {}) {
    const items = problems.filter(p => !p.warmup && (!p.kind || p.kind === "code"));
    if (!items.length || !state.me?.can_run) return "";
    const passed = items.filter(p => records[p.slug]?.independent_at);
    const due = passed.filter(p => records[p.slug].ready);
    const mastered = passed.filter(p => records[p.slug].mastered_at);
    if (!passed.length) return "";
    return `<div class="coach-summary">${passed.length} passed without help
      ${mastered.length ? ` · ${mastered.length} passed again later` : ""}
      ${due.length ? `<a href="${path(gym, due[0].slug)}">Mastery check · ${due.length} ready →</a>` : ""}</div>`;
  }

  function mount(host, gym, current, hints) {
    const sessions = new Map();
    const surface = gym.tutor ? "tutor" : "chat";  // which endpoint answers, for the model picker (ai-picker.js)
    const actions = {
      review: "Review my approach", explain: "Explain my last failure", interview: "Interview me",
      hint: "Give me one more hint", ask: "Ask coach", feedback: "Check my reasoning"
    };
    let usage;
    if (gym.tutor) api("/api/my/tutor").then(info => { usage = info; refresh(); }).catch(() => {});

    function refresh() {
      if (!host.isConnected) return;
      const item = current();
      if (!item) {
        host.textContent = "Open a solution file to start practicing.";
        return;
      }
      const {data, lang} = item;
      const p = data.problem, m = data.mastery;
      const key = p.slug + "/" + lang;
      if (!sessions.has(key)) sessions.set(key, create(key));
      const session = sessions.get(key);
      const {panel, q} = session;
      if (host.firstChild !== panel) host.replaceChildren(panel);
      const passed = Object.values(data.progress?.langs || {}).some(s => s.first_solved)
        || data.jobs?.some(j => j.action === "test" && j.ok);
      q("h3").textContent = p.title || p.slug;
      q(".coach-file").textContent = p.slug + " · " + lang;
      // A finished check already shows its result and next step in the banner.
      q(".coach-progress").hidden = !!data.check_id;
      q(".coach-level").textContent = level(m) || (passed ? "Completed" : "Practicing");
      const check = q(".coach-check");
      check.hidden = !state.me?.can_run || !!p.warmup;
      check.href = path(gym.id, p.slug);
      check.textContent = m?.ready ? "Start mastery check →" : m?.independent_at ? "Practice from scratch →" : "Start independent check →";
      q(".coach-next").textContent = m?.ready ? "Try a related problem from this track, or a fresh retry if there’s no match."
        : m?.independent_at ? m.due_at ? "Next review on " + date(m.due_at) + ". Early practice keeps this date." : "All scheduled reviews complete."
        : check.hidden ? "Use the prompts below to check your reasoning." : "Start fresh with hints and AI off. Your saved work stays intact.";
      const hint = q("[data-hints]");
      hint.hidden = !p.hints?.length;
      hint.textContent = item.shown ? `Review hints · ${item.shown}/${p.hints.length}` : "Get a first hint";
      const enabled = canChat(gym, p);
      q("form").hidden = q(".coach-cost").hidden = q(".coach-intro").hidden = !enabled;
      q(".coach-prompt").hidden = !!enabled;
      session.failure = data.jobs?.find(j => j.lang === lang && j.finished_at && j.status === "done" && !j.ok && ["test","bench"].includes(j.action));
      for (const b of panel.querySelectorAll("[data-ai]")) {
        const action = b.dataset.ai;
        b.hidden = !enabled || (action === "explain" && !session.failure)
          || (action === "hint" && (data.check_id || item.shown < (p.hints?.length || 0)));
        b.disabled = session.busy;
      }
      const budget = usage?.paused ? " The monthly board budget is exhausted."
        : usage?.budget != null ? ` $${usage.usage.usd.toFixed(2)} of $${usage.budget.toFixed(2)} used this month.` : "";
      q(".coach-cost").textContent = `Requests to the model you pick share the problem, your code, message and previous reply${gym.tutor ? ", authored hints" : ""} and, for failures, submission output.${budget}`;
    }

    function create(key) {
      const panel = document.createElement("section");
      panel.className = "exercise-coach";
      const q = selector => panel.querySelector(selector);
      const session = {panel, q, busy:false, previous:"", interview:false};
      panel.innerHTML = `<div class="coach-file"></div><h3></h3>
        <div class="coach-progress"><strong class="coach-level"></strong><p class="coach-next"></p><a class="coach-check"></a></div>
        <h4>Work through it</h4>
        <div class="coach-controls">
          <p class="coach-intro">Choose <b>Review my approach</b> to check edge cases and compare runtime and memory use with a faster or simpler alternative.</p>
          <p class="coach-cost"></p>
          <div class="coach-buttons"><button data-hints></button>
          ${["hint","review","explain","interview"].map(a => `<button data-ai="${a}">${actions[a]}</button>`).join("")}</div>
        </div>
        <div class="coach-prompt"><p>What should happen on the smallest valid input? Trace it before running your code.</p>
          <button>Next question</button><p class="small muted">AI coaching is unavailable here. These prompts work offline.</p></div>
        <div class="coach-log" role="log" aria-label="Coaching conversation"></div>
        <form><textarea rows="3" maxlength="2000" required aria-label="Message to coach" placeholder="Where are you stuck?"></textarea>
          <div class="coach-send"><span class="coach-picker"></span><button type="button" class="ghost" data-clear>Clear</button><button class="primary" data-ai="ask">Ask coach</button></div>
          </form><div class="coach-status" role="status"></div>`;
      const input = q("textarea"), log = q(".coach-log");
      aiPicker.mount(q(".coach-picker"), surface);
      const prompts = ["Which value must stay true after each step? Explain why.", "What input would expose a boundary error?",
        "Which operation dominates the cost as the input grows?", "How could you test your assumption with a smaller example?"];
      let index = 0;
      q(".coach-prompt button").onclick = () => { q(".coach-prompt p").textContent = prompts[index++ % prompts.length]; };
      q("[data-hints]").onclick = hints;
      function interview(on) {
        session.interview = on;
        input.placeholder = on ? "Explain your reasoning…" : "Where are you stuck?";
        q('[data-ai="ask"]').textContent = on ? actions.feedback : actions.ask;
      }
      q("[data-clear]").onclick = () => {
        session.previous = input.value = q(".coach-status").textContent = "";
        log.replaceChildren();
        interview(false);
      };
      function message(who, text = "") {
        const entry = document.createElement("div");
        entry.innerHTML = `<strong>${who}</strong><div></div>`;
        entry.lastChild.textContent = text;
        log.append(entry);
        log.scrollTop = log.scrollHeight;
        return entry;
      }
      async function send(action) {
        const item = current();
        if (!item || key !== item.data.problem.slug + "/" + item.lang || session.busy) return;
        const {lang, data, code} = item;
        const p = data.problem;
        const question = ["ask","feedback"].includes(action) ? input.value.trim() : "";
        if (!question && ["ask","feedback"].includes(action)) return;
        const status = q(".coach-status");
        if (["interview","review","feedback"].includes(action) && !attempted(p, lang, code)) {
          status.textContent = "Write your first attempt, then come back for feedback.";
          return;
        }
        session.busy = input.readOnly = q("[data-clear]").disabled = true;
        status.textContent = "Thinking…";
        const pending = message("You", question || actions[action]);
        const draft = input.value;
        if (question) input.value = "";
        let reply, frame;
        function show(text, complete) {
          if (!reply) {
            reply = message("Coach");
            if (host.isConnected && current()?.data.problem.slug === p.slug) roundReview.help();
          }
          const follow = log.scrollHeight - log.scrollTop - log.clientHeight < 32;
          renderSelectionAnswer(reply.lastChild, text, complete);
          if (complete && action === "review" && state.me?.can_run) {
            for (const block of reply.lastChild.querySelectorAll("pre > code")) {
              const compare = document.createElement("button");
              compare.textContent = "Compare performance";
              compare.onclick = () => compareSolutions({
                gym:gym.id, slug:p.slug, lang, original:code, alternative:block.textContent,
                select:document.querySelector("#ide-run-on, #run-on")
              });
              block.parentElement.after(compare);
            }
          }
          if (follow) log.scrollTop = log.scrollHeight;
        }
        refresh();
        try {
          const previous = session.previous.slice(0, 4000);
          let path, body;
          if (gym.tutor) {
            path = `/api/gyms/${encodeURIComponent(gym.id)}/problems/${encodeURIComponent(p.slug)}/tutor`;
            body = {action, lang, code, question, previous, job_id:action === "explain" ? session.failure.id : null};
          } else {
            let context = [p.statement?.slice(0,5000), lang, "Current draft", code.slice(0,6900),
              "Previous reply", previous].join("\n");
            if (action === "explain") {
              const job = await api("/api/jobs/" + encodeURIComponent(session.failure.id));
              context = [p.statement?.slice(0,4000), lang, "Current draft", code.slice(0,6000),
                "Last failed submission output", job.output?.slice(-5800)].join("\n");
            }
            const instruction = action === "interview" ? "Ask one interview question about my implementation. Wait for me to answer."
              : action === "feedback" ? "Evaluate my reasoning about the previous question. " + question : question || actions[action];
            path = "/api/plans/chat";
            body = {gym:gym.id, exercise:p.slug, coach_action:action, context:context.slice(0,16000), question:instruction.slice(0,2000)};
          }
          const result = await studyPlans.requestTutor(path, {...body, ...aiPicker.choice(surface)}, partial => {
            status.textContent = "Replying…";
            cancelAnimationFrame(frame);
            frame = requestAnimationFrame(() => show(partial, false));
          }, undefined, left => { status.textContent = left ? `Sending in ${left} s…` : "Thinking…"; });
          show(result.text, true);
          if (usage && result.usage) usage.usage = result.usage;
          aiPicker.answered(surface);
          if (result.model) {  // what this answer cost and how fast it came
            const m = result.model, note = document.createElement("div");
            note.className = "small muted";
            note.textContent = `${m.model} · ${m.seconds}s${m.first_token_seconds != null ? ` (first token ${m.first_token_seconds}s)` : ""} · ${m.output_tokens} tokens · $${m.usd.toFixed(4)}`;
            log.append(note);
          }
          session.previous = result.text;
          interview(action === "interview");
          status.textContent = "";
        } catch (error) {
          pending.remove();
          reply?.remove();
          input.value = draft;
          status.textContent = error.message;
        } finally {
          cancelAnimationFrame(frame);
          session.busy = input.readOnly = q("[data-clear]").disabled = false;
          refresh();
        }
      }
      q("form").onsubmit = event => { event.preventDefault(); send(session.interview ? "feedback" : "ask"); };
      q(".coach-buttons").onclick = e => { if (e.target.dataset.ai) send(e.target.dataset.ai); };
      return session;
    }
    refresh();
    return refresh;
  }
  return {mount, level, overview, path, reviewOffer, canChat};
})();
