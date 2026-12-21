// Run the exact browser asset with Node, without a hosted board or network.
const fs = require("node:fs");
const assert = require("node:assert/strict");
const {gunzipSync} = require("node:zlib");
const base = __dirname + "/../../gymhub/board/static/go-lab/";
globalThis.crypto ??= require("node:crypto").webcrypto;
require(base + "wasm_exec.js");
(async () => {
  const mod = await WebAssembly.compile(gunzipSync(fs.readFileSync(base + "runner.wasm.gz")));
  for (const [id, lab] of Object.entries(require(base + "labs.json"))) {
    for (const key of ["starter", "solution"]) {
      const go = new Go();
      globalThis.goSource = lab[key] + "\n" + (lab.helper || "");
      globalThis.goTests = JSON.stringify(lab.tests);
      globalThis.goError = globalThis.goResults = "";
      await go.run(await WebAssembly.instantiate(mod, go.importObject));
      assert.equal(globalThis.goError, "", id + " " + key + " " + globalThis.goError);
      const results = JSON.parse(globalThis.goResults);
      assert.equal(results.length, lab.tests.length);
      assert.equal(results.every(row => row.Pass), key === "solution", id + " " + JSON.stringify(results));
    }
    console.log(id + " OK");
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
