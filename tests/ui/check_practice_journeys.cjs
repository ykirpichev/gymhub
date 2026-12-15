// Follow the published course -> repository -> team links on a real, disposable board.
// Never start a workspace or submit anything. Verify the editor retains local changes.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport: {width, height: 900}});
  page.setDefaultTimeout(15000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.stack));
  page.on("response", response => {
    if (response.url().startsWith(base) && response.status() >= 400) errors.push(response.url());
  });
  let reports = 0;
  page.on("request", req => { if (req.url().endsWith("/api/env/admin/pilot")) reports++; });
  await page.goto(base + "/static/try.html");
  await page.locator("#verdict a").click();
  const paths = page.locator(".practice-paths article");
  await paths.first().waitFor();
  assert.equal(await page.locator("#env-pilot").count(), 0);
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/learn-"+width+".png"});
  const links = await paths.evaluateAll(cards => cards.map(card =>
    Array.from(card.querySelectorAll("ol a"), link => link.hash)));
  assert.deepEqual(links.map(steps => steps.length), [5, 5, 6]);
  const drafts = [];
  for (const [i, steps] of links.entries()) {
    await paths.nth(i).locator("ol a").first().click();
    for (const [j, hash] of steps.entries()) {
      await page.waitForURL(base + "/" + hash);
      const nav = page.locator(".practice-next").filter({hasText: `Step ${j + 1} of ${steps.length}`});
      await nav.waitFor();
      await page.locator(hash.startsWith("#/task/") ? "#env-work" : ".cn-top").waitFor();
      if (await page.locator("#editor").count()) {
        drafts.push(hash);
        await page.locator("#editor textarea").first().focus();
        await page.keyboard.insertText("# draft for " + hash);
        await page.waitForFunction(h => state.editor.getValue().includes(h), hash);
      }
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), hash);
      await nav.locator("a").last().click();
    }
    await paths.first().waitFor();
  }
  assert.equal(drafts.length, 3);
  for (const hash of drafts) {
    await page.locator(`.practice-paths a[href="${hash}"]`).click();
    await page.locator(".practice-next").waitFor();
    await page.waitForFunction(h => state.editor?.getValue().includes("# draft for " + h), hash);
    await page.locator(".practice-next a").first().click();
    await paths.first().waitFor();
  }
  await page.goto(base + "/#/admin");
  await page.locator("#env-pilot-load").waitFor();
  assert.equal(reports, 0);
  await page.locator("#env-pilot-load").click();
  await page.locator("#env-wake").waitFor();
  assert.equal(reports, 1);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1200, 390]) await check(browser, process.argv[2], width); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
