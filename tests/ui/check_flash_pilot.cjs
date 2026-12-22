const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs/promises");

async function check(browser, guided) {
  const page = await browser.newPage({viewport:{width:guided ? 390 : 1280, height:850}});
  page.setDefaultTimeout(5000);
  const origin = "http://gymhub.test", errors = [];
  let uid = "ann";
  page.on("pageerror", error => errors.push(error.message));
  await page.addInitScript(flag => {
    crypto.getRandomValues = a => { a[2] = Number(flag); return a; };
    const start = Date.now();
    Date.now = () => start + Number(localStorage.getItem("offset"));
  }, guided);
  await page.route("**/*", route => {
    const url = new URL(route.request().url()), key = url.pathname;
    if (url.origin !== origin) return route.fulfill({body:""});
    if (key === "/" || key.startsWith("/static/")) return route.fulfill({path:path.join(process.argv[2], key === "/" ? "index.html" : path.basename(key))});
    if (route.request().method() !== "GET") errors.push(key);
    const fixtures = {"/api/me":{user:{name:uid, uid}, can_run:true, auth:"local"},
      "/api/home":{gyms:[], runners:[]}, "/api/runners":{runners:[]}};
    return route.fulfill({json:fixtures[key] || {}});
  });
  const click = selector => page.locator(".flash-pilot " + selector).click();
  const answer = async (number, why) => {
    await page.locator(".flash-pilot input[type=number]").fill(String(number));
    await page.locator(".flash-pilot input[type=radio]").nth(why).check();
    await click("form .primary");
  };
  const download = async () => {
    const event = page.waitForEvent("download");
    await click("[data-export]");
    return JSON.parse(await fs.readFile(await (await event).path(), "utf8"));
  };
  await page.goto(origin + "/#/papers/flash-attention");
  await page.waitForSelector(".fa-reader");
  assert.equal(await page.getByText("Try the short learning pilot").count(),0);
  await page.goto(origin+"/#/papers/flash-attention/pilot");
  await click("[data-start]");
  const first = await download();
  assert.equal(first.arm, guided ? "guided" : "reading");
  assert.deepEqual(first.results, {});
  await answer(guided ? 8 : 4, 1);
  if (guided) {
    await click("[data-retry]");
    await answer(3, 0);
    assert.match(await page.locator(".flash-pilot").innerText(), /becomes 9/);
  } else {
    assert.equal(await page.locator("[data-retry]").count(), 0);
    await click("summary");
  }
  await click("[data-next]");
  await click("[data-help]");
  await page.reload();
  assert(await page.locator("[data-help]").isDisabled());
  await answer(4, 2);
  await page.reload();
  await page.getByText("Two devices, one query").waitFor();
  assert.equal(await page.getByText(/The output is/).count(), 0);
  await answer(7, 0);
  const before = await download();
  assert.equal(before.results.apply.help, true);
  assert.equal(before.results.transfer.correct, true);
  assert.equal(before.results.retry?.correct, guided ? true : undefined);
  assert.equal(before.results.recall, undefined);
  assert.equal(before.id, first.id);
  assert(!JSON.stringify(before).includes("ann"));
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  uid = "eve";
  await page.reload();
  await page.locator("[data-start]").waitFor();
  uid = "ann";
  await page.evaluate(() => localStorage.setItem("offset", String(7 * 86400000)));
  await page.reload();
  await page.getByText("A week later").waitFor();
  assert.equal(await page.getByText(/Recover masses/).count(), 0);
  await answer(5, 1);
  const after = await download();
  assert(after.results.recall.correct && after.results.recall.delayHours >= 168);
  assert.deepEqual(before.results.transfer, after.results.transfer);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const guided of [true, false]) await check(browser, guided); }
  finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode = 1;});
