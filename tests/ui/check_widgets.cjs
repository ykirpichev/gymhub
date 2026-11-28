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
