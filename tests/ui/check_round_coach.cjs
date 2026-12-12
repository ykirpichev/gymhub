"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async () => {
  const b = await chromium.launch();
  try {
    const page = await b.newPage({viewport:{width:375,height:800}});
    page.setDefaultTimeout(6000);
    const root = process.argv[2]+"/#/gym/usaaio-round-1";
    const requests = [];
    let access = false, resume;
    await page.route("**/api/me", async r => {
      const data = await (await r.fetch()).json();
      await r.fulfill({json:{...data,plan_agent:false,study_chat_gyms:access?["usaaio-round-1"]:[]}});
    });
    await page.route("**/api/plans/chat", async r => {
      requests.push(r.request().postDataJSON());
      if (requests.length === 1) return r.fulfill({json:{text:"Which class is positive?"}});
      if (requests.length === 2) return r.fulfill({status:503,json:{detail:"Try later"}});
      await new Promise(resolve => { resume = resolve; });
      await r.abort().catch(()=>{});
    });
    await page.goto(root+"/f1_score");
    await page.waitForSelector(".q-panel");
    assert.equal(await page.locator(".study-chat").count(),0);
    access = true;
    await page.reload();
    await page.click(".study-chat summary");
    const click = name => page.getByRole("button",{name,exact:true}).click();
    const input = page.getByLabel("Ask a question",{exact:true});
    await click("Guiding question");
    assert.match(await input.inputValue(),/one question/);
    await click("Send");
    await page.getByText("Which class is positive?").waitFor();
    assert(await page.evaluate(()=>state.selectionScope.assisted));
    assert.deepEqual(Object.keys(requests[0]).sort(),["context","gym","history","question"]);
    await click("One hint");
    await click("Send");
    await page.getByText("Try later",{exact:false}).waitFor();
    assert.match(await input.inputValue(),/one hint/);
    await input.fill("");
    await click("Smaller example");
    await click("Send");
    await page.waitForRequest("**/api/plans/chat",{timeout:200}).catch(()=>{});
    await click("Stop reply");
    await page.getByText("Stopped.",{exact:false}).waitFor();
    resume();
    assert.match(await input.inputValue(),/different values/);
    await page.evaluate(()=>{state.editor={getValue:()=>"print('sensitive')"};});
    await input.fill("");
    await click("Preview my code");
    assert.match(await input.inputValue(),/sensitive/);
    assert.equal(requests.length,3);
    assert(!JSON.stringify(requests).includes("sensitive"));
    await page.evaluate(()=>state.editor=null);
    await page.goto(root+"/diagnostic/mock");
    await page.waitForSelector(".diagnostic");
    assert.equal(await page.locator(".study-chat").count(),0);
  } finally { await b.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
