"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
(async()=>{
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:375,height:830}});
    p.setDefaultTimeout(10000);
    const errors=[];
    p.on("pageerror",e=>errors.push(e.message));
    const root = process.argv[2]+"/#/gym/usaaio-round-2";
    await p.goto(root);
    await p.click('a[href$="/diagnostic/labs"]');
    const fields=p.locator(".diagnostic select");
    async function check(answer,slug) {
      await p.fill(".diagnostic input",String(answer));
      await p.press(".diagnostic input","Enter");
      assert.match(await p.innerText(".diagnostic [role=status]"),/^Correct/);
      assert(await p.locator("#chart svg").getAttribute("aria-label"));
      assert.equal(await p.locator('a[href$="/'+slug+'"]').count(),1);
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    await check(6,"masked_mean");
    await fields.nth(1).selectOption("Masked");
    await check(2,"masked_mean");
    await p.click("#reset");
    assert.equal(await fields.nth(1).inputValue(),"Visible");
    await p.click('[data-lab="1"]');
    await check(50,"box_overlap");
    await fields.first().selectOption("7");
    await check(0,"box_overlap");
    await fields.first().selectOption("0");
    await check(100,"box_overlap");
    await p.click('[data-lab="2"]');
    await check(5.75,"recover_clean");
    await fields.first().selectOption("0.6");
    await fields.nth(1).selectOption("-1");
    await check(9,"recover_clean");
    await fields.nth(1).selectOption("2");
    await check(5,"recover_clean");
    await fields.first().selectOption("1");
    await p.click("#example");
    assert.match(await p.innerText(".diagnostic [role=status]"),/Worked example/);
    assert.equal(await p.locator("#move").count(),0);
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
