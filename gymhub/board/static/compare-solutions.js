"use strict";

// Keep the reviewed snapshot, even if the learner edits the file while Coach responds.
// Opening a suggestion never submits code. Both jobs use the same Run on selection.
function compareSolutions({gym, slug, lang, original, alternative, select}) {
  const target = runOnTarget(select, "bench");
  const dialog = document.createElement("dialog");
  dialog.className = "solution-compare";
  dialog.setAttribute("aria-labelledby", "compare-title");
  dialog.innerHTML = `
    <header><div><h2 id="compare-title">Compare performance</h2>
      <div class="muted small">${esc(slug)} · ${esc(lang)} · ${esc(target && select.selectedOptions[0]?.textContent || "Auto")}</div>
    </div><button class="ghost" data-close aria-label="Close comparison">✕</button></header>
    <p>Check the proposed file before running it. Local runners can execute code with your permissions.
      Two temporary jobs use your usual compute allowance. Your editor, progress and scores stay unchanged.</p>
    <div class="compare-grid">${["Original", "Alternative"].map((name, i) => `
      <section>
        <h3>${name}</h3>
        <strong>Ready</strong>
        <dl class="compare-memory"></dl>
        <div class="compare-stats"></div>
        <label>${i ? "Proposed file · editable" : "Reviewed file · read only"}
          <textarea aria-label="${name} code" spellcheck="false" autocapitalize="off" wrap="off" ${i ? "" : "readonly"}></textarea>
        </label>
        <details hidden><summary>Temporary run output</summary><pre></pre></details>
      </section>`).join("")}</div>
    <p role="status"></p>
    <details class="memory-note" hidden><summary>How memory is measured</summary><div></div></details>
    <footer><button data-stop hidden>Cancel run</button><button class="primary" data-run>Run both</button></footer>`;
  document.body.append(dialog);
  const q = selector => dialog.querySelector(selector);
  const sides = Array.from(dialog.querySelectorAll("section"));
  const [left, right] = dialog.querySelectorAll("textarea");
  left.value = original;
  right.value = alternative;
  const status = q('[role="status"]'), run = q("[data-run]"), stop = q("[data-stop]");
  let active = null;
  const note = q(".memory-note");
  const results = [];
  function reset() {
    status.textContent = "Compare median runtime over 7 runs and peak memory. Both files must pass the tests.";
    results.length = 0;
    note.hidden = true;
    note.open = false;
    for (const side of sides) {
      side.querySelector("strong").textContent = "Ready";
      side.querySelector(".compare-memory").replaceChildren();
      side.querySelector(".compare-stats").textContent = "";
      side.querySelector("details").hidden = true;
      side.querySelector("details").open = false;
      side.querySelector("pre").textContent = "";
    }
    run.disabled = !right.value.trim() || left.value.trim() === right.value.trim();
    if (run.disabled) status.textContent = "Enter a different, complete alternative file to compare.";
  }
  right.oninput = reset;
  reset();

  async function cancel(attempt) {
    if (!attempt.id) return;
    try {
      await api("/api/jobs/" + attempt.id + "/cancel", {method:"POST"});
    } catch {
      attempt.cancelFailed = true;
    }
  }
  function stopRun() {
    if (!active || active.stopped) return;
    active.stopped = true;
    stop.disabled = true;
    status.textContent = "Stopping comparison…";
    active.cancelling = cancel(active);
  }
  stop.onclick = stopRun;
  q("[data-close]").onclick = dispose;
  dialog.oncancel = stopRun;
  dialog.onclose = () => {
    stopRun();
    dialog.remove();
    const index = state.disposers.indexOf(dispose);
    if (index >= 0) state.disposers.splice(index, 1);
  };
  function dispose() { stopRun(); dialog.close(); }
  state.disposers.push(dispose);

  async function measure(attempt, side, code, machine) {
    const title = side.querySelector("strong"), stats = side.querySelector(".compare-stats");
    title.textContent = "Queuing…";
    const {id, warning} = await api("/api/jobs", {method:"POST",
      body:JSON.stringify({gym, slug, lang, code, action:"compare", target:machine})});
    attempt.id = id;
    if (attempt.stopped) { await cancel(attempt); return; }
    // Independent of the editor's submission listener and its completion notifications.
    while (!attempt.stopped) {
      const job = await api("/api/jobs/" + id);
      if (attempt.stopped) return;
      if (["done", "error", "cancelled"].includes(job.status)) {
        attempt.id = null;
        const timing = job.measurement;
        const passed = job.status === "done" && job.ok;
        results.push(job);
        showMemory(sides, results, note);
        title.textContent = !passed ? (job.status === "done" ? "Failed checks" : "Run stopped")
          : timing ? timing.ms.toFixed(4) + " ms" : "No timing";
        const range = timing && `Passed · Range ${timing.min}–${timing.max} ms`;
        stats.textContent = [range, job.host, job.hardware].filter(Boolean).join(" · ");
        side.querySelector("pre").textContent = job.output || "No output.";
        side.querySelector("details").hidden = false;
        if (!passed || !timing) side.querySelector("details").open = true;
        return job;
      }
      title.textContent = job.status === "queued" ? "Queued" : "Running…";
      stats.textContent = job.host || warning || "";
      await new Promise(resolve => setTimeout(resolve, 800));
    }
  }

  run.onclick = async () => {
    if (active) return;
    reset();
    const attempt = active = {id:null, stopped:false};
    right.readOnly = run.disabled = true;
    stop.hidden = stop.disabled = false;
    try {
      status.textContent = "Testing and timing the original…";
      const a = await measure(attempt, sides[0], original, target);
      if (attempt.stopped) return;
      if (a.status !== "done") {
        status.textContent = "The original job stopped. Check its output before retrying.";
        return;
      }
      status.textContent = "Testing and timing the alternative…";
      // Pin Auto to the first worker when possible. Pool and cloud targets
      // still need their own routing rules, so verify the final hosts below.
      const machine = target || (a.via ? {pool_machine:a.host} :
        a.runner && !a.hardware?.includes("Modal") ? {runner:a.runner} : null);
      const b = await measure(attempt, sides[1], right.value, machine);
      if (attempt.stopped) return;
      status.textContent = compareTimings(a, b);
      run.textContent = "Run again";
    } catch (error) {
      if (!attempt.stopped) await cancel(attempt);
      status.textContent = error.message;
    } finally {
      if (attempt.stopped || attempt.cancelFailed) {
        await attempt.cancelling;
        if (attempt.stopped) status.textContent = "Comparison stopped.";
        if (attempt.cancelFailed) status.textContent += " Could not confirm cancellation. The current job may still finish.";
      }
      for (const side of sides) {
        if (side.querySelector("details").hidden) side.querySelector("strong").textContent = "Stopped";
      }
      active = null;
      right.readOnly = run.disabled = false;
      stop.hidden = true;
    }
  };
  dialog.showModal();
}

const memoryMetrics = {
  python: ["Python peak", "Peak allocations traced during a separate call on the first benchmark input or a pass over the tests. Includes returned data. Prepared inputs and some native library allocations are excluded."],
  cuda: ["Extra CUDA peak", "Peak additional memory allocated through PyTorch on the active GPU during a separate pass. Excludes prepared buffers, cached free memory and direct CUDA allocations."],
  rss: ["Peak process RAM", "Highest resident memory of the process, including inputs and runtime overhead. Python includes grading and test setup. Compiled solutions include the test harness and exclude compilation."]
};

function formatPeak(bytes) {
  if (bytes == null) return "Unavailable";
  const units = ["B", "KiB", "MiB", "GiB", "TiB"];
  const index = Math.min(units.length - 1, Math.floor(Math.log2(Math.max(1, bytes)) / 10));
  return Number((bytes / 1024 ** index).toFixed(2)) + " " + units[index];
}

function showMemory(sides, results, note) {
  const keys = Object.keys(memoryMetrics).filter(key => results.some(job => job.measurement?.peak_bytes?.[key] != null));
  const explanation = note.querySelector("div");
  explanation.replaceChildren();
  note.hidden = !keys.length;
  for (const key of keys) {
    const line = document.createElement("p");
    line.textContent = memoryMetrics[key][0] + " — " + memoryMetrics[key][1];
    explanation.append(line);
  }
  sides.forEach((side, index) => {
    const list = side.querySelector(".compare-memory");
    list.replaceChildren();
    for (const key of keys.length ? keys : ["unknown"]) {
      const bytes = results[index]?.measurement?.peak_bytes?.[key];
      const label = document.createElement("dt"), value = document.createElement("dd");
      label.textContent = memoryMetrics[key]?.[0] || "Peak memory";
      value.textContent = results[index] ? formatPeak(bytes) : "Pending";
      if (bytes != null) value.title = bytes.toLocaleString() + " bytes";
      list.append(label, value);
    }
  });
}

function memoryChange(x, y) {
  const key = Object.keys(memoryMetrics).find(k => x.peak_bytes?.[k] != null && y.peak_bytes?.[k] != null);
  if (!key) return "No matching memory measurements.";
  const before = x.peak_bytes[key], after = y.peak_bytes[key];
  const label = memoryMetrics[key][0];
  if (before === after) return label + " was unchanged.";
  const difference = Math.abs(after - before);
  const percent = before ? (100 * difference / before).toFixed(1) : null;
  const amount = !before || percent === "0.0" ? formatPeak(difference) : percent + "%";
  return `${label} was ${amount} ${after < before ? "lower" : "higher"}.`;
}

function compareTimings(a, b) {
  const x = a.measurement, y = b.measurement;
  if (!a.ok || !b.ok) return "Both versions must pass before comparing speed. Check the run output.";
  if (!x || !y) return "Missing timing data. Check the run output and use a runner that supports this benchmark.";
  if (!a.host || a.host !== b.host || a.runner !== b.runner || a.hardware !== b.hardware ||
      a.tests_hash !== b.tests_hash || a.bundle?.version !== b.bundle?.version || x.kind !== y.kind || x.runs !== y.runs) {
    return "The machines or workloads differ. Choose one machine in Run on and retry.";
  }
  const memory = memoryChange(x, y);
  if (!x.ms || !y.ms) return "At least one time is below the timer’s precision. " + memory;
  const basis = x.kind === "suite" ? "built-in test suite" : "benchmark input";
  const delta = (y.ms / x.ms - 1) * 100;
  const change = Math.abs(delta) < 0.1 ? "Median times are within 0.1%."
    : `The alternative took ${Math.abs(delta).toFixed(1)}% ${delta < 0 ? "less" : "more"} time.`;
  const overlap = x.min <= y.max && y.min <= x.max ? " The ranges overlap. Repeat to check consistency." : "";
  return `${change} Median of ${x.runs} runs · ${basis}.${overlap} ${memory}`;
}
