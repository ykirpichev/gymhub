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
  await el("#task-format").selectOption("Collaboration benchmark");
  assert.deepEqual(await el(".task-card").evaluateAll(cards => cards.map(a => a.hash)), ["#/tasks/boxoffice"]);
  await el("#task-format").selectOption("Agent benchmark");
  assert.equal(await el(".task-card").count(),6);
  if (!offline) {
    // Arena left the top nav (#358); it stays reachable by URL.
    assert.equal(await el("#nav-challenge").count(), 0);
    await page.goto(base+"/#/arena");
    await el(".arena-row").first().waitFor();
    assert.equal(await el('[data-legacy-bench] a').getAttribute("href"), "#/plans");
    assert.equal(await el('.open-arena header a[href^="#/arena/"]').getAttribute("href"), "#/arena/boxoffice");
    await el('.arena-seeds a[href="#/arena/reward/3"]').click();
    await el('.arena-seeds a[aria-current="page"][href="#/arena/reward/3"]').waitFor();
    const trial = page.waitForRequest(req => req.url().endsWith("/api/agent-benchmarks/practice"));
    await el("[data-setup] button").click();
    assert.equal((await trial).postDataJSON().seed, 3);
    await el("[data-turns]").filter({hasText:"Seed 3"}).waitFor();
    await el("#bench-action").fill("submit order B");
    await el("#bench-action").press("Enter");
    await el("[data-enter]").click();
    await el("[data-feedback]").getByText(/Best score entered/).waitFor();
    await el(".arena-mine").getByText("You", {exact:true}).waitFor();
    await page.reload();
    await el(".arena-mine").getByText("You", {exact:true}).waitFor();
    await el('[data-nav="tasks"]').click();
    await el("#task-format").selectOption("Agent benchmark");
    await el('.task-card[href="#/tasks/benchmarks/reward"]').click();
    await el('[data-legacy-bench]').getByText(/Explore study plans/).waitFor();
    await el("#bench-human [data-setup] button").click();
    const send = async cmd=>{
      const input = el("#bench-action");
      const turns = await el(".bench-history li").count();
      await input.fill(cmd);
      await input.press("Enter");
      await el(".bench-history li").nth(turns).waitFor();
    };
    await el("#bench-action").waitFor();
    assert(!await el("#bench-report").isVisible());
    for (const command of ["test old ENSW","test B ENSW","test B WSNE","submit order B"]) await send(command);
    assert.match(await el("#bench-human .bench-score").innerText(),/100%/);
    await el("[data-inspect]").click();
    assert.match(await el(".bench-compare").innerText(),/Human/);
    await el("#bench-play").click();
    await el("[data-new]").click();
    await el("#bench-action").waitFor();
    assert.match(await el("[data-turns]").innerText(),/Seed 2/);
    await send("submit length A");
    assert.match(await el("[data-feedback]").innerText(),/shorter prefix/);
    await el("[data-retry]").click();
    await el("#bench-action").waitFor();
    assert.equal(await el(".bench-history li").count(),0);
    for (const cmd of ["test old NNNN","test B NNNN","test B EWSN","submit length B"]) await send(cmd);
    assert.match(await el("[data-record]").innerText(),/2 seeds passed/);
    await page.reload();
    await el("[data-record]").filter({hasText:"2 seeds passed"}).waitFor();
    await el('.bench nav [href="#/tasks/benchmarks/dispatch"]').click();
    await el("#bench-human [data-setup] button").click();
    await el("#bench-action").waitFor();
    await send("audit A");
    await send("audit B");
    await send("quote AB");
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if (process.env.GYMHUB_BENCH_SHOTS) await page.screenshot({path:process.env.GYMHUB_BENCH_SHOTS+"/human"+width+".png",fullPage:true});
    await send("submit AB");
    assert.match(await el("#bench-human .bench-score").innerText(),/100%/);
    await el("[data-inspect]").click();
    assert.match(await el(".bench-compare").innerText(),/Qwen2.5/);
    await el("#bench-trial").selectOption("0");
    await el("[data-takeover]").click();
    await el("#bench-action").waitFor();
    assert.match(await el("[data-turns]").innerText(),/7 turns left/);
    for (const cmd of ["audit B","quote AB","submit AB"]) await send(cmd);
    assert.match(await el("#bench-human .bench-score").innerText(),/100%/);
    await el('.bench nav [href="#/tasks/benchmarks/flash"]').click();
    await el("#bench-watch").click();
  } else {
    await el('.task-card[href="#/tasks/benchmarks/flash"]').click();
  }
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
  if (!offline) {
    await el("[data-takeover]").click();
    await el("#bench-action").waitFor();
    assert.equal(await el(".bench-history li").count(),2);
    assert.match(await el("[data-turns]").innerText(),/6 turns left/);
    for (const cmd of ["read algorithm", "test -1 1 2", "submit denominator algorithm"]) {
      await el("#bench-action").fill(cmd);
      await el("#bench-action").press("Enter");
      await el(".bench-history code").filter({hasText:cmd}).waitFor();
    }
    assert.match(await el("#bench-human .bench-score").innerText(),/100%/);
    assert.match(await el("[data-record]").innerText(),/0 seeds passed/);
    await el("#bench-watch").click();
  }
  await el("#bench-trial").selectOption("3");
  assert.match(await el("#bench-report").innerText(),/Reviewer hint/);
  await el("#bench-summary button").last().click();
  assert.match(await el("#bench-report .bench-score").innerText(),/100%/);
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
  if (!offline) await el("#bench-watch").click();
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
