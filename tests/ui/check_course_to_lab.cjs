// A new learner can find the next activity and read through to a single-language lab.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const {feedback} = require("./learner_controls.cjs");

async function check(browser, width, height) {
  const page = await browser.newPage({viewport:{width, height}});
  page.setDefaultTimeout(12000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  const course = process.argv[2] + "/#/gym/cpp";
  const shot = async name => {
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.equal(await page.locator("body > .feedback-launch").count(), 0);
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({
      fullPage:name === "course" && width === 1440, path:process.env.GYMHUB_UI_SCREENSHOTS + "/" + name + width + ".png"
    });
  };
  await page.goto(course);
  await page.locator(".course-track[open] .ex-row.next").waitFor();
  assert.equal(await page.locator(".course-track[open]").count(), 1);
  assert.equal(await page.locator(".coach-summary").count(), 0);
  assert.equal(await page.locator("#gym-next a").getAttribute("href"), "#/gym/cpp/cpp_routes");
  await shot("course");
  if (width === 1440) {
    const pixels = await page.evaluate(() => document.documentElement.scrollHeight);
    assert(pixels < 2.2 * height, "Course height " + pixels);
  }
  await page.goto(course + "/cpp_arithmetic");
  const next = page.locator(".cn-bottom a");
  await next.waitFor();
  assert.equal(await next.innerText(), "Next: Count result pages");
  assert.equal(await page.locator(".q-statement > h1").count(), 1);
  assert(await page.locator(".q-statement > h1:first-child + .ex-duration").isVisible());
  const first = await page.locator(".q-statement > p").first().boundingBox();
  assert(first.y >= 0 && first.y + first.height < height);
  await shot("lesson");
  await next.scrollIntoViewIfNeeded();
  await shot("next");
  await next.click();
  await page.locator(width === 390 ? "#editor textarea" : "#editor .monaco-editor").waitFor();
  await page.locator(".cn-top").waitFor();
  assert(await page.locator("#tab-statement > h1:first-child + .ex-duration").isVisible());
  assert(await page.locator("#lang").isHidden());
  assert.deepEqual(await page.locator("#tabs button:visible").allTextContents(), ["Problem","Help"]);
  for (const id of ["btn-run","btn-test"]) {
    assert(await page.locator("#" + id).evaluate(el => {
      const rect = el.getBoundingClientRect();
      return el.contains(document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2));
    }));
  }
  await shot("lab");
  await page.locator("#more-menu summary").click();
  await page.locator("#more-menu [data-quick-refresher]").waitFor();
  assert(await page.locator("#btn-bench").isHidden());
  await shot("actions");
  await page.keyboard.press("Escape");
  await feedback(page, "Comment on content");
  await page.locator("[name=comment]").waitFor();
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    await check(browser, 1440, 900);
    await check(browser, 390, 844);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
