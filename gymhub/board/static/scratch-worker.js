// One private Python session, inside the study page's opaque-origin frame.
// The only code sent here is the learner's explicit Run or Run selection.
"use strict";

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
let python, torchReady = false;

// WebGPU is available on the sandbox frame, but not in its opaque blob
// worker. The bridge only passes tensor arguments and results between them.
function tensorCall(method, args) {
  const {port1, port2} = new MessageChannel();
  return new Promise((resolve, reject) => {
    port1.onmessage = ({data}) => {
      port1.close();
      if (data.error) reject(new Error(data.error));
      else resolve(data.value);
    };
    self.postMessage({method, args:args.map(a => a instanceof python.ffi.PyProxy ? a.toJs() : a)}, [port2]);
  });
}

async function loadTorch() {
  if (!WebAssembly.promising) throw new Error("The torch preview needs WebAssembly JSPI. Try a recent Chrome or Edge.");
  const methods = await tensorCall("init", []);
  self.__torch_pyodide_runtime__ = Object.fromEntries(methods.map(name => [name, (...args) => tensorCall(name, args)]));
  const wheel = await fetch("https://files.pythonhosted.org/packages/04/09/d25e2b15939dbcaf15a058b7742badf3b8bf74b98ca1dfaba1d91dae54a8/torch_pyodide-0.0.84-py3-none-any.whl",
    {integrity:"sha256-6Aa2BWF695/7gJTvBMaAcHmfPmxr+RnAj0adVER8P/o=", credentials:"omit"});
  if (!wheel.ok) throw new Error("Could not download torch-pyodide.");
  python.unpackArchive(await wheel.arrayBuffer(), "zip", {extractDir: python.FS.cwd()});
  python.runPython("import torch\nnamespace['torch'] = torch");
  torchReady = true;
}

let resume;
self.studyPause = (state, live) => {
  self.postMessage({trace:JSON.parse(state), live});
  if (live) return new Promise(resolve => { resume = resolve; });
};

self.onmessage = async ({data: {source, helper, debug, action, lookup, examples, modules}}) => {
  if (action) {
    resume?.(action);
    resume = null;
    return;
  }
  try {
    if (!python) {
      importScripts(PYODIDE + "pyodide.js");
      python = await loadPyodide({indexURL: PYODIDE, packages: ["numpy"]});
      python.runPython(helper);
      for (const [name, text] of modules || []) python.FS.writeFile(name, text);
    }
    if (examples) {
      await python.loadPackagesFromImports(source);
      self.postMessage({stage: "Running…"});
      const report = python.pyimport("examples").run_text(source, examples);
      try { self.postMessage({report: report.toJs({dict_converter: Object.fromEntries})}); }
      finally { report.destroy(); }
      return;
    }
    python.globals.set("source", source || "");
    if (!torchReady && (lookup?.startsWith("torch.") || python.runPython("needs_torch(source)"))) {
      self.postMessage({stage: "Loading torch preview…"});
      try {
        await loadTorch();
      } catch (error) {
        self.postMessage({failed:true, output:"Torch preview unavailable. " + error.message});
        return;
      }
    }
    if (lookup) {
      python.globals.set("api_name", lookup);
      try { self.postMessage({documentation:python.runPython("api_help(api_name)")}); }
      catch { self.postMessage({documentation:"No documentation for this name."}); }
      return;
    }
    await python.loadPackagesFromImports(source);
    self.postMessage({stage:"Running…"});
    const result = await python.runPythonAsync(debug ? "run_debug(source)" : "run(source)");
    const [failed, output] = result.toJs();
    result.destroy();
    let preview;
    // Inspection must never replace a successful run with a display error.
    // Tensor gradients can require an async read from WebGPU. A failed run
    // may still have changed variables before raising.
    try { preview = JSON.parse(await python.runPythonAsync("inspect_arrays()")); } catch {}
    let scalars;
    if (debug) {
      try { scalars = JSON.parse(python.runPython("json.dumps(_scalars(namespace))")); } catch {}
    }
    let completions;
    try { completions = JSON.parse(python.runPython("completion_snapshot()")); } catch {}
    self.postMessage({failed, output, preview, scalars, completions});
  } catch (error) {
    self.postMessage({error: String(error.message || error)});
  }
};
