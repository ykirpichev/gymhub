"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async()=>{
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:375,height:850}});
    const other = await browser.newPage({viewport:{width:390,height:850}});
    const gym = process.argv[3], base = process.argv[2]+"/#/gym/"+gym+"/diagnostic/";
    const requests = [], errors = [];
    for (const page of [p,other]) {
      page.setDefaultTimeout(12000);
      page.on("dialog",dialog=>dialog.accept());
      page.on("pageerror",e=>errors.push(e.message));
      page.on("request",r=>{if(r.url().endsWith("/mock-plan")) requests.push(r.postDataJSON());});
    }
    await p.goto(base+"mock-b");
    await p.click("#begin");
    await p.check(".q-choice input[value=a]");
    await p.click("#finish");
    await p.click("#continue");
    await p.click("#finish");
    await p.click("#grade");
    await p.click('a[href$="/plan"]');
    await p.waitForSelector("#plan-steps li");
    await other.goto(base+"plan");
    await other.getByText("Start with a graded mock").waitFor();
    assert.equal(requests.length,0);
    await p.click("#sync-plan");
    await p.waitForSelector("#pause-sync");
    assert.equal(requests.length,1);
    assert.deepEqual(Object.keys(requests[0].history[0]).sort(),["at","paper","results","started","version"]);
    const slug = Object.keys(requests[0].history[0].results).find(s=>requests[0].history[0].results[s]==="miss");
    assert(slug);
    await other.click("#sync-plan");
    await other.waitForSelector('#plan-steps a[href$="/'+slug+'"]');
    assert.equal(await other.evaluate(gym=>courseMock.saved(gym,"b",2),gym),null);
    assert(await other.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await other.evaluate(({gym,slug})=>roundReview.record(gym,{slug},true,"corrected","question"),{gym,slug});
    await other.reload();
    await other.getByText(/1 corrected/).waitFor();
    await p.reload();
    await p.getByText(/1 corrected/).waitFor();
    await p.route("**/mock-plan",route=>route.abort());
    await p.reload();
    await p.locator("#sync-message").filter({hasText:"Could not finish"}).waitFor();
    await p.getByText(/1 corrected/).waitFor();
    await p.unroute("**/mock-plan");
    await p.click("#pause-sync");
    await p.getByRole("button",{name:"Turn on sync"}).waitFor();
    const count = requests.length;
    await p.reload();
    await p.getByRole("button",{name:"Turn on sync"}).waitFor();
    assert.equal(requests.length,count);
    await p.getByText("Manage saved results").click();
    await p.click("#erase-sync");
    await p.locator("#sync-message").filter({hasText:"Account copy deleted"}).waitFor();
    await other.reload();
    await other.locator("#sync-message").filter({hasText:"Sync ended"}).waitFor();
    assert.equal(await other.locator("#pause-sync").count(),0);
    const fresh = await browser.newPage();
    await fresh.goto(base+"plan");
    await fresh.click("#sync-plan");
    await fresh.waitForSelector("#pause-sync");
    await fresh.getByText("Start with a graded mock").waitFor();
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
