// Browser component check of the mode picker (#288): real practice-modes.js and style.css, replies shaped by
// practice_modes.describe (passed in as JSON). Keyboard, the confirm step for escalation, phone width.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

const dir = process.argv[2], described = JSON.parse(process.argv[3]), shots = process.argv[4];

(async () => {
  const browser = await chromium.launch();
  const checked = [];
  try {
    for (const width of [1000, 390]) {
      const page = await browser.newPage({viewport: {width, height: 900}});
      const errors = [];
      page.on("pageerror", e => errors.push(e.message));
      await page.setContent('<!doctype html><html><body><main id="box"></main></body></html>');
      await page.addStyleTag({path: path.join(dir, "style.css")});
      await page.evaluate((described) => {
        window.esc = (x) => String(x ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
        window.calls = [];
        window.redraws = 0;
        window.api = async (url, options = {}) => {
          const body = options.body ? JSON.parse(options.body) : null;
          window.calls.push([options.method || "GET", body]);
          if (!body) return described;
          if (body.mode === "pair" && !body.confirm) throw Object.assign(new Error("Pair programmer gives agents more permissions than Coach. Confirm the change to apply it."), {status: 409});
          return {...described, mode: body.mode};
        };
      }, described);
      await page.addScriptTag({path: path.join(dir, "practice-modes.js")});
      await page.evaluate(() => {
        document.getElementById("box").innerHTML = modeLine({practice_mode: "coach"}, true) + modeLine({practice_mode: null}, false);
        return modeWire(document.getElementById("box"), "ses_1", () => window.redraws++);
      });
      const text = await page.locator("#box").innerText();
      assert.match(text, /Way of working: Coach/);
      assert.match(text, /not set \(agents keep their roles\)/);
      assert.equal(await page.locator("[data-mode-picker]").count(), 1, "only the lead gets the picker");
      const summary = page.getByText("Change how agents may work");
      await summary.focus();
      await page.keyboard.press("Enter");
      await page.locator("[data-mode-form]").waitFor();
      assert.equal(await page.locator('input[value="team_lead"]').isDisabled(), true, "one agent: no team lead");
      await page.getByText("What agents may do in each mode").click();
      if (shots) await page.screenshot({path: `${shots}/modes-${width}.png`, fullPage: true});
      await page.locator('input[value="pair"]').check();
      await page.getByRole("button", {name: "Apply"}).click();
      const confirm = page.getByRole("button", {name: /Give agents more permissions: Pair programmer/});
      await confirm.waitFor();
      assert.equal(await page.evaluate(() => redraws), 0);
      await confirm.click();
      await page.getByText("Now Pair programmer.").waitFor();
      assert.equal(await page.evaluate(() => redraws), 1);
      assert.deepEqual(await page.evaluate(() => calls), [["GET", null], ["POST", {mode: "pair", confirm: false}], ["POST", {mode: "pair", confirm: true}]]);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true, "fits");
      assert.deepEqual(errors, []);
      checked.push(width);
      await page.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify({checked}));
})().catch(e => { console.error(e); process.exit(1); });
