// A lookup is local, preserves the draft and leaves the desktop editor usable.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];

async function check(browser, width, mode) {
  const page = await browser.newPage({viewport:{width, height:860}, colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(15000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("request", req => {
    if (req.url().startsWith(base + "/api/jobs") && req.method() === "POST") errors.push(req.url());
  });
  await page.addInitScript(mode => {
    localStorage.setItem("gymhub:editor", mode === "plain" ? "plain" : "full");
    localStorage.setItem("gymhub:view", mode === "ide" ? "ide" : "simple");
  }, mode);
  const button = page.getByRole("button", {name:"Quick refresher", exact:true});
  const drawer = page.getByRole("dialog", {name:/quick refresher/i});
  const query = drawer.getByRole("searchbox");
  const shot = async name => {
    assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({
      path:process.env.GYMHUB_UI_SCREENSHOTS + "/refresher-" + mode + "-" + name + width + ".png"
    });
  };
  await page.goto(base + "/#/gym/pytorch-numpy/segment_sum");
  await page.waitForFunction(() => state.editor?.getValue());
  const url = page.url();
  const draft = "# working draft";
  await page.evaluate(text => state.editor.setValue(text), draft);
  await shot("exercise");
  await button.click();
  await query.fill("unsqueeze");
  const torch = drawer.locator('td[data-label="PyTorch"]');
  assert.match(await torch.innerText(), /x\[:, None, :\][\s\S]+x\.unsqueeze\(1\)/);
  await shot("open");
  assert(await drawer.evaluate(el => el.scrollWidth <= el.clientWidth));
  if (width > 900) {
    const editor = page.locator(mode === "ide" ? "#ide-editor" : "#editor");
    assert((await drawer.boundingBox()).width <= (await editor.boundingBox()).x + 1);
    await page.evaluate(() => state.editor.focus());
    await page.keyboard.press("End");
    await page.keyboard.type("!");
    assert(await drawer.isVisible());
    await page.keyboard.press("Alt+Shift+r");
  } else {
    await drawer.getByRole("button",{name:"Close quick refresher"}).click();
  }
  await drawer.waitFor({state:"hidden"});
  assert.equal(await page.evaluate(() => state.editor.getValue()), draft + (width > 900 ? "!" : ""));
  assert.equal(page.url(), url);
  await page.keyboard.press("Alt+Shift+r");
  assert.equal(await query.inputValue(), "unsqueeze");
  await query.fill("axis=(0,1)");
  const rows = drawer.locator("tbody tr");
  assert.equal(await rows.count(), 3);
  const featureMean = rows.filter({hasText:"Mean per feature"});
  assert.match(await featureMean.innerText(), /mean\(dim=\(0, 1\)\)/);
  assert.match(await featureMean.innerText(), /\[5\.5, 6\.5, 7\.5\]/);
  await shot("axes");
  await query.fill("sliding window");
  const preview = drawer.locator(".window-preview");
  assert.deepEqual(await preview.locator("figure").first().locator("b").allTextContents(), ["1","2","6","7"]);
  assert.deepEqual(await preview.locator("figure").last().locator("b").allTextContents(), ["2","3","7","8"]);
  assert.equal(await preview.locator("p code").textContent(), "(4, 5) → (3, 4, 2, 2)");
  assert.equal(await drawer.getByRole("slider").count(), 0);
  assert(await drawer.evaluate(el => el.scrollWidth <= el.clientWidth));
  await shot("windows");
  await drawer.getByRole("button", {name:"Sliding windows"}).click();
  const [lab] = await Promise.all([
    page.waitForEvent("popup"),
    preview.getByRole("link", {name:/Explore in the NumPy lab/}).click()
  ]);
  await lab.waitForURL("**/#/plans/numpy/sliding-windows");
  await lab.getByRole("slider", {name:"Window position"}).waitFor();
  await lab.close();
  assert.equal(page.url(), url);
  assert.equal(await page.evaluate(() => state.editor.getValue()), draft + (width > 900 ? "!" : ""));
  for (const term of ["unfold", "sliding_window_view"]) {
    await query.fill(term);
    assert(await preview.isVisible());
  }
  await query.press("Escape");
  await drawer.waitFor({state:"hidden"});
  if (mode === "plain") {
    for (const route of ["ml100/pytorch-numpy/broadcast_shape_answer", "plans/numpy/distance", "plans/practice/broadcast/1/123"]) {
      await page.goto(base + "/#/" + route);
      await button.click();
      await query.fill("mean");
      await drawer.getByText("Mean per row", {exact:true}).waitFor();
      await drawer.getByRole("button",{name:"Close quick refresher"}).click();
    }
    await page.goto(base + "/#/gym/algo/merge_intervals");
    await page.locator("#editor textarea").waitFor();
    await button.click();
    await drawer.getByRole("heading", {name:"Merge intervals", exact:true}).waitFor();
    assert.equal(await drawer.locator("tensor-refresher").count(), 0);
    await shot("merge");
  }
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [width, mode] of [[390,"plain"],[1280,"plain"],[1440,"full"],[1440,"ide"]]) await check(browser,width,mode);
  } finally {await browser.close();}
})();
