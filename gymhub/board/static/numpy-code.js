import {session} from "./scratchpad.js";

function preview(id, result) {
  if (id === "image") {
    const image = (label, pixels) => `<figure><figcaption>${label} · ${pixels.length} × ${pixels.length}</figcaption>
      <div style="grid-template-columns:repeat(${pixels.length},1fr)">${pixels.flat().map(x =>
        `<i style="background:rgb(${Number(x)} ${Number(x)} ${Number(x)})"></i>`).join("")}</div></figure>`;
    return `<div class="np-images">${image("Input",result.before)}${image("Your filter",result.after)}</div>`;
  }
  if (id === "network") {
    return "<small>First check · class probabilities for each example</small>" + result.sample.map(row =>
      `<div class="np-probs">${row.map((x,i) => `<span style="flex:${Number(x)}" title="Class ${i} · ${(x*100).toFixed(1)}%"></span>`).join("")}</div>
        <small>${row.map((x,i)=>`Class ${i} · ${(x*100).toFixed(1)}%`).join(" / ")}</small>`).join("");
  }
  if (id === "recommend") {
    return `<b>First check · top picks</b><ol>${result.sample.map(i=>`<li>Movie ${Number(i)}</li>`).join("")}</ol>`;
  }
  return `<small>First check · output</small><pre>${esc(JSON.stringify(result.sample))}</pre>`;
}

function raceBars({base,candidate,speed}) {
  const line = (label, time) => `<div><span>${label}</span><i style="width:${Math.max(1,100*time/Math.max(base,candidate))}%"></i>
    <b>${time.toFixed(3)} ms</b></div>`;
  return `<div class="np-race"><strong>${speed.toFixed(2)}× baseline speed</strong>
    ${line("Loop",base)}${line("Yours",candidate)}
    <small>Median of five timed batches after warmup in this browser. Lower time wins.</small></div>`;
}

// Reuse the same opaque-origin Python sandbox as the scratchpad. No board jobs,
// code uploads, or account grades. The checks and local records are for practice.
export function coding(host, id, task, grade, key) {
  const race = task.mode === "Speed battle";
  const timed = task.mode === "Interview";
  const draftKey = key + ":draft:" + id;
  let value;
  try { value = localStorage.getItem(draftKey); } catch {}
  const label = race ? "Run speed test" : "Run checks";
  host.innerHTML = `<p>${esc(task.prompt)}</p><pre>${esc(task.example)}</pre>
    ${timed ? '<div class="np-actions"><button data-start class="primary">Start 10-minute interview</button><strong role="timer">10:00</strong></div>' : ""}
    <section data-code ${timed ? "hidden" : ""}>
      <div class="np-actions"><b>Python · NumPy as np</b><button data-reset>Reset code</button></div>
      <div data-editor></div>
      <div class="np-actions"><button data-run class="primary">${label}</button><span class="muted" data-status role="status"></span></div>
      <small class="muted">Runs in this browser. The first run downloads Python and NumPy. <span data-draft></span></small>
      <div data-report></div>
    </section>
    ${task.follow ? `<form hidden><label for="np-follow">Follow-up · ${esc(task.follow)}</label>
      <div class="np-actions"><input id="np-follow" type="number" step="any" required><button class="primary">Check answer</button></div></form>` : ""}`;
  const get = selector => host.querySelector(selector);
  const run = get("[data-run]"), reset = get("[data-reset]"), status = get("[data-status]");
  const report = get("[data-report]"), follow = get("form");
  const feedback = host.parentElement.querySelector(".np-feedback");
  const editor = createPlainEditor(get("[data-editor]"), {value:value ?? task.starter,
    minHeight:150, label:"Your NumPy solution", language:() => "python", commands:{run:() => run.click()}});
  let worker, busy = false, timeout, timer, deadline, started;
  function save() {
    // A passing report belongs only to the source that produced it.
    if (!busy) {
      report.replaceChildren();
      feedback.replaceChildren();
      status.textContent = "";
    }
    try {
      localStorage.setItem(draftKey, editor.getValue());
      get("[data-draft]").textContent = "Draft saved here.";
    } catch { get("[data-draft]").textContent = "Draft could not be saved."; }
  }
  editor.onDidChangeModelContent(save);
  reset.onclick = () => {
    if (editor.getValue() !== task.starter && confirm("Replace your code with the starter?")) {
      editor.setValue(task.starter);
      save();
    }
  };
  function stop(message) {
    clearTimeout(timeout);
    worker?.close();
    worker = null;
    busy = false;
    editor.textarea.readOnly = reset.disabled = false;
    status.textContent = message;
    run.textContent = label;
  }
  function tick() {
    const remaining = Math.max(0, Math.ceil((deadline-Date.now())/1000));
    get('[role="timer"]').textContent = Math.floor(remaining/60)+":"+String(remaining%60).padStart(2,"0");
    if (!remaining) {
      clearInterval(timer);
      stop("Time is up. Your draft is still here.");
      run.disabled = reset.disabled = editor.textarea.readOnly = true;
      feedback.replaceChildren();
      if (follow) follow.hidden = true;
      get("[data-start]").hidden = false;
      get("[data-start]").textContent = "Retry interview";
      return false;
    }
    return true;
  }
  if (timed) get("[data-start]").onclick = () => {
    started = Date.now();
    deadline = started + task.minutes*60000;
    timer = setInterval(tick, 500);
    tick();
    get("[data-start]").hidden = true;
    get("[data-code]").hidden = false;
    status.textContent = report.textContent = "";
    run.disabled = reset.disabled = editor.textarea.readOnly = false;
    editor.textarea.focus();
  };
  if (follow) follow.onsubmit = e => {
    e.preventDefault();
    if (timed && !tick()) return;
    const ok = Number(get("input").value) === task.answer;
    if (ok) {
      clearInterval(timer);
      follow.hidden = true;
    }
    grade(ok, get("input").value, ok ? task.explain : "Recheck the quantities in the follow-up.", task.follow, {started});
  };
  function receive(data) {
    if (!busy || !host.isConnected || (timed && !tick())) return;
    if (data.stage) {
      status.textContent = data.stage;
      clearTimeout(timeout);
      timeout = setTimeout(() => stop("Stopped after 20 seconds. Check for slow loops."),20000);
      return;
    }
    if (data.error || data.failed) return stop(String(data.error || data.output).slice(-500)+" Try again.");
    let result;
    try { result = JSON.parse(data.output); } catch { return stop("No result. Try again."); }
    if (!result || typeof result.ok !== "boolean") return stop("Invalid result. Try again.");
    clearTimeout(timeout);
    busy = false;
    status.textContent = "";
    run.textContent = label;
    editor.textarea.readOnly = reset.disabled = false;
    if (race && result.ok) {
      if (![result.base,result.candidate,result.speed].every(x => Number.isFinite(x) && x>0)) return stop("Timing unavailable. Try again.");
      report.innerHTML = raceBars(result);
    } else if (result.ok) {
      report.innerHTML = preview(id, result);
    }
    if (result.ok && follow) {
      run.disabled = reset.disabled = editor.textarea.readOnly = true;
      status.textContent = result.message;
      feedback.replaceChildren();
      follow.hidden = false;
      get("input").focus();
      return;
    }
    const won = result.ok && (!race || result.speed>1);
    const note = !result.ok ? result.message : won ? result.message+" "+task.why :
      "Correct output. The loop was faster. Reduce temporary arrays and try again.";
    grade(won, result.ok ? "Passed numeric checks" : "Code check failed", note, task.prompt, {speed:result.speed});
  }
  run.onclick = async () => {
    if (busy) return stop("Stopped.");
    if (timed && (!started || !tick())) return;
    busy = true;
    editor.textarea.readOnly = reset.disabled = true;
    run.textContent = "Stop";
    report.textContent = "";
    feedback.replaceChildren();
    status.textContent = "Preparing Python and NumPy…";
    timeout = setTimeout(() => stop("Python could not start. Check your connection and retry."),90000);
    const active = worker ?? session(host, receive);
    const fresh = !worker;
    worker = active;
    try {
      const response = await fetch("/static/numpy-checks.py", {credentials:"omit"});
      if (!response.ok) throw Error("Could not load checks.");
      const helper = await response.text();
      if (active !== worker || !busy) return;
      const source = `exec(${JSON.stringify(helper)})\nprint(lab_check(${JSON.stringify(id)}, ${JSON.stringify(editor.getValue())}))`;
      if (fresh) await active.start({source});
      else active.send({source});
    } catch (e) { if (worker === active) stop(e.message); }
  };
  state.disposers.push(() => {
    clearInterval(timer);
    clearTimeout(timeout);
    worker?.close();
    worker = null;
    editor.dispose();
  });
}
