"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
(async()=>{
 const b = await chromium.launch();
 try {
  const p = await b.newPage();
  p.setDefaultTimeout(7000);
  const root = process.argv[2]+"/#/gym/usaaio-round-1";
  await p.goto(root);
  await p.waitForSelector(".diagnostic-entry");
  const facts = await p.evaluate(()=>{
    const gym="usaaio-round-1";
    const job={gym,slug:"line_step",status:"done",ok:false,id:"j1",action:"test",code:"private string"};
    roundReview.code({...job,status:"error"});
    roundReview.code({...job,action:"run"});
    roundReview.code(job);
    roundReview.code(job);
    const one=mistakeBook.entries();
    const book="gymhub:mistakes:v1:local-dev";
    one[0].due=Date.now()-1000;
    localStorage.setItem(book,JSON.stringify(one));
    roundReview.help();
    roundReview.code({...job,ok:true,id:"j2"});
    const stage=mistakeBook.entries()[0].stage;
    state.selectionScope.assisted=false;
    roundReview.code({...job,ok:true,id:"j3"});
    const marks=roundReview.read(gym);
    const second = "sample-round";
    state.me.assessment_gyms.push(second);
    roundReview.code({...job,gym:second});
    const separate = roundReview.read(second).length === 1 && roundReview.read(gym).length === 3 &&
      new Set(mistakeBook.entries().map(x=>x.id)).size === 2;
    localStorage.setItem(book,JSON.stringify(mistakeBook.entries().filter(x=>!x.id.includes(second))));
    const uid=state.me.user.uid;
    state.me.user.uid="other";
    const other=roundReview.read(gym).length + mistakeBook.entries().length;
    state.me.user.uid=uid;
    const method=Storage.prototype.setItem;
    try {
      Storage.prototype.setItem=()=>{throw Error("unavailable")};
      roundReview.code({...job,id:"j4"});
    } finally {Storage.prototype.setItem=method}
    return {marks,one,other,separate,stage,after:mistakeBook.entries()[0].stage};
  });
  assert(facts.separate);
  assert.equal(facts.one.length,1);
  assert.equal(facts.one[0].count,1);
  assert.equal(facts.marks.length,3);
  assert.equal(facts.stage,0);
  assert.equal(facts.after,1);
  assert.equal(facts.other,0);
  assert(!JSON.stringify(facts).includes("private string"));
  await p.goto(root+"/diagnostic/readiness");
  await p.waitForSelector("#show-streak");
  assert.equal(await p.locator(".readiness-topic").count(),7);
  assert.match(await p.innerText(".diagnostic"),/1 assisted attempt · 1 delayed success/);
  await p.check("#show-streak");
  assert.match(await p.innerText("#streak"),/1 day/);
  await p.locator('a[href$="/weekly"]').click();
  await p.locator("input[value=D]").check();
  await p.click('#diag-form button[type=submit]');
  for(let i=1;i<7;i++)await p.click("#diag-skip");
  await p.click("#diag-finish");
  await p.getByText("Weekly check · 1 / 7").waitFor();
  await p.evaluate(()=>readiness.weekly('usaaio-round-1',1,6));
  await p.getByText("Back to readiness",{exact:false}).click();
  await p.getByText("Personal best 1 / 7",{exact:false}).waitFor();
  assert(await p.isChecked("#show-streak"));
  await p.goto(process.argv[2]+"/#/plans/mistakes");
  await p.click("[data-remove]");
  await p.getByText("When you miss", {exact:false}).waitFor();
  await p.reload();
  await p.getByText("When you miss", {exact:false}).waitFor();
 } finally {await b.close()}
})().catch(e=>{console.error(e);process.exit(1)});
