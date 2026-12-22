// A disposable SQLite board owns the rosters. Supply sample rankings without running any tasks.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, base, exercise, width) {
  const page = await browser.newPage({viewport: {width, height: 900}, colorScheme: width === 390 ? "dark" : "light"});
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.stack));
  page.on("response", response => {
    if (response.url().startsWith(base) && response.status() >= 400) errors.push(response.url());
  });
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width);
  const shot = async name => {
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path: process.env.GYMHUB_UI_SCREENSHOTS + "/" + name + width + ".png"});
  };
  await page.goto(base + "/#/teams");
  await page.locator('[data-pick=""]').click();
  await fits();
  await shot("new");
  const teamName = "Team <test> " + width;
  await page.locator('#env-new-team input[name="name"]').fill(teamName);
  await page.locator('#env-new-team input[name="agent"]').fill("Codex, OpenCode");
  await page.locator("#env-new-team button").click();
  const active = page.locator(".roster-team:visible");
  await active.getByText(teamName, {exact: true}).waitFor();
  assert.equal(await active.locator(".roster-members > li").count(), 3);
  const team = await active.getAttribute("data-team");
  await fits();
  await active.getByText("Invite a person").click();
  await active.locator('[data-action="invite"]').click();
  await active.locator('[data-out="invite"] pre').waitFor();
  await active.locator("[data-tokens] summary").click();
  await active.locator('[data-form="token"] button').click();
  await active.locator("[data-revoke]").waitFor();
  await fits();
  page.once("dialog", dialog => dialog.accept());
  await active.locator("[data-revoke]").click();
  await active.getByText("Agent tokens (0)").waitFor();
  await active.getByText("Add your agent").click();
  await active.locator('[data-form="agent"] input[name="name"]').fill("New agent");
  await active.locator('[data-form="agent"] button').click();
  await active.locator("li").getByText("New agent", {exact: true}).waitFor();
  assert.equal(await active.getAttribute("data-team"), team);

  await page.goto(base + "/#/challenge");  // no page links here any more
  await page.locator("#env-leaderboard").waitFor();
  if (width < 901) await page.locator(".contest-challenge summary").click();
  await page.locator("[data-setup-team]").first().click();
  await page.locator("dialog[open] .env-quick").waitFor();
  assert(await page.locator("dialog[open]").evaluate(d => d.scrollWidth <= d.clientWidth));
  assert.equal(await page.locator("dialog[open] option").filter({hasText: "Just me"}).count(), 0);
  await shot("setup");
  const dialog = page.locator("dialog[open]");
  await dialog.locator('[name="who"][value="agents"]').check();
  const agents = dialog.locator('[name="agent"]');
  for (let i = 1; i < await agents.count(); i++) await agents.nth(i).uncheck();
  assert(await dialog.locator(".env-quick button").isDisabled());
  await agents.nth(1).check();
  assert(await dialog.locator(".env-quick button").isEnabled());
  await page.keyboard.press("Escape");
  const select = page.locator("li > label > [data-play-as]").first();
  await select.selectOption(team);
  await page.locator('[data-view="agent"]').click();
  await page.getByText("No verified results yet").waitFor();
  assert.equal(await select.inputValue(), team);
  await page.locator('[data-board-tab="season"]').click();
  await page.getByText("No verified results yet").waitFor();
  await page.locator('[data-board-tab="agents"]').click();
  await page.locator('[data-scope="season"]').click();
  await page.locator('[data-scope="season"][aria-pressed="true"]').waitFor();
  await page.locator('[data-board-tab="compare"]').click();
  await page.locator(".contest-compare").waitFor();
  await fits();
  await page.route("**/standings?view=human", route => route.fulfill({json: {
    view: "human", total: 1, rows: [{rank: 1, name: "A".repeat(60), view: "human", reward: 1,
      tasks: [{reward: 1, checked: true}], elapsed_ms: 156000, mine: true}],
  }}));
  await page.locator('[data-board-tab="week"]').click();
  await page.locator('[data-view="human"]').click();
  await page.locator("[data-mine]").click();
  await page.keyboard.press("Enter");
  await page.locator(".contest-result[open] .contest-breakdown").waitFor();
  await fits();

  // Exercise tab on an otherwise ordinary code problem, including an empty GPU/language pair.
  const endpoint = "**/api/gyms/" + exercise.split("#/gym/")[1].replace("/", "/problems/");
  await page.route(endpoint, async route => {
    const response = await route.fetch();
    const json = await response.json();
    json.gym.leaderboard = json.problem.benchable = true;
    await route.fulfill({json});
  });
  await page.route(endpoint + "/leaderboard?*", route => {
    const hardware = new URL(route.request().url()).searchParams.get("hardware") || "GPU A";
    const entries = hardware === "GPU A" ? [{name: "Sam", me: true, rank: 1, ms: 0.23, at: Date.now() / 1000}] : [];
    return route.fulfill({json: {langs: ["python"], lang: "python", hardwares: ["GPU A", "GPU B"], hardware, entries,
      total: entries.length, me: entries[0]}});
  });
  await page.goto(base + "/" + exercise);
  await page.locator('[data-tab="leaderboard"]').click();
  await page.locator("table.leaderboard .me").waitFor();
  await fits();
  await shot("bench");
  await page.getByRole("combobox", {name: "Hardware"}).selectOption("GPU B");
  await page.getByText("No benchmark results yet").waitFor();
  await page.getByRole("combobox", {name: "Hardware"}).selectOption("GPU A");
  await page.locator("table.leaderboard .me").waitFor();
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1200, 390, 320]) await check(browser, process.argv[2], process.argv[3], width);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
