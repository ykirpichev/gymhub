"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
(async () => {
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:375,height:820}});
    p.setDefaultTimeout(6000);
    const gym = process.argv[3] || "usaaio-round-1";
    const base = process.argv[2]+"/#/gym/"+gym+"/diagnostic/share";
    await p.goto(base);
    await p.getByText("Sharing is off.").waitFor();
    assert.equal(await p.locator("#verify").count(),0);
    await p.evaluate(gym=>{
      const slug = gym === "usaaio-round-2" ? "copied_feature" : "f1_score";
      roundReview.record(gym,{slug,title:"private"},true,"mock/1/"+slug,"mock");
    },gym);
    let data;
    const until = Date.now()/1000 + 600;
    await p.route("**/sharing/check", r=>r.fulfill({json:{name:"Viewer"}}));
    await p.route("**/sharing", r=>{
      if(r.request().method() !== "POST") return r.continue();
      data = r.request().postDataJSON();
      return r.fulfill({json:{until,token:"a".repeat(64)}});
    });
    await p.route("**/sharing/read", r=>r.fulfill({json:{until,snapshot:data.snapshot}}));
    await p.reload();
    await p.fill("#viewer","b".repeat(32));
    await p.click("#verify");
    await p.getByText(/Share the preview above with Viewer/).waitFor();
    assert(!data);
    await p.click("#publish");
    await p.waitForSelector("#link");
    assert.equal(data.snapshot.days,1);
    assert.deepEqual(data.snapshot.mocks,[{questions:1,coding:0}]);
    assert.equal(data.snapshot.topics.filter(t=>t.solved===1).length,1);
    assert(!/f1_score|copied_feature|private/.test(JSON.stringify(data)));
    const link = await p.inputValue("#link");
    await p.click("#revoke");
    await p.getByText("Sharing is off.").waitFor();
    await p.goto(link);
    await p.getByText("Shared Round "+gym.slice(-1)+" progress").waitFor();
    assert.equal(await p.locator(".diagnostic button").count(),0);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
