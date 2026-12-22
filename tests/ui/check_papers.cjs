"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async()=>{
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:375,height:850}});
    p.setDefaultTimeout(8000);
    p.on("dialog", d=>d.accept());
    const errors = [];
    p.on("pageerror",e=>errors.push(e.message));
    const gym = process.argv[3], base = process.argv[2]+"/#/gym/"+gym+"/diagnostic/mock";
    await p.goto(base);
    await p.click('a[href$="/mock-b"]');
    await p.waitForURL(base+"-b");
    await p.getByRole("heading",{name:/Paper B/}).waitFor();
    await p.click("#begin");
    await p.check(".q-choice input[value=a]");
    await p.click("#next");
    await p.fill("#q-answer","999");
    await p.reload();
    await p.waitForSelector("#q-answer");
    assert.equal(await p.inputValue("#q-answer"),"999");
    await p.click("#finish");
    await p.click('a[href$="/mock-c"]');
    await p.getByRole("heading",{name:/Paper C/}).waitFor();
    await p.click("#begin");
    assert.equal(await p.locator(".q-choice input:checked").count(),0);
    await p.click("#finish");
    await p.click('a[href$="/mock-b"]');
    await p.getByRole("heading",{name:/Paper B/}).waitFor();
    await p.click("#continue");
    assert.equal(await p.locator("#jump option").count(),8);
    await p.click("#finish");
    const sent = p.waitForRequest(r=>r.method()==="POST" && r.url().endsWith("/mock?paper=b"));
    await p.click("#grade");
    assert.equal((await sent).postDataJSON().version,gym.endsWith("2") ? 2 : 5);
    await p.getByText("18 blank",{exact:false}).waitFor();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.click("#reset");
    await p.click('a[href$="/mock-c"]');
    await p.waitForSelector("#continue");
    await p.goto(base);
    await p.waitForSelector("#begin");
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
