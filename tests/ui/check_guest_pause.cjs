const assert = require("node:assert/strict");
const {chromium} = require("playwright");
const base = process.argv[2];

async function check(browser, width) {
  const page = await browser.newPage({viewport: {width, height: 850}});
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("response", r => {
    if (r.url().startsWith(base + "/") && r.status() >= 400) errors.push(r.status() + " " + r.url());
  });
  await page.goto(base);
  await page.waitForURL(base + "/guest");
  await page.locator(".guest-pause").waitFor();
  await page.locator(".bug-hunt").waitFor();
  await page.locator('[data-nav="gyms"]').click();
  await page.locator('.gym-row[href="/gyms/basics"]').first().click();
  await page.locator('a[href="/gyms/basics/pick"]').first().click();
  await page.getByLabel("Four").check();
  await page.locator("#q-submit").click();
  await page.locator("#q-result .good").waitFor();
  await page.reload();
  await page.locator(".q-head .good").waitFor();
  assert(await page.getByLabel("Four").isChecked());
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.goto(base + "/guest#/papers/flash-attention/quick");
  await page.getByRole("button",{name:"Open five-question guide"}).click();
  await page.locator(".paper-path h1").filter({hasText: "FlashAttention"}).waitFor();
  assert.deepEqual(await page.context().cookies(base), []);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1280, 390]) await check(browser, width);
  } finally { await browser.close(); }
})().catch(e => {console.error(e); process.exit(1);});
