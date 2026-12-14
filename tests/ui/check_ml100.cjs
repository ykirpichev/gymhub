// Exercise the actual course catalog, then simulate a partial and a completed board.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width, height:850}, colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.addInitScript(() => localStorage.setItem("gymhub:editor", "plain"));
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const path = page.locator(".ml-path");
  const bar = page.locator('.prep-bar[aria-label="ML 100"]').first();
  await page.goto(base + "/#/gyms");
  const guide = page.locator(".learning-path");
  const toggle = guide.locator("summary");
  await toggle.waitFor();
  assert.equal(await guide.evaluate(el => el.open), width >= 900);
  await toggle.press("Enter");
  await fits();
  await page.locator("#gym-search").fill("NumPy");
  assert(!await guide.isVisible());
  await page.locator("#clear-search").click();
  assert(await guide.isVisible());
  assert.equal(await guide.evaluate(el => el.open), width < 900);
  await page.locator(".ml-entry").click();
  await path.waitFor();
  await fits();
  const catalog = await page.evaluate(async () => {
    const {gyms} = await api("/api/home");
    const data = ml100.plan(gyms);
    const last = data.sessions[7].steps[0];
    const [gym, slug] = last.key.split("/");
    gyms.find(g => g.id === gym).progress = {exercises:{[slug]:{langs:{answer:{first_solved:"2026-04-01"}}}}};
    return {sizes:data.sessions.map(m => m.steps.length), keys:data.steps.map(s => s.key),
      lessons:data.sessions.filter(m => m.lesson).length, missing:data.missing,
      nextAfterSolve:ml100.plan(gyms, {last:last.key}).next.number,
      code:data.steps.filter(s => s.kind === "code").length};
  });
  assert.deepEqual(catalog.sizes, Array(10).fill(10));
  assert.equal(new Set(catalog.keys).size, 100);
  assert.equal(catalog.lessons, 10);
  assert.equal(catalog.missing, 0);
  assert.equal(catalog.code, 46);
  assert.equal(catalog.nextAfterSolve, 72);
  if (width > 600) {
    await page.locator(".ml-actions .primary").click();
    await page.locator("#q-answer").fill("0");
    await page.locator("#q-submit").click();
    await page.locator("#q-result .book-notice").waitFor();
    assert.equal(await bar.locator(".prep-solved").innerText(), "");
    await page.locator("#q-answer").fill("(5, 4, 3)");
    await page.locator("#q-submit").click();
    await bar.getByText("✓ Complete").waitFor();
    await page.locator('[data-nav="gyms"]').click();
    await page.getByText("1 of 100 solved", {exact:true}).waitFor();
    await page.getByRole("link", {name:"Continue", exact:true}).click();
    await page.waitForURL("**/#/ml100/pytorch-numpy/broadcast_bug");
    await bar.locator("a").first().click();
  }
  await page.locator(".ml-meter .done").waitFor();
  assert.equal(await page.locator(".ml-meter .done").count(), 1);
  await page.locator(".ml-hero a").click();
  // Miss only module 2. The placement check does not change any grades.
  for (const choice of [1,0,0,2,1,0,2,1,0,2]) {
    await page.locator(".ml-check label").nth(choice).click();
    await page.locator(".ml-check button.primary").click();
  }
  await page.getByText("9 of 10 correct").waitFor();
  await fits();
  await page.locator(".ml-check .primary").click();
  await bar.waitFor();
  assert.equal(await bar.getAttribute("data-step"), "ml-fundamentals/ml_workflow_order");
  await page.locator('[data-nav="home"]').click();
  await page.locator('.plan-focus a.button[href="#/ml100/ml-fundamentals/ml_workflow_order"]').waitFor();
  await page.reload();
  await page.locator(".plan-focus .button").click();
  await bar.locator("a").first().click();
  await page.locator(".ml-intro").getByText("Data & evaluation").waitFor();
  assert.equal(await page.locator(".ml-meter .done").count(), 1);
  await page.locator(".ml-actions a").last().click();
  await page.locator('.prep-bar[data-step="ml-fundamentals/evaluation_lesson"]').first().waitFor();
  await bar.locator("a").first().click();
  await page.locator("#ml-private").click();
  await page.locator("#ml-pace").selectOption("45");
  await page.locator("#ml-preview").click();
  await page.locator("#plan-preview").getByText("ML 100 · Data & evaluation").first().waitFor();
  await page.locator("#plan-preview button").click();
  await page.locator(".prep-detail").waitFor();
  await page.locator('[data-nav="plans"]').click();
  await page.locator(".ml-entry").click();
  await path.waitFor();
  if (width < 600) await page.getByLabel("Choose a module").selectOption({index:0});
  else await page.locator(".ml-layout nav a").first().click();
  await page.locator('a.ml-row[href$="/segment_sum"]').click();
  await page.locator("#btn-test").waitFor();
  await fits();
  await page.evaluate(() => state.editor.setValue("# test draft"));
  await bar.locator("a").first().click();
  await page.locator(".ml-actions .primary").click();
  await page.locator("#btn-test").waitFor();
  assert.equal(await page.evaluate(() => state.editor.getValue()), "# test draft");

  let partial = true;
  await page.route("**/api/home*", async route => {
    const response = await route.fetch();
    const data = await response.json();
    for (const gym of data.gyms) {
      gym.progress = {exercises:Object.fromEntries(gym.problem_list.map(p => [p.slug,{langs:{python:{first_solved:"2026-04-01"}}}]))};
    }
    if (partial) data.gyms = data.gyms.filter(g => g.id !== "ml-coding");
    await route.fulfill({response, json:data});
  });
  await page.goto(base + "/#/ml100");
  await page.locator("#ml-reload").waitFor();
  assert.equal(await page.locator(".ml-meter .done").count() + await page.locator(".ml-meter .missing").count(), 100);
  assert(!await page.locator(".ml-hero").getByText(/All 100 solved/).count());
  partial = false;
  await page.locator("#ml-reload").click();
  await page.locator(".ml-hero").getByText(/All 100 solved/).waitFor();
  assert.equal(await page.locator(".ml-meter .done").count(), 100);
  await fits();
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1200,390]) await check(browser, process.argv[2], width);
  } finally { await browser.close(); }
})();
