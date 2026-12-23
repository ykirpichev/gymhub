"use strict";

// Rerun a paper's claim with a pinned program, in the scratchpad's isolated Python worker.
// The program (flash_claim.py) measures everything, words the verdict and builds the recipe,
// so the page and a terminal always show the same report. Each claim keeps one result in memory while the reader is open.
const claimLab = (() => {
  const PROGRAM = "flash_claim.py";
  const claims = [
    ["output", "The output doesn’t change", "Theorem 1", 5],
    ["memory", "Extra memory grows linearly, not with the square of the length", "Theorem 1", 5],
    ["speed", "Attention runs faster", "Figure 2", 6],
  ];
  const merges = [["correct", "Algorithm 1, as published"], ["average", "Wrong: average the tile outputs"],
    ["no_rescale", "Wrong: forget to rescale"], ["skip_last", "Wrong: leave out the last tile"]];
  const scores = [["random", "Random"], ["equal", "All equal"]];
  const options = list => list.map(([value, label]) => `<option value="${value}">${esc(label)}</option>`).join("");

  function html(paper, gpuHref) {
    return `<section class="cl-lab" aria-labelledby="cl-title">
      <h3 id="cl-title">Rerun a claim yourself</h3>
      <p>Pick a claim from the paper. A short NumPy program tests it on your computer, in this browser. No GPU needed.</p>
      <fieldset><legend>Claim</legend>${claims.map(([id, label, source, page], i) => `<div>
        <label><input type="radio" name="cl-claim" value="${id}" ${i ? "" : "checked"}> <span>${esc(label)}</span></label>
        <a data-source="${page}" href="${paper.pdf}#page=${page}">${source} · p. ${page}</a></div>`).join("")}</fieldset>
      <div class="cl-inputs">
        <label>Merge step <select data-merge-step>${options(merges)}</select></label>
        <label>Attention scores <select data-scores-kind>${options(scores)}</select></label>
        <label>Tokens <select data-tokens>
          <option value="1024">1,024 · full tiles</option>
          <option value="300">300 · short last tile</option>
        </select></label>
      </div>
      <button type="button" class="button primary" data-run>Run the test</button>
      <p class="small" role="status" data-status>The first run downloads Python.</p>
      <div data-report></div>
      <p class="small"><a href="/static/${PROGRAM}" download>Download the program</a> to run it in a terminal. To measure
        FlashAttention on a real GPU, <a href="${gpuHref}">write the FA1 kernel</a>.</p>
    </section>`;
  }

  const table = (caption, head, rows) => `<table class="cl-table"><caption>${caption}</caption>
    ${head ? `<thead><tr>${head.map(h => `<th scope="col">${h}</th>`).join("")}</tr></thead>` : ""}
    <tbody>${rows.map(([name, ...values]) => `<tr><th scope="row">${esc(name)}</th>${values.map(v => `<td>${esc(v)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;

  function comparison(previous, report) {
    if (!previous) return table("Measured in this run", null, report.rows);
    const before = previous.report;
    const setup = new Map(before.environment);
    const changes = report.environment.filter(([key, value]) => setup.get(key) !== value)
      .map(([key, value]) => [key, setup.get(key) ?? "—", value]);
    const same = before.verdict[0] === report.verdict[0] && before.verdict[1] === report.verdict[1];
    let note;
    if (changes.length) note = same ? "The setup changed and the verdict stayed the same." : "Both the setup and the verdict changed.";
    else if (!same && report.claim === "speed") note = "The verdict changed with the same setup. Check the timing spread and try again on an idle computer.";
    else if (!same) note = "The verdict changed despite matching recorded settings. Check the inputs and implementation before relying on either result.";
    else note = "The recorded settings and verdict match your previous run.";
    const prior = new Map(before.rows), current = new Map(report.rows);
    const rows = [...new Set([...prior.keys(), ...current.keys()])].map(key =>
      [key, prior.get(key) ?? "—", current.get(key) ?? "—"]);
    return `<details class="cl-comparison" open><summary>Compare with your last run of this claim</summary>
      <p class="small">${note}</p>
      ${table("Setup and verdict", ["", "Previous", "This run"], [...changes, ["Verdict", before.verdict[1], report.verdict[1]]])}
      ${table("Measurements", ["", "Previous", "This run"], rows)}
    </details>`;
  }

  function reportHtml(report, text, previous) {
    const [status, title, why] = report.verdict;
    return `<div class="cl-verdict" data-verdict="${esc(status)}"><b>${esc(title)}</b><p>${esc(why)}</p></div>
      ${comparison(previous, report)}
      ${table(`${esc(report.kind)}: how it differs from the paper`, ["", "Paper", "This run"], report.differences)}
      <details class="cl-recipe"><summary>Recipe to share</summary>
        <p class="small">It has the settings, versions and results. It has nothing about you.</p>
        <pre tabindex="0">${esc(text)}</pre><button type="button" class="small-button" data-copy>Copy recipe</button>
        ${previous ? `<details><summary>Previous recipe</summary><pre tabindex="0">${esc(previous.text)}</pre>
          <button type="button" class="small-button" data-copy>Copy previous recipe</button></details>` : ""}
      </details>`;
  }

  // The program runs under its own module name, so its command line entry point stays off.
  function source(program, settings) {
    return `import json
_program = ${JSON.stringify(program)}
_lab = {"__name__": "flash_claim"}
exec(compile(_program, "${PROGRAM}", "exec"), _lab)
_report = _lab["run"](**json.loads(${JSON.stringify(JSON.stringify(settings))}), revision=_lab["revision"](_program))
print(json.dumps({"report": _report, "text": _lab["as_text"](_report)}))`;
  }

  function bind(root) {
    const box = root.querySelector(".cl-lab");
    if (!box) return;
    const find = s => box.querySelector(s);
    const run = find("[data-run]"), status = find("[data-status]"), out = find("[data-report]");
    const claim = () => find("[name=cl-claim]:checked").value;
    const last = new Map();
    let worker, timer, turn = 0, busy = false;

    function finish(message, reset) {
      clearTimeout(timer);
      if (reset) { worker?.close(); worker = null; }
      busy = false;
      turn++;
      run.textContent = "Run the test";
      status.textContent = message;
    }
    function limit(seconds) {
      clearTimeout(timer);
      timer = setTimeout(() => finish("Stopped: it took too long. Run it again, or use the program in a terminal.", true), seconds * 1000);
    }
    function receive(data) {
      if (!busy) return;
      if (!box.isConnected) return finish("", true);
      if (data.error) return finish("Python could not start. " + data.error, true);
      if (data.stage) { status.textContent = data.stage; return limit(90); }
      let result;
      try { if (!data.failed) result = JSON.parse(data.output); } catch {}
      if (!result) return finish("The program stopped. " + String(data.output || "").trim().split("\n").at(-1), true);
      const key = result.report.claim;
      out.innerHTML = reportHtml(result.report, result.text, last.get(key));
      last.set(key, result);
      for (const button of out.querySelectorAll("[data-copy]")) button.onclick = copy;
      finish("Done. Measured on your computer just now.");
    }
    async function copy(event) {
      const button = event.currentTarget, text = button.previousElementSibling;
      try {
        await navigator.clipboard.writeText(text.textContent);
        button.textContent = "Copied";
      } catch {
        getSelection().selectAllChildren(text);
        button.textContent = "Press Ctrl or ⌘ + C to copy";
      }
    }
    // A result belongs to the settings that produced it.
    box.addEventListener("change", () => {
      find(".cl-inputs").hidden = claim() !== "output";
      out.innerHTML = "";
      if (busy) finish("Stopped.", true);
      else status.textContent = last.has(claim()) ? "Run again to compare with your last result." : "";
    });
    run.onclick = async () => {
      if (busy) return finish("Stopped.", true);
      const mine = ++turn;
      busy = true;
      run.textContent = "Stop";
      out.innerHTML = "";
      status.textContent = worker ? "Running…" : "Loading Python…";
      limit(120);
      const settings = {claim: claim()};
      if (settings.claim === "output")
        Object.assign(settings, {merge: find("[data-merge-step]").value, scores: find("[data-scores-kind]").value,
          n: Number(find("[data-tokens]").value)});
      try {
        const [{session}, program] = await Promise.all([import("./scratchpad.js"), fetch("/static/" + PROGRAM).then(response => {
          if (!response.ok) throw new Error("Could not load the program.");
          return response.text();
        })]);
        if (mine !== turn || !box.isConnected) return;
        const request = {source: source(program, settings)};
        if (worker) worker.send(request);
        else {
          const active = session(box, data => { if (worker === active) receive(data); });
          worker = active;
          await active.start(request);
        }
      } catch (error) {
        if (mine === turn) finish(error.message, true);
      }
    };
  }
  return {html, bind};
})();
