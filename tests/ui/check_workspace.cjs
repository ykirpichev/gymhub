// Exercise the actual Monaco key handler and pointer capture on a seeded board.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(page, base) {
  const errors = [];
  page.setDefaultTimeout(15000);
  page.on("pageerror", e => errors.push(e.message));
  // Capture the shortcuts without sending any code to a runner.
  const actions = [];
  await page.route("**/api/jobs", route => {
    actions.push(route.request().postDataJSON().action);
    return route.fulfill({status: 409, json:{detail:"Intercepted " + actions.length}});
  });
  const box = selector => page.locator(selector).boundingBox();
  const layout = name => page.locator(`[data-layout="${name}"]`);
  async function focusShortcut() {
    await page.keyboard.press("ControlOrMeta+Alt+Enter");
  }
  async function drag(selector, dx, dy) {
    const {x,y,width,height} = await box(selector);
    await page.mouse.move(x + width/2, y + height/2);
    await page.mouse.down();
    await page.mouse.move(x + width/2 + dx, y + height/2 + dy, {steps: 4});
    await page.mouse.up();
  }
  const vim = () => page.locator(".vim-status").filter({hasText:"NORMAL"}).waitFor();
  const code = () => page.evaluate(() => state.editor.getValue());
  await page.goto(base + "/#/gym/algo/merge_intervals");
  await page.locator("#editor .monaco-editor").waitFor();
  await page.locator(".course-nav").waitFor();
  await layout("focus").waitFor();
  const complete = async (source, suffix, expected) => {
    await page.evaluate(source => {
      state.editor.setValue(source);
      state.editor.setPosition(state.editor.getModel().getFullModelRange().getEndPosition());
      state.editor.focus();
    }, source);
    await page.keyboard.type(suffix);
    await page.locator(".suggest-widget.visible .monaco-list-row.focused .label-name")
      .filter({hasText:expected}).first().waitFor();
    await page.keyboard.press("Tab");
    assert.equal(await code(), source + expected);
  };
  await page.locator("#lang").selectOption("python");
  await complete("import numpy as n\nresult = n.", "args", "argsort");
  await complete("values = []\nvalues.", "app", "append");
  await complete("from collections import Counter\ncounts = Counter()\ncounts.", "most_", "most_common");
  await complete("import torch.nn.functional as F\nF.", "cosine_sim", "cosine_similarity");
  await page.locator("#lang").selectOption("cpp");
  await complete("std::", "vec", "vector");
  await complete("std::vector<int> values;\nvalues.", "pu", "push_back");
  await complete("const std::string& name = value;\nname.", "subs", "substr");
  await complete("std::optional<int> item;\nitem.", "has_v", "has_value");
  await complete("std::filesystem::", "is_direc", "is_directory");
  await page.locator("#lang").selectOption("python");
  const initial = await box("#editor");
  await drag("#problem-grip", -90, 0);
  await drag("#output-grip", 0, 75);
  const resized = await box("#editor");
  assert(Math.abs(resized.width - initial.width - 90) < 2);
  assert(Math.abs(resized.height - initial.height - 75) < 2);
  await layout("problem").click();
  assert(await page.locator("#problem-grip").isHidden());
  await layout("focus").click();
  assert(await page.locator("#output").isHidden());
  assert(await page.locator(".app-header").isHidden());
  assert((await box("#editor")).height > resized.height);
  await layout("problem").click();
  assert(await page.locator("#problem-pane").isVisible());
  await focusShortcut();
  assert(await page.locator("#problem-pane").isHidden());
  assert(await page.locator("#output").isVisible());
  await layout("problem").click();
  await page.waitForFunction(width => Math.abs(document.querySelector("#editor").offsetWidth - width) < 2, resized.width);
  await page.reload();
  await page.locator("#editor .monaco-editor").waitFor();
  await page.waitForFunction(({width, height}) => {
    const rect = document.querySelector("#editor").getBoundingClientRect();
    return Math.abs(rect.width - width) < 2 && Math.abs(rect.height - height) < 2;
  }, resized);
  await page.locator("#problem-grip").dblclick();
  await page.locator("#output-grip").press("Enter");
  assert(Math.abs((await box("#editor")).width - initial.width) < 2);
  assert(Math.abs((await box("#editor")).height - initial.height) < 2);
  await page.locator("#output-grip").press("ArrowUp");
  assert(Math.abs((await box("#editor")).height - initial.height + 16) < 2);
  await drag("#output-grip", 0, -550);
  assert((await box("#editor")).height >= 160);
  await page.locator("#problem-grip").press("End");
  await page.setViewportSize({width:980, height:800});
  await page.waitForFunction(() => document.querySelector("#editor").clientWidth >= 438);
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.locator("#problem-grip").press("Enter");
  await page.setViewportSize({width:800, height:800});
  assert(await page.locator("#problem-grip").isHidden());
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.setViewportSize({width:1512,height:940});
  await page.locator("#output-grip").press("Enter");

  await page.evaluate(() => state.editor.setValue("alpha\nbeta"));
  await page.locator("#more-menu summary").click();
  await page.locator("#btn-vim").click();
  await vim();
  await page.keyboard.type("jli");
  assert.match(await page.locator(".vim-status").innerText(), /INSERT/);
  await page.keyboard.type("X");
  await page.keyboard.press("Escape");
  assert.equal(await code(), "alpha\nbXeta");
  await page.keyboard.type("dd");
  assert.equal(await code(), "alpha");
  await page.keyboard.press("u");
  assert.equal(await code(), "alpha\nbXeta");
  await page.keyboard.type("/alpha");
  await page.keyboard.press("Enter");
  assert.equal(await page.evaluate(() => state.editor.getPosition().lineNumber), 1);
  if (process.env.WORKSPACE_SHOT) await page.screenshot({path:process.env.WORKSPACE_SHOT});
  await page.keyboard.type(":w");
  await page.keyboard.press("Enter");
  await page.locator("#output").filter({hasText:"Intercepted 1"}).waitFor();
  await layout("focus").click();
  await page.keyboard.type("i");
  await focusShortcut();
  assert(await page.locator("#problem-pane").isVisible());
  assert.match(await page.locator(".vim-status").innerText(), /INSERT/);
  await focusShortcut();
  await page.keyboard.press("Escape");
  await vim();
  assert(await page.locator("#output").isHidden());
  await page.keyboard.press("ControlOrMeta+Enter");
  await page.locator("#output").filter({hasText:"Intercepted 2"}).waitFor();
  assert(await page.locator("#problem-pane").isHidden());
  await layout("focus").click();
  await page.keyboard.press("ControlOrMeta+Shift+Enter");
  await page.locator("#output").filter({hasText:"Intercepted 3"}).waitFor();
  assert.deepEqual(actions, ["save", "run", "test"]);
  await page.keyboard.type("i");
  await page.locator("#lang").selectOption("cpp");
  await vim();
  await page.locator("#lang").selectOption("python");
  await vim();
  assert.equal(await code(), "alpha\nbXeta");
  await page.locator("#more-menu summary").click();
  await page.locator("#btn-ide").click();
  await vim();
  assert.equal(await code(), "alpha\nbXeta");
  const before = await box("#ide-editor");
  await drag('[data-resize="panel"]', 0, 45);
  assert(Math.abs((await box("#ide-editor")).height - before.height - 45) < 2);
  await focusShortcut();
  for (const id of ["ide-sidebar","ide-preview-group","ide-panel"]) assert(await page.locator("#" + id).isHidden());
  await layout("output").click();
  assert(await page.locator("#ide-panel").isVisible());
  await page.locator("#ide-panel-close").click();
  await layout("focus").click();
  for (const id of ["ide-sidebar","ide-preview-group","ide-panel"]) assert(await page.locator("#" + id).isVisible());
  await page.evaluate(() => { state.editor.focus(); state.editor.setPosition({lineNumber:1,column:1}); });
  await page.keyboard.type("j");
  assert.equal(await page.evaluate(() => state.editor.getPosition().lineNumber), 2);
  await page.keyboard.type("i");
  await page.locator('.exercise[data-slug="gpu_busy_time"]').click();
  await page.locator('.ide-tab.active[data-tab^="gpu_busy_time/"]').waitFor();
  await vim();
  const second = await code();
  await page.keyboard.type("d");
  await page.locator('.ide-tab[data-tab^="merge_intervals/"]').click();
  await vim();
  await page.keyboard.type("d");
  await page.keyboard.press("Escape");
  assert.equal(await code(), "alpha\nbXeta");
  await page.locator('.ide-tab[data-tab^="gpu_busy_time/"]').click();
  assert.equal(await code(), second);
  await page.locator('.ide-tab[data-tab^="merge_intervals/"]').click();
  await page.setViewportSize({width:905, height:760});
  await page.waitForFunction(() => {
    const menu = document.querySelector(".ide-more summary").getBoundingClientRect();
    return menu.right <= innerWidth && document.querySelector("#ide-tablist").clientWidth > 100;
  });
  await page.locator(".ide-more summary").click();
  const toggle = await box("#btn-vim");
  assert(toggle.x >= 0 && toggle.x + toggle.width <= 905);
  await page.locator("#btn-vim").click();
  await page.evaluate(() => state.editor.setPosition({lineNumber:2,column:1}));
  await page.keyboard.type("j");
  assert.equal(await code(), "alpha\njbXeta");
  await page.setViewportSize({width:1512, height:940});
  await page.route("**/monaco-vim@*/**", route => route.abort());
  await page.reload();
  await page.locator("#ide-editor .monaco-editor").waitFor();
  await page.locator(".ide-more summary").click();
  await page.locator("#btn-vim").click();
  await page.locator(".vim-status").filter({hasText:"standard keys"}).waitFor();
  await page.evaluate(() => { state.editor.focus(); state.editor.setPosition({lineNumber:1,column:1}); });
  await page.keyboard.type("k");
  assert.equal(await code(), "kalpha\njbXeta");
  assert.deepEqual(errors, []);
}

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({viewport:{width:1512,height:940}});
    await check(page, process.argv[2]);
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
