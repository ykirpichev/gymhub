// All inference is intercepted. No attempt is started, submitted or charged.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width,height:850}, hasTouch:width < 600,
    colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(7000);
  const errors = [], requests = [];
  page.on("pageerror", error => errors.push(error.stack));
  await page.route("**/api/me", async route => {
    const response = await route.fetch();
    await route.fulfill({response, json:{...await response.json(), plan_agent:true}});
  });
  let release;
  const hold = new Promise(resolve => release = resolve);
  const answer = "The total can balance even when a cent goes to the wrong customer.";
  await page.route("**/api/plans/chat", async route => {
    requests.push(route.request().postDataJSON());
    if (requests.length === 1) await hold;
    if (requests.length === 2) return route.fulfill({status:429, json:{detail:"Wait a moment"}});
    await route.fulfill({contentType:"application/x-ndjson",
      body:[{text:answer}, {done:true}].map(x => JSON.stringify(x)+"\n").join("")});
  });

  await page.goto(base + "/#/task/teams/checkout_ledger");
  const panel = page.locator(".excerpt-panel");
  const launcher = page.locator(".excerpt-launch");
  const button = page.locator(".selection-tutor");
  const question = panel.locator("textarea");
  const quote = panel.locator("blockquote");
  const line = page.locator("[data-cl-patch]");
  const selected = await line.innerText();
  await line.evaluate(el => getSelection().selectAllChildren(el));
  const before = await page.evaluate(() => scrollY);
  await button.click();
  assert.equal(await quote.innerText(), selected);
  assert.equal(await page.evaluate(() => scrollY), before);
  await panel.getByText("Elaborate").click();
  assert.equal(requests.length, 0);
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/tutor"+width+".png"});
  const first = await panel.boundingBox();
  await panel.getByLabel("Move to other side").click();
  const second = await panel.boundingBox();
  assert(first.x !== second.x || first.y !== second.y);
  assert(second.x >= 0 && second.y >= 0 && second.x + second.width <= width);
  await question.press("Enter");
  await panel.getByText("Thinking…").waitFor();
  await panel.getByLabel("Minimize tutor").click();
  await page.locator('[data-split="2"]').click();
  await page.locator("[data-cl-fix]").click();
  await page.getByText("OpenCode revised").waitFor();
  release();
  await page.getByLabel("Reply ready").click();
  await panel.getByText(answer).waitFor();
  assert.deepEqual(requests[0], {selection:true, context:selected, question:"Walk me through this in more detail.", history:[]});
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/reply"+width+".png"});
  await question.fill("Why?");
  await question.press("Enter");
  await panel.getByText("Wait a moment").waitFor();
  assert.equal(await question.inputValue(), "Why?");
  await question.press("Enter");
  await panel.getByText(answer).nth(1).waitFor();
  assert.deepEqual(requests[2], {...requests[0], question:"Why?", history:[{question:requests[0].question,answer}]});
  await panel.getByLabel("Close tutor").click();

  // Select just the revised patch, without approving it.
  await line.evaluate(el => el.scrollIntoView({block:"center"}));
  const bounds = await line.boundingBox();
  await launcher.click();
  await page.keyboard.press("Escape");
  assert(!await page.locator(".excerpt-picker").isVisible());
  await launcher.click();
  await page.mouse.move(bounds.x, bounds.y);
  await page.mouse.down();
  await page.mouse.move(bounds.x + bounds.width, bounds.y + bounds.height);
  await page.mouse.up();
  await quote.waitFor();
  assert.equal(await quote.innerText(), (await line.innerText()).trim());
  await question.fill("New question");
  await question.press("Enter");
  await panel.getByText(answer).waitFor();
  assert.deepEqual(requests[3].history, []);
  assert.equal(requests[3].context, await quote.innerText());
  assert(await page.locator("[data-cl-approve]").isVisible());

  await page.goto(base + "/#/tasks");
  const title = page.locator(".practice-intro h2");
  await title.waitFor();
  assert(!await panel.isVisible());
  assert.equal(await launcher.count(), 1);
  await launcher.click();
  if (width < 600) {
    const bounds = await title.boundingBox();
    await page.touchscreen.tap(bounds.x+16, bounds.y+12);
  } else {
    const bounds = await title.boundingBox();
    await page.mouse.click(bounds.x+16, bounds.y+12);
  }
  assert.equal(await quote.innerText(), await title.innerText());
  await panel.getByLabel("Close tutor").click();
  await title.evaluate(el => {
    const pre = document.createElement("pre");
    pre.dataset.agentCmd = "sample";
    pre.textContent = "private connection";
    el.after(pre);
    const range = document.createRange();
    range.setStartBefore(el);
    range.setEndAfter(pre);
    getSelection().removeAllRanges();
    getSelection().addRange(range);
  });
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  assert(!await button.isVisible());
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1280,390]) await check(browser,process.argv[2],width); }
  finally { await browser.close(); }
})();
