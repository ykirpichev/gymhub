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
    <pre class="project-diff" hidden></pre><div class="project-curve" aria-live="polite"></div>`;
  host.replaceChildren(panel);
  const note = panel.querySelector(".project-note");
  const curve = panel.querySelector(".project-curve");
  const actions = panel.querySelector(".project-actions");
  const history = panel.querySelector(".project-history");
  const live = () => panel.isConnected && !model.isDisposed?.();
  const key = `gymhub:transformer:${state.me.user.uid}:${problem.slug}`;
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
      showMetrics(curve, row.output || "");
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
  if (index === 6) button(actions, "Run project", () => {
    const run = document.getElementById(output.id === "output" ? "btn-run" : "ide-run");
    if (output.id === "ide-output" && model !== state.editor?.getModel?.()) {
      note.textContent = "Select the recovery file in the editor first.";
      return;
    }
    run?.click();
  });
  note.textContent = "Drafts stay in this browser. Save to continue on another device.";
  panel.onJob = (job, source) => {
    if (job.slug !== problem.slug || !["run", "test"].includes(job.action)) return;
    curve.replaceChildren();
    if (!["done","error","cancelled","failed"].includes(job.status)) return;
    if (job.action === "test" && job.ok) passed(index);
    if (source != null) remember(job.ok ? "Passed" : "Failed", source, job);
    if (job.ok && source === model.getValue()) showMetrics(curve, job.output || "");
  };
  const last = versions().find(v => v.id && v.code === model.getValue());
  if (last?.label === "Passed") showMetrics(curve, last.output || "");
  const changed = () => {
    if (!live()) { subscription?.dispose(); return; }
    curve.replaceChildren();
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
    const data = await api(`/api/gyms/${gym}/problems/${prior}`);
    if (!live()) return;
    const job = data.jobs.find(j => j.action === "test" && j.ok && j.lang === "python" && j.has_code);
    const draft = readDraft(gym, prior, "python")?.code ?? data.problem.current?.python;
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
