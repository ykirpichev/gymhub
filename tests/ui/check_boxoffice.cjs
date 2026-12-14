const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const guest = !!process.env.GYMHUB_GUEST_ONLY;
const base = process.argv[2]+(guest?"/guest":"/");
const shots = process.env.GYMHUB_BENCH_SHOTS;

async function play(browser,width) {
  const page=await browser.newPage({viewport:{width,height:960},colorScheme:width<600?"dark":"light"});
  const errors=[];
  page.setDefaultTimeout(guest?55000:8000);
  page.on("pageerror",err=>errors.push(err.message));
  page.on("dialog",d=>d.accept());
  page.on("request",r=>{
    if (r.method()==="POST" && (guest || !["/api/agent-benchmarks/boxoffice","/api/arena/boxoffice"].includes(new URL(r.url()).pathname))) errors.push(r.url());
  });
  const el=selector=>page.locator(".bo "+selector);
  const click=async selector=>{
    await el(selector).first().click();
    await page.locator(".bo:not([aria-busy])").waitFor();
  };
  const act=cmd=>click('[data-command="'+cmd+'"]');
  const select=role=>click('[data-role="'+role+'"]');
  const shot=async id=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),id+" overflow");
    if(shots){
      await page.evaluate(()=>scrollTo(0,0));
      await page.screenshot({path:shots+"/sale-"+id+width+".png",fullPage:true});
    }
  };
  try {
    await page.goto(base+"#/tasks/boxoffice",{waitUntil:"domcontentloaded"});
    await el(".bo-work").waitFor();
    await shot("start");
    await act("delegate queue");
    await select("holds");
    await act("delegate holds");
    await select("checkout");
    await act("trace checkout");
    await click("[data-question]");
    assert.match(await el(".bo-log").innerText(),/over capacity/);
    await act("delegate checkout");
    assert(await el('[data-command="ship"]').isDisabled());
    await click("[data-review]");
    assert.match(await el(".bo-log").innerText(),/two-second cache/);
    await shot("chat");
    await act("set checkout 1");
    await act("replay");
    assert.equal(await el(".bo-chart span").count(),8);
    await shot("replay");
    await act("ship");
    await page.reload({waitUntil:"domcontentloaded"});
    await el(".bo-work").waitFor();
    assert.match(await el(".bo-banner").innerText(),/encore/);
    assert.equal(await el(".bo-chart").count(),0);
    await act("trace queue");
    await select("holds");
    await act("trace holds");
    await act("set holds 1");
    await select("checkout");
    await act("delegate checkout");
    await act("replay");
    await act("ship");
    await el("[data-result]").waitFor();
    await shot("result");
    await el('[data-second="0"]').press("Home");
    assert.equal(await el(".bo-results output").first().innerText(),"1");
    assert.equal(await el(".bo-results meter").first().getAttribute("value"),"0");
    const downloaded=page.waitForEvent("download");
    await click("[data-export]");
    const record=JSON.parse(fs.readFileSync(await (await downloaded).path(),"utf8"));
    assert(record.points>7000);
    if(!guest){
      await click('a[href="#/tasks/boxoffice/1/solo"]');
      await el(".bo-work").waitFor();
      assert.equal(await el('[data-command^="delegate"]').count(),0);
      await act("ship");
      await act("ship");
      assert.match(await el(".bo-boards").innerText(),/79.70 pts · 13 turns/);
    }
    if(width===1340) console.log(JSON.stringify(record));
    await click('a[href="#/arena/boxoffice"]');
    if(guest){
      await el(".bo-actions").getByText("Sign in to compete").waitFor();
    } else if(width===1340){
      await el("[data-enter]").first().waitFor();
      await shot("cup");
      await click('[data-enter="pair"]');
      await act("trace queue");
      await page.reload({waitUntil:"domcontentloaded"});
      await el(".bo-work").waitFor();
      assert.equal(await el("[data-reset]").count(),0);
      assert.match(await el(".bo-stats").innerText(),/14 turns/);
      await act("ship");
      await act("ship");
      await el("[data-result]").waitFor();
      assert.equal(await el("[data-export]").count(),0);
      assert.match(await el(".bo-stand").innerText(),/Verify the weekly case/);
      assert.match(await el(".bo-stand").innerText(),/#1 · 1 player · you/);
      await click('a[href="#/arena/boxoffice/previous"]');
      await el(".bo-week").filter({hasText:"Closed"}).waitFor();
      assert.equal(await el("[data-enter]").count(),0);
    } else {
      await el("[data-result]").waitFor();
      await shot("ranks");
    }
    assert.deepEqual(errors,[]);
  } catch (e) {
    console.error(errors,(await page.locator("body").innerText()).slice(0,1600));
    throw e;
  } finally { await page.close(); }
}
(async()=>{
  const browser=await chromium.launch();
  try { for (const w of [1340,390]) await play(browser,w); }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
