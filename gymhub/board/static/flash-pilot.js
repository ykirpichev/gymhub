"use strict";

// A local, opt-in comparison for the FlashAttention paper. Keep prompts and raw answers out of exports.
const flashPilot = (() => {
  const home = "#/papers/flash-attention", day = 86400000, budget = 180000;
  const items = {
    diagnostic: {
      title: "Before reading",
      prompt: "An online softmax row has mass 8. The next tile raises the maximum by ln 2. What is the old tile’s mass in the new scale?",
      answer: 4, reasons: ["Its token count is unchanged.", "Each old exponential gets a factor of ½.", "A higher maximum doubles the old weights."],
      reason: 1, why: "Subtracting ln 2 in the exponent multiplies every old weight by ½. So 8 becomes 4."
    },
    retry: {
      title: "Try a different tile",
      prompt: "The next maximum is ln 3 above the old one. The previous mass was 9. What does that mass contribute now?",
      answer: 3, reasons: ["The exponent drops by ln 3.", "Only the new keys need scaling.", "The weights each increase by 3."],
      reason: 0, why: "The scale factor is exp(−ln 3) = ⅓. The old mass becomes 9 / 3 = 3."
    },
    apply: {
      title: "A fresh row",
      prompt: "A tile has mass 6 and normalized output 2. A single new key raises the maximum by ln 2 and has value 10. Predict the combined normalized output.",
      answer: 4, reasons: ["The two outputs count equally.", "The original masses stay 6 and 1.", "The old tile now weighs three times as much as the new key."],
      reason: 2, why: "Mass 6 becomes 3. The new key has weight 1. The output is (3 × 2 + 10) / 4 = 4."
    },
    transfer: {
      title: "Two devices, one query",
      prompt: "GPU A sends a log-sum-exp of ln 5 and local output 8. GPU B sends a log-sum-exp of 0 and local output 2. What scalar should the coordinator return?",
      answer: 7, reasons: ["Exponentiating each log-sum-exp recovers its total weight.", "Each device has one vote.", "A log-sum-exp of zero means an empty shard."],
      reason: 0, why: "Each device normalized locally. Recover masses 5 and 1. The global output is (5 × 8 + 1 × 2) / 6 = 7."
    },
    recall: {
      title: "A week later",
      prompt: "A streaming row has maximum 0 and mass 12. Two new scores both equal ln 4. What is the new total mass relative to the updated maximum?",
      answer: 5, reasons: ["Add the two new terms to the unchanged mass.", "Quarter the old mass, then count each new maximum once.", "The largest scores replace everything earlier."],
      reason: 1, why: "Old terms now weigh 12 / 4 = 3. Both new terms contribute 1. The sum is 5."
    }
  };
  const rule = "A row’s mass is the sum of exp(score − maximum). When the maximum increases by Δ, multiply the previous mass by exp(−Δ). Combine normalized outputs by weighting each by its mass on the same scale.";
  const reading = `<aside>${rule}<p>For example, if the maximum rises by ln 5, mass 10 becomes 2. A new maximum contributes 1. The two outputs now combine with weights 2/3 and 1/3.</p></aside>`;
  function key() {
    const scope = state.guest ? "gymhub:guest:v1:skills" : "gymhub:skills:v1:" + state.me.user.uid;
    return scope + ":flash-pilot";
  }
  function link() {
    // Enrollment is by direct link. Only remind this browser's participant.
    try {
      const run = JSON.parse(localStorage.getItem(key()));
      if (!run?.results) return "";
      let label = "Resume learning pilot";
      if (run.results.recall) label = "Review pilot results";
      else if (run.due) {
        const elapsed = Date.now() - run.due;
        if (elapsed < 0) label = "View pilot results and return date";
        else if (elapsed < day) label = "Take the delayed check before reviewing";
        else label = "Try the delayed question for practice";
      }
      return `<p class="small"><a href="${home}/pilot">${label} →</a></p>`;
    } catch { return ""; }
  }

  function render(paper) {
    let run, timer, previous;
    const storageKey = key();
    const clock = studySkills.activeClock();
    const find = selector => view.querySelector(selector);
    const storageError = () => {
      view.innerHTML = `<p>Couldn’t save the pilot in this browser. <a href="${home}">Return to the paper</a></p>`;
    };
    try { previous = localStorage.getItem(storageKey); run = JSON.parse(previous); }
    catch { storageError(); return; }

    function save() {
      if (!run) return;
      try {
        if (localStorage.getItem(storageKey) !== previous) {
          clearTimeout(timer);
          run = null;
          view.innerHTML = "<p>This pilot changed in another tab. Reload to resume the saved attempt.</p>";
          return false;
        }
        const data = JSON.stringify(run);
        localStorage.setItem(storageKey, data);
        previous = data;
        return true;
      } catch {
        clearTimeout(timer);
        storageError();
        run = null;
        return false;
      }
    }

    function sample() {
      const lap = clock.lap();
      run.seconds += lap.seconds;
      run.idle ||= lap.idle;
    }
    function persist() {
      if (run && run.phase !== "wait") { sample(); save(); }
    }
    function checkDue() {
      if (run?.phase !== "wait" || run.results.recall) return;
      clearTimeout(timer);
      if (document.hidden) return;
      const remaining = run.due - Date.now();
      if (remaining > 0) {
        timer = setTimeout(checkDue, Math.min(remaining, 7 * day));
      } else {
        clock.lap();
        enter("recall");
      }
    }
    document.addEventListener("visibilitychange", checkDue);
    window.addEventListener("pagehide", persist);
    state.disposers.push(() => {
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", checkDue);
      window.removeEventListener("pagehide", persist);
      persist();
    });

    function enter(phase) {
      clearTimeout(timer);
      run.phase = phase;
      run.help = false;
      run.external = false;
      run.opened = Date.now();
      if (save()) draw(); // Persist exposure before the prompt is shown.
    }
    function download() {
      persist();
      if (!run) return;
      const {id, arm, results, studySeconds, idle} = run;
      const data = {schema:"flash-1", id, arm, results, studySeconds, idle};
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(data)], {type:"application/json"}));
      a.download = "flash-" + id + ".json";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    }
    function screen(title, html) {
      view.innerHTML = `<section class="studio panel flash-pilot">
        <small>FlashAttention · Learning pilot</small><h1 tabindex="-1">${title}</h1>
        ${html}<footer><a href="${home}">Back to paper</a>
        ${run ? '<button data-export>Download results</button>' : ""}</footer></section>`;
      find("h1").focus();
      if (run) find("[data-export]").onclick = download;
    }
    function begin() {
      clock.lap();
      const bits = crypto.getRandomValues(new Uint32Array(3));
      run = {id: bits.slice(0,2).join("-"), arm: bits[2] % 2 ? "guided" : "reading",
        results:{}, seconds:0, idle:false};
      enter("diagnostic");
    }
    function startChecks() {
      sample();
      run.studySeconds = Math.min(budget, Math.max(0, Date.now() - run.studyStart)) / 1000;
      enter("apply");
    }
    function study() {
      const remaining = run.studyStart + budget - Date.now();
      if (remaining <= 0) return startChecks();
      timer = setTimeout(startChecks, remaining);
      if (run.phase === "retry") return ask("retry");
      const baseline = run.results.diagnostic;
      const skip = baseline.correct && !baseline.help && !baseline.external;
      const retry = run.results.retry;
      const guided = run.arm === "guided";
      const message = guided ? `<p>${baseline.correct ? "Correct." : "Check the change of scale."} ${items.diagnostic.why}</p>` : "";
      screen(guided ? "Guided practice" : "Read the explanation", `
        <p>Up to three minutes, ending at ${new Date(run.studyStart + budget).toLocaleTimeString()}. Then close your notes.</p>
        ${skip ? "<p>You solved the diagnostic independently. Skip ahead or revisit the rule.</p>" : ""}
        ${skip ? `<details><summary>Revisit the explanation</summary>${message}${reading}</details>` : message + reading}
        ${retry ? `<p>${retry.correct ? "Correct." : "Try the scaling step again mentally."} ${items.retry.why}</p>` : ""}
        <div class="paper-check-actions">
          ${guided && !retry ? '<button class="primary" data-retry>Practice a different example</button>' : ""}
          <button data-next>Start fresh checks</button>
        </div>`);
      if (find("[data-retry]")) find("[data-retry]").onclick = () => enter("retry");
      find("[data-next]").onclick = startChecks;
    }

    function ask(name) {
      const item = items[name];
      let notice = "";
      if (name === "recall") {
        const deadline = run.due + day;
        notice = Date.now() >= deadline ? "The seven-day window has closed. You can still practice this question."
          : "Answers submitted from " + new Date(deadline).toLocaleString() + " onward count as practice.";
      }
      screen(item.title, `${notice ? `<p>${notice}</p>` : ""}
        <p>${item.prompt}</p>
        <form><label>Your prediction <input required type="number" step="any"></label>
        <fieldset><legend>Why?</legend>${item.reasons.map((reason, i) =>
          `<label><input type="radio" name="reason" value="${i}" required> ${reason}</label>`).join("")}</fieldset>
        <label><input type="checkbox" ${run.external ? "checked disabled" : ""}> I used notes or outside help on this question</label>
        <aside ${run.help ? "" : "hidden"}>${name === "transfer" ? "Convert each log-sum-exp back from log space." : rule}</aside>
        <div class="paper-check-actions"><button class="primary">Commit prediction</button>
          <button type="button" data-help ${run.help ? "disabled" : ""}>Hint · counts as help</button></div></form>`);
      find("[data-help]").onclick = event => {
        run.help = true;
        if (!save()) return;
        find("aside").hidden = false;
        event.target.disabled = true;
      };
      find("input[type=checkbox]").onchange = event => {
        run.external = true;
        if (!save()) return;
        event.target.disabled = true;
      };
      find("form").onsubmit = event => {
        event.preventDefault();
        if (run.results[name]) return;
        if (name === "retry" && Date.now() >= run.studyStart + budget) return startChecks();
        sample();
        const prediction = find("input[type=number]").valueAsNumber;
        const reason = Number(find("input:checked[type=radio]").value);
        const correct = prediction === item.answer && reason === item.reason;
        const result = run.results[name] = {correct, help:run.help, external:run.external, seconds:run.seconds};
        if (name === "diagnostic") {
          run.studyStart = Date.now();
          enter("study");
        } else if (name === "retry") enter("study");
        else if (name === "apply") enter("transfer"); // Hold feedback until both first attempts are frozen.
        else {
          if (name === "transfer") run.due = Date.now() + 7 * day;
          else result.delayHours = (Date.now() - run.due + 7 * day) / 3600000;
          enter("wait");
        }
      };
    }

    function attemptLabel(name, result) {
      if (name === "retry") return "practice";
      if (name === "recall" && result.delayHours >= 192) return "late practice";
      return result.help || result.external ? "with help" : "first try without reported help";
    }

    function draw() {
      if (!run) {
        screen("Can you apply the idea a week later?", `<p>Predict a result, spend up to three minutes on guided practice or ordinary reading (assigned at random), then solve two new cases. Return here in seven days before reviewing.</p>
          <p>Participation is optional. This browser saves a random ID, timing, outcomes and help use. No raw answers are saved. Download a summary only if you want to share it.</p>
          <button class="primary" data-start>Join pilot</button>`);
        find("[data-start]").onclick = begin;
      } else if (["study", "retry"].includes(run.phase)) study();
      else if (run.phase !== "wait") ask(run.phase);
      else {
        checkDue();
        if (run?.phase !== "wait") return;
        const intro = run.results.recall ? "Delayed check complete" : "Come back on " + new Date(run.due).toLocaleString();
        const results = Object.entries(run.results).map(([name, r]) => `<p><b>${items[name].title}</b> ·
          ${r.correct ? "Correct" : "Missed"} · ${attemptLabel(name, r)}
          <br>${items[name].why}</p>`).join("");
        screen(intro, `<p>${run.arm === "guided" ? "Guided practice" : "Ordinary reading"} · ${Math.round(run.studySeconds)} s of study</p>
          ${results}<a href="${home}">Revisit ${esc(paper.title)} and the merge lab →</a>`);
      }
    }
    draw();
  }
  return {link, render};
})();
