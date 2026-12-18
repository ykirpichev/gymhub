// Loaded only by signed-in milestone editors. No reference code is sent to this module.
const gym = "distributed-gpu";
const steps = ["forward", "backward", "train", "text", "resume", "profile", "recover"].map(s => "dist_transformer_" + s);
const labels = ["Block", "Gradients", "AdamW", "Text", "Restart", "Profile", "Recovery"];
const names = ["forward_step", "gradient_step", "train_step", "text_step", "checkpoint", "profile_step"];
const marker = /^# (?:Project import: .*|Paste .* from milestone \d here\.)$/m;

function combine(current, previous, index) {
  if (!/^def solve\s*\(/m.test(previous) || marker.test(previous)) return null;
  const source = previous.trim().replace(/^def solve(?=\s*\()/m, "def " + names[index - 1]);
  const start = `# Begin imported step ${index}`, end = `# End imported step ${index}`;
  const imported = [start, source, end].join("\n");
  if (marker.test(current)) {
    const imports = "import torch\nimport torch.distributed as dist\nimport torch.nn.functional as F\n";
    const pos = current.search(marker);
    const before = current.slice(0, pos);
    const prefix = source.includes(imports) ? before.replace(imports, "") : before;
    return prefix + current.slice(pos).replace(marker, () => imported);
  }
  // Refresh only the named section. A v8 file without boundaries stays intact.
  const a = current.indexOf(start), b = current.indexOf(end);
  if (a < 0 || b <= a) return null;
  return current.slice(0, a) + imported + current.slice(b + end.length);
}

function showMetrics(host, output) {
  host.replaceChildren();
  const series = name => {
    const text = output.match(new RegExp(name + " loss: ([0-9. ]+)"))?.[1];
    const values = text?.trim().split(/ +/).map(Number) || [];
    return values.length <= 512 && values.every(Number.isFinite) ? values : [];
  };
  const train = series("Training"), val = series("Validation");
  if (train.length > 1) {
    const all = [...train, ...val];
    const min = Math.min(...all), range = Math.max(...all) - min || 1;
    const points = arr => arr.map((v, i) => [3 + i * 274 / (arr.length - 1), 65 - 60 * (v - min) / range]).join(" ");
    host.innerHTML = `<strong>Training loss · ${train[0]} → ${train.at(-1)}</strong>
      ${val.length > 1 ? `<div>Validation · ${val[0]} → ${val.at(-1)} · best at step ${val.indexOf(Math.min(...val))}</div>` : ""}
      <svg viewBox="0 0 280 70" role="img" aria-label="Loss before each update. Solid training, dashed validation.">
        <polyline fill="none" stroke="currentColor" stroke-width="2" points="${points(train)}"/>
        ${val.length > 1 ? `<polyline stroke-dasharray="5 3" fill="none" stroke="var(--text)" stroke-width="2" points="${points(val)}"/>` : ""}
      </svg>`;
  }
  const lines = output.split("\n").map(s => s.replace(/^Rank 0: /,""));
  for (const line of new Set(lines.filter(s => /^(Sample:|Profile \d+ ranks:|Resumed |Recovered )/.test(s)).slice(0, 5))) {
    const row = document.createElement("div");
    row.textContent = line.replace("Sample: ", "Sample · ");
    host.append(row);
  }
}

// Only compare complete jobs with the same fixed Gloo workload. The numerical
// checks run on the worker. These lines describe the measurements for display.
function readBenchmarks(output) {
  const rows = new Map();
  for (const [, text] of output.matchAll(/BENCHMARK (\{[^\n]{1,400}\})/g)) {
    try {
      const r = JSON.parse(text);
      if (![1,2,3].includes(r.ranks) || r.tokens !== 180 ||
          !Number.isInteger(r.slow) || r.slow < 0 || r.slow >= r.ranks ||
          !Number.isSafeInteger(r.memory) || r.memory <= 0 ||
          !Number.isFinite(r.share) || r.share < 0 || r.share > 100 ||
          !Array.isArray(r.rates) || r.rates.length !== 3 ||
          !r.rates.every(x => Number.isFinite(x) && x > 0)) continue;
      const [min, rate, max] = r.rates.slice().sort((a,b) => a-b);
      rows.set(r.ranks, {...r, min, rate, max});
    } catch { /* Incomplete line while the worker is streaming. */ }
  }
  if (rows.size !== 3) return [];
  return [1,2,3].map(n => ({...rows.get(n), efficiency:100*rows.get(n).rate/(n*rows.get(1).rate)}));
}

function showExperiment(host, output, versions, recovery) {
  host.replaceChildren();
  const rows = readBenchmarks(output);
  if (!rows.length) return;
  const previous = versions.filter(v => v.label === "Passed" && v.output && v.output !== output)
    .map(v => ({at:v.at, rows:readBenchmarks(v.output)})).filter(v => v.rows.length);
  host.innerHTML = `<div class="project-bench">
    <strong>Benchmark comparison</strong>
    <small>CPU · Gloo · 3 trials × 180 tokens · median rate</small>
    <div class="project-actions">
      <select aria-label="Benchmark metric">
        <option value="rate">Throughput · tokens/s</option>
        <option value="efficiency">Scaling efficiency · %</option>
        <option value="share">Time in reductions · %</option>
        <option value="memory">Persistent memory · bytes/rank</option>
      </select>
      <select aria-label="Compare benchmark with"><option value="">Current run only</option></select>
    </div>
    <div class="project-bars"></div>
    <label>Memory budget per rank
      <select aria-label="Memory budget per rank"><option value="0">Any</option><option>16 KiB</option><option>10 KiB</option><option>6 KiB</option><option>4 KiB</option></select>
    </label>
    <div class="project-choice"></div>
    <small>Memory includes weights and both AdamW moments. Timing includes waiting for peers. Compare runs on similar hardware.</small>
  </div>`;
  const [metric, compare, limit] = host.querySelectorAll("select");
  previous.forEach((v,i) => compare.add(new Option("Compare with " + v.at, i)));
  compare.hidden = !previous.length;
  const bars = host.querySelector(".project-bars");
  const fmt = n => n.toLocaleString(undefined, {maximumFractionDigits:1});
  function draw() {
    bars.replaceChildren();
    const field = metric.value;
    const older = previous[compare.value]?.rows || [];
    const budget = parseInt(limit.value, 10) * 1024;
    const fits = row => !budget || row.memory <= budget;
    const scale = Math.max(...[...rows, ...older].map(r => r[field]), 0.001);
    for (const [i, row] of rows.entries()) {
      const old = older[i]?.[field];
      const value = row[field];
      const item = document.createElement("div");
      item.className = "project-reading";
      const title = document.createElement("div");
      const number = document.createElement("b");
      number.textContent = fmt(value) + (["share","efficiency"].includes(field) ? "%" : "");
      title.append(row.ranks + (i ? " ranks" : " rank"), number);
      item.append(title);
      for (const n of [value, old]) {
        if (n == null) continue;
        const bar = document.createElement("div");
        bar.style.width = (100*n/scale) + "%";
        item.append(bar);
      }
      const detail = document.createElement("small");
      const label = {rate:`Range ${fmt(row.min)}–${fmt(row.max)} tokens/s`,
        efficiency:"Relative to one worker", share:`Slowest worker · rank ${row.slow}`,
        memory:`${fmt(row.memory / 1024)} KiB per worker`}[field];
      detail.textContent = label + (fits(row) ? "" : " · over budget");
      if (old != null) {
        const unit = ["share", "efficiency"].includes(field) ? " pp" : "";
        const delta = value === old ? "unchanged" : (value > old ? "+" : "−") + fmt(Math.abs(value-old)) + unit;
        detail.textContent += ` · Previous ${fmt(old)} (${delta})`;
      }
      item.append(detail);
      bars.append(item);
    }
    const best = rows.filter(fits).sort((a,b) => b.rate-a.rate)[0];
    host.querySelector(".project-choice").textContent = best
      ? `Fastest within budget · ${best.ranks} ${best.ranks === 1 ? "worker" : "workers"} at ${fmt(best.rate)} tokens/s`
      : "No measured configuration fits this budget.";
  }
  metric.onchange = compare.onchange = limit.onchange = draw;
  draw();
  if (recovery && ["2->3","3->2"].every(pair =>
      output.includes(`VERIFIED ${pair} windows=16 weights=ok moments=ok losses=ok sample=ok`))) {
    const report = document.createElement("div");
    report.className = "project-verification";
    report.innerHTML = `<strong>Project verified · 2 → 3 and 3 → 2 ranks</strong>
      <div>✓ Trained and saved checkpoints</div>
      <div>✓ Interrupted step 8 and rejected damaged step 6</div>
      <div>✓ Restarted from step 4 and replayed 16 windows</div>
      <div>✓ Matched weights, AdamW moments, losses and text</div>`;
    host.prepend(report);
  }
}

async function download(code, milestone) {
  const response = await fetch("/static/transformer_run.py");
  if (!response.ok) throw new Error("Launcher unavailable");
  const launcher = await response.text();
  if (!launcher.startsWith("# GymHub")) throw new Error("Invalid launcher");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([code, `\n\n_MILESTONE = ${milestone}\n`, launcher], {type:"text/plain"}));
  a.download = "transformer.py";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}

function compare(host, before, after) {
  const a = before.split("\n"), b = after.split("\n");
  let start = 0, end = 0;
  while (start < Math.min(a.length, b.length) && a[start] === b[start]) start++;
  while (end < Math.min(a.length, b.length)-start && a.at(-1-end) === b.at(-1-end)) end++;
  host.textContent = before === after ? "No changes." : [
    `Changes from line ${start+1}`,
    ...a.slice(start, a.length-end).map(s => "- " + s),
    ...b.slice(start, b.length-end).map(s => "+ " + s),
  ].join("\n");
  host.hidden = false;
}

export async function mount(host, problem, model, output) {
  const index = steps.indexOf(problem.slug);
  if (index < 0 || !host.isConnected || model.isDisposed?.()) return;
  const panel = document.createElement("section");
  panel.className = "transformer-project";
  panel.innerHTML = `<div><strong>Transformer project</strong><span>${index+1} / ${steps.length}</span></div>
    <nav aria-label="Project milestones"></nav>
    <div class="project-import"></div>
    <div class="project-actions"></div>
    <div class="project-note" role="status"></div>
    <details class="project-history"><summary>Versions &amp; runs</summary>
      <div class="project-actions"></div><pre hidden></pre>
      <small>Last 12 versions on this browser. Use Save to sync your working file.</small>
    </details>
    <pre class="project-diff" hidden></pre><div class="project-curve" aria-live="polite"></div>
    <div class="project-experiment" aria-live="polite"></div>`;
  host.replaceChildren(panel);
  const note = panel.querySelector(".project-note");
  const curve = panel.querySelector(".project-curve");
  const actions = panel.querySelector(".project-actions");
  const history = panel.querySelector(".project-history");
  const live = () => panel.isConnected && !model.isDisposed?.();
  const key = state.guest ? `gymhub:guest:v1:transformer:${problem.slug}` : `gymhub:transformer:${state.me.user.uid}:${problem.slug}`;
  const links = steps.map((slug, i) => {
    const a = document.createElement("a");
    a.href = courseHref(gym, slug) + (location.hash.match(/\/in\/[\w-]+$/)?.[0] || "");
    a.textContent = labels[i];
    if (i === index) a.setAttribute("aria-current", "step");
    panel.querySelector("nav").append(a);
    return a;
  });
  function passed(i, changed = false) {
    links[i].textContent = (changed ? "↻ " : "✓ ") + labels[i];
    links[i].title = changed ? "Grader updated. Submit again to confirm." : "Passed";
  }
  courseOutline(gym).then(({problems}) => {
    for (const [i, slug] of steps.entries()) {
      const status = problems.find(p => p.slug === slug)?.status;
      if (status?.solved) passed(i, status.changed);
    }
  }).catch(() => {});
  function button(parent, label, action) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "ghost small-button";
    b.textContent = label;
    b.onclick = action;
    parent.append(b);
    return b;
  }

  function versions() {
    try { return JSON.parse(localStorage.getItem(key) || "[]"); }
    catch { return []; }
  }
  const experiment = panel.querySelector(".project-experiment");
  function results(output) {
    showMetrics(curve, output);
    if (index >= 5) showExperiment(experiment, output, versions(), index === 6);
  }
  function remember(label, code, job) {
    const rows = versions();
    if (job?.id && rows.some(r => r.id === job.id)) return true;
    rows.unshift({label, code, id:job?.id, at:new Date().toLocaleString(), output:job?.output?.slice(-4096)});
    try { localStorage.setItem(key, JSON.stringify(rows.slice(0,12))); }
    catch { note.textContent = "Storage is full. Save your code before replacing it."; return false; }
    renderHistory();
    return true;
  }
  function renderHistory() {
    const rows = versions();
    const list = history.querySelector("div"), preview = history.querySelector("pre");
    list.replaceChildren();
    preview.hidden = true;
    if (!rows.length) return;
    const select = document.createElement("select");
    select.setAttribute("aria-label","Local version");
    rows.forEach((row, i) => select.add(new Option(row.label + " · " + row.at, i)));
    select.onchange = () => { preview.hidden = true; };
    list.append(select);
    button(list, "Compare", () => compare(preview, model.getValue(), rows[select.value].code));
    button(list, "Restore", () => {
      const row = rows[select.value];
      if (row.code !== model.getValue() && !remember("Before restore", model.getValue())) return;
      model.setValue(row.code);
      results(row.label === "Passed" ? row.output || "" : "");
      note.textContent = "Restored " + row.at + ". Save to sync this version.";
    });
    button(list, "Run details", () => {
      preview.textContent = rows[select.value].output || "No output for this version.";
      preview.hidden = false;
    });
  }
  renderHistory();
  button(actions, "Snapshot", () => {
    if (remember("Snapshot", model.getValue())) note.textContent = "Snapshot saved in Versions & runs.";
  });
  if (index >= 3) button(actions, "Download transformer.py", async () => {
    const code = model.getValue();
    if (marker.test(code)) { note.textContent = "Import the previous step before downloading."; return; }
    try { await download(code, index+1); }
    catch { note.textContent = "Download failed. Try again when connected."; }
  });
  if (index >= 5) button(actions, index === 6 ? "Verify project" : "Benchmark project", () => {
    if (marker.test(model.getValue())) {
      note.textContent = "Import the previous step before running your assembled project.";
      return;
    }
    const run = document.getElementById(output.id === "output" ? "btn-run" : "ide-run");
    if (output.id === "ide-output" && model !== state.editor?.getModel?.()) {
      note.textContent = "Select the current milestone file in the editor first.";
      return;
    }
    if (!run || run.disabled) {
      note.textContent = "Run is unavailable. Check the runner status.";
      return;
    }
    run.click();
  });
  note.textContent = "Drafts stay in this browser. Save to continue on another device.";
  panel.onJob = (job, source) => {
    if (job.slug !== problem.slug || !["run", "test"].includes(job.action)) return;
    curve.replaceChildren();
    experiment.replaceChildren();
    if (!["done","error","cancelled","failed"].includes(job.status)) {
      if (index >= 5) note.textContent = job.status === "queued" ? "Waiting for a worker…" :
        (index === 6 ? "Running benchmarks and both restart drills…" : "Measuring one, two and three workers…");
      return;
    }
    if (job.action === "test" && job.ok) passed(index);
    const stored = source != null && remember(job.ok ? "Passed" : "Failed", source, job);
    if (source !== model.getValue()) {
      if (index >= 5) note.textContent = "This result belongs to another version. Run the current draft to compare.";
      return;
    }
    if (job.ok) results(job.output || "");
    if (index >= 5 && stored) note.textContent = !job.ok ? "Check the run output for the first failing check." :
      (!experiment.childElementCount || (index === 6 && !experiment.querySelector(".project-verification")))
        ? "Run all built-in cases to get a complete project report." : "Results for this version · saved in Versions & runs.";
  };
  const last = versions().find(v => v.id && v.code === model.getValue());
  if (last?.label === "Passed") results(last.output || "");
  const changed = () => {
    if (!live()) { subscription?.dispose(); return; }
    curve.replaceChildren();
    if (experiment.childElementCount) note.textContent = "Draft changed. Run again to refresh the comparison.";
    experiment.replaceChildren();
    panel.querySelector(".project-diff").hidden = true;
  };
  const subscription = model.onDidChangeContent?.(changed) || model.onDidChangeModelContent?.(changed);
  if (!index) return;
  const prior = steps[index-1];
  const original = model.getValue();
  const imports = panel.querySelector(".project-import");
  const diff = panel.querySelector(".project-diff");
  function insert(source, label, automatic = false) {
    if (!live()) return;
    const code = model.getValue();
    if (automatic && (code !== original || code !== problem.starters.python)) return false;
    const merged = combine(code, source, index);
    if (!merged || code === merged) {
      note.textContent = merged ? "Already up to date." : "Keep the import comment or the imported step boundaries.";
      return false;
    }
    if (!automatic && !remember("Before import", code)) return false;
    model.setValue(merged);
    note.textContent = `Imported your ${label} from step ${index}. Changes here are independent.`;
    diff.hidden = true;
    return true;
  }
  try {
    const data = state.guest ? {jobs:[], problem:{starters:{}}} : await api(`/api/gyms/${gym}/problems/${prior}`);
    if (!live()) return;
    const job = data.jobs.find(j => j.action === "test" && j.ok && j.lang === "python" && j.has_code);
    const draft = state.guest ? guestPractice.read("draft:" + gym + "/" + prior) : readDraft(gym, prior, "python")?.code ?? data.problem.current?.python;
    let code;
    if (job) {
      try { code = (await api(`/api/jobs/${encodeURIComponent(job.id)}/code`)).code; }
      catch { /* A saved draft can outlive the job. */ }
    }
    if (!live()) return;
    const choices = [];
    if (code) choices.push(["passing code", code]);
    if (draft && draft !== data.problem.starters.python && draft !== code) choices.push(["draft", draft]);
    if (!choices.length) {
      if (marker.test(original)) note.textContent = `Finish step ${index} to bring your helpers into the starter, or add them here.`;
      return;
    }
    const changedTests = data.tests_changed?.python;
    if (choices.length === 1 && code && !changedTests && insert(code, "passing code", true)) return;
    if (!marker.test(model.getValue()) && !model.getValue().includes(`# Begin imported step ${index}`)) return;
    const detail = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = `Import from step ${index}`;
    detail.append(summary);
    detail.open = marker.test(model.getValue());
    imports.append(detail);
    if (changedTests) note.textContent = "The previous grader changed. Check your earlier work before importing.";
    else if (choices.length > 1) note.textContent = "Your draft differs from the passing version. Compare before importing.";
    for (const [label, source] of choices) {
      const row = document.createElement("div");
      row.className = "project-actions";
      detail.append(row);
      button(row, "Compare " + label, () => {
        const current = model.getValue();
        compare(diff, current, combine(current, source, index) || current);
      });
      button(row, "Import " + label, () => { if (insert(source, label)) detail.open = false; });
    }
  } catch {
    if (live()) note.textContent = "Could not load earlier work. Reopen this step to retry.";
  }
}
