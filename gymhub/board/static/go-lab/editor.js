const asset = name => new URL(name, import.meta.url);
let compiled;

async function runtime() {
  const file = await fetch(asset("runner.wasm.gz"));
  if (!file.ok) throw Error("Go runtime unavailable. Retry or download the lab kit.");
  const wasm = file.body.pipeThrough(new DecompressionStream("gzip"));
  return WebAssembly.compile(await new Response(wasm).arrayBuffer());
}

async function check(source, tests) {
  const module = await (compiled ||= runtime().catch(error => { compiled = null; throw error; }));
  const worker = new Worker(asset("worker.js"));
  let timer;
  try {
    return await new Promise((resolve, reject) => {
      timer = setTimeout(() => reject(Error("Time limit reached. Check for a blocked channel or a loop that never finishes.")), 5000);
      worker.onmessage = ({data}) => data.error ? reject(Error(data.error)) : resolve(data.results);
      worker.onerror = () => reject(Error("Go execution stopped. Try again or run the native tests."));
      worker.postMessage({source, tests, module});
    });
  } finally {
    clearTimeout(timer);
    worker.terminate();
  }
}

export async function mount(form, slug, guest) {
  const response = await fetch(asset("labs.json"));
  if (!response.ok) throw Error("Unavailable lab");
  const labs = await response.json();
  if (!form.isConnected || !Object.hasOwn(labs, slug)) return;
  const lab = labs[slug];
  const host = document.createElement("section");
  host.className = "go-lab";
  host.innerHTML = `
    <link rel="stylesheet" href="/static/go-lab/editor.css">
    <div class="go-line"><label for="go-source"><strong>solution.go</strong></label>
      <a href="/static/go-lab/ferry.zip" download>Download all labs</a></div>
    <textarea id="go-source" autocomplete="off" spellcheck="false" autocapitalize="off" wrap="off" maxlength="24000"></textarea>
    <div class="go-line"><button type="button" class="primary" data-run>Run tests</button>
      <button type="button" data-reset>Reset</button><span class="muted small" data-storage></span></div>
    <div role="status" aria-live="polite" class="go-result"></div>
    <details><summary>Test cases</summary><pre data-cases></pre></details>
    <details><summary>Show a worked solution</summary><pre data-answer></pre></details>
    <p class="small muted">Runs in this browser with <a href="/static/go-lab/NOTICES.txt">Yaegi</a>. Use the supplied declarations and Go builtins. The download includes native Go tests.</p>`;
  const $ = s => host.querySelector(s);
  const input = $("textarea"), run = $("[data-run]"), reset = $("[data-reset]"), output = $(".go-result");
  const box = form.querySelector("input[name=q-item]");
  const status = $("[data-storage]");
  const draft = guest ? publicLibrary.code("go") : readDraft("golang", slug, "go")?.code;
  input.value = draft ?? lab.starter;
  input.rows = Math.max(9, lab.starter.split("\n").length + 3);
  $("[data-cases]").textContent = (lab.helper ? lab.helper + "\n\n" : "") +
    lab.tests.map(t => t.call + " → " + t.want).join("\n");
  $("[data-answer]").textContent = lab.solution;
  input.oninput = () => {
    output.replaceChildren();
    if (!guest) writeDraft("golang", slug, "go", {code:input.value, base:lab.starter});
    const saved = guest ? publicLibrary.saveCode("go", input.value)
      : readDraft("golang", slug, "go")?.code === input.value;
    status.textContent = saved ? "Draft saved in this browser" : "Draft storage unavailable";
  };
  input.onkeydown = event => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      run.click();
    }
  };
  reset.onclick = () => {
    if (input.value !== lab.starter && !confirm("Replace your draft with the starter code?")) return;
    input.value = lab.starter;
    input.oninput();
    input.focus();
  };
  run.onclick = async () => {
    run.disabled = reset.disabled = true;
    input.readOnly = true;
    output.textContent = compiled ? "Running tests…" : "Loading Go and running tests…";
    try {
      const results = await check(input.value + "\n" + (lab.helper || ""), lab.tests);
      if (!form.isConnected) return;
      const n = results.filter(r => r.Pass).length;
      const passed = n === lab.tests.length && n === results.length;
      const summary = document.createElement("strong");
      summary.className = passed ? "good" : "bad";
      summary.textContent = n + " of " + lab.tests.length + " passed" + (passed ? " · Save progress below" : "");
      const detail = document.createElement("pre");
      detail.textContent = results.map(r => (r.Pass ? "✓ " : "✗ ") + r.Call +
        (r.Pass ? "" : "\n  Got " + r.Got + ", expected " + r.Want)).join("\n");
      output.replaceChildren(summary, detail);
      if (passed && box && !box.checked) {
        box.checked = true;
        box.dispatchEvent(new Event("input", {bubbles:true}));
      }
    } catch (error) {
      output.textContent = error.message + "\nEdit the code and run again.";
    } finally {
      input.readOnly = false;
      reset.disabled = run.disabled = false;
    }
  };
  form.before(host);
}
