// Exercise the draft and submission UI without starting a paid GPU job.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, base, gym, lang, width) {
  const page = await browser.newPage({viewport: {width, height: 860}});
  page.setDefaultTimeout(12000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  const target = {cloud:"T4"};
  await page.route("**/api/run-targets?*", route => route.fulfill({json:{choices:[
    {target, name:"Cloud T4 (Modal)", hardware:"T4 GPU", kind:"cloud"}
  ]}}));
  const posts = [];
  await page.route("**/api/jobs", route => {
    posts.push(route.request().postDataJSON());
    return route.fulfill({status:409, json:{detail:"Fixture stopped before billing"}});
  });
  await page.goto(base + "/#/gym/" + gym + "/causal_attention");
  const load = page.getByRole("button", {name:"Load lab starter"});
  await load.click();
  await page.getByText("Starter loaded. Find the TODO.").waitFor();
  const code = await page.evaluate(() => state.editor.getValue());
  assert.match(code, lang === "triton" ? /@triton.jit/ : /__global__/);
  assert.equal(posts.length, 0);
  await page.locator("#run-on").selectOption(JSON.stringify(target));
  for (const action of ["run","bench"]) {
    if (action === "bench" && !await page.locator("#btn-bench").isVisible())
      await page.locator("#more-menu summary").click();
    const sent = page.waitForRequest(req => req.url().endsWith("/api/jobs") && req.method()==="POST");
    await page.locator("#btn-" + action).click();
    const job = (await sent).postDataJSON();
    assert.deepEqual(job.target, target);
    assert.equal(job.lang, lang);
    assert.equal(job.code, code);
    assert.equal(job.action, action);
  }
  await page.evaluate(() => state.editor.setValue("// keep my draft"));
  page.once("dialog", dialog => dialog.dismiss());
  await load.click();
  await page.getByText("Draft kept.").waitFor();
  assert.equal(await page.evaluate(() => state.editor.getValue()), "// keep my draft");
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    await check(browser, process.argv[2], "triton", "triton", 1280);
    await check(browser, process.argv[2], "gpu", "cuda", 390);
  } finally { await browser.close(); }
})();
