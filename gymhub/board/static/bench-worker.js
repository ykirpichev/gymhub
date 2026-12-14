// Guest actions stay in this worker. Only the published runner is executable.
"use strict";
const indexURL = "https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
let python;
const sale = new URL(self.location.href).searchParams.has("boxoffice");
self.onmessage = async ({data}) => {
  try {
    if (!python) {
      importScripts(indexURL + "pyodide.js");
      const response = await fetch(sale ? "/browser/boxoffice.py" : "/browser/agent_bench.py", {credentials:"omit"});
      if (!response.ok) throw Error();
      const runtime = await loadPyodide({indexURL});
      runtime.FS.writeFile("agent_bench.py", await response.text());
      runtime.runPython("import agent_bench, json");
      python = runtime;
    }
    python.globals.set("trial_json", JSON.stringify(data));
    const result = python.runPython(`
args = json.loads(trial_json)
runner = agent_bench.collaboration if "mode" in args else agent_bench.practice
json.dumps(runner(**args))
`);
    self.postMessage(JSON.parse(result));
  } catch {
    self.postMessage({error:"Could not run browser Python. Check your connection and retry."});
  }
};
