// A fresh worker for every run. Student Go sees only interpreter builtins.
importScripts("./wasm_exec.js");

self.onmessage = async ({data}) => {
  try {
    const runtime = new Go();
    runtime.env = {GOMEMLIMIT: "48MiB"};
    runtime.exit = code => { if (code) self.goError = "Go stopped before finishing the tests."; };
    self.goSource = data.source;
    self.goTests = JSON.stringify(data.tests);
    const instance = await WebAssembly.instantiate(data.module, runtime.importObject);
    await runtime.run(instance);
    if (self.goError) throw new Error(self.goError);
    self.postMessage({results:JSON.parse(self.goResults)});
  } catch (error) {
    self.postMessage({error:String(error.message || error).slice(0, 1800)});
  }
};
