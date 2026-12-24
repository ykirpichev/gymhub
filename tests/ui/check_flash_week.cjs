const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width,height:900}});
  page.setDefaultTimeout(9500);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.addInitScript(() => localStorage.setItem("gymhub:editor","plain"));
  const login = async () => {
    await page.fill("#local-form [name=username]", "reader" + width);
    await page.fill("#local-form [name=password]", "practice-only");
    await page.click("#local-form button");
  };
  await page.goto(base + "/#/invite/flash-week");
  await login();
  await page.waitForSelector(".goal-home");
  await page.click(".user-menu summary");
  await page.click("#sign-out");
  await page.waitForSelector("#local-form");

  await page.goto(base + "/guest#/papers/flash-attention/quick");
  await page.getByRole("button",{name:"Open five-question guide"}).click();
  for (const step of ["problem","new","equation","backward","recall"]) {
    if (step==="new" || step==="equation") {
      await page.click("#step-" + step + " .fa-check summary");
      await page.click("#step-" + step + " .paper-reveal");
    }
    await page.click("#step-" + step + " .paper-next");
  }
  assert.equal(await page.getAttribute("[data-paper-signin]", "href"), "/?signin=1#/papers/flash-attention/quick/recall");
  const merge = "#/gym/flash-attention/shard_merge";
  const next = page.locator("[data-practice] > a");
  // A guest reads the public lab page first and signs in from there.
  assert.equal(await next.getAttribute("href"), "/gyms/flash-attention/shard_merge");
  await next.click();
  await page.locator(`a[href="/?signin=1${merge}"]`).first().click();
  await login();
  await page.click(".guest-transfer .primary");
  const editor = page.locator("#editor textarea");
  assert.match(await editor.inputValue(), /def solve\(shards\)/);
  assert.equal(new URL(page.url()).hash, merge);
  await page.click(".flash-course-link a");
  await page.waitForSelector("#step-recall[open]");
  assert.equal(new URL(page.url()).hash, "#/papers/flash-attention/quick/recall");
  assert.equal(await page.locator(".paper-step.done").count(), 5);
  await page.click("#step-recall .fa-extra summary");
  await page.click('#prove a[href="' + merge + '"]');
  await editor.fill("# original solution");
  await page.click("#btn-test");
  await page.locator("#banner").filter({hasText:"seven-day check is ready"}).waitFor();
  await page.goto(base + "/#/");
  await page.click(".flash-week a");
  await page.locator("#check-instructions").filter({hasText:"Seven-day check"}).waitFor();
  assert.equal(await page.locator("#tabs [data-tab=hints], #tabs [data-tab=tutor]").count(), 0);
  assert.match(await editor.inputValue(), /def combine\(left, right\)/);
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await editor.fill("# scratch solution");
  await page.reload();
  assert.equal(await editor.inputValue(), "# scratch solution");
  await page.click("#btn-test");
  await page.locator("#banner").filter({hasText:"passed on the first submission"}).waitFor();
  await page.click("#banner a");
  await page.waitForSelector(".goal-home");
  assert.equal(await page.locator(".flash-week").count(), 0);
  await page.goto(base + "/" + merge);
  assert.equal(await editor.inputValue(), "# original solution");
  assert.match(await page.innerText(".flash-course-link"), /passed on the first submission/);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1280, 390]) await check(browser, width); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
