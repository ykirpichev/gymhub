// This module is loaded only for the five signed-in project editors.
const gym = "distributed-gpu";
const steps = ["forward", "backward", "train", "text", "resume"].map(s => "dist_transformer_" + s);
const labels = ["Block", "Gradients", "AdamW", "Text", "Restart"];
const names = ["forward_step", "gradient_step", "train_step", "text_step"];
const marker = /^# (?:Project import: .*|Paste .* from milestone \d here\.)$/m;

function combine(starter, previous, index) {
  // Keep any extra helpers, decorators and imports the learner wrote.
  if (!marker.test(starter) || !/^def solve\s*\(/m.test(previous) || marker.test(previous)) return null;
  const source = previous.trim().replace(/^def solve(?=\s*\()/m, "def " + names[index - 1]);
  // Drop duplicate starter imports while preserving any edits around the marker.
  const imports = "import torch\nimport torch.distributed as dist\nimport torch.nn.functional as F\n";
  const before = starter.slice(0, starter.search(marker));
  const prefix = source.includes(imports) ? before.replace(imports, "") : before;
  const after = starter.slice(before.length).replace(marker, () => source);
  return prefix.trim() ? prefix + after : after;
}

function showCurve(host, output) {
  const match = /Training loss: ([0-9. ]+)\r?\nSample: ([^\n]*)/.exec(output);
  if (!match) return;
  const values = match[1].trim().split(/ +/).map(Number);
  if (values.length < 2 || values.length > 512 || !values.every(Number.isFinite)) return;
  const min = Math.min(...values), spread = Math.max(...values) - min || 1;
  const points = values.map((v, i) => [2 + i * 276 / (values.length - 1), 48 - 44 * (v - min) / spread]);
  host.innerHTML = `<strong>Training loss · ${values[0]} → ${values.at(-1)}</strong>
    <svg viewBox="0 0 280 52" aria-label="Loss over ${values.length} updates" role="img">
      <polyline fill="none" stroke="currentColor" stroke-width="2" points="${points.join(" ")}"/>
    </svg><span></span>`;
  host.querySelector("span").textContent = "Sample · " + match[2];
}

async function download(model, checkpoint) {
  const response = await fetch("/static/transformer_run.py");
  if (!response.ok) throw new Error("Launcher unavailable");
  const launcher = await response.text();
  if (!launcher.startsWith("# GymHub")) throw new Error("Invalid launcher");
  const source = [model.getValue(), "\n\n_CHECKPOINTS = ", checkpoint ? "True" : "False", "\n", launcher];
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(source, {type:"text/plain"}));
  a.download = "transformer.py";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}

export async function mount(host, problem, model, output) {
  const index = steps.indexOf(problem.slug);
  if (index < 0 || !host.isConnected || model.isDisposed?.()) return;
  const panel = document.createElement("section");
  panel.className = "transformer-project";
  panel.innerHTML = `<div><strong>Transformer project</strong><span>${index+1} / 5</span></div>
    <nav aria-label="Project milestones"></nav>
    <div class="project-note" role="status"></div><div class="project-actions"></div>
    <div class="project-curve"></div>`;
  host.replaceChildren(panel);
  const note = panel.querySelector(".project-note");
  const live = () => panel.isConnected && !model.isDisposed?.();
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
  }).catch(() => {}); // Progress is optional when the outline is offline.
  const curve = panel.querySelector(".project-curve");
  panel.onJob = job => {
    if (job.slug !== problem.slug) return;
    if (job.action === "test" && job.ok) passed(index);
    if (index === 3) showCurve(curve, job.output || "");
  };
  if (index === 3 && output?.id === "output") showCurve(curve, output.textContent);
  function button(label, action) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "ghost small-button";
    b.textContent = label;
    b.onclick = action;
    panel.querySelector(".project-actions").append(b);
    return b;
  }
  if (index >= 3) button("Download transformer.py", async () => {
    try { await download(model, index === 4); }
    catch { note.textContent = "Download failed. Try again when connected."; }
  });
  note.textContent = "Drafts stay in this browser. Save to continue on another device.";
  if (!index || !marker.test(model.getValue())) return;
  const prior = steps[index - 1];
  const starter = problem.starters.python;
  const original = model.getValue();
  function insert(source, label, automatic = false) {
    if (!live()) return;
    const code = model.getValue();
    if (automatic && (code !== original || code !== starter)) return false;
    const merged = combine(code, source, index);
    if (!merged) {
      note.textContent = "Keep the import comment and a top-level solve function in the previous file.";
      return false;
    }
    model.setValue(merged);
    note.textContent = `Imported your ${label} from step ${index}. Changes here are independent.`;
    panel.querySelector("[data-import]")?.remove();
    return true;
  }
  try {
    const data = await api(`/api/gyms/${gym}/problems/${prior}`);
    if (!live()) return;
    const job = data.jobs.find(j => j.action === "test" && j.ok && j.lang === "python" && j.has_code);
    const draft = readDraft(gym, prior, "python")?.code || data.problem.current?.python;
    let code;
    if (job) {
      try { code = (await api(`/api/jobs/${encodeURIComponent(job.id)}/code`)).code; }
      catch { /* An expired submission may still have a saved draft. */ }
      if (code && insert(code, "passing code", true)) return;
    }
    if (!live()) return;
    const source = code || (draft !== data.problem.starters.python && draft);
    if (!marker.test(model.getValue())) return;
    if (!source || !combine(model.getValue(), source, index)) {
      note.textContent = `Finish step ${index} to bring your helpers into the starter, or add them here.`;
      return;
    }
    const label = code ? "passing code" : "draft";
    note.textContent = `Your step ${index} ${label} is available. Import replaces just the import comment.`;
    button(`Import ${label}`, () => insert(source, label)).dataset.import = prior;
  } catch {
    if (live()) note.textContent = "Could not load your earlier work. Retry by reopening this step.";
  }
}
