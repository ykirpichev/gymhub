"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width, height:850}, colorScheme:width < 600 ? "dark" : "light"});
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.setDefaultTimeout(9000);
  const fits = async name => {
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({
      path:process.env.GYMHUB_UI_SCREENSHOTS + "/report-" + name + width + ".png", fullPage:true});
  };
  const url = base + "/#/ml100/solutions/pytorch-numpy/segment_sum";
  const area = page.locator(".ml-community");
  await page.goto(url);
  await area.getByText(/Approach 1/).click();
  await area.locator(".ml-publish summary").click();
  await area.locator("textarea").fill("My unsent draft");
  await area.getByText("Report this approach").click();
  await area.getByLabel("Reason").selectOption("personal");
  await fits("form");
  await area.getByRole("button", {name:"Send report"}).click();
  await area.getByText(/Reported to the board admins/).waitFor();
  assert.equal(await area.locator("textarea").inputValue(), "My unsent draft");
  assert.equal(await area.locator(".ml-approach").count(), 0);
  await page.reload();
  await area.getByText(/No other learners/).waitFor();

  await page.goto(base + "/#/admin");
  await page.getByText("Review reported ML 100 solutions").click();
  await area.getByText("Personal information or secrets (1)").waitFor();
  assert.equal(await area.locator("pre").count(), 0);
  await area.getByRole("button", {name:"Review solution"}).click();
  await area.getByText(/# peer/).waitFor();
  assert.equal(await area.locator("script, p b").count(), 0);
  await fits("admin");
  const hide = width === 390;
  await area.getByRole("button", {name:hide ? "Hide solution" : "Dismiss reports"}).click();
  await area.getByText(hide ? "Solution hidden. Reports closed." : "Reports dismissed.").waitFor();
  await area.getByText("No open solution reports.").waitFor();
  await page.goto(url);
  await area.getByText(/No other learners/).waitFor();
  assert.deepEqual(errors, []);
}

(async () => {
  const browser = await chromium.launch();
  try { await check(browser, process.argv[2], Number(process.argv[3])); }
  finally { await browser.close(); }
})();
