const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width, height:860}});
  page.setDefaultTimeout(12000);
  const failures = [];
  page.on("pageerror", error => failures.push(error.message));
  page.on("request", req => {
    if (req.method() === "POST" && req.url().includes("/api/jobs")) failures.push(req.url());
  });
  const fits = async () => assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), page.url());
  await page.goto(base);
  const link = page.locator('.welcome-intro a[href="/gyms/rattle"]');
  await link.waitFor();
  assert.equal(await link.innerText(), "Rattle");
  const card = page.locator(".landing-gym").filter({has:page.locator('a[href="/gyms/rattle"]')});
  assert.match(await card.textContent(), /242 activities/);
  await fits();
  await link.click();
  await page.waitForURL(base + "/gyms/rattle");
  const first = page.locator('a[href="/gyms/rattle/why_proofs"]').first();
  await first.waitFor({state:"attached"});
  const details = page.locator(".course-details");
  await details.locator(":scope > summary").click();
  await details.getByText(/Each of the 121 coding exercises follows/).first().waitFor();
  assert.match(await page.locator("body").innerText(), /121\s+lessons/);
  await fits();
  await first.click();
  const lesson = page.locator(".q-statement");
  await lesson.locator("code.language-rattle").waitFor();
  const check = lesson.locator("details").filter({hasText:"Show the reasoning"});
  await check.locator("summary").click();
  assert.match(await check.innerText(), /About half of all pairs/);
  await page.locator(".lesson-tools > summary").click();
  const editor = page.getByRole("textbox", {name:"Rattle program in main.rt"});
  assert.match(await editor.inputValue(), /midpoint\(200, 250\)/);
  await editor.press("Control+Enter");
  assert.equal(await page.locator(".rattle-example [data-run]").isVisible(), false);
  const signin = page.getByRole("link", {name:"Sign in to run on Modal"});
  assert.equal(await signin.getAttribute("href"), "/?signin=1#/gym/rattle/why_proofs");
  await fits();
  assert.deepEqual(failures, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1280, 390]) await check(browser, process.argv[2], width);
  } finally { await browser.close(); }
})();
