import {decorateEditor} from "./plain-highlight.js";
import {paintRattle} from "./rattle-language.js";

// A lesson is a standalone main.rt. Keep its draft and output separate from
// the solve editor, the learner's saved workspace and the Mark as read action.
export function mountRattleLesson(host, original, slug) {
  const key = `gymhub:rattle-lesson:${state.me?.user?.uid}:${slug}`;
  let value = original;
  try {
    const draft = JSON.parse(sessionStorage.getItem(key));
    if (draft?.original === original && typeof draft.value === "string") value = draft.value;
  } catch {}

  const panel = document.createElement("section");
  panel.className = "rattle-example";
  panel.setAttribute("aria-label", "Rattle example");
  panel.innerHTML = `
    <div class="rt-bar">
      <strong class="mono">main.rt</strong>
      <span class="rt-edited small muted"></span>
      <span class="small muted rt-shortcut">Ctrl+Space for suggestions</span>
      <button type="button" class="small-button ghost" data-reset>Reset</button>
      <a class="small" download="main.rt">Download main.rt</a>
    </div>
    <div class="rt-source"></div>
    <div class="rt-bar">
      <button type="button" class="primary" data-run title="Run on Modal (Ctrl or ⌘ + Enter)"
        aria-keyshortcuts="Control+Enter Meta+Enter">${studioIcon("play")} Run</button>
      <button type="button" data-stop hidden>Stop</button>
      <span class="small muted rt-note">Runs on Modal · Compute charges may apply</span>
    </div>
    <div class="rt-console" hidden>
      <strong class="small" role="status"></strong>
      <button type="button" class="small-button ghost" data-jump hidden></button>
      <pre tabindex="0" aria-label="Program output" hidden></pre>
    </div>`;
  host.replaceChildren(panel);
  const find = selector => panel.querySelector(selector);
  const run = find("[data-run]"), stop = find("[data-stop]"), reset = find("[data-reset]");
  const status = find('[role="status"]'), output = find("pre"), consoleBox = find(".rt-console");
  const jump = find("[data-jump]");
  const editor = createPlainEditor(find(".rt-source"), {
    value, label:"Rattle program in main.rt", minHeight:100, language:() => "rattle",
    commands:{run:() => {
      if (run.disabled) return;
      run.click();
      consoleBox.scrollIntoView({block:"nearest"});
    }},
  });
  decorateEditor(editor, paintRattle);
  const canRun = !state.guest && Boolean(state.me?.can_run);
  if (state.guest) {
    run.hidden = true;
    const signin = document.createElement("a");
    signin.href = "/?signin=1#/gym/rattle/" + encodeURIComponent(slug);
    signin.textContent = "Sign in to run on Modal";
    find(".rt-note").replaceChildren(signin, " · Compute charges may apply");
  } else if (!canRun) find(".rt-note").textContent = "Running code is disabled for this account.";
  let pending = false, jobId = null, stopping = false, disposed = false;

  function controls() {
    const source = editor.getValue();
    run.disabled = pending || !canRun || !source.trim();
    reset.disabled = pending || source === original;
    stop.hidden = !pending;
    stop.disabled = stopping;
    editor.textarea.readOnly = pending;
    find(".rt-edited").textContent = source === original ? "" : "Edited";
    find("a").href = "data:text/plain;charset=utf-8," + encodeURIComponent(source);
  }
  controls();
  editor.onDidChangeModelContent(() => {
    controls();
    consoleBox.hidden = true;
    const value = editor.getValue();
    try {
      if (value === original) sessionStorage.removeItem(key);
      else sessionStorage.setItem(key, JSON.stringify({original, value}));
    } catch {}
  });
  reset.onclick = () => {
    editor.setValue(original);
    editor.focus();
  };

  function show(label, text = "", failed = false) {
    consoleBox.hidden = false;
    status.textContent = label;
    status.classList.toggle("bad", failed);
    output.textContent = text;
    output.hidden = !text;
    jump.hidden = true;
    const line = failed && Number(text.match(/\bmain\.rt:(\d+):\d+/)?.[1]);
    if (!line) return;
    const lines = editor.getValue().split("\n");
    if (line > lines.length) return;
    jump.hidden = false;
    jump.textContent = "Go to line " + line;
    jump.onclick = () => {
      const area = editor.textarea;
      const start = lines.slice(0, line - 1).reduce((sum, s) => sum + s.length + 1, 0);
      area.focus();
      area.setSelectionRange(start, start + lines[line - 1].length);
      area.scrollTop = (line - 1) * parseFloat(getComputedStyle(area).lineHeight) - area.clientHeight / 2;
      area.scrollIntoView({block:"nearest"});
    };
  }

  async function cancel() {
    stopping = true;
    stop.disabled = true;
    show("Stopping…");
    if (!jobId) return; // The request is still in flight. Cancel as soon as it returns.
    try {
      await api(`/api/jobs/${jobId}/cancel`, {method:"POST", keepalive:true});
    } catch (error) {
      if (pending) {
        stopping = false;
        stop.disabled = false;
        show("Could not stop", error.message, true);
      }
    }
  }
  stop.onclick = cancel;

  run.onclick = async () => {
    if (run.disabled) return;
    pending = true;
    stopping = false;
    controls();
    show("Queuing on Modal…");
    try {
      const body = {gym:"rattle", slug, action:"rattle_lesson", lang:"rattle", code:editor.getValue()};
      const {id} = await api("/api/jobs", {method:"POST", body:JSON.stringify(body)});
      jobId = id;
      if (stopping || disposed) await cancel();
      if (disposed) return;
      const marker = "Rattle · running main.rt\n";
      const job = await followJob(id, update => {
        if (stopping) return;
        const log = update.output || "";
        const start = log.indexOf(marker);
        if (start >= 0) return show("Running on Modal…", log.slice(start + marker.length));
        const phase = log.trim().split("\n").at(-1);
        show(update.status === "queued" ? "Queued on Modal…" :
          phase.startsWith("Rattle · ") ? phase + "…" : "Running on Modal…");
      });
      // Only strip the worker's preamble. A program can print arbitrary text.
      const text = (job.output || "").replace(/^(?:Rattle · checking (?:theorem|verdict)\n)*(?:Rattle · running main\.rt\n)?/, "");
      if (stopping || job.status === "cancelled") show("Stopped");
      else if (job.ok) show("Program output", text || "(no output)");
      else show("Run failed", text || "The worker did not return a result.", true);
    } catch (error) {
      show("Could not run", error.message, true);
    } finally {
      pending = false;
      jobId = null;
      if (!disposed) controls();
    }
  };
  state.disposers.push(() => {
    disposed = true;
    if (pending && jobId && !stopping) cancel();
    editor.dispose();
  });
}
