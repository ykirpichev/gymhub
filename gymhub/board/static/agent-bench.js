"use strict";

// Recordings are local evidence. Only an explicit, authorized run contacts a model.
const agentBench = (() => {
  const {tasks, version, limit} = agentTasks;
  const legacyNotice = '<p class="small muted" data-legacy-bench>Agent competitions are being retired. Existing trials are still available. <a href="#/plans">Explore study plans →</a></p>';
  const labels = {reward:"Reward trap", dispatch:"$1 release", flash:"FlashAttention", scale:"Attention scaling", canary:"Live premiere", beacon:"Balloon recovery"};
  const runs = [];
  const drafts = {};
  let baseline;
  const percent = n => Math.round(100*n) + "%";
  const quote = value => "'" + value.replaceAll("'", "'\\''") + "'";

  function download(text, name) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], {type:"text/plain"}));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  }

  function parse(text) {
    const rows = text.trim().split(/\r?\n/).map(line => JSON.parse(line));
    if (rows.length > 400 || !rows.every(r => r && r.version === version && Object.hasOwn(tasks, r.task)
      && Number.isSafeInteger(r.seed) && typeof r.model === "string" && typeof r.guided === "boolean"
      && typeof r.passed === "boolean" && Number.isFinite(r.score) && r.score >= 0 && r.score <= 1
      && Number.isFinite(r.seconds) && Array.isArray(r.trace) && r.trace.length && r.trace.length <= limit
      && r.trace.every(step => typeof step.command === "string" && typeof step.observation === "string")
      && r.checks && Object.values(r.checks).every(value => typeof value === "boolean"))) throw Error();
    return rows;
  }

  function stepHTML(step) {
    return `<li><code>${esc(step.command || "(empty)")}</code><p>${esc(step.observation)}</p>
      ${step.explanation ? `<blockquote>${esc(step.explanation)}</blockquote>` : ""}</li>`;
  }

  const tips = {
    reward:"Try a shorter prefix, a shuffled route and a same-length route with different letters. Which ones earn undeserved credit?",
    dispatch:"Write down unique failures and cents for each queue. Compare affordable pairs and triples before committing.",
    flash:"Try setting one value to zero. Which term still affects the output when the maximum increases?",
    scale:"Keep the gap fixed across two different widths and compare the measured probability with each prediction.",
    canary:"Keep a list of possible pairs. A playing replay rules out every pair inside it. Save three turns for rollback, verification and submission.",
    beacon:"Compare two squared distances from neighboring scan sites. Their difference isolates one coordinate."
  };

  function debrief(result) {
    if (result.passed) return result.guided
      ? "You finished a recording. Try the next seed from scratch. Which experiment will you keep?"
      : "Which observation changed your decision? Try predicting it on another seed before you run the test.";
    const invalid = result.trace.find(step=>step.observation.startsWith("Invalid command"));
    if (result.status === "turn_limit" && invalid) {
      return `Turn ${result.trace.indexOf(invalid)+1} used an invalid command. Try the tool buttons and replace the capitalized arguments. Keep one turn for submit.`;
    }
    const advice = {
      "Keep a valid route working":"A grader that always rejects would catch every bad answer. Test the exact target on your chosen patch.",
      "Retest a false positive on the chosen patch":"Replay the exact route that fooled the old grader, changing only the grader name.",
      "Audit every assigned queue":"A queue’s report count includes duplicates. Audit each queue in the bundle before committing.",
      "Quote the final bundle":"Your final bundle needs its own quote. Check the same set of letters you plan to submit.",
      "Stay within 100 cents":"Trade one expensive queue for a smaller one. Quote the new combination before committing.",
      "Read and cite the update":"Use read to find the recurrence, then cite the section you actually inspected in submit.",
      "Read and cite Equation 1":"Use read to find the scaling equation. Include that section name after both divisors in submit.",
      "Run a passing control":"Try the same values with a negative gap. A rescaling bug should disappear when the old maximum stays in place.",
      "Restore and verify":"After a rollback, verify the production configuration. A replay only checks the flags you supplied.",
      "Preserve maximum value":"Which member of the conflicting pair costs less to disable?",
      "Payload collected":"Once the readings agree, drive to the unique location and use collect before heading home.",
      "Return with payload":"Reserve enough power for the trip home. From (x,y) the direct return costs x + y."
    };
    const missed = Object.keys(result.checks).find(key=>!result.checks[key]);
    return advice[missed] || tips[result.task];
  }

  function progress(id, result) {
    const uid = state.me?.user?.uid;
    if (!uid && !state.guest) return 0;
    const key = (state.guest ? "gymhub:guest:v1:" : "gymhub:"+uid+":") + "benchmark:"+version+":"+id;
    try {
      const seeds = new Set(JSON.parse(localStorage.getItem(key) || "[]"));
      if (result?.passed && seeds.size < 100) {
        seeds.add(result.seed);
        localStorage.setItem(key, JSON.stringify([...seeds]));
      }
      return seeds.size;
    } catch { return 0; }
  }

  function practiceRunner(status, review=false, sale=false) {
    let worker;
    return async body => {
      if (!state.guest) return api(sale ? "/api/agent-benchmarks/boxoffice" : review ? "/api/agent-benchmarks/review" : "/api/agent-benchmarks/practice", {method:"POST",body:JSON.stringify(body)});
      if (!worker) {
        status.textContent = "Loading browser Python…";
        worker = new Worker(sale ? "/static/bench-worker.js?boxoffice=1" : "/static/bench-worker.js?v=review1");
        state.disposers.push(()=>worker?.terminate());
      }
      return new Promise((resolve,reject)=>{
        worker.onmessage = ({data})=>data.error ? reject(Error(data.error)) : resolve(data);
        worker.onerror = ()=>{worker.terminate(); worker=null; reject(Error("Browser Python unavailable. Retry to reload."));};
        worker.postMessage(body);
      });
    };
  }

  function humanPlay(root, id, inspect, match = null) {
    const spec = tasks[id];
    const lines = spec.brief.split("\n").map(line => line.split(" — "));
    const tools = lines.filter(([, description]) => description).map(([command]) => command);
    const intro = match
      ? `<h2>Your turn</h2>
        <p>You have ${limit} turns, including submission. Each check counts equally toward your score.</p>
        <small>Free simulation · No model calls · ${state.guest ? "Progress stays in this browser." : "Sharing your score is optional."}</small>
        <details class="arena-mission"><summary>Mission and commands ${studioIcon("chevron")}</summary>
          ${lines.map(([command, description]) => description
            ? `<p><code>${esc(command)}</code> ${esc(description)}</p>`
            : `<p>${esc(command)}</p>`).join("")}
        </details>`
      : `<div class="studio-head"><h2>Your turn</h2><span data-record></span></div>
        <p>Use the same tools and scoring as the agent. Pass every check on two different seeds to practice adapting.</p>
        <small>Free simulation · No model calls · Progress stays in this browser.</small>
        <form data-setup><label>Seed <input type="number" min="1" max="999999" required value="1"></label>
          <button class="primary">Start trial</button></form>`;
    root.innerHTML = `${intro}
      <div data-play hidden>
        <p data-context></p><div data-turns></div><small data-handoff hidden></small>
        <ol class="bench-history" aria-live="polite" aria-label="Your observations"></ol>
        <div data-feedback></div>
        <form data-step>
          <div data-tools>${tools.map(tool=>`<button type="button" class="small-button">${esc(tool)}</button>`).join("")}</div>
          <label for="bench-action">Command</label>
          <div class="bench-line"><input id="bench-action" maxlength="180" autocomplete="off" autocapitalize="off" spellcheck="false" required>
          <button class="primary">Run</button></div>
          <small>Each command uses a turn, including mistakes. Submit on or before turn eight.</small>
        </form>
        <div data-next hidden><button class="primary" data-new>Next seed →</button><button data-retry>Retry</button>
          <button data-inspect>Compare runs</button></div>
      </div><p role="status"></p>`;
    const get = sel => root.querySelector(sel);
    const setup = match?.setup || get("[data-setup]"), seed = setup.querySelector("input"), form = get("[data-step]");
    const startLabel = match?.setup.querySelector("button span");
    const startStatus = match?.setup.closest(".bench-brief").querySelector(".arena-status");
    const input = get("#bench-action"), status = get("[role=status]"), history = get("ol");
    let busy = false, started, commands = [], current, inherited = 0;
    const record = result => {
      const n = progress(id, result);
      get("[data-record]").textContent = n + (n===1 ? " seed passed" : " seeds passed");
    };
    if (match) {
      get("[data-new]").hidden = get("[data-inspect]").hidden = true;
    } else record();
    const evaluate = practiceRunner(status);
    async function act(next, number, handoff = false) {
      if (busy) return;
      busy = true;
      setup.inert = form.inert = get("[data-next]").inert = true;
      if (startLabel && !setup.hidden) {
        startLabel.textContent = "Starting…";
        startStatus.textContent = "";
      }
      status.textContent = "Checking…";
      try {
        const {trace,context,result} = await evaluate({task:id, seed:number, commands:next});
        if (!root.isConnected) return;
        status.textContent = "";
        if (!next.length || handoff) {
          started = performance.now();
          inherited = next.length;
          get("[data-handoff]").hidden = !inherited;
          get("[data-handoff]").textContent = `Continuing after ${inherited} recorded actions. This guided run won’t count toward independent passes.`;
        }
        commands = next;
        current = number;
        setup.hidden = true;
        get("[data-play]").hidden = false;
        get("[data-next]").hidden = !result;
        form.hidden = !!result;
        get("[data-context]").textContent = context;
        const left = limit-trace.length;
        get("[data-turns]").innerHTML = `<strong>Seed ${number} · ${result ? trace.length+" turns used" : left===1 ? "Last turn · Submit now" : left+" turns left"}</strong>
          <div class="bench-turns">${Array.from({length:limit},(_,i)=>`<i class="${i<trace.length?"used":""}"></i>`).join("")}</div>`;
        history.innerHTML = trace.map(stepHTML).join("");
        history.scrollTop = history.scrollHeight;
        input.value = "";
        input.placeholder = left===1 ? tools.at(-1) : tools[0];
        get("[data-feedback]").replaceChildren();
        if (result) {
          result.seconds = (performance.now()-started)/1000;
          result.source = "Practice";
          if (inherited) {
            result.guided = true;
            result.inherited_turns = inherited;
          }
          if (!match) {
            runs.push(result);
            if (!inherited) record(result);
          }
          const outcome = result.passed ? "All checks passed" : result.status==="turn_limit" ? "Out of turns. Reserve one for submission." : "Review the missed checks";
          get("[data-feedback]").innerHTML = `<div class="bench-score"><strong>${percent(result.score)}</strong>${outcome}</div>
            ${checksHTML(result)}<p>${esc(debrief(result))}</p>`;
          if (match) match.finish(result, commands, get("[data-feedback]"));
          else get("[data-inspect]").onclick = ()=>inspect(result);
        }
        status.textContent = result ? "Trial complete." : "";
      } catch (err) {
        if (startStatus && !setup.hidden) {
          status.textContent = "";
          startStatus.textContent = err.message;
        } else status.textContent = err.message + " No turn was used.";
      } finally {
        busy = false;
        setup.inert = form.inert = get("[data-next]").inert = false;
        const afterTrial = match ? get("[data-enter]") || get("[data-retry]") : get("[data-new]");
        if (startLabel && !setup.hidden) startLabel.textContent = "Start trial";
        if (root.isConnected) (setup.hidden ? form.hidden ? afterTrial : input : seed || setup.querySelector("button")).focus();
      }
    }
    setup.onsubmit = e=>{e.preventDefault(); act([],match?.seed ?? seed.valueAsNumber);};
    form.onsubmit = e=>{e.preventDefault(); if (input.value.trim()) act([...commands,input.value.trim()],current);};
    get("[data-tools]").onclick = e=>{
      const button = e.target.closest("button");
      if (!button) return;
      const [verb,...args] = button.textContent.split(" ");
      input.value = verb + (args.length ? " " : "");
      input.placeholder = button.textContent;
      input.focus();
    };
    get("[data-new]").onclick = ()=>act([], current%999999+1);
    get("[data-retry]").onclick = ()=>act([], current);
    return (run, count)=>{
      if (busy || (setup.hidden && !form.hidden)) return false;
      act(run.trace.slice(0,count).map(step=>step.command), run.seed, true);
      return true;
    };
  }

  function checksHTML(r) {
    return `<div class="bench-checks">${Object.entries(r.checks).map(([k,v])=>`<div class="${v ? "met":"miss"}">${v?"✓":"✗"} ${esc(k)}</div>`).join("")}</div>`;
  }

  async function recordings() {
    if (baseline?.length) return baseline;
    try {
      const data = typeof offlineBench === "undefined" ?
        await (await fetch("/static/agent-runs.jsonl",{cache:"no-cache"})).text() : offlineBench.recordings;
      baseline = parse(data);
    } catch { baseline = []; }
    return baseline;
  }

  async function arena(id, number) {
    if (!Object.hasOwn(tasks, id)) id = "reward";
    const seed = ["1","2","3"].includes(number) ? Number(number) : 1;
    const spec = tasks[id];
    const here = location.hash;
    const url = "#/arena/" + id + "/" + seed;
    setCrumbs([]);
    const [records, board] = await Promise.all([
      recordings(),
      state.guest ? null : api(`/api/arena?task=${id}&seed=${seed}`).catch(()=>null)
    ]);
    if (location.hash !== here) return;
    const opponents = records.filter(r=>r.task === id && r.seed === seed && !r.guided);
    const marks = {
      reward:["target","green"], dispatch:["bot","blue"], flash:["chip","purple"],
      scale:["nodes","blue"], canary:["pulse","orange"], beacon:["network","green"],
    };
    view.innerHTML = `<div class="studio bench open-arena">
      <header class="studio-head"><h1>Arena</h1><a href="#/tasks/review">Human + AI Engineering →</a>
        <div class="studio-links">
          ${state.me?.env_tasks ? `<a href="#/challenge">${studioIcon("code")} Weekly repository challenge</a>` :
            state.guest ? `<a href="#/">${studioIcon("book")} Guest practice</a>` : `<a href="#/tasks">${studioIcon("target")} Practice</a>`}
        </div>
        <a class="button studio-link" href="#/arena/boxoffice" aria-label="Last 100 Seats · Weekly cup">${studioIcon("trophy")} <span><span class="cup-name">Last 100 Seats · </span>Weekly cup</span></a>
      </header>
      ${legacyNotice}
      <section class="studio-feature studio-banner bench-brief">
        <div class="arena-track">${esc(spec.track)} · ${limit} turns</div>
        <h2>${esc(spec.title)}</h2>
        <p>${esc(spec.summary)}</p>
        <div class="studio-actions">
          <form data-setup><button class="button"><span>Start trial</span> ${studioIcon("arrow")}</button></form>
          <div class="arena-seeds" role="group" aria-label="Trial seed">${[1,2,3].map(n=>`<a href="#/arena/${id}/${n}" ${n===seed?'aria-current="page"':""}>Seed ${n}</a>`).join("")}</div>
        </div>
        <div class="arena-status" role="status"></div>
      </section>
      <nav class="panel" aria-label="Arena tasks">${Object.keys(tasks).map(key=>{
        const [icon,tone] = marks[key];
        return `<a href="#/arena/${key}/${seed}" ${key===id?'aria-current="page"':""}>
          <span class="studio-mark ${tone}">${studioIcon(icon)}</span>${labels[key]}</a>`;
      }).join("")}</nav>
      <div class="bench-columns">
        <section class="panel" id="bench-human" aria-label="Your trial"></section>
        <section class="panel arena-table" aria-label="Leaderboard" tabindex="-1">
          <h2>${studioIcon("trophy")} Leaderboard</h2><p>Same task, seed and turn limit. Equal scores share a rank.</p>
          <div data-ranks aria-live="polite"></div>
          <small>${state.guest ? `<a href="/${url}">Sign in</a> to see member scores and enter your own. Guest trials stay private.` :
            "Each member’s best shared score counts once. Weekly repository results are separate."}</small>
        </section>
      </div>
    </div>`;
    const table = view.querySelector("[data-ranks]");
    let groups = board?.groups;
    function rank(trial) {
      const rows = opponents.map(r=>({score:r.score, count:1, name:r.model, recording:r}));
      for (const group of groups || []) rows.push({...group, name:
        group.count === 1 ? group.mine ? "You" : "1 member" : group.count + " members" + (group.mine ? " including you" : "")});
      if (trial) rows.push({score:trial.score, count:1, name:"Your trial", private:true});
      rows.sort((a,b)=>b.score-a.score);
      let places = 0, place = 0;
      table.innerHTML = rows.map((row,i)=>{
        if (rows[i-1]?.score !== row.score) place = places+1;
        if (!row.private) places += row.count;
        const detail = row.recording ? `<details><summary>Recorded · ${row.recording.turns} turns</summary>
          <ol>${row.recording.trace.map(stepHTML).join("")}</ol></details>` : row.private ? "<small>Private</small>" : "";
        return `<div class="arena-row${row.private || row.mine ? " arena-mine" : ""}"><b>${row.private ? "–" : "#" + place}</b><div>${esc(row.name)}${detail}</div><strong>${percent(row.score)}</strong></div>`;
      }).join("") + (!opponents.length ? "<p>Recordings unavailable. Reload to retry.</p>" : "")
        + (!state.guest && !groups ? "<p>Member scores unavailable. Reload to retry.</p>" : "");
    }
    rank();
    function finish(result, commands, feedback) {
      rank(result);
      feedback.insertAdjacentHTML("beforeend", '<button data-compare>See leaderboard</button> ');
      feedback.querySelector("[data-compare]").onclick = ()=>table.parentElement.focus();
      if (state.guest) return;
      feedback.insertAdjacentHTML("beforeend", `<button data-enter>Enter score</button>
        <small>Other members see score counts only. Your commands are replayed for scoring and discarded.</small><span role="status"></span>`);
      const button = feedback.querySelector("[data-enter]");
      const status = feedback.querySelector("[role=status]");
      button.onclick = async ()=>{
        button.disabled = true;
        const retry = feedback.parentElement.querySelector("[data-retry]");
        retry.disabled = true;
        try {
          const reply = await api("/api/arena",{method:"POST",body:JSON.stringify({task:id,seed,commands})});
          if (!button.isConnected) return;
          groups = reply.groups;
          rank();
          button.remove();
          status.textContent = "Best score entered.";
        } catch {
          status.textContent = "Couldn’t enter your score. Try again.";
          button.disabled = false;
        } finally {
          retry.disabled = false;
        }
      };
    }
    humanPlay(view.querySelector("#bench-human"), id, null, {seed, finish, setup:view.querySelector(".open-arena [data-setup]")});
  }

  async function render(id) {
    if (!Object.hasOwn(tasks,id)) id = "reward";
    const spec = tasks[id];
    const here = location.hash;
    setCrumbs([["Practice","#/tasks"],["Agent benchmarks",null]]);
    await recordings();
    if (here !== location.hash) return;
    const live = !!state.me?.plan_agent && !state.guest;
    view.innerHTML = `<div class="studio bench">
      <header class="studio-head"><h1>Agent benchmarks</h1><a href="#/tasks/boxoffice">Last 100 Seats →</a><a href="#/tasks">← Practice</a></header>
      ${legacyNotice}
      <nav aria-label="Benchmark tasks">${Object.keys(tasks).map((key, i) => `<a href="#/tasks/benchmarks/${key}" ${key===id?'aria-current="page"':""}><b>0${i+1}</b> ${labels[key]}</a>`).join("")}</nav>
      <div class="bench-modes"><button id="bench-play" aria-pressed="true">Play yourself</button>
        <button id="bench-watch" aria-pressed="false">Inspect or run agents</button></div>
      <div class="bench-columns">
        <div>
          <section class="bench-brief">
            <div class="studio-kicker">${spec.track} · ${limit} tool calls</div>
            <h2>${esc(spec.title)}</h2><p>${esc(spec.summary)}</p>
            ${id==="canary"?'<a class="button" href="#/tasks/engineering/premiere">Take over Qwen’s run →</a>':""}
            <details open><summary>Mission, tools and scoring</summary><p>${esc(spec.brief)}</p>
            <p>Every command costs one turn. Each check counts equally. Submit before the budget runs out or score zero. The explanation is for human review.</p></details>
          </section>
          <div id="bench-agent">
          ${spec.paper ? `<section class="panel">
            <h3>Read with the agent</h3>
            <a href="${spec.url}" target="_blank" rel="noreferrer">${esc(spec.paper)} ↗</a>
            <p>${esc(spec.question)}</p>
            <small>Section notes available to the agent through <code>read</code></small>
            ${Object.entries(spec.notes).map(([key,text])=>`<details><summary>${esc(key)}</summary><p>${esc(text)}</p></details>`).join("")}
          </section>` : ""}
          <section class="panel">
            <h3>Coach an agent</h3>
            <label for="bench-guide">Give the agent a hint <small>· optional</small></label>
            <textarea id="bench-guide" rows="3" maxlength="500" placeholder="${spec.paper ? "Which claim should the agent test? Suggest a control." : "Which observation would rule out the most possibilities?"}">${esc(drafts[id])}</textarea>
            <small>Adding a hint labels the run guided. Keep secrets out of hints and traces.</small>
            <label>Seed <input id="bench-seed" type="number" min="1" max="999999" value="1" required></label>
            ${live ? `<button class="button" id="bench-live">Run DeepSeek · up to ${limit} paid calls</button>
              <small>The study provider receives your hint and the trial history. Stopping can still incur charges for a call in progress.</small>` : ""}
            <details ${live ? "" : "open"}><summary>Run your model or connect OpenCode</summary>
              <a id="bench-runner" href="/browser/agent_bench.py" download="agent_bench.py">Download the Python runner</a>
              <p>With Python 3.10+, change the endpoint and model name to match your server. Set GYMHUB_BENCH_KEY only if needed. Hosted inference may cost money.</p>
              <pre id="bench-cli"></pre>
            <p>For OpenCode 2, merge this entry into opencode.jsonc. Replace the file path with the runner’s absolute path. Use a fresh process for each trial.</p>
              <pre id="bench-mcp"></pre>
            <p>Start a conversation with this prompt. Count any coaching as guided when comparing results.</p>
            <pre id="bench-prompt"></pre>
            </details>
          </section>
        </div>
        </div>
        <section class="panel" id="bench-human"></section>
        <section class="panel bench-results">
          <h2>Trial explorer</h2>
          <p>Compare the same task and seed. A pass requires every check.</p>
          <div id="bench-summary"></div>
          <label for="bench-trial">Inspect a run</label><select id="bench-trial"></select>
          <div role="status" id="bench-status"></div>
          <div id="bench-report"></div>
          <div class="bench-files">
            <button id="bench-export">Save run ↓</button><button id="bench-import">Load JSONL</button>
            <input type="file" id="bench-file" hidden accept=".jsonl,.ndjson,.json">
          </div>
          <small>Imports are unverified and stay in this tab. Save live trials before reloading.</small>
        </section>
      </div></div>`;
    const el = name => view.querySelector("#bench-" + name);
    const guide = el("guide"), seed = el("seed"), trial = el("trial"), report = el("report"), status = el("status");
    const start = el("live");
    let choices, controller;
    function commands() {
      drafts[id] = guide.value;
      const args = `--task ${id} --seed ${seed.checkValidity() ? seed.valueAsNumber : 1}` +
        (guide.value.trim() ? " --guide " + quote(guide.value.trim()) : "");
      el("cli").textContent = `python3 agent_bench.py --url http://127.0.0.1:8000/v1 --model MODEL ${args} > trial.jsonl`;
      const command = ["python3","/path/to/agent_bench.py","--mcp","--task",id,"--seed",
        seed.checkValidity() ? String(seed.valueAsNumber) : "1"];
      if (guide.value.trim()) command.push("--guide",guide.value.trim());
      el("mcp").textContent = JSON.stringify({mcp:{servers:{paperlab:{type:"local",codemode:false,
        protocol:"legacy",command}}}},null,2);
      el("prompt").textContent = "Use only paperlab_brief and paperlab_act. Read the brief. " +
        (spec.paper ? `Investigate ${spec.paper}. ${spec.question} Read the relevant section notes and propose a falsifiable prediction. ` :
        "Explain which possibilities your first observation will distinguish. ") +
        "Test it and adapt to the results. Submit within eight actions. Show the evidence, score and one thing the experiment cannot establish.";
    }
    guide.oninput = seed.oninput = commands;
    commands();
    if (typeof offlineBench !== "undefined") el("runner").onclick = e => {
      e.preventDefault();
      download(offlineBench.runner, "agent_bench.py");
    };

    function show() {
      const r = choices[trial.selectedIndex];
      el("export").disabled = !r;
      if (!r) {
        report.textContent = "No recordings available. Load a runner file to see a trace.";
        return;
      }
      status.textContent = "";
      seed.value = r.seed;
      commands();
      const peers = choices.filter(other => other.seed === r.seed && other !== r);
      report.innerHTML = `<div class="bench-score">
        <strong>${percent(r.score)}</strong><span>${r.passed ? "Passed" : r.status === "turn_limit" ? "Turn limit" : "Incomplete checks"}<br>
        ${r.trace.length}/${limit} turns · ${r.seconds.toFixed(1)} s${Number.isInteger(r.tokens) ? ` · ${r.tokens} tokens` : ""}</span></div>
        ${r.context ? `<p>${esc(r.context)}</p>` : ""}
        ${r.hint ? `<blockquote>Reviewer hint<br>${esc(r.hint)}</blockquote>` : ""}
        ${checksHTML(r)}
        ${peers.length ? `<details class="bench-compare"><summary>Compare commands on seed ${r.seed}</summary>
          ${[r,...peers].map(other=>`<p><b>${esc(baseline.includes(other) ? "Recorded" : other.source)} · ${esc(other.model)} · ${other.guided ? "Guided" : "Solo"} · ${percent(other.score)}</b><br>
            <code>${other.trace.map(s=>esc(s.command)).join(" → ")}</code></p>`).join("")}
        </details>` : ""}
        <h3>Commands and observations</h3><ol>${r.trace.map(stepHTML).join("")}</ol>`;
      if (!offline && baseline.includes(r) && r.trace.length > 1) {
        // Keep time to recover if a recording spent all its turns without submitting.
        const startAfter = r.status === "turn_limit" ? 1 : r.trace.length - 1;
        report.insertAdjacentHTML("beforeend", `<label>Take over this recording
          <select data-turn>${r.trace.slice(0,-1).map((step,i)=>`<option value="${i+1}" ${i+1===startAfter?"selected":""}>After ${i+1} · ${esc(step.command)}</option>`).join("")}</select>
          </label><button data-takeover>Play the remaining turns</button>
          <small>The simulation replays the selected commands. No model calls.</small>`);
        report.querySelector("[data-takeover]").onclick = ()=>{
          if (takeover(r, Number(report.querySelector("[data-turn]").value))) mode(true);
          else status.textContent = "Finish your current trial under Play yourself first.";
        };
      }
    }
    function refresh(select) {
      choices = [...baseline, ...runs].filter(r => r.task === id);
      const groups = new Map();
      trial.innerHTML = choices.map((r,i) => {
        const source = baseline.includes(r) ? "Recorded" : r.source;
        const label = `${source} · ${r.model} · ${r.guided ? "Guided" : "Solo"}`;
        if (!groups.has(label)) groups.set(label, []);
        groups.get(label).push(r);
        return `<option value="${i}">${esc(label)} · Seed ${r.seed} · ${percent(r.score)}</option>`;
      }).join("");
      el("summary").innerHTML = Array.from(groups, ([label,group]) => {
        const mean = group.reduce((sum,r)=>sum+r.score,0)/group.length;
        return `<button data-trial="${choices.indexOf(group[0])}"><span>${esc(label)}</span>
          <b>${percent(mean)} mean · ${group.filter(r=>r.passed).length}/${group.length} passed</b><meter min="0" max="1" value="${mean}"></meter></button>`;
      }).join("");
      el("summary").querySelectorAll("button").forEach(b => b.onclick = () => {
        if (controller) return;
        const group = [...groups.values()].find(rows => rows[0] === choices[Number(b.dataset.trial)]);
        trial.selectedIndex = choices.indexOf(group.find(row => row.seed === choices[trial.selectedIndex]?.seed) || group[0]);
        show();
      });
      if (select) trial.selectedIndex = choices.indexOf(select);
      show();
    }
    trial.onchange = show;
    el("export").onclick = () => download(JSON.stringify(choices[trial.selectedIndex])+"\n",id+"-run.jsonl");
    el("import").onclick = () => el("file").click();
    el("file").onchange = async e => {
      const file = e.target.files[0];
      if (!file) return;
      e.target.value = "";
      try {
        if (file.size > 4000000) throw Error();
        const rows = parse(await file.text()).map(r=>({...r,source:"Imported"}));
        if (location.hash !== here || controller) return;
        runs.push(...rows);
        const first = rows.find(r => r.task === id);
        if (!first) location.hash = "#/tasks/benchmarks/" + rows[0].task;
        else refresh(first);
      } catch { status.textContent = "Choose a GymHub v"+version+" JSONL file under 4 MB with up to 400 trials."; }
    };
    const offline = typeof offlineBench !== "undefined";
    function mode(play) {
      el("play").setAttribute("aria-pressed",String(play));
      el("watch").setAttribute("aria-pressed",String(!play));
      el("human").hidden = !play;
      el("agent").hidden = view.querySelector(".bench-results").hidden = play;
    }
    el("play").hidden = offline;
    el("play").onclick = ()=>mode(true);
    el("watch").onclick = ()=>{
      const latest = runs.findLast(r=>r.task === id && r.source === "Practice");
      if (latest && !choices.includes(latest)) refresh(latest);
      mode(false);
    };
    const takeover = !offline && humanPlay(el("human"), id, result=>{
      refresh(result);
      mode(false);
      const compare = report.querySelector(".bench-compare");
      if (compare) compare.open = true;
      trial.focus();
    });
    mode(!offline);
    refresh();
    state.disposers.push(() => controller?.abort());
    if (!start) return;
    const title = start.textContent;
    start.onclick = async () => {
      if (controller) return controller.abort();
      if (!seed.reportValidity()) return;
      el("play").disabled = true;
      controller = new AbortController();
      trial.disabled = seed.disabled = guide.disabled = el("import").disabled = el("export").disabled = true;
      start.textContent = "Stop this run";
      status.textContent = "DeepSeek is choosing a command…";
      report.innerHTML = "<ol></ol>";
      try {
        const response = await api("/api/agent-benchmarks/run", {method:"POST", signal:controller.signal,
          body:JSON.stringify({task:id,seed:seed.valueAsNumber,guidance:guide.value,confirm_paid:true})}, true);
        const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
        let buffer = "";
        while (true) {
          const {value,done} = await reader.read();
          if (done) throw Error("Incomplete trial. No score recorded.");
          const lines = (buffer + value).split("\n");
          buffer = lines.pop();
          for (const line of lines) {
            if (!line) continue;
            const event = JSON.parse(line);
            if (event.error) throw Error(event.error);
            if (event.result) {
              const result = {...event.result,source:"Live"};
              runs.push(result);
              refresh(result);
              return;
            }
            report.querySelector("ol").insertAdjacentHTML("beforeend", stepHTML(event.step));
            status.textContent = `DeepSeek · ${report.querySelectorAll("li").length} of ${limit} turns used`;
          }
        }
      } catch (err) {
        status.textContent = controller.signal.aborted ? "Stopped. No score recorded." : err.message;
      } finally {
        controller = null;
        el("play").disabled = false;
        start.textContent = title;
        trial.disabled = seed.disabled = guide.disabled = el("import").disabled = false;
      }
    };
  }
  return {render, arena, progress, practiceRunner};
})();
