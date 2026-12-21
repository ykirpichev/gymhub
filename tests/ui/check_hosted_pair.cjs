"use strict";
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];

(async()=>{
  const browser = await chromium.launch();
  const page = await browser.newPage({viewport:{width:390,height:880}});
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.setDefaultTimeout(14000);
  const panel = page.getByRole("region",{name:"Hosted agents"});
  const button = name=>panel.getByRole("button",{name,exact:true});
  try {
    await page.route("**/*",r=>r.request().url().startsWith(base) ||
      r.request().url().startsWith("https://cdn.jsdelivr.net/") ? r.continue() : r.abort());
    const login = await page.request.post(base+"/api/auth/google",{data:{credential:"token-ann"},headers:{"X-Gymhub":"1"}});
    assert.equal(login.status(),200);
    let launches=0;
    page.on("request",r=>{if (r.method()==="POST" && r.url().endsWith("/hosted-agents/runs")) launches++;});
    await page.goto(base+"/#/task/teams/prefix_cache_serving");
    // Prefix Cache Serving can rotate into the weekly challenge. The two-agent
    // setup and the Quick refresher both require a practice attempt.
    const seatCount = page.locator("[data-hosted-seats]");
    await seatCount.waitFor();
    const mode = page.getByRole("combobox", {name:"Attempt type"});
    const book = page.getByRole("button", {name:"Quick refresher", exact:true});
    if (await mode.count()) {
      assert.equal(await book.count(), 0);
      await mode.selectOption("practice");
    }
    await book.click();
    const refresher = page.getByRole("dialog", {name:"Quick refresher"});
    await refresher.getByRole("heading", {name:"Prefix cache ownership"}).waitFor();
    await page.keyboard.press("Escape");
    await refresher.waitFor({state:"hidden"});
    await seatCount.selectOption("2");
    await page.getByRole("button",{name:"Set up two agents"}).click();
    await button("Require my review").click();
    await panel.getByText(/Merge review required/).waitFor();
    assert(await panel.getByRole("checkbox",{name:/Team lead/}).isChecked());
    await panel.getByLabel("Second model").selectOption("kimi-k3-1-pro");
    const budget=panel.getByLabel("Inference budget ($)");
    await budget.fill("2.44");
    assert(await button("Review launch").isDisabled());
    await panel.getByText(/at least \$2.45/).waitFor();
    await budget.fill("3");
    await panel.getByLabel("Runtime (min)").fill("10");
    await button("Review launch").click();
    await button("Start both agents").waitFor();
    assert.equal(launches,0);
    assert.match(await panel.innerText(),/DeepSeek .*OpenCode 1.*Kimi .*OpenCode 2/);
    assert(await panel.evaluate(el=>el.scrollWidth<=el.clientWidth));
    await button("Start both agents").press("Enter");
    await panel.locator("[data-run]").nth(1).waitFor();
    await page.reload();
    await panel.locator("[data-run]").nth(1).waitFor();
    assert.equal(launches,1);
    assert.equal(await panel.locator("[data-run]").filter({hasText:"Team lead"}).count(),2);
    const room = page.locator("#env-room-box");
    await room.locator(".env-room-toggle").click();
    await room.locator('[data-view="tasks"]').click();
    assert.equal(await room.locator("[data-room-card]").count(),5);
    await room.locator('[data-room-card="prefix"]').press("Enter");
    assert.match(await room.locator(".room-task-note").innerText(),/main passes part prefix/);
    assert(await room.locator(".room-tasks").evaluate(el=>el.scrollWidth<=el.clientWidth));
    await room.locator("#env-room-tabs button").nth(1).click();
    const draft = room.locator("#env-room-text");
    await room.getByRole("button",{name:"Delegate a card"}).click();
    assert.match(await draft.inputValue(),/^Take card prefix/);
    await room.locator('[data-room-card="scheduler"]').click();
    assert.equal(await room.getByRole("button",{name:"Delegate a card"}).count(),0);
    assert.match(await draft.inputValue(),/^Take card prefix/);
    await draft.fill("");
    await room.locator('[data-room-card="prefix"]').click();
    await room.locator(".env-room-toggle").click();
    await panel.locator("[data-jump]").click();
    const editor = page.locator("#env-ws-box .editor-chat");
    const seats = editor.getByLabel("Hosted agent and model");
    const assignment = editor.getByLabel("Draft a card assignment");
    const note = editor.getByRole("textbox");
    const frame = page.locator("#env-ws-box iframe").first();
    await frame.evaluate(el=>el.dataset.mounted="yes");
    await editor.getByRole("button",{name:"Hint",exact:true}).click();
    assert.match(await note.inputValue(), /one hint/);
    await page.getByRole("button",{name:"Run public tests"}).click();
    await page.locator(".workspace-result").getByText(/5 passed/).waitFor();
    assert.match(await note.inputValue(), /one hint/);
    assert.equal(await frame.getAttribute("data-mounted"),"yes");
    await note.fill("");
    for (const [i,part] of ["blocks","prefix"].entries()) {
      const value = await seats.locator("option").filter({hasText:"OpenCode "+(i+1)}).getAttribute("value");
      await seats.selectOption(value);
      assert.equal(await note.inputValue(),"");
      assert.equal(await assignment.locator('option[value="scheduler"]').count(),0);
      await assignment.selectOption(part);
      assert.match(await note.inputValue(),new RegExp("Take the "+part+" card only"));
      assert(await assignment.isDisabled());
      const sent = page.waitForResponse(r=>r.url().endsWith("/runs/"+value+"/messages"));
      await editor.getByRole("button",{name:"Send"}).click();
      assert.equal((await sent).status(),200);
      await editor.getByRole("log").getByText(new RegExp("Take the "+part+" card only")).waitFor();
    }
    assert(!/Take the blocks/.test(await editor.getByRole("log").innerText()));
    await editor.getByRole("log").getByText(/Investigating prefix/).waitFor();
    assert(!/Investigating blocks/.test(await editor.getByRole("log").innerText()));
    await seats.selectOption(await seats.locator("option").filter({hasText:"OpenCode 1"}).getAttribute("value"));
    await editor.getByRole("log").getByText(/Investigating blocks/).waitFor();
    assert(!/Investigating prefix/.test(await editor.getByRole("log").innerText()));
    if (process.env.GYMHUB_BENCH_SHOTS) {
      await page.setViewportSize({width:1360,height:950});
      await room.screenshot({path:process.env.GYMHUB_BENCH_SHOTS+"/repository.png"});
    }
    assert.deepEqual(errors,[]);
  } catch (e) {
    console.error((await page.locator("body").innerText()).slice(0,1800),errors);
    throw e;
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
