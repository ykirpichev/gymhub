// Follow the published course -> repository -> team links on a real, disposable board.
// Mark a lesson read on the disposable board. Never start a workspace or run code.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport: {width, height: 850}, isMobile: width < 500, hasTouch: width < 500});
  page.setDefaultTimeout(15000);
  const errors = [];
  const homeViews = [];
  let reports = 0;
  page.on("request", request => {
    const url = new URL(request.url());
    if (url.pathname === "/api/home") homeViews.push(url.searchParams.get("view"));
    if (url.pathname === "/api/env/admin/pilot") reports++;
  });
  page.on("pageerror", error => errors.push(error.stack));
  page.on("response", response => {
    if (response.url().startsWith(base) && response.status() >= 400) errors.push(response.url());
  });
  await page.goto(base + "/static/try.html");
  await page.locator("#verdict a").click();
  const paths = page.locator(".practice-paths article");
  await paths.first().waitFor();
  assert.deepEqual(homeViews, ["practice"]);
  assert.equal(reports, 0);
  await page.locator("#env-pilot-load").click();
  await page.locator("#env-wake").waitFor();
  assert.equal(reports, 1);
  const links = await paths.evaluateAll(cards => cards.map(card =>
    Array.from(card.querySelectorAll("ol a"), link => link.hash)));
  assert.deepEqual(links.map(steps => steps.length), [5, 5, 6]);
  const resume = page.locator(".practice-resume");
  const fit = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await fit();
  // Mark a lesson read, then resume at the first unfinished exercise, even after a reload.
  const first = paths.first();
  await first.locator("ol a").first().click();
  await page.locator("#q-submit").click();
  await page.locator("#q-submit:enabled").filter({hasText: "Read ✓"}).waitFor();
  await page.locator("#nav-tasks").click();
  await page.locator(".practice-paths progress").first().waitFor();
  assert.equal(await page.evaluate(() => scrollY), 0);
  assert.equal(await first.locator("progress").getAttribute("value"), "1");
  assert.equal(await first.locator('[aria-current="step"]').getAttribute("href"), links[0][1]);
  assert.equal(await resume.getAttribute("href"), links[0][1]);
  await fit();
  if (process.env.GYMHUB_PRACTICE_SHOTS) await page.screenshot({path: process.env.GYMHUB_PRACTICE_SHOTS + "/progress-" + width + ".png"});
  await resume.click();
  await page.locator(".practice-next").waitFor();
  await page.reload();
  await page.locator(".practice-next").filter({hasText: "Step 2 of 5"}).waitFor();

  await page.getByRole("link", {name: "Home", exact: true}).click();
  await page.locator(".goal-home .practice-resume").waitFor();
  assert(homeViews.includes("home") && !homeViews.includes(null));
  assert.equal(reports, 1);
  assert.equal(await resume.getAttribute("href"), links[0][1]);
  await fit();
  await resume.click();
  await page.locator(".practice-next a").first().click();
  await first.waitFor();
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
  // No work was run. Simply visiting a code step keeps its draft resumable without credit.
  assert.equal(await paths.last().locator("progress").getAttribute("value"), "0");
  await page.reload();
  assert.equal(await resume.getAttribute("href"), drafts.at(-1));
  await resume.click();
  await page.waitForFunction(h => state.editor?.getValue().includes("# draft for " + h), drafts.at(-1));
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1200, 390]) await check(browser, process.argv[2], width); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
