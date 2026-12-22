"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
(async()=>{
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:360,height:800}});
    p.setDefaultTimeout(9500);
    const errors=[];
    p.on("dialog",d=>d.accept());
    p.on("pageerror",e=>errors.push(e.message));
    const gym = process.argv[3];
    const [answer, version] = gym.endsWith("2") ? ["d", 8] : ["c", 8];
    await p.goto(process.argv[2]+"/#/gym/"+gym+"/diagnostic/mock-b");
    await p.click("#begin");
    await p.click("#flag");
    await p.check(".q-choice input[value=a]");
    await p.click("#finish");
    await p.click("#continue");
    await p.click("#finish");
    await p.click("#grade");
    await p.waitForSelector("#result-filter");
    const frozen = ()=>p.evaluate(([gym,version])=>courseMock.saved(gym,"b",version),[gym,version]);
    const before = await frozen();
    assert.deepEqual(before.score.explanations,{});
    for (const [filter,n] of [["Blank",27],["Correct",0],["flagged",1],["Missed",1]]) {
      await p.selectOption("#result-filter",filter);
      assert.equal(await p.locator("#mock-items > li:visible").count(),n);
    }
    await p.click("button[data-retry='0']");
    assert.equal(await p.locator(".q-choice input:checked").count(),0);
    await p.check(".q-choice input[value=a]");
    await p.click("#retry-check");
    await p.getByText(/Try again. Open the activity/).waitFor();
    await p.check(".q-choice input[value="+answer+"]");
    await p.click("#retry-check");
    await p.getByText("Correct on retry.").waitFor();
    assert((await p.innerText("#retry-feedback .markdown")).length>5);
    assert.deepEqual(await frozen(),before);
    await p.selectOption("#result-filter","Blank");
    await p.click("button[data-retry='1']");
    await p.fill("#q-answer","2");
    await p.click("#retry-check");
    assert.match(await p.innerText("#retry-feedback"),/three digits/);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.click('a[href$="/plan"]');
    await p.getByText(/1 corrected/).waitFor();
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
