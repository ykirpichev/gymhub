"use strict";
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function check() {
  const browser = await chromium.launch();
  const base = process.argv[2];
  const page = await browser.newPage({viewport: {width: 1240, height: 900}});
  const errors = [];
  const refreshes = [];
  page.on("request", request => {
    const url = new URL(request.url());
    if (request.method() === "GET" && /\/(team|team\/board|hosted-agents\/runs)$/.test(url.pathname)) {
      refreshes.push(url);
    }
  });
  page.on("pageerror", e => errors.push(e.message));
  page.setDefaultTimeout(12000);
  const panel = page.getByRole("region", {name: "Hosted agents"});
  const button = name => panel.getByRole("button", {name, exact: true});
  const capture = async name => {
    if (process.env.GYMHUB_HOSTED_SHOTS) await panel.screenshot({path: process.env.GYMHUB_HOSTED_SHOTS + "/" + name + ".png"});
  };
  try {
    const login = await page.request.post(base + "/api/auth/google", {data: {credential: "token-ann"}, headers: {"X-Gymhub": "1"}});
    assert.equal(login.status(), 200);
    await page.route("**/*", route => {
      const url = route.request().url();
      return url.startsWith(base) || url.startsWith("https://cdn.jsdelivr.net/") ? route.continue() : route.abort();
    });
    await page.goto(base + "/#/task/systems/pair");
    const model = panel.getByRole("combobox", {name: "Model", exact: true});
    assert.equal(await model.inputValue(), "deepseek-v4-1-flash-1017");
    await button("Require my review").click();
    await panel.getByText(/Merge review required/).waitFor();
    await capture("setup");
    await model.selectOption("kimi-k3-1-pro");
    const budget = panel.getByLabel("Inference budget ($)");
    await budget.fill("1");
    assert(await button("Review launch").isDisabled());
    await panel.getByText(/at least \$2.18/).waitFor();
    await budget.fill("4");
    await panel.getByLabel("Runtime (min)").fill("2");
    await button("Review launch").click();
    await button("Edit").click();
    assert.equal(await budget.inputValue(), "4");
    await button("Review launch").click();
    await button("Start agent").waitFor();
    await capture("review");
    await button("Start agent").click();
    await panel.getByText("Checking rounding <tests>").waitFor();
    assert.match(await panel.innerText(), /\$0.0030 spent of \$4.00/);
    assert.match(await panel.innerText(), /\$2.1791 reserved/);
    // The first poll can arrive before a full microdollar of compute has accrued.
    const amount = /(?:<\$0\.000001|\$\d+\.\d{4,6})/.source;
    const breakdown = new RegExp("estimated so far " + amount + " · hosted inference \\$0\\.0030 · OpenCode worker "
      + amount + " · controller " + amount + " · estimated sandbox and checks " + amount + "(?![.0-9])");
    assert.match(await panel.innerText(), breakdown);
    const boundary = await page.evaluate(() => {
      const el = document.createElement("div");
      el.innerHTML = envUsage({usd_worker: 0.0000005, usd_controller: 0, usd_sandbox: 0.000001}, true);
      return el.textContent;
    });
    assert.equal(boundary, "Cost unknown · OpenCode worker <$0.000001 · controller $0.0000 · estimated sandbox and checks $0.000001");
    await capture("running");
    await page.setViewportSize({width: 390, height: 844});
    await page.reload();
    await panel.getByText("Checking rounding <tests>").waitFor();
    assert.equal(await budget.count(), 0);
    assert(await panel.evaluate(el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth));
    await capture("mobile");
    await panel.getByRole("button", {name: /^Stop /}).click();
    await panel.getByText("stopped", {exact:true}).waitFor();
    await capture("stopped");
    // Quick setup creates a fresh browser attempt, without starting paid inference.
    await page.locator("#env-cancel").click();
    const setup = page.getByRole("button", {name: "Set up hosted agent"});
    await setup.waitFor();
    const session = page.waitForResponse(r => r.url().endsWith("/sessions") && r.request().method() === "POST");
    await setup.click();
    const created = await session;
    assert.equal(created.status(), 200);
    assert.equal(created.request().postDataJSON().where, "remote");
    await panel.getByText(/Waiting for the team workspace/).waitFor();
    assert(refreshes.length > 0);
    assert(refreshes.every(url => url.pathname.endsWith("/team") &&
      url.searchParams.get("panel") === "true" && url.searchParams.get("hosted") === "true"));
    assert.deepEqual(errors, []);
  } catch (error) {
    console.error(errors, await panel.count() ? await panel.ariaSnapshot() : (await page.locator("#view").innerText()).slice(0, 500));
    throw error;
  } finally {
    await browser.close();
  }
}
check().catch(error => {console.error(error); process.exitCode = 1;});
