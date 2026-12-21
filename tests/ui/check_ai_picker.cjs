// The assistant's model and effort picker (gymhub/board/static/ai-picker.js) in the selection tutor.
// The model list and all inference are intercepted. Nothing is charged.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

const MODELS = {
  models: [
    {id:"planner", label:"DeepSeek V4.1 Flash", model:"deepseek", efforts:["fast","deep"], included:true, usd_per_answer:{fast:0.0017, deep:0.0043}, surfaces:["chat"]},
    {id:"claude", label:"Claude Sonnet 5.5", model:"claude-sonnet-5-5", efforts:["fast","balanced","deep"],
     usd_per_answer:{fast:0.013, balanced:0.02, deep:0.034}, surfaces:["chat","tutor"]},
    {id:"claude-haiku", label:"Claude Haiku 5.5", model:"claude-haiku-5-5", efforts:["fast","balanced","deep"],
     usd_per_answer:{fast:0.00065, balanced:0.001, deep:0.0017}, surfaces:["chat","tutor"]},
  ],
  defaults:{chat:"planner", tutor:"claude"},
  efforts:[{id:"fast", label:"Fast", hint:"Answers at once"}, {id:"balanced", label:"Balanced", hint:"Thinks briefly first"},
           {id:"deep", label:"Deep", hint:"Thinks it through: slower, uses more tokens"}],
  budget:2, usage:{month:"2026-12", requests:3, usd:0.12},
};

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width, height:850}, hasTouch:width < 600, colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(7000);
  const errors = [], requests = [];
  page.on("pageerror", error => errors.push(error.stack));
  await page.route("**/api/me", async route => {
    const response = await route.fetch();
    await route.fulfill({response, json:{...await response.json(), plan_agent:true}});
  });
  let catalog = MODELS;
  await page.route("**/api/ai/models", route => route.fulfill({json:catalog}));
  let cooldowns = 1;  // the first question meets a 1-second cooldown: the page counts down and sends it again
  await page.route("**/api/plans/chat", async route => {
    if (cooldowns-- > 0) {
      return route.fulfill({status:429, headers:{"Retry-After":"1"},
        json:{detail:{message:"The assistant is ready again in 1 second.", retry_after:1}}});
    }
    requests.push(route.request().postDataJSON());
    if (route.request().postDataJSON().question === "Fail?") {  // the model fails before its first word
      return route.fulfill({contentType:"application/x-ndjson", body:'{"error":"Qwen4 answered HTTP 404. Pick another model."}\n'});
    }
    await route.fulfill({contentType:"application/x-ndjson", body:[{text:"An answer."}, {done:true}].map(x => JSON.stringify(x) + "\n").join("")});
  });
  await page.goto(base + "/#/tasks/drill/double-charge");
  const line = page.locator(".drill-code pre span").nth(2);
  await line.evaluate(el => getSelection().selectAllChildren(el));
  await page.locator(".selection-tutor").click();
  const panel = page.locator(".excerpt-panel.front");
  const pick = panel.locator(".ai-pick");
  // The board's default for the chat, at Fast.
  await pick.getByText("DeepSeek V4.1 Flash").waitFor();
  assert.match(await pick.innerText(), /Fast/);
  await panel.locator("textarea").fill("Why?");
  await panel.locator("textarea").press("Enter");
  await panel.locator("[role=status]").getByText("Sending in 1 s…").waitFor();
  await panel.getByText("An answer.").waitFor();
  assert.equal(await panel.locator("[role=status]").innerText(), "");
  assert.deepEqual([requests[0].provider, requests[0].effort], ["planner", "fast"]);

  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS + "/ai-closed" + width + ".png"});
  // Pick Claude Haiku, then Deep. DeepSeek has no Balanced, Claude does.
  await pick.click();
  const menu = page.locator(".ai-menu:visible");
  await menu.waitFor();
  assert.equal(await menu.locator(".ai-models button").count(), 3);
  assert.match(await menu.locator("[data-id=planner]").innerText(), /~\$0\.002 an answer · included/);
  assert(await menu.locator("[data-effort=balanced]").isDisabled());
  assert.match(await menu.locator(".ai-budget").innerText(), /\$0\.12 of your \$2\.00/);
  await menu.locator("[data-id=claude-haiku]").click();
  assert(!await menu.locator("[data-effort=balanced]").isDisabled());
  assert.match(await menu.locator("[data-id=claude-haiku]").innerText(), /< \$0\.001 an answer/);
  const box = await menu.boundingBox();
  assert(box.x >= 0 && box.x + box.width <= width && box.y >= 0 && box.y + box.height <= 850, JSON.stringify(box));
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS + "/ai-picker" + width + ".png"});
  await menu.locator("[data-effort=deep]").click();
  assert(await menu.isHidden());
  assert.match(await pick.innerText(), /Claude Haiku 5\.5[\s\S]*Deep/);
  await panel.locator("textarea").fill("And now?");
  await panel.locator("textarea").press("Enter");
  await panel.getByText("An answer.").nth(1).waitFor();
  assert.deepEqual([requests[1].provider, requests[1].effort], ["claude-haiku", "deep"]);
  // A failed reply says why, and the question comes back for another try.
  await panel.locator("textarea").fill("Fail?");
  await panel.locator("textarea").press("Enter");
  await panel.locator("[role=status]").getByText("Qwen4 answered HTTP 404. Pick another model.").waitFor();
  assert.equal(await panel.locator("textarea").inputValue(), "Fail?");
  await panel.locator("textarea").fill("");

  // Escape closes the menu; the choice is kept for the next visit.
  await pick.click();
  await page.keyboard.press("Escape");
  assert(await menu.isHidden());
  await page.reload();
  await line.evaluate(el => getSelection().selectAllChildren(el));
  await page.locator(".selection-tutor").click();
  await page.locator(".excerpt-panel.front .ai-pick").getByText("Claude Haiku 5.5").waitFor();
  // A previous admin's selection cannot put Sonnet back in a member's picker.
  catalog = {...MODELS, models:MODELS.models.filter(m => m.id !== "claude"), defaults:{chat:"planner", tutor:"claude-haiku"}};
  await page.evaluate(() => localStorage.setItem("gymhub:ai-choice:v1", JSON.stringify({provider:"claude", effort:"fast"})));
  await page.evaluate(async () => {
    aiPicker.reset();
    await aiPicker.load();
  });
  assert.deepEqual(await page.evaluate(() => aiPicker.choice("chat")), {provider:"planner", effort:"fast"});
  await page.reload();
  await line.evaluate(el => getSelection().selectAllChildren(el));
  await page.locator(".selection-tutor").click();
  await pick.getByText("DeepSeek V4.1 Flash").waitFor();
  await pick.click();
  await menu.locator("[data-id=claude-haiku]").waitFor();
  assert.equal(await menu.locator("[data-id=claude]").count(), 0);
  await page.keyboard.press("Escape");
  await page.evaluate(() => localStorage.removeItem("gymhub:ai-choice:v1"));
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1280, 390]) await check(browser, process.argv[2], width); }
  finally { await browser.close(); }
})();
