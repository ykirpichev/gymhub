// Real reviewer session, local fixture. Only transient failures are injected.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const [base, sid, action] = process.argv.slice(2);
const request = action === "request";
(async () => {
  const browser = await chromium.launch();
  try {
    const context = await browser.newContext({viewport:{width:request ? 390 : 1280,height:850},colorScheme:request?"dark":"light"});
    const page = await context.newPage();
    const errors = [], writes = [];
    page.on("pageerror",e=>errors.push(e.message));
    page.setDefaultTimeout(8500);
    const login = await page.request.post(base+"/api/auth/google",{data:{credential:"token-ann"},headers:{"X-Gymhub":"1"}});
    assert.equal(login.status(),200);
    await page.route("**/*",async route=>{
      const r=route.request(), url=new URL(r.url());
      if (url.origin!==base) return url.origin==="https://cdn.jsdelivr.net" ? route.continue() : route.abort();
      if (url.pathname.endsWith("/review") && r.method()==="POST") {
        writes.push(r.postDataJSON());
        if (request && writes.length===1) return route.fulfill({status:503,json:{detail:"Temporary outage"}});
      }
      return route.continue();
    });
    await page.goto(base+"/#/task/systems/pair");
    const entry=page.locator(request ? ".room-heading [data-diff]" : "#env-team-body [data-diff]").first();
    await entry.press("Enter");
    const panel=page.getByRole("dialog",{name:/Patch #/});
    const button=name=>panel.getByRole("button",{name,exact:true});
    await panel.locator("pre").first().waitFor();
    assert.match(await panel.innerText(),/Ran the boundary test/);
    assert.match(await panel.innerText(),/Author’s report/);
    assert.match(await panel.locator(".patch-checks").innerText(),request ? /The limiter · Failed/ : /The limiter · Passed/);
    assert.equal(await panel.locator("img").count(),0);
    assert(await panel.evaluate(el=>el.scrollWidth<=el.clientWidth));
    const poll=()=>page.evaluate(async sid=>{
      const {session}=await api("/api/env/sessions/"+sid);
      await envTeamWire(session,()=>{});
    },sid);
    if (request) {
      const feedback=panel.getByRole("textbox"), send=button("Request changes");
      assert.match(await panel.innerText(),/not shown/);
      assert.match(await panel.innerText(),/<img src=x>/);
      assert(await send.isDisabled());
      await feedback.fill("   ");
      assert(await send.isDisabled());
      await feedback.fill("Check count == limit before accepting.");
      assert(await button("Approve").isDisabled());
      await panel.locator("details").first().locator("summary").click();
      await poll();
      assert.equal(await panel.locator("details").first().getAttribute("open"),null);
      assert.equal(await feedback.inputValue(),"Check count == limit before accepting.");
      if (process.env.GYMHUB_PATCH_SHOTS) await page.screenshot({path:process.env.GYMHUB_PATCH_SHOTS+"/phone.png"});
      await send.click();
      await panel.getByText("Temporary outage").waitFor();
      assert.equal(await feedback.inputValue(),"Check count == limit before accepting.");
      await send.evaluate(b=>{b.click(); b.click();});
      await panel.getByText(/Changes requested/).waitFor();
      assert.equal(writes.length,2);
      assert.equal(writes[1].approve,false);
    } else {
      assert((await panel.innerText()).includes("len(hits) >= self.limit"));
      await page.keyboard.press("Escape");
      await panel.waitFor({state:"detached"});
      await page.locator("#env-board-body [data-diff]").first().click();
      await panel.locator("pre").first().waitFor();
      if (process.env.GYMHUB_PATCH_SHOTS) await page.screenshot({path:process.env.GYMHUB_PATCH_SHOTS+"/desktop.png"});
      // A concurrent reviewer accepts the revision while this window has a draft.
      await panel.getByRole("textbox").fill("Local draft");
      const second=await page.context().newPage();
      await second.route("**/*",r=>[base,"https://cdn.jsdelivr.net"].includes(new URL(r.request().url()).origin)?r.continue():r.abort());
      await second.goto(base+"/#/task/systems/pair");
      await second.locator(".room-heading [data-diff]").click();
      await second.getByRole("dialog").getByRole("button",{name:"Approve",exact:true}).click();
      await second.getByText(/Approved and merged into team main/).waitFor();
      await poll();
      await panel.getByText(/This review changed/).waitFor();
      assert.equal(await panel.getByRole("textbox").inputValue(),"Local draft");
      assert.equal(await panel.locator("[data-action]:visible").count(),0);
      assert.equal(writes.length,0);
      await second.close();
    }
    await button("Close patch").click();
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
