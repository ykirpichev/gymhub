"use strict";

// Guest home: short programs that run but return a wrong answer. A visitor repairs one in the page.
// The code runs in the same isolated browser Python as guest exercises (guestPractice.examples).
const bugHunt = (() => {
  const array = (data, shape = [data.length]) => ({$: "ndarray", dtype: "<f8", shape, data});
  const cases = list => JSON.stringify({version: 1, atol: 1e-6, rtol: 1e-6, strict: true, ...list});
  const third = 1 / 3;
  const bugs = [
    {
      id: "future", title: "The model that reads the future", topic: "Transformers",
      symptom: "Training loss looks amazing. Generated text is garbage.",
      code: `import numpy as np

def solve(scores):
    # Token t may look at tokens 0..t, never at a later one.
    T = scores.shape[0]
    hide = np.ones((T, T))
    hide = np.triu(hide, k=2)
    scores = np.where(hide > 0, -np.inf, scores)
    e = np.exp(scores - scores.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)`,
      fix: ["k=2", "k=1"],
      hint: "With equal scores, the first token should put all its attention on itself. Which diagonal does k=2 start hiding from?",
      why: "k=2 left the next token visible, so the model could copy the answer during training. Nothing crashes. Only generation gives it away.",
      examples: cases({params: ["scores"], cases: [
        {name: "two equal scores", args: [array([0, 0, 0, 0], [2, 2])], expected: array([1, 0, .5, .5], [2, 2])},
        {name: "three equal scores", args: [array(Array(9).fill(0), [3, 3])],
          expected: array([1, 0, 0, .5, .5, 0, third, third, third], [3, 3])},
        {name: "a tempting next token", args: [array([0, 9, 0, 0], [2, 2])], expected: array([1, 0, .5, .5], [2, 2])},
      ]}),
      next: ["/gyms/ml-coding/softmax_cross_entropy", "Next: write softmax that never overflows"],
    },
    {
      id: "loss", title: "The loss that never reaches zero", topic: "NumPy and PyTorch",
      symptom: "Every prediction is perfect. The loss still says 1.33.",
      code: `import numpy as np

def solve(pred, target):
    # pred has shape (n,). target comes from a data loader as (n, 1).
    error = pred - target
    return (error ** 2).mean()`,
      fix: ["pred - target", "pred - target[:, 0]"],
      hint: "Add print(error.shape) before the return. How many numbers are you averaging?",
      why: "(n,) minus (n, 1) broadcasts to an n × n table, so every prediction was compared with every target. PyTorch does the same.",
      examples: cases({params: ["pred", "target"], cases: [
        {name: "perfect predictions", args: [array([1, 2, 3]), array([1, 2, 3], [3, 1])], expected: 0},
        {name: "one miss", args: [array([1, 2]), array([1, 4], [2, 1])], expected: 2},
      ]}),
      next: ["/gyms/pytorch-numpy/copy_debug", "Next: find the update that disappears"],
    },
    {
      id: "gpus", title: "Two GPUs, one wrong average", topic: "FlashAttention",
      symptom: "Each GPU’s answer is right. The combined answer is not.",
      code: `import numpy as np

def solve(outputs, mass):
    # Each GPU attended to its own share of the tokens.
    # outputs[g]: its attention output
    # mass[g]: its sum of exp(score)
    return outputs.mean(axis=0)`,
      fix: ["outputs.mean(axis=0)", "mass @ outputs / mass.sum()"],
      hint: "One GPU saw twice as much softmax mass as the other. Should both get an equal vote?",
      why: "Weighting each part by its softmax mass gives the exact answer. FlashAttention uses the same merge to stream attention through a GPU’s fast memory.",
      examples: cases({params: ["outputs", "mass"], cases: [
        {name: "2 : 1 mass", args: [array([4, 10], [2, 1]), array([2, 1])], expected: array([6])},
        {name: "three GPUs", args: [array([1, 0, 0, 1, 2, 2], [3, 2]), array([1, 1, 2])], expected: array([1.25, 1.25])},
      ]}),
      next: ["#/papers/flash-attention/quick", `Next: read FlashAttention in ${paperPaths.quickMinutes} minutes`],
    },
  ];
  const {read, save} = guestPractice;
  const solved = bug => read("bug:" + bug.id + ":done") === "1";

  function section(first) {
    const heading = first ? "h1" : "h2";
    return `<section class="bug-hunt" aria-labelledby="bug-title">
      <div class="bug-intro">
        <div class="studio-kicker">${studioIcon("code")} Try one now · No account</div>
        <${heading} id="bug-title">This code runs. <span>The answer is wrong.</span></${heading}>
        <p>Three classic bugs from machine learning code. Each needs one small fix. Edit the code and run it right here.</p>
        <div class="bug-list" role="group" aria-label="Choose a bug">
          ${bugs.map(bug => `<button type="button" data-bug="${bug.id}">
            <span class="bug-tick" aria-hidden="true"></span>
            <span><b>${bug.title}</b><small>${bug.topic}</small></span></button>`).join("")}
        </div>
      </div>
      <div class="bug-window"></div>
    </section>`;
  }

  async function mount(root) {
    const host = root.querySelector(".bug-window");
    const [{decorateEditor}, {paintPython}] = await Promise.all([import("./plain-highlight.js"), import("./python-highlight.js")]);
    if (!host.isConnected) return;
    let runner;
    const marks = () => root.querySelectorAll("[data-bug]").forEach(button => {
      const bug = bugs.find(item => item.id === button.dataset.bug);
      const done = solved(bug);
      button.classList.toggle("done", done);
      button.querySelector(".bug-tick").textContent = done ? "✓" : "";
      button.querySelector("small").textContent = bug.topic + (done ? " · Fixed" : "");
    });

    // The report covers every case. Show the first one that fails, or why the code did not load.
    function firstFailure(text) {
      const blocks = text.split("\n── example ").slice(1);
      const failing = blocks.find(block => !/^ {2}PASS$/m.test(block));
      const lines = (failing ? failing.replace(/^[^:]+: /, "Example: ") : text.split("\n").slice(2).join("\n")).split("\n");
      const end = lines.findIndex(line => /^ {2}FAIL$|^\d+\/\d+ examples match/.test(line));
      return lines.slice(0, end < 0 ? undefined : end).join("\n").trim();
    }

    function open(bug, focus = false) {
      runner?.stop();
      root.querySelectorAll("[data-bug]").forEach(button => button.setAttribute("aria-pressed", button.dataset.bug === bug.id));
      host.innerHTML = `<p class="bug-symptom">${bug.symptom}</p>
        <div class="bug-editor"></div>
        <div class="bug-actions">
          <button type="button" class="primary">Run examples</button>
          <button type="button" data-hint aria-expanded="false">Hint</button>
          <button type="button" data-reset>Reset</button>
        </div>
        <p class="bug-hint" hidden>${bug.hint}</p>
        <pre class="bug-output" role="status"></pre>
        <div class="bug-fixed" role="status"></div>`;
      const run = host.querySelector(".primary"), output = host.querySelector(".bug-output"), fixed = host.querySelector(".bug-fixed");
      const editor = createPlainEditor(host.querySelector(".bug-editor"), {
        label: bug.title + ", Python code", minHeight: 0, value: read("bug:" + bug.id) ?? bug.code, commands: {run: () => run.click()},
      });
      decorateEditor(editor, paintPython);
      editor.onDidChangeModelContent(() => {
        const code = editor.getValue();
        save("bug:" + bug.id, code === bug.code ? null : code);
      });
      const clear = () => { output.textContent = ""; fixed.replaceChildren(); };
      runner = guestPractice.examples({examples: bug.examples}, editor, run, output, (ok, report) => {
        if (!ok) {
          output.textContent = "Still wrong.\n" + firstFailure(report.text);
          return;
        }
        output.textContent = "";
        save("bug:" + bug.id + ":done", "1");
        marks();
        const later = bugs.find(other => !solved(other));
        fixed.innerHTML = `<b>✓ Fixed. Every example passes.</b><p>${bug.why}</p>
          <a class="button" href="${bug.next[0]}">${bug.next[1]} →</a>
          ${later ? '<button type="button">Try another bug</button>' : ""}`;
        if (later) fixed.querySelector("button").onclick = () => open(later, true);
      });
      run.onclick = () => { fixed.replaceChildren(); runner.run(); };
      const hint = host.querySelector("[data-hint]");
      hint.onclick = () => {
        const note = host.querySelector(".bug-hint");
        note.hidden = !note.hidden;
        hint.setAttribute("aria-expanded", !note.hidden);
      };
      host.querySelector("[data-reset]").onclick = () => {
        runner.stop();
        editor.setValue(bug.code);
        clear();
      };
      if (focus) editor.textarea.focus();
    }
    root.querySelectorAll("[data-bug]").forEach(button => {
      button.onclick = () => open(bugs.find(bug => bug.id === button.dataset.bug));
    });
    marks();
    open(bugs.find(bug => !solved(bug)) || bugs[0]);
  }
  return {bugs, section, mount};
})();
