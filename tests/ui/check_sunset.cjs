const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const guest=!!process.env.GYMHUB_GUEST_ONLY;

async function checkRoutes() {
  const sim=await import("../../gymhub/board/static/sunset-sim.js");
  for (let seed=1;seed<=250;seed++) {
    const best=sim.bestRoute(seed);
    let s=sim.start(seed);
    const history=[];
    while (!sim.finished(s)) {
      const suggested=sim.negotiate(s);
      for (const offer of suggested.offers) {
        const next=sim.step(s,offer.moves);
        assert.deepEqual(next.team.map(t=>t.pos),offer.moves);
        assert.equal(sim.tally(next,next.used).points-sim.tally(s,s.used).points,offer.points);
        assert.equal(sim.tally(next,next.bank).points-sim.tally(s,s.bank).points,offer.delivered);
        assert.equal(s.energy-next.energy,offer.cost);
        assert.ok(offer.safe);
      }
      const moves=best.paths.map(path=>path[s.round]||"home");
      const preview=sim.plan(s,moves);
      for (const [i,m] of moves.entries()) assert.equal(preview.agents[i].next,m==="home"?"H":m);
      s=sim.step(s,moves);
      history.push(moves);
      assert.equal(sim.bestFrom(s).points,best.points);
    }
    assert.deepEqual(sim.replay(seed,history),s);
    assert.ok(sim.won(s));
    assert.equal(sim.tally(s,s.bank).points,best.points);
    assert.equal(s.energy,sim.charge-best.cost);
    const unattended=sim.unattended(seed);
    if (sim.won(unattended)) assert.ok(sim.tally(unattended,unattended.bank).points<=best.points);
  }
}

async function play(browser,width) {
  const page=await browser.newPage({viewport:{width,height:890},colorScheme:width<600?"dark":"light"});
  page.setDefaultTimeout(guest?60000:6000);
  if (guest) {
    page.on("requestfailed",r=>console.error(r.url().split("?")[0],r.failure()?.errorText));
    page.on("response",r=>{ if(r.status()>=400) console.error(r.status(),r.url().split("?")[0]); });
  }
  const errors=[];
  page.on("pageerror",e=>{console.error(e.message);errors.push(e.message);});
  page.on("request",r=>{if (r.method()!=="GET") errors.push(r.url());});
  const el=sel=>page.locator(".sun "+sel);
  const click=sel=>el(sel).click();
  const shot=async name=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+" overflow");
    if(process.env.GYMHUB_BENCH_SHOTS) await page.screenshot({path:process.env.GYMHUB_BENCH_SHOTS+"/sun-"+name+width+".png",fullPage:true});
  };
  const base=process.argv[2]+(guest?"/guest":"/");
  await page.goto(base+"#/tasks/engineering/sunset",{waitUntil:"domcontentloaded"});
  await el("[data-move]").waitFor();
  assert.equal(await el("[data-site]").count(),15);
  assert.match(await el(".sun-warning").innerText(),/Both rovers/);
  await shot("start");
  await click("[data-auto]");
  assert.match(await el(".sun-radio").innerText(),/salt/);
  assert.doesNotMatch(await el(".sun-radio").innerText(),/richer/);
  await click(".sun-log summary");
  await click('[data-rewind="0"]');
  const site=async (i,id)=>{
    await click('[data-choose="'+i+'"]');
    await click('[data-site="'+id+'"]');
  };
  await site(1,"G");
  await click("[data-move]");
  assert.match(await el(".sun-radio").innerText(),/richer/);
  for (const [a,b] of [["D","F"],["I","K"]]) {
    await site(0,a); await site(1,b); await click("[data-move]");
  }
  await page.reload();
  await el(".sun-radio").getByText(/Dust storm/).waitFor();
  await shot("storm");
  await el('[data-order="0"]').selectOption("home");
  await site(1,"L");
  await click("[data-move]");
  await site(1,"M");
  await click("[data-move]");
  await site(1,"H");
  await click("[data-move]");
  assert.match(await el(".sun-report").innerText(),/Mission accomplished/);
  assert.deepEqual(await el(".sun-compare strong").allTextContents(),["29","0","29"]);
  await click(".sun-report summary");
  await shot("result");
  await click("[data-retry]");
  for (let k=0;k<5;k++) await click("[data-move]");
  assert.match(await el(".sun-report").innerText(),/Previous attempt on this map · 29/);
  assert.match(await el(".sun-rescue").innerText(),/Revisit round 3/);
  await click(".sun-rescue button");
  await site(0,"E");
  await site(1,"B");
  await click("[data-move]");
  await site(0,"J");
  await site(1,"C");
  await click("[data-move]");
  await site(0,"I");
  await site(1,"H");
  await click("[data-move]");
  await site(0,"H");
  await click("[data-move]");
  assert.match(await el(".sun-report").innerText(),/Mission accomplished/);
  assert.deepEqual(await el(".sun-compare strong").allTextContents(),["24","0","29"]);
  await click("[data-next]");
  assert.match(await el(".sun-area").innerText(),/SOL 2/);
  await page.locator(".eng nav a").first().click();
  await page.locator(".air [data-take]").waitFor();
  await page.locator('.eng nav a[href="#/tasks/engineering/sunset"]').click();
  await el(".sun-area").filter({hasText:/SOL 2/}).waitFor();
  assert.deepEqual(errors,[]);
  await page.close();
}

(async()=>{
  if (!guest) await checkRoutes();
  const browser=await chromium.launch();
  try { for (const w of [1280,390]) await play(browser,w); }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
