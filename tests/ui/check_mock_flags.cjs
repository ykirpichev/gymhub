"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async()=>{
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:360,height:800}});
    p.setDefaultTimeout(8500);
    const notices=[], errors=[];
    p.on("dialog",d=>{notices.push(d.message());return d.accept();});
    p.on("pageerror",e=>errors.push(e.message));
    const gym = process.argv[3];
    await p.goto(process.argv[2]+"/#/gym/"+gym+"/diagnostic/mock-b");
    await p.click("#begin");
    await p.click("#flag");
    await p.check(".q-choice input[value=a]");
    await p.click("#blank-next");
    await p.fill("#q-answer","12");
    await p.reload();
    await p.waitForSelector("#flag-next");
    assert.match(await p.innerText("#pace"),/per unanswered/);
    await p.click("#flag-next");
    assert.equal(await p.inputValue("#jump"),"0");
    assert.equal(await p.getAttribute("#flag","aria-pressed"),"true");
    assert(await p.isChecked(".q-choice input[value=a]"));
    await p.click("#mock-summary");
    assert.equal(await p.locator("#mock-map button").count(),20);
    assert.match(await p.getAttribute('[data-index="1"]',"aria-label"),/three digits/);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.locator('#mock-map [data-index="1"]').press("Enter");
    assert.equal(await p.inputValue("#q-answer"),"12");
    await p.click("#finish");
    assert.match(notices[0],/18 blank · 1 flagged · 1 invalid/);
    await p.click("#continue");
    assert.equal(await p.getAttribute("#flag","aria-pressed"),"false");
    await p.fill("textarea","def solve(x): return x");
    await p.click("#flag");
    await p.click("#blank-next");
    await p.click("#flag-next");
    assert.match(await p.inputValue("textarea"),/return x/);
    await p.click("#flag");
    await p.click("#finish");
    assert.match(notices[1],/7 blank · 0 flagged/);
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
