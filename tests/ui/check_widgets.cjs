// Draws every board widget (gymhub/board/static/widgets.js) in headless Chromium and moves each of its
// controls through its range, failing on any page or console error, a widget that does not draw, or
// a readout that shows NaN or undefined. Run by tests/test_widgets.py: node check_widgets.cjs <static dir> <names json>
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

(async () => {
  const [dir, namesJson] = process.argv.slice(2);
  const names = JSON.parse(namesJson);
  const blocks = names.map((name) => `<pre><code class="language-widget">${name}</code></pre>`).join("\n");
  const html = `<!doctype html><html><head><style>${fs.readFileSync(path.join(dir, "style.css"), "utf8")}</style></head>
<body><main>${blocks}<pre><code class="language-widget">no-such-widget</code></pre></main>
<script>${fs.readFileSync(path.join(dir, "widgets.js"), "utf8")}</script></body></html>`;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 900, height: 900 } });
  const problems = [];
  page.on("pageerror", (error) => problems.push(`page error: ${error.message}`));
  page.on("console", (message) => message.type() === "error" && problems.push(`console: ${message.text()}`));
  await page.setContent(html);
  await page.waitForFunction((n) => document.querySelectorAll(".widget").length === n, names.length, { timeout: 10000 });
  const report = await page.evaluate(async (names) => {
    const out = [];
    const bad = (root) => /NaN|undefined|Infinity(?! )/.test(root.querySelector(".w-readout").textContent + root.querySelector(".w-picture").textContent);
    for (const name of names) {
      const root = document.querySelector(`.widget[data-widget="${name}"]`);
      if (!root) { out.push(`${name}: not drawn`); continue; }
      if (bad(root)) out.push(`${name}: shows NaN/undefined at its defaults`);
      for (const input of root.querySelectorAll("input[type=range]")) {
        for (const v of [input.min, input.max, Math.round((Number(input.min) + Number(input.max)) / 2)]) {
          input.value = v;
          input.dispatchEvent(new Event("input"));
          if (bad(root)) out.push(`${name}: shows NaN/undefined with ${input.id}=${v}`);
        }
      }
      for (const select of root.querySelectorAll("select")) {
        for (const option of select.options) {
          select.value = option.value;
          select.dispatchEvent(new Event("input"));
          if (bad(root)) out.push(`${name}: shows NaN/undefined with option ${option.value}`);
        }
      }
    }
    if (!document.querySelector("code.language-widget[data-drawn=unknown]")) out.push("an unknown widget name was not left as text");
    return out;
  }, names);
  if (names.includes("quantum")) {
    const checks = await page.evaluate(() => {
      const failures = [];
      function check(mode, setting, step, expected) {
        const host = document.createElement("div");
        host.innerHTML = `<pre><code class="language-widget">quantum mode=${mode} step=${step}</code></pre>`;
        document.body.append(host);
        gymWidgets.draw();
        const select = host.querySelector("select");
        select.value = setting;
        select.dispatchEvent(new Event("input"));
        const rows = [...host.querySelectorAll("tbody tr")];
        const chances = rows.map(row => parseFloat(row.cells[2].textContent));
        if (String(chances) !== String(expected)) failures.push(`${mode} ${setting} step ${step}: ${chances}`);
        host.querySelector(".w-readout button").click();
        const counts = rows.map(row => Number(row.cells[3].textContent));
        if (counts.some((n, i) => n !== host.querySelectorAll(`.q-results [data-outcome="${i}"]`).length)) {
          failures.push(`${mode}: shot grid disagrees with counts`);
        }
        if (mode !== "shots") {
          host.querySelector(".q-steps button").click();
          if (host.querySelector("input").value !== "0" || host.querySelector(".q-results").children.length) {
            failures.push(`${mode}: clicking first chart did not reset the step and shots`);
          }
        }
        if (counts.reduce((a, b) => a + b, 0) !== 100 || counts.some((n, i) => n && !expected[i])) {
          failures.push(`${mode}: impossible shot counts ${counts}`);
        }
        host.remove();
      }
      check("shots", "0", 0, [36, 64]);
      check("gates", "I", 3, [100, 0]);
      check("gates", "Z", 3, [0, 100]);
      const equal = [50, 0, 0, 50], unequal = [0, 50, 50, 0];
      for (const error of ["I", "X", "Z", "XZ"]) {
        check("bell", error, 3, error.includes("X") ? unequal : equal);
        check("bell", error, 4, error.includes("Z") ? unequal : equal);
      }
      check("search", "01", 1, [25, 25, 25, 25]);
      check("search", "01", 2, [0, 100, 0, 0]);
      check("search", "01", 4, [25, 25, 25, 25]);
      const sites = document.createElement("div");
      sites.innerHTML = '<pre><code class="language-widget">quantum mode=sites</code></pre>';
      document.body.append(sites);
      gymWidgets.draw();
      const [shape, state, basis] = sites.querySelectorAll("select");
      for (const [t, levels] of [["1", "E = 1,E = 3"], ["0.6", "E = 1.4,E = 2.6"]]) {
        shape.value = t;
        for (const [input, site, energy] of [["+", "50,50", "100,0"], ["-", "50,50", "0,100"], ["L", "100,0", "50,50"]]) {
          state.value = input;
          for (const [mode, probabilities, labels] of [["site", site, "Left,Right"], ["energy", energy, levels]]) {
            basis.value = mode;
            basis.dispatchEvent(new Event("input"));
            const bits = [...sites.querySelectorAll(".w-stat b")].slice(1).map(b => b.textContent);
            const chances = [...sites.querySelectorAll("tbody tr")].map(row => parseFloat(row.cells[2].textContent));
            if (String(bits) !== labels || String(chances) !== probabilities || sites.querySelector(".q-results span")) {
              failures.push(`sites ${t} ${input} ${mode}: ${bits} ${chances}`);
            }
            sites.querySelector(".w-readout button").click();
            if (sites.querySelectorAll(".q-results span").length !== 100) failures.push("Missing site samples");
          }
        }
      }
      sites.remove();
      function checkSpectrum(mode, cases) {
        const host = document.createElement("div");
        host.innerHTML = `<pre><code class="language-widget">quantum mode=${mode}</code></pre>`;
        document.body.append(host);
        gymWidgets.draw();
        for (const [input, option, peak, chance] of cases) {
          host.querySelector("input").value = input;
          const select = host.querySelector("select");
          select.value = option;
          select.dispatchEvent(new Event("input"));
          const [bin, probability] = Array.from(host.querySelectorAll(".w-stat b"), b => b.textContent);
          if (bin !== peak || probability !== chance || !host.querySelector("svg rect")) {
            failures.push(`${mode} ${input} ${option}: peak ${bin} with ${probability}`);
          }
          if (mode === "spectrum" && option === 4 && host.querySelectorAll("svg rect").length !== 1) {
            failures.push("Aliased energies should produce just one visible bar");
          }
        }
        host.remove();
      }
      checkSpectrum("phase", [[24, 3, "3", "100%"], [20, 3, "2, 3", "41.1%"],
        [20, 4, "5", "100%"], [63, 5, "0, 31", "40.6%"], [64, 2, "0", "100%"]]);
      checkSpectrum("spectrum", [[25, 1, "5", "75%"], [75, 1, "7", "75%"],
        [50, 2, "2, 6", "50%"], [25, 4, "4", "100%"]]);
      const certificate = document.createElement("div");
      certificate.innerHTML = '<pre><code class="language-widget">quantum mode=certificate</code></pre>';
      document.body.append(certificate);
      gymWidgets.draw();
      const [shots, bias] = certificate.querySelectorAll("input");
      for (const [n, b, expected, result] of [[800, 0, "58.4%", "Certified"],
        [200, 0, "48.8%", "Inconclusive"], [800, 5, "48.4%", "Inconclusive"]]) {
        shots.value = n;
        bias.value = b;
        bias.dispatchEvent(new Event("input"));
        const [counts, bound, verdict] = Array.from(certificate.querySelectorAll(".w-stat b"), el => el.textContent);
        if (counts !== `${n * 0.12} / ${n * 0.2}` || bound !== expected || result !== verdict) {
          failures.push(`certificate ${n} ${b}: ${counts}, ${bound}, ${verdict}`);
        }
      }
      certificate.remove();
      return failures;
    });
    problems.push(...checks);
  }
  const fmt = await page.evaluate(() => {
    const { quantize, FORMATS } = gymWidgets;
    const f = (id) => FORMATS.find((x) => x.id === id);
    return [quantize(3.14159, f("bf16")), quantize(1000, f("e4m3")), quantize(2.6, f("e2m1")), quantize(70000, f("fp16")), quantize(0.3, f("e2m1"))];
  });
  const expected = [3.140625, 448, 3, 65504, 0.5];
  if (JSON.stringify(fmt) !== JSON.stringify(expected)) problems.push(`quantize: ${JSON.stringify(fmt)}, expected ${JSON.stringify(expected)}`);
  await browser.close();
  const all = [...problems, ...report];
  console.log(JSON.stringify(all));
  process.exit(all.length ? 1 : 0);
})().catch((error) => { console.log(JSON.stringify([String(error)])); process.exit(1); });
