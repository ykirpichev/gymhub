"use strict";

// Recordings are local evidence. Only an explicit, authorized run contacts a model.
const agentBench = (() => {
  const {tasks, version, limit} = agentTasks;
  const labels = {flash:"FlashAttention", scale:"Attention scaling", canary:"Live premiere", beacon:"Balloon recovery"};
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

  async function render(id) {
    if (!Object.hasOwn(tasks,id)) id = "flash";
    const spec = tasks[id];
    const here = location.hash;
    setCrumbs([["Practice","#/tasks"],["Agent benchmarks",null]]);
    if (!baseline) {
      try {
        const data = typeof offlineBench === "undefined" ?
          await (await fetch("/static/agent-runs.jsonl",{cache:"no-cache"})).text() : offlineBench.recordings;
        baseline = parse(data);
      } catch { baseline = []; }
    }
    if (here !== location.hash) return;
    const live = !!state.me?.plan_agent && !state.guest;
    view.innerHTML = `<div class="studio bench">
      <header class="studio-head"><h1>Agent benchmarks</h1><a href="#/tasks">← Practice</a></header>
      <nav aria-label="Benchmark tasks">${Object.keys(tasks).map((key, i) => `<a href="#/tasks/benchmarks/${key}" ${key===id?'aria-current="page"':""}><b>0${i+1}</b> ${labels[key]}</a>`).join("")}</nav>
      <div class="bench-columns">
        <div>
          <section class="bench-brief">
            <div class="studio-kicker">${spec.track} · ${limit} tool calls</div>
            <h2>${esc(spec.title)}</h2><p>${esc(spec.summary)}</p>
            <details><summary>Mission, tools and scoring</summary><p>${esc(spec.brief)}</p>
            <p>Every command costs one turn. Each check counts equally. Submit before the budget runs out or score zero. The explanation is for human review.</p></details>
          </section>
          ${spec.paper ? `<section class="panel">
            <h3>Read with the agent</h3>
            <a href="${spec.url}" target="_blank" rel="noreferrer">${esc(spec.paper)} ↗</a>
            <p>${esc(spec.question)}</p>
            <small>Section notes available to the agent through <code>read</code></small>
            ${Object.entries(spec.notes).map(([key,text])=>`<details><summary>${esc(key)}</summary><p>${esc(text)}</p></details>`).join("")}
          </section>` : ""}
          <section class="panel">
            <h3>Try your own strategy</h3>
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
        <div class="bench-checks">${Object.entries(r.checks).map(([k,v])=>`<div class="${v ? "met":"miss"}">${v?"✓":"✗"} ${esc(k)}</div>`).join("")}</div>
        ${peers.length ? `<details class="bench-compare"><summary>Compare commands on seed ${r.seed}</summary>
          ${[r,...peers].map(other=>`<p><b>${esc(baseline.includes(other) ? "Recorded" : other.source)} · ${esc(other.model)} · ${other.guided ? "Guided" : "Solo"} · ${percent(other.score)}</b><br>
            <code>${other.trace.map(s=>esc(s.command)).join(" → ")}</code></p>`).join("")}
        </details>` : ""}
        <h3>Agent commands and observations</h3><ol>${r.trace.map(stepHTML).join("")}</ol>`;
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
    refresh();
    state.disposers.push(() => controller?.abort());
    if (!start) return;
    const title = start.textContent;
    start.onclick = async () => {
      if (controller) return controller.abort();
      if (!seed.reportValidity()) return;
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
        start.textContent = title;
        trial.disabled = seed.disabled = guide.disabled = el("import").disabled = false;
      }
    };
  }
  return {render};
})();
