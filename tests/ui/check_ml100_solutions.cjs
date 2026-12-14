"use strict";

const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width, height:850}, colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.addInitScript(() => localStorage.setItem("gymhub:editor", "plain"));
  const area = page.locator(".ml-community");
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const prefix = width === 390 ? "weekly/2026-12-07/" : "";
  const url = base + "/#/ml100/" + prefix + "pytorch-numpy/segment_sum";
  await page.goto(url);
  await page.getByText("Community solutions", {exact:true}).click();
  await area.getByText(/Approach 1/).click();
  await area.getByText(/# peer/).waitFor();
  await area.locator(".ml-publish summary").click();
  assert.match(await area.locator(".ml-publish code").innerText(), /# local-dev/);
  assert.equal(await area.locator("script, summary b").count(), 0);
  await area.locator("textarea").fill("Sum all rows for each customer.");
  await fits();
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({
    path:process.env.GYMHUB_UI_SCREENSHOTS + "/community-" + width + ".png", fullPage:true});
  await area.getByText("Publish solution").click();
  await area.getByText(/Solution shared with/).waitFor();
  await page.reload();
  await area.getByText("View shared code").click();
  await area.locator("p").filter({hasText:"Sum all rows for each customer."}).waitFor();
  if (width === 390) {
    await page.goto(base + "/#/ml100");
    await page.getByText("Manage shared solutions").click();
    await area.getByText("Your shared solutions").waitFor();
  }
  await area.getByRole("button", {name:"Stop sharing", exact:true}).click();
  await area.getByText(/Sharing stopped/).waitFor();
  if (width === 390) {
    await page.goto(url);
    await page.getByText("Community solutions", {exact:true}).click();
  }
  await area.getByText(/Approach 1/).waitFor();
  await fits();
  await area.locator("a").first().click();
  await page.locator(".prep-bar").waitFor();
  assert.equal(page.url(), url);
  await page.goto(base + "/#/ml100/solutions/pytorch-numpy/pairwise_sq_dists");
  await area.getByText("Try it first").waitFor();
  assert.equal(await area.locator("pre, form").count(), 0);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1200,390]) await check(browser, process.argv[2], width);
  } finally { await browser.close(); }
})();
