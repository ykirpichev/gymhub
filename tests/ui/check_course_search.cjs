// The ML catalog includes a full tensor course and other courses that mention NumPy.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width, height:900}, colorScheme:width === 390 ? "dark" : "light"});
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const search = async query => {
    await page.locator("#learning-goal").fill(query);
    await page.locator(".goal-form button").click();
  };
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.goto(base);
  await search("nUmPy");
  const results = page.locator(".goal-results");
  const course = results.locator(".goal-overview");
  const topics = results.locator(".goal-topics a");
  const root = "#/gym/pytorch-numpy";
  assert.equal(await results.locator("a").first().getAttribute("href"), root);
  assert.match(await course.innerText(), /PyTorch and NumPy/);
  assert.deepEqual(await results.locator(".goal-topics a:visible").evaluateAll(links => links.map(a => a.hash)),
    ["arrays_lesson","broadcasting_lesson","indexing_lesson"].map(slug => root + "/" + slug));
  assert.equal(await results.getByText("Broadcasting", {exact:true}).getAttribute("href"), "#/plans/practice/broadcast");
  await fits();
  if (process.env.GYMHUB_UI_SCREENSHOTS) await results.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/numpy-"+width+".png"});
  await results.locator(".goal-course summary").click();
  assert(await topics.last().isVisible());
  const count = await topics.count();
  await fits();
  await results.locator("details.goal-list summary").click();
  await results.locator('a[href="#/gym/ml-coding/project_numpy_gpt"]').waitFor();
  await page.locator("#session-length").selectOption("10");
  assert(await course.isVisible());
  assert((await results.locator(".goal-list a").count()) > 0);
  for (const meta of await results.locator(".goal-list small").allTextContents()) {
    assert(Number(meta.match(/(\d+) min/)[1]) <= 10);
  }
  await course.click();
  await page.locator(".gym-intro h2").filter({hasText:"PyTorch and NumPy"}).waitFor();
  assert.equal(await page.locator("#f-track option").count() - 1, count);
  const activities = page.locator("#ex-list .ex-row");
  const total = await activities.count();
  assert.equal(await page.locator("#gym-next a").getAttribute("href"), await page.locator(".ex-row.next").getAttribute("href"));
  await page.locator(".course-details > summary").press("Enter");
  await page.locator(".course-details > p").first().waitFor();
  await fits();
  const expanded = page.locator(".course-track[open]");
  assert.equal(await expanded.count(), 1);
  assert(await expanded.locator(".ex-row.next").isVisible());
  const chapter = page.locator(".course-track").nth(1);
  const heading = chapter.locator("summary");
  assert(await chapter.locator(".ex-row").first().isHidden());
  await heading.press("Enter");
  assert(await chapter.locator(".ex-row").first().isVisible());
  await heading.press("Space");
  assert.equal(await expanded.count(), 1);
  const filter = page.locator("#toggle-filters");
  assert(await page.locator("#f-track").isHidden());
  await filter.click();
  await page.locator("#f-track").selectOption({index: 1});
  assert.equal(await expanded.count(), 1);
  assert.match(await filter.innerText(), /On/);
  assert.equal(await page.locator(".course-track").count(), 1);
  await page.locator('[data-level="easy"]').click();
  await page.locator("#f-unsolved").check();
  assert((await activities.count()) > 0 && (await activities.count()) < total);
  assert.equal(await page.locator(".ex-row .level.easy").count(), await activities.count());
  await fits();
  await page.reload();
  await page.locator(".course-track[open]").first().waitFor();
  assert(await page.locator("#f-track").isHidden());
  assert.match(await filter.innerText(), /On/);
  await filter.click();
  await page.locator("#f-track").selectOption("");
  assert.equal(await expanded.count(), await page.locator(".course-track").count());
  await page.locator("#clear-course").click();
  assert.equal(await expanded.count(), 1);
  assert.equal(await activities.count(), total);
  assert.equal(await page.locator("#f-track").inputValue(), "");
  assert(!await page.locator("#f-unsolved").isChecked());
  await page.locator('[data-nav="gyms"]').click();
  await page.locator("#gym-search").fill("NumPy");
  assert.equal(await page.locator("#gym-lists a").first().getAttribute("href"), root);
  assert.equal(await page.locator(`#gym-lists a[href="${root}"]`).count(), 1);
  await page.locator('[data-nav="home"]').click();
  await search("NumPy broadcasting");
  assert.equal(await course.count(), 0);
  assert.equal(await results.locator('a[href*="ml-coding"]').count(), 0);
  await results.locator('a[href="#/plans/practice/broadcast"]').waitFor();
  await results.locator('a[href="#/plans/numpy"]').waitFor();
  for (const [query, slug] of [["NumPy loss","loss"], ["One loss per example","loss"], ["weighted loss","mastery"], ["Catch a weighting error","mastery"]]) {
    await search(query);
    assert.equal(await results.locator("a").first().getAttribute("href"), "#/plans/numpy/"+slug);
    await fits();
  }
  await search("I want a full course about NumPy");
  await topics.nth(1).click();
  await page.waitForURL("**/" + root + "/broadcasting_lesson");
  await page.locator("#q-submit").waitFor();
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1260, 390, 320]) await check(browser, width); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
