"use strict";
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];
const offline = base.startsWith("file:");
async function check(browser, width) {
  const page = await browser.newPage({viewport:{width,height:1000},colorScheme:width<800?"dark":"light"});
  page.setDefaultTimeout(8000);
  const el = s => page.locator(s);
  const errors = [], calls = [];
  page.on("pageerror",error=>errors.push(error.message));
  await page.route("**/api/me", async route=>{
    const response = await route.fetch();
    await route.fulfill({response,json:{...await response.json(),plan_agent:width>800}});
  });
  await page.route("**/api/agent-benchmarks/run", async route=>{
    calls.push(route.request().postDataJSON());
    const step = {command:"submit",observation:"Submitted."};
    const result = {model:"Test provider",guided:true,task:"flash",seed:5,score:0,passed:false,
      seconds:1.2,checks:{"Test":false},trace:[step]};
    await route.fulfill({contentType:"application/x-ndjson",body:JSON.stringify({step})+"\n"+JSON.stringify({result})+"\n"});
  });
  await page.goto(base+(offline?"":"/")+"#/tasks");
  await el("#task-format").selectOption("Agent benchmark");
  assert.equal(await el(".task-card").count(),4);
  await el('.task-card[href="#/tasks/benchmarks/flash"]').click();
  await el("#bench-trial").waitFor();
  assert.equal(await el("#bench-trial option").count(),9);
  assert.equal(await el("#bench-report li").count(),3);
  assert.match(await el(".bench-brief").innerText(),/kernel/);
  await el(".bench .panel details").first().locator("summary").click();
  assert.match(await el(".bench .panel").first().innerText(),/Algorithm 1/);
  if (process.env.GYMHUB_BENCH_SHOTS) await page.screenshot({path:process.env.GYMHUB_BENCH_SHOTS+"/bench"+width+".png"});
  await el(".bench-compare summary").click();
  assert.equal(await el(".bench-compare p").count(),3);
  assert.match(await el("#bench-mcp").textContent(),/paperlab/);
  assert.match(await el("#bench-prompt").textContent(),/FlashAttention/);
  await el("#bench-trial").selectOption("3");
  assert.match(await el("#bench-report").innerText(),/Reviewer hint/);
  await el("#bench-summary button").last().click();
  assert.match(await el(".bench-score").innerText(),/100%/);
  await el("#bench-guide").fill("Check both tiles");
  await el("#bench-seed").fill("5");
  assert.match(await el("#bench-cli").textContent(),/--seed 5 --guide 'Check both tiles'/);
  assert.equal(calls.length,0);
  if (width>800 && !offline) {
    await el("#bench-live").click();
    await el("#bench-summary button").filter({hasText:"Test provider"}).waitFor();
    assert.deepEqual(calls,[{task:"flash",seed:5,guidance:"Check both tiles",confirm_paid:true}]);
  } else assert.equal(await el("#bench-live").count(),0);
  for (const id of ["scale","canary","beacon","flash"]) {
    await el('.bench nav [href="#/tasks/benchmarks/'+id+'"]').click();
    await el('.bench nav [aria-current][href="#/tasks/benchmarks/'+id+'"]').waitFor();
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),id+" overflow at "+width);
  }
  const download = page.waitForEvent("download");
  await el("#bench-export").click();
  const file = await download;
  await el("#bench-file").setInputFiles(await file.path());
  await el("#bench-summary button").filter({hasText:"Imported"}).waitFor();
  assert.deepEqual(errors,[]);
  await page.close();
}
(async()=>{
  const browser = await chromium.launch();
  try { for (const width of [1340,390]) await check(browser,width); }
  finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1;});
