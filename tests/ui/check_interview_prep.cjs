// Exercise the real board and lesson grader. Leave code in the editor as a draft.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport: {width, height: 860}, colorScheme: width < 500 ? "dark" : "light"});
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on("pageerror", err => errors.push(err.message));
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.goto(base);
  async function interviewGoal() {
    await page.locator("#learning-goal").fill("I want to prepare for an ML interview");
    await page.locator(".goal-form button").click();
  }
  await interviewGoal();
  await page.locator(".prep-entry a").click();
  const days = page.locator(".prep aside a");
  async function pick(day) {
    if (width > 800) await days.nth(day-1).click();
    else await page.locator(".prep select").selectOption({index: day-1});
  }
  await page.locator(".prep-head").waitFor();
  assert.equal(await days.count(), 7);
  await fits();
  if (width > 500) {
    await page.locator(".prep-head a").click();
    await page.locator("#q-submit").click();
    await page.locator(".prep-solved").first().filter({hasText: "Complete"}).waitFor();
    await page.locator(".prep-bar").first().locator(".button").click();
    await page.locator(".prep-bar[data-step='ml-coding/standardize_features']").waitFor();
    await page.evaluate(() => state.editor.setValue("# my draft"));
    await page.locator(".prep-bar a").first().click();
  }
  await page.getByText("1 of 25 complete", {exact:true}).waitFor();
  await page.locator(".prep-head a").click();
  await page.locator(".prep-bar[data-step='ml-coding/standardize_features']").waitFor();
  if (width > 500) assert.equal(await page.evaluate(() => state.editor.getValue()), "# my draft");
  await page.locator(".prep-bar a").first().click();
  await pick(6);
  await page.locator(".prep-lab summary").click();
  await page.locator("[data-forward]").click();
  const result = page.locator(".tile-result");
  assert.match(await result.innerText(), /0.135/);
  await page.locator("[data-forward]").click();
  const outputs = () => result.locator("p:last-child b").allTextContents();
  assert.deepEqual(await outputs(), ["2.884","2.884"]);
  await page.locator(".prep-lab input").check();
  assert.match(await result.innerText(), /Skip the tile/);
  const masked = await outputs();
  assert.equal(masked[0], masked[1]);
  assert.notEqual(masked[0], "2.884");
  await fits();
  await page.locator('.prep-detail a[href="#/gym/flash-attention"]').click();
  await page.locator(".gym-intro").filter({hasText: "FlashAttention"}).waitFor();
  await fits();
  await page.locator('a[href="#/gym/flash-attention/kernel_lab"]').first().click();
  await page.locator('a[href="/static/flash_attention.py"]').waitFor();
  await page.locator('a[href="#/gym/triton/causal_attention"]').waitFor();
  await fits();
  await page.goto(base + "/#/gym/flash-attention/triton_update");
  const blanks = page.locator(".q-fill-code input");
  await blanks.first().waitFor();
  assert.equal(await blanks.count(), 4);
  await fits();
  await page.goto(base + "/#/plans");
  await page.locator(".plan-update > summary").click();
  await page.locator('.plan-update a[href="#/gym/flash-attention/conditional_rescale"]').waitFor();
  await page.goto(base + "/#/prep/week/day/6");
  await page.locator(".prep header a").last().click();
  await page.waitForURL("**/#/prep/short");
  await page.locator(".prep-head a[href*='/short/']").waitFor();
  assert.equal(await days.count(), 3);
  await pick(3);
  await page.getByText("Open mock →").click();
  const clock = page.locator("#mock-clock");
  await clock.click();
  await page.reload();
  await clock.filter({hasText: "Stop"}).waitFor();
  await clock.click();
  assert.equal(await clock.innerText(), "Start 45 min");
  await fits();
  await page.locator('[data-nav="home"]').click();
  await page.locator('.plan-focus .button[href^="#/prep/short/"]').waitFor();
  await page.locator(".other-goal summary").click();
  await interviewGoal();
  await page.locator(".prep-entry a[href='#/prep/short']").waitFor();
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1200, 390]) await check(browser, process.argv[2], width);
  } finally { await browser.close(); }
})();
