const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const guest = !!process.env.GYMHUB_GUEST_ONLY;
const base = process.argv[2];

async function run(browser,width) {
  const page=await browser.newPage({viewport:{width,height:870},colorScheme:width>600?"light":"dark"});
  page.setDefaultTimeout(guest?65000:7000);
  const errors=[];
  if (guest) page.on("requestfailed",r=>console.error(r.url().split("?")[0],r.failure()?.errorText));
  if (guest) page.on("response",r=>{if(r.status()>=400) console.error(r.status(),r.url().split("?")[0]);});
  page.on("pageerror",e=>{errors.push(e.message); console.error(e.message);});
  page.on("request",r=>{
    if (r.method()!=="GET" && (guest || !r.url().endsWith("/api/agent-benchmarks/practice"))) errors.push(r.url());
  });
  const el=sel=>page.locator(".air "+sel);
  const click=async sel=>el(sel).click();
  const shot=async name=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+" overflow");
    if(process.env.GYMHUB_BENCH_SHOTS) await page.screenshot({path:process.env.GYMHUB_BENCH_SHOTS+"/air-"+name+width+".png",fullPage:true});
  };
  await page.goto(base+(guest?"/guest":"/")+"#/tasks/engineering"+(width<600?"/premiere":""),{waitUntil:"domcontentloaded"});
  await el("[data-take]").waitFor();
  await shot("intro");
  await click("[data-question]");
  assert.match(await el(".air-reply").innerText(),/3 of the 6/);
  await click("[data-finish]");
  await el(".air-report").getByText("Qwen finished the run").or(el(".eng-status").filter({hasText:"No turn was used"})).waitFor();
  assert.equal(await el(".eng-status").innerText(),"");
  assert.match(await el(".air-report").innerText(),/0% · frozen/);
  await click("[data-retry]");
  await click('[data-flag="C"]');
  await click('[data-flag="D"]');
  await click("[data-send]");
  await el(".air-latest").getByText("replay CD").waitFor();
  await click("[data-undo]");
  await el(".air-latest").getByText("replay CDEF").waitFor();
  for (let i=0;i<3;i++) {
    if(i) await click("[data-take]");
    let count=0;
    while(await el("[data-hint]").count()) {
      assert(++count<=4,"out of replay turns");
      await click("[data-hint]");
      if (i===0 && count===1) await shot("hint");
      await click("[data-send]");
      await el(".air-evidence li").nth(count).waitFor();
      if (count===1 && !i) {
        await page.reload();
        await el(".air-evidence li").nth(1).waitFor();
      }
    }
    const f="E";
    await click('[data-flag="'+f+'"]');
    await click("[data-send]");
    await el(".air-latest").getByText("rollback "+f).waitFor();
    await click("[data-send]");
    await el(".air-monitor.on-air").waitFor();
    await click("[data-send]");
    await el(".air-report").getByText("Broadcast saved").waitFor();
    assert.equal(await el('.air-report a[href^="#/arena/"]').getAttribute("href"), "#/arena/canary/"+((i+1)%3+1));
    assert.match(await el(".air-scores").innerText(),i===2?/100% · \+75 pts/:/100% · \+100 pts/);
    await shot("review");
    await click("[data-next]");
  }
  await click("[data-solo]");
  await el(".air-brief").getByText(/Solo · Case 4/).waitFor();
  assert.equal(await el("[data-hint]").count(),0);
  await click('[data-pair="AD"]');
  await click("[data-send]");
  await el(".air-latest").getByText("replay AD").waitFor();
  await page.reload();
  await el(".air-latest").getByText("replay AD").waitFor();
  assert.equal(await el("[data-undo]").count(),0);
  await click('[data-flag="A"]');
  await click("[data-send]");
  await el(".air-latest").getByText("rollback A").waitFor();
  await click("[data-send]");
  await el(".air-monitor.on-air").waitFor();
  await click("[data-send]");
  await el(".air-report").getByText("Broadcast saved").waitFor();
  assert.match(await el(".air-report").innerText(),/Distinct cases solved in this benchmark · 1/);
  await click("[data-solo]");
  await el(".air-brief").getByText(/Solo · Case 5/).waitFor();
  if (!guest) {
    await page.goto(base + "/#/tasks/engineering/premiere/replay");
    await el('a[href="#/tasks/engineering/premiere"]').filter({hasText:"Open saved case"}).click();
    await el(".air-brief").getByText(/Solo · Case 5/).waitFor();
    await page.goto(base + "/#/tasks/engineering/premiere/replay");
    await click("[data-replace]");
    await el(".air-latest").filter({hasText:"replay CEF"}).waitFor();
    assert.match(await el(".air-brief").innerText(),/6 turns left/);
    await page.reload();
    await el(".air-latest").filter({hasText:"replay CEF"}).waitFor();
    await shot("handoff");
  }
  assert.deepEqual(errors,[]);
  await page.close();
}
(async()=>{
  const browser=await chromium.launch();
  // Three full page loads per width. Pace the deployed-board check so the
  // second profile doesn't consume the first profile's per-minute allowance.
  try {
    for(const width of [1280,390]) {
      if (guest && width===390) await new Promise(resolve=>setTimeout(resolve,61000-Date.now()%60000));
      await run(browser,width);
    }
  }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
