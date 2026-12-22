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
  const answer = "The client stopped waiting. The server may still have processed the payment.";
  const code = 'if (attempt < 3) {\n    retry("order");\n}';
  const formatted = ["### Retry safely", "**Reuse** the `key`.", "1. Save it.\n2. Retry.",
    "```javascript\n" + code + "\n```", "```text\n" + "result ".repeat(30) + "\n```",
    '<img src=x onerror="alert(1)"> ![image](/tracking) [link](https://example.org)',
    // DeepSeek-style math: \[…\] over lines (aligned with \\, "=" lines), \(…\), and brackets that lost their backslash.
    String.raw`Substitute \(p = \sigma(z)\):
\[
\begin{aligned}
\ell &= -y\log p - (1-y)\log(1-p) \\
&= \log(1+e^z) - yz
\end{aligned}
\]
[
\frac{\partial \ell}{\partial z}
=
\sigma(z) - y
]`, String.raw`[ \nabla_w = \frac{1}{N} X^\top (p - y), \qquad \nabla_b = \operatorname{mean}(p - y). ]`].join("\n\n");
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "clipboard", {value:{writeText:async text => window.copied = text}});
  });
  await page.route("**/api/plans/chat", async route => {
    requests.push(route.request().postDataJSON());
    if (requests.length === 1) await hold;
    if (requests.length === 2) return route.fulfill({status:429, json:{detail:"Wait a moment"}});
    await route.fulfill({contentType:"application/x-ndjson",
      body:[{text:requests.at(-1).question === "Show code" ? formatted : answer},
        {done:true}].map(x => JSON.stringify(x)+"\n").join("")});
  });

  await page.goto(base + "/#/plans/debug/votes");
  const panels = page.locator(".excerpt-panel");
  const panel = page.locator(".excerpt-panel.front");
  const library = page.getByRole("dialog", {name:"Tutor history"});
  const newTopic = library.getByText("New selection");
  const launcher = page.locator(".excerpt-launch");
  const button = page.locator(".selection-tutor");
  const question = panel.locator("textarea");
  const quote = panel.locator("blockquote");
  const line = page.locator(".case-source pre span").nth(2);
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
  // A second live selection gets its own composer. Closing it leaves the first request alone.
  await panel.getByText("New selection").click();
  const nextLine = page.locator(".case-source pre span").first();
  const nextBounds = await nextLine.boundingBox();
  await page.mouse.move(nextBounds.x, nextBounds.y);
  await page.mouse.down();
  await page.mouse.move(nextBounds.x + nextBounds.width, nextBounds.y + nextBounds.height);
  await page.mouse.up();
  await quote.waitFor();
  assert.equal(await panels.count(), 2);
  assert.notEqual(await quote.innerText(), selected);
  assert(await question.isEditable());
  await question.fill("Another topic");
  await panel.getByLabel("Close tutor").click();
  assert.equal(await panels.count(), 1);
  assert.equal(await quote.innerText(), selected);
  await panel.getByText("Thinking…").waitFor();
  await panel.getByLabel("Minimize tutor").click();
  await page.locator(".case-guess").fill("2");
  await page.locator(".case-actions .primary").click();
  await page.locator("[data-next]").click();
  await page.getByText("What causes this result?").waitFor();
  release();
  await page.getByLabel("Reply ready").click();
  await panel.getByText(answer).waitFor();
  assert.deepEqual(requests[0], {selection:true, context:selected, question:"Walk me through this in more detail.", history:[]});
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/reply"+width+".png"});
  await question.fill("Why?");
  await panel.getByRole("button", {name:"Follow up"}).click();
  await panel.getByText("Wait a moment").waitFor();
  assert.equal(await question.inputValue(), "Why?");
  await question.press("Enter");
  await panel.getByText(answer).nth(1).waitFor();
  assert.deepEqual(requests[2], {...requests[0], question:"Why?", history:[{question:requests[0].question,answer}]});
  await panel.getByLabel("Close tutor").click();

  // A screen rectangle isolates one row of a patch and doesn't click the task.
  await line.scrollIntoViewIfNeeded();
  const bounds = await line.boundingBox();
  await launcher.click();
  await newTopic.click();
  await page.keyboard.press("Escape");
  assert(!await page.locator(".excerpt-picker").isVisible());
  await launcher.click();
  await newTopic.click();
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
  assert.equal(await page.locator(".case-stage fieldset:disabled").count(), 0);

  // Revisit the first exploration, then make a sibling of "Why?".
  const history = panel.getByRole("button", {name:"History", exact:true});
  const tree = library.locator(".excerpt-tree");
  await question.fill("Keep this draft");
  await history.click();
  assert.equal(await tree.locator(".selection").count(), 2);
  await library.getByRole("searchbox").fill("Why?");
  assert.equal(await tree.locator(".selection").count(), 1);
  await tree.getByText("Why?", {exact:true}).click();
  assert.equal(await quote.innerText(), selected);
  assert.equal(await panels.count(), 2);
  const other = panels.first();
  assert.equal(await other.locator("textarea").inputValue(), "Keep this draft");
  if (width > 760) {
    const a = await other.boundingBox(), b = await panel.boundingBox();
    assert(a.x + a.width <= b.x || b.x + b.width <= a.x);
    const bar = await panel.locator("header strong").boundingBox();
    await page.mouse.move(bar.x + 12, bar.y + 10);
    await page.mouse.down();
    await page.mouse.move(bar.x + 12 + (b.x > a.x ? -50 : 50), bar.y + 10);
    await page.mouse.up();
    assert.equal(Math.abs((await panel.boundingBox()).x - b.x), 50);
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/windows.png"});
  } else assert(!await other.isVisible());
  await history.click();
  await library.locator(".excerpt-open").getByText("New question").click();
  assert.equal(await question.inputValue(), "Keep this draft");
  await history.click();
  await tree.getByText("Why?", {exact:true}).click();
  assert.equal(await panels.count(), 2);
  await panel.getByText("Branch from here").first().click();
  assert.equal(await panels.count(), 3);
  assert.equal(await panel.locator(".chat-message").count(), 1);
  await question.fill("Show code");
  await question.press("Enter");
  const reply = panel.locator(".chat-message").last();
  await reply.getByText("Copy code").first().waitFor();
  assert.deepEqual(requests[4], {...requests[2], question:"Show code"});
  assert.equal(await reply.locator("h3").innerText(), "Retry safely");
  assert.equal(await reply.locator("p > code").innerText(), "key");
  assert.equal(await reply.locator("ol li").count(), 2);
  assert.equal(await reply.locator("img, a, script").count(), 0);
  assert.equal(await reply.locator(".katex-display").count(), 3);
  assert.equal(await reply.locator(".katex").count(), 4);
  assert.equal(await reply.locator(".katex-error, h1, h2").count(), 0);
  assert.equal(await reply.locator(".katex-display").first().locator(".mtable").count(), 1);  // \\ kept the aligned rows
  assert.doesNotMatch(await reply.innerText(), /\\(frac|begin|nabla|sigma)|@@MATH/);
  assert.equal(await reply.locator("pre code").first().textContent(), code + "\n");
  assert(await reply.locator("pre").last().evaluate(el => el.scrollWidth > el.clientWidth));
  assert(await panel.evaluate(el => el.scrollWidth <= el.clientWidth));
  await reply.getByText("Copy code").first().click();
  assert.equal(await page.evaluate(() => window.copied), code);

  // Drag the visible corner, then use the keyboard and check the viewport limits.
  const otherSize = await other.boundingBox();
  const grip = panel.getByLabel("Resize tutor");
  const corner = await grip.boundingBox(), start = await panel.boundingBox();
  const dx = corner.x < start.x + start.width / 2 ? -1 : 1;
  const dy = corner.y < start.y + start.height / 2 ? -1 : 1;
  const dw = width < 600 ? -40 : 120;
  await page.mouse.move(corner.x + 12, corner.y + 12);
  await page.mouse.down();
  await page.mouse.move(corner.x + 12 + dx * dw, corner.y + 12 + dy * 60);
  await page.mouse.up();
  const resized = await panel.boundingBox();
  assert.equal(resized.width, start.width + dw);
  assert.equal(resized.height, start.height + 60);
  await grip.press(dy > 0 ? "ArrowDown" : "ArrowUp");
  const larger = await panel.boundingBox();
  assert.equal(larger.height, resized.height + 24);
  // Move an already resized window and try every edge, including real touch
  // pointer events in the phone viewport. The opposite edge must stay put.
  const touch = width < 600 ? await page.context().newCDPSession(page) : null;
  async function drag(target, dx, dy) {
    const rect = await target.boundingBox();
    const x = Math.round(rect.x + rect.width / 2), y = Math.round(rect.y + rect.height / 2);
    if (touch) {
      const dispatch = (type, touchPoints) => touch.send("Input.dispatchTouchEvent", {type, touchPoints});
      await dispatch("touchStart", [{x,y}]);
      await dispatch("touchMove", [{x:x+dx,y:y+dy}]);
      await dispatch("touchEnd", []);
    } else {
      await page.mouse.move(x, y);
      await page.mouse.down();
      await page.mouse.move(x + dx, y + dy);
      await page.mouse.up();
    }
    return panel.boundingBox();
  }
  const titleBar = panel.locator("header strong");
  const shifted = await drag(titleBar, dx * 20, dy * 30);
  assert.equal(shifted.x, larger.x + dx * 20);
  assert.equal(shifted.y, larger.y + dy * 30);
  for (const edge of ["w","n","e","s","ne","sw","nw","se"]) {
    const x = edge.includes("w") ? 16 : edge.includes("e") ? -16 : 0;
    const y = edge.includes("n") ? 16 : edge.includes("s") ? -16 : 0;
    const hit = panel.locator('[data-edge="' + edge + '"]');
    const smaller = await drag(hit, x, y);
    assert.deepEqual(smaller, {x:shifted.x + Math.max(x, 0), y:shifted.y + Math.max(y, 0),
      width:shifted.width - Math.abs(x), height:shifted.height - Math.abs(y)}, edge);
    assert.deepEqual(await drag(hit, -x, -y), shifted, edge);
  }
  await grip.press(dy > 0 ? "Shift+ArrowDown" : "Shift+ArrowUp");
  assert.equal((await panel.boundingBox()).y, Math.max(8, Math.min(850 - 8 - shifted.height, shifted.y + dy * 24)));
  await page.setViewportSize({width:320, height:480});
  const small = await panel.boundingBox();
  assert(small.x >= 0 && small.y >= 0 && small.x + small.width <= 320 && small.y + small.height <= 480, JSON.stringify(small));
  await page.setViewportSize({width, height:850});
  await page.waitForFunction(() => document.querySelector(".excerpt-windows").clientHeight === 834);
  assert.deepEqual(await other.boundingBox(), otherSize);
  assert.equal(await other.locator("textarea").inputValue(), "Keep this draft");
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/code"+width+".png"});
  await history.click();
  assert.equal(await tree.locator("[aria-current]").innerText(), "Show code");
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/tree"+width+".png"});
  await page.reload();
  await launcher.click();
  await tree.getByText("Why?", {exact:true}).click();
  assert.equal((await panel.boundingBox()).height, larger.height);
  assert.equal(await panel.locator(".chat-message pre").count(), 0);
  assert.equal(await panel.locator(".chat-message").count(), 2);
  assert.equal(requests.length, 5);
  await panel.getByText("New selection").click();
  await page.keyboard.press("Escape");
  assert.equal(await panel.locator(".chat-message").count(), 2);
  // The local path stays complete as the four-turn inference window moves.
  for (let i = 1; i <= 4; ++i) {
    await question.fill("Step " + i);
    await question.press("Enter");
    await panel.getByText(answer).nth(i + 1).waitFor();
  }
  assert.deepEqual(requests.at(-1).history.map(t => t.question), ["Why?", "Step 1", "Step 2", "Step 3"]);
  assert.equal(await panel.locator(".chat-message").count(), 6);
  await history.click();
  await tree.locator(".selection").last().click();
  assert.equal(await panel.locator(".chat-message").count(), 0);
  await question.fill("Fresh start");
  await question.press("Enter");
  await panel.getByText(answer).waitFor();
  assert.deepEqual(requests.at(-1), {...requests[0], question:"Fresh start"});
  await grip.press("Enter");
  assert.equal((await panel.boundingBox()).width, first.width);
  await history.click();
  page.once("dialog", dialog => dialog.accept());
  await library.getByText("Clear history").click();
  assert.equal(await panels.count(), 0);
  await launcher.click();
  assert(await page.locator(".excerpt-picker").isVisible());

  await page.goto(base + "/#/task/teams/checkout_ledger");
  const title = page.locator(".repo-heading h1");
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
