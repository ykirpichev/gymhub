// "Run" below each whole program in a compiled language's lesson. The gym names a playground: a code exercise whose
// solution is a whole program (GYM_MARKDOWN.md, "playground"). A run sends the lesson's program there as an ordinary
// Run job, so it is graded nowhere, recorded nowhere, and isolated like every other run.
const MAIN = /^\s*(?:int|auto) main\s*\(/m;
const OWN_HEADER = /^\s*#include\s+"/m; // one file of several: it can't be compiled alone

// The runner prints each case for a lab. Keep what the program printed, and why it stopped.
export function programOutput(log) {
  const lines = log.split("\n");
  const first = lines.findIndex(line => line.startsWith("── case 1/"));
  if (first < 0) { // it didn't compile: skip the runner's own lines
    return {compiled: !/  compile error$/m.test(log), printed: "", problem: lines.slice(1).filter(line => !line.startsWith(lines[0].split(" ")[0])).join("\n").trim()};
  }
  const printed = [], problem = [];
  let failed = false;
  for (const line of lines.slice(first + 1)) {
    if (line.startsWith("  | ")) printed.push(line.slice(4));
    else if (line === "  |") printed.push("");
    else if (line === "  CRASH" || line === "  The program failed at exit") failed = true;
    else if (failed && line.startsWith("    ")) problem.push(line.slice(4));
  }
  return {compiled: true, printed: printed.join("\n"), problem: problem.join("\n")};
}

function mount(pre, original, gym, slug, lang) {
  const panel = document.createElement("section");
  panel.className = "lesson-program";
  panel.setAttribute("aria-label", "Program");
  panel.innerHTML = `
    <div class="lp-source" hidden></div>
    <div class="lp-bar">
      <button type="button" data-run title="Run (Ctrl or ⌘ + Enter in the editor)">${studioIcon("play")} Run</button>
      <button type="button" data-edit>Edit</button>
      <button type="button" data-stop hidden>Stop</button>
      <button type="button" class="ghost" data-reset hidden>Reset</button>
      <span class="small muted" role="status"></span>
    </div>
    <pre class="lp-output" tabindex="0" aria-label="Program output" hidden></pre>`;
  pre.after(panel);
  const find = selector => panel.querySelector(selector);
  const run = find("[data-run]"), edit = find("[data-edit]"), stop = find("[data-stop]"), reset = find("[data-reset]");
  const status = find('[role="status"]'), output = find(".lp-output");
  let editor = null, jobId = null, pending = false, stopping = false, disposed = false;

  const source = () => editor ? editor.getValue() : original;
  function controls() {
    run.disabled = pending || !source().trim();
    stop.hidden = !pending;
    stop.disabled = stopping;
    reset.hidden = source() === original;
    reset.disabled = pending;
  }
  function show(label, text = "", failed = false) {
    status.textContent = label;
    status.classList.toggle("bad", failed);
    output.textContent = text;
    output.hidden = !text;
  }
  const cancel = () => api(`/api/jobs/${jobId}/cancel`, {method: "POST", keepalive: true}).catch(() => {});

  edit.onclick = () => {
    const host = find(".lp-source");
    host.hidden = false;
    pre.hidden = true;
    edit.hidden = true;
    editor = createPlainEditor(host, {value: original, label: "Program", minHeight: 100, language: () => lang,
      commands: {run: () => { if (!run.disabled) run.click(); }}});
    editor.onDidChangeModelContent(controls);
    editor.focus();
  };
  reset.onclick = () => {
    editor.setValue(original);
    show("");
    controls();
  };
  stop.onclick = () => {
    stopping = true;
    controls();
    show("Stopping…");
    if (jobId) cancel(); // else the request is still in flight: cancelled as soon as it returns
  };
  run.onclick = async () => {
    pending = true;
    stopping = false;
    controls();
    show("Waiting for a machine…");
    try {
      const reply = await api("/api/jobs", {method: "POST", body: JSON.stringify({gym, slug, lang, action: "run", code: source(),
        options: {cases: [{text: ""}], only_custom: true}})});
      jobId = reply.id;
      if (stopping || disposed) cancel();
      else if (reply.warning) show(reply.warning);
      const job = await followJob(jobId, update => {
        if (!stopping && update.status === "running") show("Compiling and running…");
      });
      const {compiled, printed, problem} = programOutput(job.output || "");
      if (stopping || job.status === "cancelled") show("Stopped");
      else if (problem) {
        // The course's own programs are correct, so one that doesn't compile uses a newer C++ version.
        show(compiled ? "The program failed" : source() !== original ? "The program did not compile"
          : "This program needs a newer compiler than the board's machine has. Run it on your computer.", [printed, problem].filter(Boolean).join("\n\n"), true);
      } else if (job.status === "error") show("Could not run", job.output || "", true);
      else show(printed ? "Output" : "The program printed nothing", printed);
    } catch (error) {
      show("Could not run: " + error.message, "", true);
    } finally {
      pending = false;
      jobId = null;
      if (!disposed) controls();
    }
  };
  state.disposers.push(() => {
    disposed = true;
    if (jobId && !stopping) cancel();
    editor?.dispose();
  });
}

export function mountPrograms(lesson, gym, slug) {
  for (const code of lesson.querySelectorAll('pre > code[class*="language-"]')) {
    const lang = code.className.match(/language-(\S+)/)[1];
    if (lang === "cpp" && MAIN.test(code.textContent) && !OWN_HEADER.test(code.textContent)) {
      mount(code.parentElement, code.textContent, gym, slug, lang);
    }
  }
}
