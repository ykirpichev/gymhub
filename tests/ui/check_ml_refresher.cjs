// Verify the course inventory from the board. A search-only fallback is insufficient for a catalog item.
const {openRefresher} = require("./learner_controls.cjs");
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const [base, gym] = process.argv.slice(2);
const coding = gym === "ml-coding";

async function check(browser, width, ide = false) {
  const page = await browser.newPage({viewport:{width, height:850}, colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(10000);
  await page.addInitScript(ide => {
    localStorage.setItem("gymhub:editor", ide ? "full" : "plain");
    localStorage.setItem("gymhub:view", ide ? "ide" : "simple");
  }, ide);
  const errors = [], requests = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", r => {
    requests.push(r.url());
    if (r.url().includes("/api/jobs") && r.method() === "POST") errors.push(r.url());
  });
  const button = page.locator("[data-quick-refresher]");
  const drawer = page.getByRole("dialog", {name:"Quick refresher"});
  const heading = drawer.locator("article h2");
  const input = drawer.getByRole("searchbox");
  const go = async slug => {
    await page.goto(base + "/#/gym/" + gym + "/" + slug);
    await page.locator('[data-quick-refresher="' + gym + '/' + slug + '"]').waitFor({state:"attached"});
    assert.equal(await button.count(), 1, slug);
  };
  const shot = async label => {
    await page.waitForFunction(d => d.scrollWidth <= d.clientWidth && document.documentElement.scrollWidth <= innerWidth,
      await drawer.elementHandle());
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({
      path:process.env.GYMHUB_UI_SCREENSHOTS + "/ref-" + gym + "-" + label + width + ".png"
    });
  };
  const {problems} = await (await page.request.get(base + "/api/gyms/" + gym)).json();
  // A track opens with a lesson. ML Coding has one per track, so every card links to it.
  const lessons = new Map(problems.filter(p => p.kind === "lesson").reverse().map(p=>[p.track,p.slug]));
  assert.equal(lessons.size, coding ? 9 : 12);
  if (coding) assert.equal(problems.length - lessons.size, 86);

  if (coding) {
    await go("softmax_cross_entropy");
    await page.waitForFunction(() => state.editor?.getModel());
    await page.evaluate(() => state.editor.setValue("# preserve this draft"));
    assert(!requests.some(u=>u.includes("refresher-ml-coding.js")));
    await page.keyboard.press("Alt+Shift+r");
    await heading.filter({hasText:"Stable softmax"}).waitFor();
    assert(!requests.some(u=>u.includes("tensor-refresher.js")));
    await shot("softmax");
    await drawer.getByRole("button",{name:"NumPy & PyTorch"}).click();
    await drawer.locator("tensor-refresher").waitFor();
    await input.fill("unsqueeze");
    await drawer.getByText("Add an axis",{exact:true}).waitFor();
    await page.keyboard.press("Escape");
    await drawer.waitFor({state:"hidden"});
    await openRefresher(page);
    assert.equal(await input.inputValue(), "unsqueeze");
    await drawer.getByRole("button",{name:/← ML Coding/}).click();
    await heading.filter({hasText:"Stable softmax"}).waitFor();
    assert.equal(await page.evaluate(() => state.editor.getValue()), "# preserve this draft");
    await input.fill("LoRA");
    await input.press("Enter");
    await heading.filter({hasText:"Low-rank"}).waitFor();
    await drawer.getByRole("button",{name:"This exercise"}).click();
    if (ide) {
      await page.keyboard.press("Escape");
      await page.locator("#ide-side-problems").click();
      await page.locator('.ide-node.exercise[data-slug="pca"]').click();
      await page.locator('[data-quick-refresher="ml-coding/pca"]').waitFor({state:"attached"});
      await openRefresher(page);
      await heading.filter({hasText:"Principal component"}).waitFor();
      await page.locator('.ide-tab[data-tab="softmax_cross_entropy/python"]').click();
      await heading.filter({hasText:"Stable softmax"}).waitFor();
      assert.equal(await page.evaluate(() => state.editor.getValue()), "# preserve this draft");
    }
  } else {
    await go("sigmoid_calc");
    const field = page.locator("#q-answer");
    await field.fill("0.123");
    await field.press("Alt+Shift+r");
    await heading.filter({hasText:"Score, probability, loss"}).waitFor();
    assert(!requests.some(u=>u.includes("refresher-ml-coding.js")));
    assert.match(await drawer.locator(".syntax code").innerText(), /logaddexp/);
    assert.doesNotMatch(await drawer.locator("article").innerText(), /0\.88/);
    await shot("review");
    await input.fill("calibration error");
    await input.press("Enter");
    await heading.filter({hasText:"Calibration error"}).waitFor();
    await page.keyboard.press("Escape");
    await drawer.waitFor({state:"hidden"});
    assert.equal(await field.inputValue(), "0.123");
    await go("debug_overfitting");
    await openRefresher(page);
    await heading.waitFor();
    await shot("diagnosis");
  }
  await drawer.getByRole("button",{name:"All topics"}).click();
  assert.equal(await drawer.locator(".chapter").count(), lessons.size);
  await page.keyboard.press("Escape");
  await drawer.waitFor({state:"hidden"});

  if (width > 900 && !ide) {
    // check_catalog_refresher.cjs matches the ML Fundamentals cards to its catalog.
    for (const {slug, track, kind} of coding ? problems : []) {
      await go(slug);
      await openRefresher(page);
      await heading.waitFor();
      assert.equal(await input.inputValue(), "", slug);
      const link = drawer.locator('article a[target="_blank"]');
      assert.equal(await link.getAttribute("href"), "#/gym/" + gym + "/" + lessons.get(track), slug);
      assert((await drawer.locator("article > pre").innerText()).trim(), slug);
      if (kind === "code") assert((await drawer.locator(".syntax code").innerText()).trim(), slug);
      await drawer.getByRole("button", {name:"Close quick refresher"}).click();
    }
    await page.goto(base + "/#/review/" + gym + "/" + (coding ? "pca" : "ece_score"));
    await page.locator(".review-note").waitFor();
    await page.keyboard.press("Alt+Shift+r");
    assert.equal(await button.count(), 0);
    assert.equal(await drawer.count(), 0);
  }
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    await check(browser, 1280);
    await check(browser, 390);
    if (coding) await check(browser, 1440, true);
  } finally {await browser.close();}
})();
