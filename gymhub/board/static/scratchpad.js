// Pyodide exposes JS to Python. Put its worker in a sandbox without
// allow-same-origin so pasted code cannot access the board's credentials or
// storage. The frame contains fixed markup. Source only travels over a port.
const frameHTML = `<!doctype html>
  <meta http-equiv="Content-Security-Policy" content="default-src 'none';
    script-src 'unsafe-inline' 'unsafe-eval' blob: https://cdn.jsdelivr.net/pyodide/v0.29.3/full/;
    worker-src blob:; connect-src https://cdn.jsdelivr.net/pyodide/v0.29.3/full/
    https://celsowm.github.io/torch-pyodide/runtime/0.0.84/runtime.mjs https://files.pythonhosted.org/packages/">
  <script>
    // Pinned to the same torch-pyodide release as the worker's wheel.
    let torch, methods;
    async function tensorCall({method, args}) {
      if (method === "init") {
        if (!await navigator.gpu?.requestAdapter()) throw Error("Enable WebGPU in a supported browser.");
        const response = await fetch("https://celsowm.github.io/torch-pyodide/runtime/0.0.84/runtime.mjs",
          {integrity:"sha256-IUKRu4vlhRGJxzVbfm1+JfWCj4Ve4wxOi5KbpExqYQ4=", credentials:"omit"});
        const url = URL.createObjectURL(new Blob([await response.arrayBuffer()], {type:"text/javascript"}));
        try {
          const {TorchPyodideRuntime} = await import(url);
          torch = new TorchPyodideRuntime();
          methods = Object.getOwnPropertyNames(TorchPyodideRuntime.prototype).filter(m => m !== "constructor");
          return methods;
        } finally { URL.revokeObjectURL(url); }
      }
      if (!methods?.includes(method)) throw Error("Unknown torch operation");
      return torch[method](...args);
    }
    onmessage = ({source, data, ports}) => {
      if (source !== parent) return;
      const port = ports[0];
      try {
        const url = URL.createObjectURL(new Blob([data], {type:"text/javascript"}));
        const worker = new Worker(url);
        worker.onerror = event => port.postMessage({error:event.message || "Python could not start."});
        worker.onmessage = ({data, ports}) => {
          const reply = ports[0];
          if (!reply) return port.postMessage(data);
          tensorCall(data).then(value => reply.postMessage({value})).catch(e => reply.postMessage({error:e.message}));
        };
        port.onmessage = event => worker.postMessage(event.data);
      } catch (e) { port.postMessage({error:e.message}); }
    };
  </script>`;

async function readAsset(name) {
  const response = await fetch("/static/" + name);
  if (!response.ok) throw new Error("Could not load " + name);
  return response.text();
}

export function session(host, receive) {
  const frame = document.createElement("iframe");
  frame.hidden = true;
  frame.sandbox = "allow-scripts";
  const {port1, port2} = new MessageChannel();
  port1.onmessage = ({data}) => receive(data);
  const loaded = new Promise(resolve => { frame.onload = resolve; });
  frame.srcdoc = frameHTML;
  host.append(frame);
  return {
    async start(request) {
      const [worker, helper] = await Promise.all([readAsset("scratch-worker.js"), readAsset("scratch.py"), loaded]);
      if (request.examples) {
        // The opaque worker cannot fetch board URLs itself. Send only the two
        // public comparison modules, never a grader or an authenticated request.
        const modules = await Promise.all(["compare.py", "examples.py"].map(async name => {
          const response = await fetch("/browser/" + name, {credentials: "omit"});
          if (!response.ok) throw new Error("Unable to load Python examples.");
          return [name, await response.text()];
        }));
        request = {...request, modules};
      }
      if (!frame.isConnected) return;
      frame.contentWindow.postMessage(worker, "*", [port2]);
      port1.postMessage({...request, helper});
    },
    send(request) { port1.postMessage(request); },
    resume(action) { port1.postMessage({action}); },
    close() { port1.close(); frame.remove(); },
  };
}

import {mountExplorer} from "./study-api.js";
import {mountGraph} from "./study-graph.js";
import {mountDebugger} from "./study-debug.js";
import {mountInspector, mountPrediction, snapshot} from "./study-tools.js";
import {mountVisuals} from "./study-visuals.js";
import {highlightPython} from "./python-highlight.js";

function mountEditorControls(host, editor) {
  const area = editor.textarea;
  area.id = "scratch-code";
  bindResizeGrip(host.querySelector("#scratch-grip"), area, "scratchpad height", {
    horizontal: true, min: 120,
    total: () => window.innerHeight,
    limit: height => Math.max(120, Math.floor(height * .8)),
    apply(value) {
      host.classList.toggle("scratch-auto", !value);
      if (value) area.style.setProperty("--scratch-height", value);
      // A short draft's scrollHeight still includes the manual minimum until it's removed.
      else if (area.style.removeProperty("--scratch-height")) editor.layout();
    },
  });

  const toggle = host.querySelector("#scratch-numbers");
  const key = "gymhub:scratch:line-numbers";
  toggle.checked = !matchMedia("(max-width: 640px)").matches;
  try {
    const saved = localStorage.getItem(key);
    if (saved !== null) toggle.checked = saved === "1";
  } catch {}
  const gutter = document.createElement("div");
  gutter.className = "scratch-lines";
  gutter.setAttribute("aria-hidden", "true");
  const lines = document.createElement("span");
  gutter.append(lines);
  area.before(gutter);
  highlightPython(editor);
  let count = 0;
  function scroll() {
    lines.style.transform = `translateY(${-area.scrollTop}px)`;
  }
  function update() {
    gutter.hidden = !toggle.checked;
    if (gutter.hidden) return;
    const next = area.value.split("\n").length;
    if (next !== count) {
      count = next;
      gutter.style.width = Math.max(2, String(count).length) + "ch";
      lines.textContent = Array.from({length:count}, (_, i) => i + 1).join("\n");
    }
    scroll();
  }
  toggle.onchange = () => {
    try { localStorage.setItem(key, toggle.checked ? "1" : "0"); } catch {}
    update();
  };
  area.addEventListener("scroll", scroll);
  editor.onDidChangeModelContent(update);
  update();
}

// Keep scratch runs out of submission notifications and course review tracking.
// A Stop or navigation can race the initial POST. Cancel even if the ID arrives later.
function modalRun({gym, slug}, target, source, receive) {
  let id, closed = false, timer;
  const cancel = () => api(`/api/jobs/${id}/cancel`, {method:"POST", keepalive:true}).catch(() => {});
  async function poll() {
    const job = await api(`/api/jobs/${id}`);
    if (closed) return;
    if (["done","error","cancelled"].includes(job.status)) {
      closed = true;
      receive({output:job.output || (job.ok ? "Done." : "Run stopped."), failed:!job.ok});
    } else {
      receive({stage:job.output || (job.status === "queued" ? "Waiting for Modal…" : "Starting sandbox…")});
      timer = setTimeout(() => poll().catch(fail), 1000);
    }
  }
  function close() {
    clearTimeout(timer);
    if (!closed && id) cancel();
    closed = true;
  }
  function fail(error) {
    if (closed) return;
    close();
    receive({failed:true, output:error.message || "Modal run failed. Try Browser."});
  }
  api("/api/jobs", {method:"POST", body:JSON.stringify({gym, slug, action:"scratch", lang:"python", code:source, target})})
    .then(job => {
      id = job.id;
      return closed ? cancel() : poll();
    }).catch(fail);
  return {close};
}

export function mountScratchpad(host, value, title, onOutput, exercise) {
  host.innerHTML = `<div class="scratch-bar"><h2>Python scratchpad</h2>
      <div class="scratch-bar">
        <label class="scratch-number-toggle"><input type="checkbox" id="scratch-numbers" aria-controls="scratch-code">Line numbers</label>
        <button type="button" id="scratch-reset" disabled title="Clear variables and output, keep your code">Reset session</button>
      </div></div>
    <div id="scratch"></div>
    <div id="scratch-grip"></div>
    <div class="scratch-bar">
      <button type="button" class="primary" id="scratch-run">Run</button>
      <span class="small muted scratch-key">${/Mac|iPhone|iPad/.test(navigator.platform) ? "⌘" : "Ctrl+"}Enter</span>
      <label class="scratch-runtime">Run on
        <select id="scratch-run-on" aria-label="Run on" disabled><option value="">Browser</option></select>
      </label>
      <button type="button" id="scratch-ask" hidden>Ask about line</button>
      <details class="menu scratch-more">
        <summary>More <span aria-hidden="true">▾</span></summary>
        <div>
          <button type="button" id="scratch-debug">Debug</button>
          <button type="button" id="scratch-predict">Predict</button>
          <hr>
          <button type="button" aria-controls="scratch-api">API explorer</button>
          <button type="button" aria-controls="scratch-viz">Visualize arrays &amp; gradients</button>
          <button type="button" aria-controls="scratch-packages">Python packages</button>
        </div>
      </details>
    </div>
    <p class="small muted" id="scratch-remote" hidden></p>
    <section class="scratch-debugger" hidden></section>
    <form class="scratch-prediction" hidden></form>
    <div class="scratch-result">
      <div class="scratch-bar"><h3>Output</h3>
        <button type="button" id="scratch-explain" hidden>Explain error</button></div>
      <details class="ran-example" hidden><summary>Example source</summary><pre></pre>
        <button type="button">Edit in scratchpad</button></details>
      <div class="prediction-feedback" role="status" hidden><b></b><span></span></div>
      <pre id="scratch-output" role="status">Run the code or select a few lines to see their values here.</pre>
    </div>
    <details class="scratch-variables"><summary>Variables</summary><div></div></details>
    <details class="study-graph"><summary>PyTorch computation graph</summary><div></div></details>
    <details class="scratch-tool api-explorer" id="scratch-api" name="scratch-tool"><summary>API explorer</summary><div></div></details>
    <details class="scratch-tool study-visuals" id="scratch-viz" name="scratch-tool"><summary>Visualize arrays &amp; gradients</summary><div></div></details>
    <details class="scratch-tool small muted" id="scratch-packages" name="scratch-tool"><summary>Python packages &amp; torch preview</summary>
      <p>NumPy is ready as <code>np</code>. In Browser, variables stay until you leave this step, change runtimes or reset.</p>
      <p>The first browser run downloads Python and NumPy. Import other packages available in Pyodide as needed.</p>
      <p>Use <code>import torch</code> to try a subset of PyTorch with torch-pyodide. Requires WebGPU and a compatible browser. Some APIs and results differ from native PyTorch.</p>
    </details>
    <p id="scratch-status" class="small muted" role="status">${host.closest(".lesson-tools") ? "Draft lasts until you leave this lesson." : "Draft saved in this browser. No submissions."}</p>`;
  const runButton = host.querySelector("#scratch-run");
  const reset = host.querySelector("#scratch-reset");
  const output = host.querySelector("#scratch-output");
  const runtime = new Map();
  const editor = createPlainEditor(host.querySelector("#scratch"), {
    label:"Private scratchpad", language:() => "python", runtime, value, commands:{run},
  });
  mountEditorControls(host, editor);
  const area = editor.textarea;
  area.placeholder = "a = np.arange(12).reshape(3, 4)\na.shape\na.T";
  const askLine = host.querySelector("#scratch-ask");
  const explain = host.querySelector("#scratch-explain");
  const example = host.querySelector(".ran-example");
  const visuals = mountVisuals(host.querySelector(".study-visuals"), title, insert, predict);
  const variables = mountInspector(host.querySelector(".scratch-variables"), visuals.showArray);
  const prediction = mountPrediction(host, execute, title);
  const predictButton = host.querySelector("#scratch-predict");
  const debugButton = host.querySelector("#scratch-debug");
  const graph = mountGraph(host.querySelector(".study-graph"), insert, debug, editor, title);
  const trace = mountDebugger(host.querySelector(".scratch-debugger"), action => {
    limit(20);
    active.resume(action);
  }, graph.update);
  let active = null, busy = false, timer, lastSource = "", tutor, documentation, remote;
  mountExplorer(host.querySelector(".api-explorer"), {runExample, insert, predict, lookup});

  const runOn = host.querySelector("#scratch-run-on");
  const remoteNote = host.querySelector("#scratch-remote");
  runOn.title = "Runs in this browser without a worker.";
  function updatePill() {
    if (state.guest) return;
    state.scratchRuntime = runOn.value ? "Modal · " + runOn.value : "Browser · Python";
    renderRunnerPill();
  }
  updatePill();
  if (!state.guest && state.me?.can_run && exercise?.gym && exercise.slug) {
    const params = new URLSearchParams({...exercise, lang:"python", scratch:"true"});
    api("/api/run-targets?" + params).then(({scratch, choices}) => {
      if (!host.isConnected || !scratch) return;
      const choice = choices.find(item => item.kind === "cloud" && item.target?.cloud);
      if (!choice) {
        runOn.add(Object.assign(new Option("Modal unavailable", ""), {disabled:true}));
        runOn.title = "Browser Python is available. No Modal sandbox is available for this step.";
        label();
        return;
      }
      const device = choice.target.cloud;
      const option = new Option("Modal · " + device + (choice.blocked ? " (limit reached)" : ""), device);
      option.disabled = Boolean(choice.blocked);
      option.title = choice.blocked || choice.hardware;
      runOn.add(option);
      runOn.title = choice.blocked || "Choose Browser or a fresh Modal sandbox for each run.";
      remoteNote.textContent = `${choice.hardware}. Run sends the selected code or draft to a fresh Modal sandbox. Variables reset each run. Debug and Predict use Browser.`;
      label();
    }).catch(() => { runOn.title = "Couldn’t check Modal availability. Browser Python is available."; });
  }
  runOn.onchange = () => {
    remoteNote.hidden = !runOn.value;
    updatePill();
    stop(runOn.value ? "Run to start a fresh Modal sandbox." : "Run to start a browser session.");
  };
  function useBrowser() {
    if (runOn.value) {
      runOn.value = "";
      runOn.onchange();
    }
  }

  function lookup(name) {
    if (busy) return Promise.reject(new Error("Finish the current run first."));
    useBrowser();
    busy = true;
    reset.disabled = debugButton.disabled = predictButton.disabled = true;
    label();
    prepare();
    return new Promise(resolve => {
      documentation = resolve;
      dispatch({lookup:name});
    });
  }

  function reveal() {
    const tools = host.closest(".lesson-tools");
    if (tools) tools.open = true;
  }

  function enableTutor(ask) {
    tutor = ask;
    askLine.hidden = false;
    askLine.onclick = () => {
      const {value, selectionStart:start, selectionEnd:end} = area;
      const selected = value.slice(start, end) || value.split("\n")[value.slice(0, start).split("\n").length - 1];
      if (selected.trim()) ask("What does this code do?", selected);
      else area.focus();
    };
    explain.onclick = () => ask("Why did this fail and how can I fix it?",
      lastSource.slice(-900) + "\n\n" + output.textContent.slice(-1000));
  }

  function label() {
    runOn.disabled = busy || runOn.options.length === 1;
    askLine.textContent = area.selectionStart !== area.selectionEnd ? "Ask about selection" : "Ask about line";
    runButton.textContent = busy ? "Stop" : area.selectionStart !== area.selectionEnd ? "Run selection" : "Run";
  }
  area.addEventListener("selectionchange", label);
  area.addEventListener("select", label);
  area.addEventListener("input", label);

  function show(text, failed = false) {
    output.textContent = text;
    output.classList.toggle("failed", failed);
    output.scrollTop = 0;
    // An expanded chat or a tall draft can push the result below the panel.
    const clipped = output.getBoundingClientRect().bottom - host.getBoundingClientRect().bottom;
    if (clipped > 0) host.scrollTop += clipped + 16;
  }

  function finish() {
    clearTimeout(timer);
    busy = false;
    reset.disabled = !active;
    predictButton.disabled = debugButton.disabled = false;
    label();
  }

  function stop(message, failed = false) {
    remote?.close();
    remote = null;
    active?.close();
    active = null;
    runtime.clear();
    documentation?.(message);
    documentation = null;
    explain.hidden = true;
    example.hidden = true;
    prediction.start();
    trace.reset();
    variables.update(snapshot());
    visuals.update();
    graph.update();
    finish();
    show(message, failed);
  }

  function limit(seconds) {
    clearTimeout(timer);
    timer = setTimeout(() => stop(`Stopped after ${seconds} seconds. Session reset. Your code is still here.`), seconds * 1000);
  }

  function prepare() {
    // The first load downloads the Python runtime and NumPy. The worker starts
    // a separate 20-second execution limit once those downloads finish.
    if (active) return limit(90);
    clearTimeout(timer);
    timer = setTimeout(() => stop("Python couldn’t finish downloading. Check your connection and run again.", true), 300000);
  }

  function receive(data) {
    if (!busy) return;
    if (documentation && !data.error) {
      if (data.stage) return;
      documentation(data.documentation || data.output || "No documentation available.");
      documentation = null;
      finish();
    } else if (data.trace) {
      if (!trace.stop(data.trace, data.live)) return;
      if (data.live) limit(600);
      output.textContent = data.live ? "Paused. Choose Step or Continue." : "Recording steps…";
    } else if (data.error) {
      stop(data.error + "\nSession reset. Check your connection or try again.", true);
    } else if (data.stage) {
      show(data.stage);
      if (data.stage === "Running…") limit(20);
    } else {
      finish();
      graph.update(data.preview);
      trace.finish(data);
      explain.hidden = !tutor || !data.failed;
      const values = snapshot(data.preview);
      runtime.clear();
      for (const [name, entry] of Object.entries(data.completions || {}).slice(0,128)) {
        if (!Array.isArray(entry) || !/^[a-zA-Z]\w{0,99}$/.test(name)) continue;
        const [type, names] = entry;
        if (typeof type !== "string" || typeof names !== "string" || names.length > 96000) continue;
        runtime.set(name, {type:type.slice(0,100), members:names.split(" ",1536).filter(s => /^[a-zA-Z]\w{0,99}$/.test(s))});
      }
      variables.update(values);
      visuals.update(values);
      prediction.finish(String(data.output || ""), values, data.failed);
      show(data.output || "Done. Type a variable or expression to see its value.", data.failed);
      if (!data.failed && data.output) onOutput?.();
    }
  }

  function run(snippet) {
    execute(snippet ?? (area.value.slice(area.selectionStart, area.selectionEnd) || area.value), snippet);
  }

  function predict(snippet) {
    reveal();
    if (busy) return output.scrollIntoView({block:"nearest"});
    useBrowser();
    const source = snippet ?? (area.value.slice(area.selectionStart, area.selectionEnd) || area.value);
    if (!source.trim()) return area.focus();
    prediction.open(source, snippet);
  }

  function execute(source, snippet, guess, debug = false) {
    if (busy) {
      output.scrollIntoView({block:"nearest"});
      return;
    }
    if (!source.trim()) { area.focus(); return; }
    if (debug || guess) useBrowser();
    prediction.start(guess);
    predictButton.disabled = debugButton.disabled = true;
    if (debug) trace.start(source);
    else trace.reset();
    lastSource = source;
    explain.hidden = true;
    example.hidden = !snippet;
    example.open = false;
    example.querySelector("pre").textContent = snippet || "";
    busy = true;
    label();
    reset.disabled = true;
    if (runOn.value) {
      show("Requesting Modal sandbox…");
      limit(120);
      remote = modalRun(exercise, {cloud:runOn.value}, source, data => {
        if (data.stage) return show(data.stage);
        remote = null;
        receive(data);
      });
      return;
    }
    show(active ? "Preparing imports…" : "Loading Python and NumPy in your browser… The first download can take a few minutes.");
    prepare();
    dispatch({source, debug});
  }

  function dispatch(request) {
    if (active) return active.send(request);
    const current = session(host, receive);
    active = current;
    current.start(request).catch(error => {
      if (active === current) receive({error:error.message});
    });
  }

  function runExample(code) {
    reveal();
    run(code);
    output.scrollIntoView({block:"nearest"});
  }

  function insert(code) {
    reveal();
    const before = area.value.trim() ? area.value + "\n\n" : "";
    editor.setValue(before + code);
    area.focus();
    area.setSelectionRange(before.length, area.value.length);
    area.scrollTop = area.scrollHeight;
    label();
  }

  example.querySelector("button").onclick = () => insert(lastSource);
  function debug(snippet) {
    reveal();
    execute(snippet ?? (area.value.slice(area.selectionStart, area.selectionEnd) || area.value), snippet, null, true);
  }
  const more = host.querySelector(".scratch-more");
  const summary = more.querySelector("summary");
  more.ontoggle = () => {
    if (more.open) more.querySelector("div").scrollIntoView({block:"nearest"});
  };
  more.onkeydown = event => {
    if (event.key === "Escape") {
      more.open = false;
      summary.focus();
    }
  };
  const dismiss = event => {
    if (!more.contains(event.target)) more.open = false;
  };
  document.addEventListener("click", dismiss);
  state.disposers.push(() => document.removeEventListener("click", dismiss));
  more.querySelector("div").onclick = event => {
    const button = event.target.closest("button");
    if (!button) return;
    more.open = false;
    summary.focus({preventScroll:true});
    if (button === debugButton) return debug();
    if (button === predictButton) return predict();
    const panel = host.querySelector("#" + button.getAttribute("aria-controls"));
    panel.open = true;
    panel.querySelector("summary").focus({preventScroll:true});
    panel.scrollIntoView({block:"nearest"});
  };
  runButton.onclick = () => busy ? stop(remote ? "Cancellation requested." : "Stopped. Session reset.") : run();
  reset.onclick = () => stop("Session reset. Run your code to start again.");
  state.disposers.push(() => {
    clearTimeout(timer);
    remote?.close();
    active?.close();
    editor.dispose();
    if (!state.guest) {
      delete state.scratchRuntime;
      renderRunnerPill();
    }
  });
  requestAnimationFrame(() => {
    if (host.isConnected && typeof mistakeBook !== "undefined") mistakeBook.resume((source, kind, target) => {
      reveal();
      prediction.open(source, source, {kind, target});
    });
  });
  return {editor, insert, runExample, predict, debug, enableTutor};
}
