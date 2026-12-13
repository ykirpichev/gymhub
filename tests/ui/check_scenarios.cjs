const { chromium } = require("playwright");
const assert = require("node:assert/strict");
// Scenarios (#289) on a real, disposable board: filters, a recorded first decision, the debrief, the task link and
// resume. Never starts a workspace or calls a model. Screenshots only when a folder is given.
const base = process.argv[2], out = process.argv[3];
(async () => {
  const browser = await chromium.launch();
  for (const [name, viewport, scale] of [["desktop", { width: 1280, height: 900 }, 2], ["phone", { width: 390, height: 844 }, 2]]) {
    const page = await browser.newPage({ viewport, deviceScaleFactor: scale });
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.setDefaultTimeout(15000);
    const shot = (file) => out ? page.screenshot({ path: `${out}/${file}`, fullPage: true }) : null;
    await page.goto(base + "/#/tasks");
    await page.getByRole("link", { name: /Scenarios · Lead and review/ }).click();
    await page.waitForSelector(".scenario-list li");
    assert.equal(await page.locator(".scenario-list > li").count(), 5);
    await shot(`list-${name}.png`);
    // filter
    await page.selectOption("select[name=category]", "Cost challenge");
    await page.waitForFunction(() => document.querySelectorAll(".scenario-list > li").length === 1);
    await page.selectOption("select[name=category]", "");
    await page.waitForFunction(() => document.querySelectorAll(".scenario-list > li").length === 5);
    // open the incident, decide wrong first, by keyboard
    await page.getByRole("link", { name: "The gateway won't come back", exact: true }).click();
    await page.waitForSelector(".scenario-decision");
    if (name === "desktop") {
      assert.equal(await page.locator("#scenario-outcome").innerText(), "");
      await shot(`incident-before-${name}.png`);
      await page.getByLabel("Add two more gateway replicas").check();
      await page.getByRole("button", { name: "Decide" }).click();
    } else {  // already decided on desktop: the first choice stays the result
      await page.getByLabel(/Ship a client fix/).check();
      await page.getByRole("button", { name: "Try another answer" }).click();
      await page.waitForFunction(() => /your latest/.test(document.querySelector("#scenario-outcome").innerText));
    }
    await page.waitForSelector("#scenario-outcome h3");
    assert.match(await page.locator("#scenario-outcome").innerText(), /wasn't the best one/);
    await shot(`incident-after-${name}.png`);
    const scroll = await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1);
    assert.ok(scroll, "fits the width");
    // continue in the task
    await page.getByRole("link", { name: /Continue in the task/ }).click();
    await page.waitForURL(/#\/task\/terminal\/retry_storm/);
    await page.locator("#env-work").waitFor();  // let the task page finish before leaving it
    // cost challenge
    await page.goto(base + "/#/scenario/cost-one-dollar");
    await page.waitForSelector(".scenario-decision");
    await page.getByLabel(/Small model drafts/).check();
    await page.getByRole("button", { name: name === "desktop" ? "Decide" : "Try another answer" }).click();
    await page.waitForSelector("#scenario-outcome h3");
    assert.match(await page.locator("#scenario-outcome").innerText(), /Right on the first try/);
    if (name === "desktop") await shot(`cost-after-${name}.png`);
    await page.goto(base + "/#/scenarios");
    await page.waitForSelector(".scenario-list li");
    assert.match(await page.locator(".practice-intro").innerText(), /Continue · The gateway won't come back/);
    if (name === "desktop") await shot(`list-progress-${name}.png`);
    assert.deepEqual(errors, []);
    await page.close();
  }
  await browser.close();
  console.log("scenarios ok");
})().catch(e => { console.error(e); process.exit(1); });
