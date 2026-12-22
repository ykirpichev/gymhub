// Run the actual board scripts against a small local catalog. No network or paid work.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const dir = process.argv[2];
const origin = "http://gymhub.test";

async function check(browser, width) {
  const page = await browser.newPage({viewport: {width, height: 900}});
  page.setDefaultTimeout(5000);
  let signedIn = false, pilot = false;
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const slugs = ["overload_lesson", "retry_amplification", "stop_retry_storm", "tail_lesson", "latency_report", "serving_lesson", "kv_cache_size"];
  const slo = {id: "slo", title: "Service objectives", problem_list: slugs.map(slug => ({slug, title: slug, kind: slug.endsWith("lesson") ? "lesson" : "code"}))};
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.fulfill({body: ""});
    const key = url.pathname;
    if (key === "/" || key === "/guest" || key.startsWith("/static/"))
      return route.fulfill({path: path.join(dir, key === "/" || key === "/guest" ? "index.html" : path.basename(key))});
    if (key === "/api/me" && !signedIn) return route.fulfill({status: 401, json: {detail: "Sign in"}});
    if (key.startsWith("/api/env/") && !pilot) errors.push(key);
    const fixtures = {
      "/api/auth/config": {mode: "local"}, "/api/showcase": {gyms: [
        {id: "slo", title: "Service objectives", description: "A service simulation", problems: 7, langs: ["Python"]},
      ]},
      "/api/me": {user: {name: "Engineer", uid: "engineer"}, env_tasks: pilot, auth: "local"},
      "/api/runners": {runners: []}, "/api/home": {gyms: [slo]},
      "/api/env/team/needs": {count: 1, sessions: [{gym: "teams", slug: "gateway_retry_storm"}]},
      "/api/env/tasks": {tasks: [{gym: "terminal", slug: "retry_storm", title: "Repair <client>"},
        {gym: "teams", slug: "gateway_retry_storm", title: "Repair gateway"}]},
    };
    return route.fulfill({json: fixtures[key] || {}});
  });
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.goto(origin);
  await page.locator(".welcome-intro").waitFor();
  if (width === 390) {
    await page.setViewportSize({width: 320, height: 900});
    await fits();
    await page.setViewportSize({width, height: 900});
  }
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path: process.env.GYMHUB_UI_SCREENSHOTS + "/landing-" + width + ".png", fullPage:true});
  for (const section of ["learning-preview", "compute-preview", "signin-card"]) {
    await page.locator(`.landing-nav [data-section="${section}"]`).press("Enter");
    await page.locator(`.${section} h2:focus`).waitFor();
    assert.equal(page.url(), origin + "/");
    await fits();
  }
  // Arena is no longer linked from the front door (#358), but its pages still work by URL.
  await page.locator(".welcome-intro").waitFor();
  assert.equal(await page.locator('.welcome-intro a[href="/guest#/arena"]').count(), 0);
  await page.goto(origin + "/guest#/arena");
  await page.locator('.open-arena nav a[href="#/arena/canary/1"]').click();
  await page.locator('.bench-brief h2').filter({hasText:"Save the live premiere"}).waitFor();
  await page.locator(".arena-row").first().waitFor();
  assert.match(await page.locator(".bench-brief h2").innerText(), /Save the live premiere/);
  assert.equal(await page.locator(".arena-row").count(), 2);
  assert.match(await page.locator(".arena-table").innerText(), /Qwen/);
  await page.locator(".arena-row summary").first().click();
  await page.locator(".arena-row li").first().waitFor();
  await fits();
  await page.goto(origin);
  await page.locator(".landing summary").click();
  await page.locator(".landing-gym").waitFor();
  assert.doesNotMatch(await page.locator("#view").innerText(), /simulat/i);
  assert.equal(await page.locator('a[href*="try.html"]').count(), 0);
  await page.locator('.compute-links a[href="#/compute"]').click();
  assert.equal(page.url(), origin + "/#/compute");
  assert.equal(await page.locator(".signin-card h2:focus").innerText(), "Sign in to open Compute");
  assert.equal(await page.locator('.compute-links a[href="/guest#/papers/flash-attention/quick"]').count(), 1);
  await page.goto(origin + "/guest#/tasks/drill/gpu-layout");
  await page.locator(".drill-choice").first().waitFor();
  await fits();
  await page.goto(origin + "/static/try.html?guest=1");
  const status = page.locator("#status");
  assert.equal(await status.innerText(), "Retry storm");
  await fits();
  const budget = page.locator("#budget");
  await budget.press("Home");
  assert.equal(await page.locator("#goodput").innerText(), "98.0%");
  await budget.press("ArrowRight");
  assert.equal(await status.innerText(), "Service recovered");
  assert.equal(await page.locator("#tail").innerText(), "116 ms");
  assert.notEqual(await page.locator("#current").getAttribute("points"), await page.locator("#original").getAttribute("points"));
  await page.locator("#timeout").press("End");
  assert.equal(await status.innerText(), "Almost there");
  await page.locator("#reset-policy").click();
  assert.equal(await status.innerText(), "Retry storm");
  if (process.env.GYMHUB_PRACTICE_SHOTS) await page.screenshot({path: process.env.GYMHUB_PRACTICE_SHOTS + "/try-" + width + ".png", fullPage: true});
  await page.locator("#verdict a").click();
  await page.locator('.guest-library a[href="#/tasks/drill/double-charge"]').click();
  await page.locator(".drill-choice").first().waitFor();
  await fits();
  await page.goto(origin);
  await page.getByRole("link", {name: "personal study plan"}).click();
  assert.equal(page.url(), origin + "/#/plans");
  await page.locator(".signin-card h2:focus").waitFor();
  await page.locator('[name="username"]').fill("engineer");
  await page.locator('[name="password"]').fill("fixture-password");
  signedIn = true;
  await page.locator("#local-form button").click();
  await page.locator('.plan-empty a[href="#/plans/new"]').waitFor();
  await page.goto(origin + "/#/tasks");
  await page.locator(".practice-paths").waitFor();
  assert.equal(page.url(), origin + "/#/gyms");
  assert.deepEqual(await page.locator(".main-nav [data-nav]").allTextContents(), ["Home", "Plans", "Learn", "Papers"]);
  assert.equal(await page.locator('.main-nav [aria-current="page"]').innerText(), "Learn");
  assert.equal(await page.locator(".practice-paths article").count(), 3);
  await page.locator("#gym-search").fill("retry");
  assert.equal(await page.locator('.step-results a[href="#/gym/slo/stop_retry_storm"]').count(), 1);
  assert.equal(await page.locator('.task-card[href="/static/try.html"]').count(), 1);
  assert.equal(await page.locator('.task-card[href^="#/gym/"]').count(), 0);
  await page.locator("#clear-search").click();
  await page.locator("#learn-topic").selectOption("Reliability");
  assert.equal(await page.locator('.gym-row[href="#/gym/slo"]').count(), 1);
  assert(await page.locator('.task-card[href="/static/try.html"]').isVisible());
  await page.locator("#task-format").selectOption("exercises");
  assert.equal(await page.locator(".step-results a").count(), 4);
  assert.equal(await page.locator('.step-results a[href*="lesson"]').count(), 0);
  await page.locator("#clear-search").click();
  await page.locator("#task-format").selectOption("papers");
  assert.equal(await page.locator(".task-card").count(), 3);
  await page.locator("#gym-search").fill("Dao benchmark");
  assert.equal(await page.locator(".task-card").getAttribute("href"), "#/tasks/benchmarks/flash");
  await fits();
  await page.locator("#clear-search").click();
  await page.locator("#show-tasks").click();
  assert.equal(await page.locator(".task-card").count(), 18);
  assert.equal(await page.locator(".task-card[href='#/plans/numpy']").count(), 1);
  assert.equal(await page.locator(".practice-paths a[href^='#/task/']").count(), 0);
  assert.equal(await page.locator("#nav-challenge").count(), 0);
  await page.goto(origin + "/#/arena");
  await page.locator(".arena-row").first().waitFor();
  await page.locator('.arena-seeds a[href="#/arena/reward/3"]').click();
  await page.locator('.arena-seeds a[aria-current="page"][href="#/arena/reward/3"]').waitFor();
  await page.locator('nav a[href="#/arena/flash/3"]').click();
  await page.locator('.arena-seeds a[aria-current="page"][href="#/arena/flash/3"]').waitFor();
  await page.locator('.arena-mission summary').press("Enter");
  await page.locator('.arena-mission code').first().waitFor();
  await fits();
  await page.locator('[data-nav="gyms"]').click();
  await page.locator(".practice-paths").waitFor();
  await fits();
  await page.locator("#learn-topic").selectOption("Code review");
  assert.equal(await page.locator(".task-card").count(), 1);
  await page.locator("#gym-search").fill("missing");
  await page.getByRole("button", {name: "Clear filters"}).click();
  await page.locator("#task-format").selectOption("Agent simulation");
  assert.equal(await page.locator(".task-card").count(), 6);
  const drills = await page.locator(".task-card").evaluateAll(cards => cards.map(a => a.hash));
  for (const href of drills) {
    await page.locator(`.task-card[href="${href}"]`).click();
    await page.locator(".drill-choice").first().waitFor();
    assert.equal(await page.locator('.main-nav [aria-current="page"]').innerText(), "Learn");
    assert.equal(await page.locator(".agent-drill header a").getAttribute("href"), "#/gyms");
    const answers = await page.evaluate(() => agentDrills.find(d => location.hash.endsWith("/" + d.id)).steps.map(s => s.answer));
    for (const [index, answer] of answers.entries()) {
      if (!index) {
        await page.locator(`[data-choice="${1-answer}"]`).click();
        assert(await page.locator("#drill-turn .primary").isHidden());
        assert.match(await page.locator("#drill-feedback").innerText(), /Try the other approach/);
      }
      await page.locator(`[data-choice="${answer}"]`).press("Enter");
      await fits();
      await page.locator("#drill-turn .primary").click();
    }
    assert.match(await page.locator(".drill-result h2").innerText(), /2 of 3/);
    await page.locator(".agent-drill header a").click();
    await page.locator(".task-card").first().waitFor();
    assert.equal(await page.locator("#task-format").inputValue(), "Agent simulation");
    assert.match(await page.locator(`.task-card[href="${href}"]`).innerText(), /Best 2\/3/);
  }
  assert.equal(await page.locator('#task-format option[value="workspaces"]').count(), 0);
  pilot = true;
  await page.route("**/api/env/tasks?progress=1", route => route.fulfill({status:503, json:{detail:"Offline"}}), {times:1});
  await page.reload();
  await page.locator("#learn-retry").waitFor();
  assert(await page.locator('.gym-row[href="#/gym/slo"]').isVisible());
  assert.equal(await page.locator('#task-format option[value="workspaces"]').count(), 0);
  await page.locator("#learn-retry").click();
  await page.locator('#task-format option[value="workspaces"]').waitFor({state:"attached"});
  await page.locator(".practice-paths").waitFor();
  assert.equal(await page.locator("#nav-challenge").count(), 0);
  assert.equal(await page.locator("#nav-needs").getAttribute("href"), "#/task/teams/gateway_retry_storm");
  assert.equal(await page.locator("#nav-tasks").count(), 0);
  await page.locator("#task-format").selectOption("workspaces");
  assert.equal(await page.locator("#task-format").inputValue(), "workspaces");
  assert.equal(await page.locator(".task-card").count(), 2);
  await page.locator("#task-format").selectOption("Team workspace");
  assert.equal(await page.locator(".task-card").count(), 1);
  await page.locator("#task-format").selectOption("Repository");
  assert.match(await page.locator(".task-card").innerText(), /Repair <client>/);
  assert.equal(await page.locator(".task-card client").count(), 0);
  await page.locator("#learn-paths").click();
  assert.equal(await page.locator(".practice-paths a[href^='#/task/']").count(), 2);
  assert.equal(await page.locator(".practice-paths client").count(), 0);
  assert.match(await page.locator(".practice-paths").innerText(), /Fix the inference client/);
  assert.equal(await page.locator('.practice-paths article:first-child a').nth(3).getAttribute("href"), "#/task/terminal/retry_storm");
  await fits();
  await page.evaluate(() => {
    const latest = {task_version_id: "v2", entrant: {view: "human+agent"}, result: {tier: "trusted_worker", status: "failed", reward: .2,
      components: {part_money: 1, part_fees: 0, system: 0}, elapsed_ms: 65000, usage: {cost_usd: null}}};
    const task = {id: "v2", team: {parts: ["money", "fees", "payments", "ledger"].map(id => ({id, title: id, paths: [id + ".py"], weight: .2})),
      system: {title: "Balances", weight: .2}}};
    const prior = {...latest, entrant: {view: "human"}, result: {...latest.result, elapsed_ms: 93000}};
    view.innerHTML = envFinish(latest, task, null, [{...prior, task_version_id: "v1", entrant: {view: "wrong"}}, prior]);
  });
  const out = await page.locator("#view").innerText();
  assert.match(out, /Partial progress/);
  assert.match(out, /1 of 5 checks passed/);
  assert.match(out, /2 unreported/);
  assert.match(out, /Passed · money.py/);
  assert.match(out, /check fees.py/);
  // The comparison with an earlier attempt now comes from the board (/outcome, tests/test_envtasks_outcome.py).
  assert.equal(await page.locator("#view #env-outcome").count(), 1);
  assert.doesNotMatch(out, /wrong/);
  await fits();
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1100, 390]) await check(browser, width); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
