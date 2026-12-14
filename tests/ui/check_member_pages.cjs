// Exercise account controls against isolated fixtures, including failed preference saves.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

async function check(browser, auth, width) {
  const page = await browser.newPage({viewport: {width, height: 900}, colorScheme: width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(5000);
  const origin = "http://gymhub.test";
  const errors = [], writes = [], reads = [];
  page.on("pageerror", error => errors.push(error.message));
  const local = auth === "local";
  const previewUnavailable = auth === "iap";
  const profile = {kind: "human", name: "Maya", min_attempts: 3, roles: {
    worker: {attempts: 4, ranges: {acceptance: {low: 0.5, median: 0.75, high: 1, n: 4}}},
  }};
  const agent = {kind: "agent", name: "Reviewer", key: "agent__test", min_attempts: 3, roles: {}};
  const gym = {id: "algo", title: "Algorithms", problem_list: [{slug: "sort", kind: "code"}],
    progress: {exercises: {sort: {langs: {python: {first_solved: new Date().toISOString()}}}}}};
  const fixtures = {
    "/api/me": {auth, user: {name: "Maya", email: "maya@example.test", uid: "maya"}, can_run: true,
      env_tasks: local, notifications: {jobs: true, machines: false}},
    "/api/me/deletion": {email: "maya", blocked: local ? "" : "Last administrator"},
    "/api/home": {gyms: local ? [gym] : [], runners: []},
    "/api/runners": {runners: []},
    "/api/env/profile": {profile, agents: [agent]},
    "/api/env/profiles/pf_demo": {profile: {...profile, name: "Jamie"}},
  };
  await page.route("**/*", route => {
    const req = route.request(), url = new URL(req.url()), key = url.pathname;
    if (url.origin !== origin) return route.fulfill({body: ""});
    if (key === "/" || key.startsWith("/static/")) {
      return route.fulfill({path: path.join(process.argv[2], key === "/" ? "index.html" : path.basename(key))});
    }
    if (req.method() === "GET") {
      reads.push(key);
      if (key === "/api/me/deletion" && previewUnavailable) return route.fulfill({status: 503, json: {}});
      return route.fulfill({json: fixtures[key] || {}});
    }
    const body = req.postDataJSON();
    writes.push([req.method(), key, body]);
    if (key === "/api/me/notifications" && !body.jobs) {
      return route.fulfill({status: 400, json: {detail: "Save failed"}});
    }
    return route.fulfill({json: {profile: {public: body.public, public_id: "pf_demo"}}});
  });
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const heading = name => page.getByRole("heading", {level: 1, name, exact: true}).waitFor();
  await page.goto(origin + "/#/profile");
  await heading("Profile");
  await fits();
  if (local) {
    assert.match(await page.locator(".member-course").innerText(), /1 \/ 1 solved/);
    const own = page.locator('[data-share=""]');
    const agentButton = page.locator('[data-share="agents/agent__test"]');
    await own.click();
    await page.locator('.profile-sharing a[href$="/pf_demo"]').waitFor();
    assert.equal(await agentButton.innerText(), "Share results");
    await own.click();
    await page.getByText("Sharing stopped.").waitFor();
    await agentButton.click();
    await page.getByText("Sharing enabled.").waitFor();
    assert.deepEqual(writes.splice(0), [
      ["POST", "/api/env/profile", {public: true}],
      ["POST", "/api/env/profile", {public: false}],
      ["POST", "/api/env/profile/agents/agent__test", {public: true}],
    ]);
    reads.length = 0;
    await page.goto(origin + "/#/profile/pf_demo");
    await heading("Shared profile");
    assert(!reads.includes("/api/home") && !reads.includes("/api/env/profile"));
    assert.equal(await page.locator(".member-identity h2").innerText(), "Jamie");
    assert.equal(await page.locator(".member-activity, .member-courses, [data-share]").count(), 0);
    await fits();
    await page.locator(".user-menu summary").click();
    await page.locator('.user-menu a[href="#/settings"]').click();
  } else {
    assert(!reads.some(key => key.startsWith("/api/env/profile")));
    assert.equal(await page.locator(".practice-profile").count(), 0);
    await page.locator('.studio-head a[href="#/settings"]').click();
  }
  await heading("Settings");
  await fits();
  assert.equal(await page.locator("#password-form").count(), Number(local));
  assert.equal(await page.locator("#export-data").count(), Number(auth !== "dev"));
  assert.equal(reads.includes("/api/me/deletion"), auth !== "dev");
  if (previewUnavailable) {
    assert(await page.locator("#notify-form").isVisible());
    assert.equal(await page.locator(".danger-zone").count(), 0);
  } else if (auth !== "dev") {
    assert.equal(await page.locator("#export-data").getAttribute("href"), "/api/me/export");
    await page.locator(".danger-zone summary").click();
    assert.equal(await page.locator("#delete-confirm").count(), Number(local));
    await fits();
  }
  if (local) {
    await page.fill("#delete-confirm", "other");
    assert(await page.isDisabled("#delete-account"));
    await page.fill("#delete-confirm", "maya");
    assert(await page.isEnabled("#delete-account"));
    await page.check('#notify-form [name="machines"]');
    await page.getByText("Saved.", {exact: true}).waitFor();
    // A fast failed save can restore the checkbox before uncheck() verifies it.
    const jobs = page.locator('#notify-form [name="jobs"]');
    assert(await jobs.isChecked());
    await jobs.click();
    await page.getByText("Save failed").waitFor();
    assert(await page.isChecked('#notify-form [name="jobs"]'));
    await page.fill('#password-form [name="old"]', "old-test");
    await page.fill('#password-form [name="new"]', "new-test");
    await page.click("#password-form button");
    await page.getByText("Password changed.").waitFor();
    assert.equal(await page.inputValue('#password-form [name="new"]'), "");
    assert.deepEqual(writes.splice(0), [
      ["PUT", "/api/me/notifications", {jobs: true, machines: true}],
      ["PUT", "/api/me/notifications", {jobs: false, machines: true}],
      ["POST", "/api/me/password", {old: "old-test", new: "new-test"}],
    ]);
  }
  await page.locator('.studio-head a[href="#/profile"]').click();
  await heading("Profile");
  await page.goto(origin + "/#/account");
  await heading("Settings");
  assert.deepEqual(writes, []);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [auth, width] of [["local", 1280], ["local", 320], ["app", 390], ["iap", 1024], ["dev", 820]]) {
      await check(browser, auth, width);
    }
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
