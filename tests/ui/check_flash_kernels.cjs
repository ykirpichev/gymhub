// Exercise both passes and the cloud submission path without sending a GPU job.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, base, slug, width) {
  const page = await browser.newPage({viewport:{width, height:900}});
  page.setDefaultTimeout(12000);
  const errors = [], posts = [];
  page.on("pageerror", e => errors.push(e.message));
  const target = {cloud:"T4"};
  await page.route("**/api/run-targets?*", route => route.fulfill({json:{choices:[
    {target, name:"Cloud T4 (Modal)", hardware:"T4 GPU", kind:"cloud"}
  ]}}));
  await page.route("**/api/jobs", route => {
    posts.push(route.request().postDataJSON());
    return route.fulfill({status:409, json:{detail:"Fixture stopped before billing"}});
  });
  await page.goto(base + "/#/gym/flash-kernels/" + slug);
  const widget = page.locator('.widget[data-widget="flash-attention"]');
  await widget.waitFor();
  const press = name => widget.getByRole("button", {name, exact:true}).click();
  const feedback = () => widget.getByRole("status").filter({hasText:/./}).last().textContent();
  assert.ok(await widget.evaluate(w => [w, w.querySelector(".fa-grid, .fa-merge-grid")].every(el => el.scrollWidth <= el.clientWidth + 1)));
  if (slug === "forward") {
    await press("Keep max");
    assert.match(await feedback(), /Try again/);
    await press("Next tile");
    await press("Raise max");
    assert.match(await feedback(), /Correct.*0\.018/);
    await press("Next tile");
    assert.match(await widget.locator(".fa-step").textContent(), /multiplied by exp\(1 − 5\) = 0\.018/);
    await press("Keep max");
    assert.match(await feedback(), /Correct/);
    await press("Next tile");
    const output = widget.locator(".w-stat b");
    assert.equal(await output.nth(3).textContent(), await output.nth(4).textContent());
    const result = await output.nth(3).textContent();
    await widget.getByLabel("Tile width").selectOption("3");
    await press("Next tile");
    await press("Next tile");
    assert.equal(await output.nth(3).textContent(), result);
    await widget.getByLabel("Attention").selectOption("causal");
    await widget.getByLabel("Query").selectOption("0");
    await press("Next tile");
    await press("Skip tile");
    assert.match(await feedback(), /Correct.*masked/);
    await press("Next tile");
    assert.equal(await output.nth(3).textContent(), "2.000");
  } else if (slug === "backward") {
    await press("Negative");
    assert.match(await feedback(), /Correct/);
    await press("Next key");
    await press("Positive");
    assert.match(await feedback(), /Correct/);
    await widget.getByLabel("Attention").selectOption("causal");
    await widget.getByLabel("Query").selectOption("0");
    await press("Next key");
    await press("Zero");
    assert.match(await feedback(), /Correct.*Masked/);
  }
  assert.equal(posts.length, 0);
  for (const lang of slug === "shard_merge_triton" ? ["triton"] : ["triton", "cuda"]) {
    if (slug === "shard_merge_triton") {
      assert(await page.locator("#lang").isHidden());
      assert.equal(await page.locator("#lang").inputValue(), lang);
    } else await page.locator("#lang").selectOption(lang);
    await page.waitForFunction(lang => state.editor?.getValue().includes(lang === "triton" ? "@triton.jit" : 'extern "C"'), lang);
    const code = await page.evaluate(() => state.editor.getValue());
    assert.match(code, /TODO/);
    assert.equal(code.includes("dQ"), slug === "backward");
    await page.locator("#run-on").selectOption(JSON.stringify(target));
    for (const action of ["run","bench"]) {
      if (action === "bench" && !await page.locator("#btn-bench").isVisible())
        await page.locator("#more-menu summary").click();
      const sent = page.waitForRequest(req => req.url().endsWith("/api/jobs") && req.method()==="POST");
      await page.locator("#btn-" + action).click();
      const job = (await sent).postDataJSON();
      assert.equal(job.gym, "flash-kernels");
      assert.deepEqual(job.target, target);
      assert.equal(job.lang, lang);
      assert.equal(job.code, code);
      assert.equal(job.action, action);
      assert.equal(job.slug, slug);
    }
  }
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    await check(browser, process.argv[2], "forward", 1280);
    await check(browser, process.argv[2], "backward", 390);
    await check(browser, process.argv[2], "shard_merge_triton", 390);
  } finally { await browser.close(); }
})();
