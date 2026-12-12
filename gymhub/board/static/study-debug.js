import {snapshot} from "./study-tools.js";

// Live stops in JSPI browsers and recorded steps elsewhere share a timeline.
// Moving backwards only selects an immutable snapshot. It never re-runs code.
export function mountDebugger(host, send, showGraph) {
  host.innerHTML = `<div class="scratch-bar"><b>Debugger</b><span class="small muted"></span></div>
    <pre class="trace-source"></pre><div class="viz-controls">
      <button type="button">Back</button><button type="button" class="primary">Step</button>
      <button type="button">Continue</button><button type="button">Close</button>
    </div><div class="trace-position" role="status"></div>
    <div class="trace-state"></div><pre class="trace-output"></pre>`;
  const [back, next, resume, close] = host.querySelectorAll("button");
  const code = host.querySelector(".trace-source");
  const info = host.querySelector(".trace-position");
  const vars = host.querySelector(".trace-state");
  const output = host.querySelector(".trace-output");
  const status = host.querySelector(".scratch-bar span");
  let timeline, position, paused, done, recorded, source, running;
  function reset() {
    host.hidden = true;
    paused = running = false;
    timeline = [];
    source = [];
    code.replaceChildren();
    vars.replaceChildren();
    output.textContent = "";
  }
  function controls() {
    const atEnd = position >= timeline.length-1;
    back.disabled = position < 1 || running;
    next.disabled = running || (atEnd && !paused);
    next.textContent = atEnd && paused ? "Step" : "Next";
    resume.hidden = !paused;
    close.hidden = !done;
  }
  function draw() {
    const frame = timeline[position];
    if (!frame) return;
    showGraph(frame.preview);
    status.textContent = (done ? "Replay" : paused ? "Paused" : "Tracing") + " · " + (position+1) + " / " + timeline.length;
    const line = frame.line;
    info.textContent = frame.end ? (frame.failed ? "Stopped on error" : "After execution") :
      `Before line ${line} · ${frame.function === "<module>" ? "top level" : frame.function}`;
    if (timeline.length > 160) info.textContent += " · First 160 stops and final state";
    if (recorded && done) info.textContent += " · This browser uses recorded steps";
    const start = Math.max(0, (line || source.length)-6);
    code.replaceChildren();
    for (let i=start; i<Math.min(source.length, start+13); i++) {
      const row = document.createElement("span");
      row.className = i+1 === line ? "current-line" : "";
      row.textContent = `${String(i+1).padStart(3)}  ${source[i].slice(0,600)}\n`;
      code.append(row);
    }
    const current = code.querySelector(".current-line");
    code.scrollTop = current ? current.offsetTop - code.clientHeight/2 : code.scrollHeight;
    const entries = new Map();
    const tuple = xs => "(" + xs.join(", ") + (xs.length === 1 ? "," : "") + ")";
    for (const [name,value] of Object.entries(frame.scalars || {})) {
      if (typeof value === "string") entries.set(name,value);
    }
    for (const x of snapshot(frame.preview).items) {
      const lines = [`${x.dtype} · shape ${tuple(x.shape)}`,
        `Strides ${tuple(x.strides)} ${x.torch ? "elements" : "bytes"}`];
      if (x.shared.length) lines.push("Shares memory with " + x.shared.join(", "));
      if (x.possible.length) lines.push("May overlap " + x.possible.join(", "));
      if (x.torch && x.requiresGrad) lines.push("grad = " + (typeof x.grad === "string" ? x.grad : "None"));
      if (x.values) lines.push(x.values.slice(0,4).map(row => "[" + row.join(" ") + "]").join("\n") + (x.shape.slice(-2).some((n,i) => n > (i || x.shape.length === 1 ? 8 : 4)) ? " …" : ""));
      entries.set(x.name, lines.join("\n"));
    }
    vars.innerHTML = entries.size ? `<dl>${[...entries].map(([name,value]) =>
      `<dt>${esc(name)}</dt><dd>${esc(value)}</dd>`).join("")}</dl>` : "No variables to show yet.";
    if (frame.preview?.truncated) vars.append("Showing the first 12 arrays and tensors.");
    output.textContent = frame.output || "";
    output.hidden = !output.textContent;
    controls();
  }
  function start(text) {
    reset();
    done = recorded = false;
    running = true;
    position = -1;
    source = text.split("\n");
    host.hidden = false;
    info.textContent = "Preparing the first step…";
    status.textContent = "";
    controls();
    host.scrollIntoView({block:"nearest"});
  }
  function stop(frame, live) {
    if (host.hidden || done || timeline.length >= 160 || !Number.isInteger(frame?.line)) return false;
    timeline.push(frame);
    paused = !!live;
    recorded = !live;
    running = !paused;
    if (paused || timeline.length === 1) {
      position = timeline.length - 1;
      draw();
      if (timeline.length === 1) host.scrollIntoView({block:"nearest"});
    }
    return true;
  }
  function finish(data) {
    if (host.hidden) return;
    done = true;
    running = paused = false;
    timeline.push({end:true, failed:data.failed, preview:data.preview, scalars:data.scalars,
      output:String(data.output || "").slice(-1200)});
    position = recorded ? 0 : timeline.length - 1;
    draw();
  }
  function proceed(action) {
    paused = false;
    running = true;
    status.textContent = "Running…";
    controls();
    send(action);
  }
  back.onclick = () => { position--; draw(); };
  next.onclick = () => {
    if (position < timeline.length-1) { position++; draw(); }
    else if (paused) proceed("step");
  };
  resume.onclick = () => proceed("continue");
  close.onclick = () => { showGraph(timeline.at(-1)?.preview); reset(); };
  reset();
  return {start, stop, finish, reset};
}
