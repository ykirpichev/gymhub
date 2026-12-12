// Render the real SQLite fixture report on the admin Tasks panel.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const data = JSON.parse(require("node:fs").readFileSync(0, "utf8"));

(async () => {
  const browser = await chromium.launch();
  const checked = [];
  try {
    for (const width of [1000, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 1000 } });
      await page.setContent('<section id="env-pilot" class="panel"></section>');
      await page.addStyleTag({ path: "gymhub/board/static/style.css" });
      await page.addScriptTag({ path: "gymhub/board/static/envtasks.js" });
      await page.evaluate(async report => {
        window.api = async url => {
          if (url !== "/api/env/admin/pilot") throw new Error("unexpected request");
          return report;
        };
        window.esc = value => String(value);
        await envPilotPanel();
      }, data);
      const rows = page.locator("#env-pilot table").filter({hasText: "Sandbox and checks"}).locator("tbody tr");
      assert.equal(await rows.count(), 2);
      const agent = await rows.first().innerText();
      assert.match(agent, /1 of 2 recorded/);
      assert.ok(agent.includes("Subtotal $0.000001 · mean –"));
      assert.ok(agent.includes("Subtotal $0.00 · mean –"));
      const human = await rows.last().innerText();
      assert.ok(human.includes("Subtotal $0.25 · mean $0.25"));
      assert.ok(human.includes("Subtotal – · mean –"));
      const costs = page.locator("#env-pilot table").filter({hasText: "OpenCode worker"});
      assert.match(await costs.innerText(), /OpenCode worker.*1 of 2 recorded\s+Subtotal \$0.003 · mean –/);
      assert.match(await costs.innerText(), /Controller.*1 of 2 recorded\s+Subtotal \$0.0004 · mean –/);
      assert.match(await costs.innerText(), /Attempt total .*1 of 2 recorded\s+Subtotal \$0.023401 · mean –/);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      checked.push(width);
      await page.close();
    }
    process.stdout.write(JSON.stringify(checked));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
