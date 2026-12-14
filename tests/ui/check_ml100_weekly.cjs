"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width, height:880}, timezoneId:"Pacific/Auckland",
    colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const shot = async name => {
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({
      path:process.env.GYMHUB_UI_SCREENSHOTS + "/weekly-" + name + width + ".png", fullPage:true});
  };
  await page.addInitScript(() => {
    localStorage.setItem("gymhub:editor", "plain");
    Object.defineProperty(navigator, "clipboard", {value:{writeText:async url => { window.copied = url; }}});
  });
  const week = page.locator(".ml-week");
  const bar = page.locator(".prep-bar").first();
  await page.goto(base + "/#/ml100");
  await page.locator(".ml-week-entry").click();
  await week.waitFor();
  const current = await page.evaluate(() => api("/api/ml100/weekly"));
  assert.equal(await week.locator("h1").innerText(), current.title);
  assert.equal(await week.locator("a.ml-task").count(), 3);
  await week.locator("#ml-share").click();
  await week.getByText("Challenge link copied.").waitFor();
  assert.equal(await page.evaluate(() => window.copied), base + "/#/ml100/weekly/" + current.week);
  await fits();
  await shot("start");

  // The first edition stays addressable even after rollover.
  const first = base + "/#/ml100/weekly/2026-12-07";
  await page.goto(first);
  await week.getByText("Recover the missing events").waitFor();
  const active = current.week === "2026-12-07";
  if (!active) await week.getByText(/This challenge has closed/).waitFor();
  await week.locator("a.ml-task").first().click();
  await bar.waitFor();
  assert.equal(await page.locator(".q-choice input:checked").count(), 0);
  if (width > 600) {
    const select = id => page.locator('.q-choice input[value="' + id + '"]').check();
    await select("a");
    await page.locator("#q-submit").click();
    await page.locator("#q-result .book-notice").waitFor();
    await bar.locator("a").first().click();
    await week.waitFor();
    if (active) await week.locator(".ml-task.retry").waitFor();
    await week.locator("a.ml-task").first().click();
    await bar.waitFor();
    assert.equal(await page.locator(".q-choice input:checked").count(), 0);
    for (const id of ["a","c","e"]) await select(id);
    await page.locator("#q-submit").click();
    await bar.getByText("✓ Complete").waitFor();
    await bar.locator(".button").click();
    await page.locator('.prep-bar[data-step="pytorch-numpy/repeated_index_add"]').first().waitFor();
    await select("b");
    await page.locator("#q-submit").click();
    await bar.getByText("✓ Complete").waitFor();
    await bar.locator(".button").click();
    await page.locator('.prep-bar[data-step="pytorch-numpy/segment_sum"]').waitFor();
    await bar.getByText("View results").click();
    await week.waitFor();
    await page.reload();
    await week.waitFor();
    assert.equal(await week.locator(".ml-task.passed").count(), active ? 2 : 0);
    await shot("results");
  }
  await page.goto(base + "/#/ml100/weekly/invalid");
  await page.getByText("Challenge unavailable").waitFor();
  await page.getByText("This week’s challenge").click();
  await week.waitFor();
  // Simulate reopening a dated link after the next Monday, with one gym unavailable.
  await page.route("**/api/ml100/weekly?week=2026-12-07", async route => {
    const response = await route.fetch();
    const card = await response.json();
    card.active = false;
    card.steps[2] = {status:"unavailable"};
    await route.fulfill({response, json:card});
  });
  await page.goto(first);
  await week.getByText(/This challenge has closed/).waitFor();
  await week.locator(".ml-debrief").waitFor();
  await week.getByText(/Unavailable on this board/).waitFor();
  assert.equal(await week.locator("a.ml-task").count(), 2);
  await week.getByText(/Open this week/).click();
  await week.getByText("Your tasks").waitFor();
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
