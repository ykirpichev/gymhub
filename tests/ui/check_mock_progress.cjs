"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async()=>{
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:360,height:820}});
    const gym = process.argv[3], base = process.argv[2]+"/#/gym/"+gym+"/diagnostic/plan";
    const errors = [];
    p.on("pageerror",e=>errors.push(e.message));
    p.setDefaultTimeout(10000);
    await p.goto(base);
    await p.getByText("Start with a graded mock").waitFor();
    assert.equal(await p.locator(".mock-progress").count(),0);
    const seed = async count=>{
      await p.evaluate(async ({gym,count})=>{
        const form = await api("/api/gyms/"+gym+"/diagnostic");
        const history = Array.from({length:count},(_,i)=>{
          const paper = i===1?"b":"a", spec = form.papers[paper];
          const at = Date.now()-i*86400000;
          const results = Object.fromEntries([...spec.questions,...spec.coding].map(s=>[s,"pass"]));
          if (i===1) results[spec.questions[0]] = "miss";
          if (!i) results[spec.coding[0]] = "pending";
          return {paper,version:spec.version,started:at-1000,at,results,points:i===1?142.5:150,passed:i===0?7:8};
        });
        localStorage.setItem(roundReview.key(gym)+":mock-plan",JSON.stringify({history}));
      },{gym,count});
      await p.reload();
      await p.waitForSelector(".mock-bars button");
    };
    await seed(1);
    const detail = p.locator(".mock-detail");
    assert.match(await detail.innerText(),/Grade another mock/);
    await seed(12);
    assert.equal(await p.locator(".mock-bars button").count(),12);
    assert.equal(await p.locator(".mock-topic").count(),7);
    assert.match(await detail.innerText(),/Retake/);
    assert.match(await detail.innerText(),/\+7.5 points/);
    assert(await p.evaluate(()=>{
      const active = document.querySelector(".mock-bars button[aria-pressed=true]").getBoundingClientRect();
      return active.left>=0 && active.right<=innerWidth;
    }));
    await p.selectOption("#mock-metric","1");
    assert.match(await detail.innerText(),/7 \/ 8 · 1 pending/);
    assert.match(await detail.innerText(),/Awaiting grades/);
    await p.locator(".mock-bars button").nth(10).press("Enter");
    assert.match(await detail.innerText(),/11\. Paper B/);
    await p.selectOption("#mock-metric","2");
    assert.match(await detail.innerText(),/1 missed/);
    assert.equal(await p.locator("#mock-metric option").count(),9);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
