"use strict";
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
(async () => {
 const gym = process.argv[3] || "usaaio-round-1";
 const answer = gym === "usaaio-round-2" ? "020" : "003";
 const browser = await chromium.launch();
 try {
  const p = await browser.newPage({viewport:{width:375,height:830}});
  const errors = [];
  p.on("pageerror", e => errors.push(e.message));
  p.on("dialog", d => d.accept());
  p.setDefaultTimeout(6000);
  await p.goto(process.argv[2] + "/#/gym/" + gym);
  await p.locator('a[href$="diagnostic/mock"]').click();
  await p.click("#begin");
  await p.waitForSelector("#jump");
  const key = "gymhub:mock:local-dev:"+gym+":v11";
  const deadline = () => p.evaluate(k => JSON.parse(localStorage.getItem(k)).until, key);
  const first = await deadline();
  assert.equal(await p.locator("#jump option").count(),20);
  assert.equal(await p.locator(".study-chat,.excerpt-launch").count(),0);
  await p.selectOption("#jump","5");
  await p.fill("#q-answer",answer);
  await p.reload();
  await p.waitForSelector("#q-answer");
  assert.equal(await p.inputValue("#q-answer"),answer);
  assert.equal(await deadline(),first);
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await p.evaluate(k=>{const data=JSON.parse(localStorage.getItem(k));data.until=Date.now()-1;localStorage.setItem(k,JSON.stringify(data))},key);
  await p.reload();
  await p.click("#continue");
  await p.waitForSelector("textarea");
  assert.equal(await p.locator("#jump option").count(),8);
  await p.fill("textarea","def solve(x): return 42");
  await p.click("#finish");
  let submits=0, polls=0;
  await p.route("**/api/jobs",route=>{
    assert(route.request().postDataJSON().options.review);
    submits++;
    return route.fulfill({json:{id:"sample"}});
  });
  await p.route("**/api/jobs/sample",route=>++polls===1 ? route.fulfill({status:503,json:{detail:"Unavailable"}}) :
    route.fulfill({json:{status:"done",ok:true}}));
  await p.click("#grade");
  await p.getByText(/Grading paused/).waitFor();
  await p.reload();
  await p.click("#grade");
  await p.getByText(/1 of 8 passed/).waitFor();
  assert.equal(submits,1);
  assert.match(await p.innerText(".diagnostic"),/36 \/ 150/);
  await p.click("#reset");
  await p.waitForSelector("#begin");
  assert.deepEqual(errors,[]);
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
