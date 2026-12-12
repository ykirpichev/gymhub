// Real disposable board and public tasks. Only the attempt history and earned pass are synthetic.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport: {width, height: 860}, isMobile: width < 500, hasTouch: width < 500});
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on("pageerror", error => { errors.push(error.stack); console.error(error); });
  const fit = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const shot = async name => {
    if (process.env.GYMHUB_PRACTICE_SHOTS) await page.screenshot({path: process.env.GYMHUB_PRACTICE_SHOTS + "/" + name + "-" + width + ".png"});
  };
  await page.goto(base + "/static/try.html");
  const review = page.locator("#policy-review");
  assert(await review.isHidden());
  await page.locator("#budget").press("Home");
  await page.locator("#budget").press("ArrowRight");
  await review.locator("summary").click();
  assert.match(await review.innerText(), /ChatGPT/);
  assert.match(await review.innerText(), /316 ms/);
  assert.match(await review.innerText(), /200 ms lower/);
  await fit();
  await page.locator("#reset-policy").click();
  assert(await review.isHidden());
  await page.locator("#verdict a").click();
  await page.locator('a[href="#/skills"]').first().click();
  await page.locator(".skill-grid").first().waitFor();
  assert.equal(await page.locator("#skill-download").count(), 0);
  await page.route("**/api/env/tasks?progress=1", async route => {
    const data = await (await route.fetch()).json();
    data.tasks.find(t => t.gym === "terminal" && t.slug === "retry_storm").passed = true;
    await route.fulfill({json: data});
  });
  await page.reload();
  await page.selectOption("#skill-award", {label: "Service reliability"});
  assert.equal(await page.locator(".achievement canvas").getAttribute("aria-label"), "Service reliability · 1 exercise passed");
  const [download] = await Promise.all([page.waitForEvent("download"), page.locator("#skill-download").click()]);
  assert.equal(download.suggestedFilename(), "gymhub-achievement.png");
  const png = fs.readFileSync(await download.path());
  assert.equal(png.toString("ascii", 1, 4), "PNG");
  assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [1200, 630]);
  await fit();
  await shot("skills");

  await page.route("**/api/env/tasks/terminal/retry_storm", async route => {
    const data = await (await route.fetch()).json();
    const attempt = (id, bot = false) => ({
      session_id: String(id), task_version_id: data.task.id, gym: "terminal", slug: "retry_storm",
      created_at: Date.now()/1000 - id * 3600, state: "completed", mode: "practice", feedback_given: true, reviewable: true,
      entrant: bot ? {view: "agent", agents: 1, humans: 0, agents_detail: [{model: "Model A"}]} : {view: "human", agents: 0, humans: 1},
      result: {tier: "trusted_worker", status: bot ? "passed" : "failed", reward: bot ? 1 : 0, elapsed_ms: 93000,
        components: {p99_ms: bot ? 180 : 220}, verify_ms: 150, usage: bot ? {hosted_pending: true} : {cost_usd: 0}},
    });
    data.sessions = [attempt(1), attempt(2), attempt(3,true), {...attempt(4), task_version_id: "old"},
      {...attempt(5), competition_id: "week"}, {...attempt(6), result: {...attempt(6).result, tier: "self_reported"}}];
    await route.fulfill({json: data});
  });
  let fetched = 0;
  await page.route("**/api/env/sessions/1/compare/3", async route => {
    fetched++;
    await route.fulfill({json: {files: [{path: "inference_client/retry.py", status: "changed", diff: "-old\n+<img src=x>\n"}]}});
  });
  await page.goto(base + "/#/task/terminal/retry_storm");
  const box = page.locator("#practice-compare");
  await box.locator("table").waitFor();
  assert.match(await page.locator("#env-work").innerText(), /idempotency key/);
  const hints = page.locator("#practice-hints");
  assert.equal(await hints.locator("h4").count(), 0);
  await hints.locator("button").click();
  assert.equal(await hints.locator("h4").count(), 1);
  assert.doesNotMatch(await hints.innerText(), /Hint 2/);
  await hints.locator("button").click();
  await hints.locator("button").click();
  assert(await hints.locator("button").isDisabled());
  const table = await box.locator("table").innerText();
  for (const label of ["You", "AI only", "Model A", "Failed", "Passed", "p99 ms", "1m 33s", "Pending", "$0.000000"]) assert(table.includes(label), table);
  assert.equal(await box.locator("select").first().locator("option").count(), 3);
  assert.equal(fetched, 0);
  await box.getByText("Compare code").click();
  await box.locator("pre").waitFor();
  assert.equal(fetched, 1);
  assert.equal(await box.locator("img").count(), 0);
  assert.match(await box.locator("pre").innerText(), /<img src=x>/);
  await box.evaluate(el => el.scrollIntoView({block:"start"}));
  await shot("review");
  await fit();
  await box.locator("select").last().selectOption("1");
  assert.equal(await box.locator("pre").count(), 0);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1200, 390]) await check(browser, process.argv[2], width);
  } finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode = 1;});
