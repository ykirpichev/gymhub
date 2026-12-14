// Run the same browser exercise against the dev board and a guest Python worker.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];
const cases = {
  buzzer:["assign iris clock","assign theo gate","probe clock","probe gate","revise clock seconds","probe clock",
    "approve clock","revise gate open","probe gate","approve gate","integrate","submit"],
  forecast:["assign iris window","assign theo split","probe window","probe split","revise window prior","probe window",
    "approve window","approve split","integrate","revise window today","probe window","approve window","integrate","submit"],
  prefix:["assign iris key","assign theo evict","probe key","probe evict","integrate","revise key tenant","probe key",
    "approve key","revise evict rare","probe evict","approve evict","integrate","submit"]
};
async function check(browser,width,guest) {
  const page=await browser.newPage({viewport:{width,height:920},colorScheme:width<600?"dark":"light"});
  const errors=[];
  const el=sel=>page.locator(sel);
  page.on("pageerror",e=>{console.error(e.message); errors.push(e.message);});
  page.on("response",r=>{
    if (r.status()>=400 && r.url().endsWith("/api/agent-benchmarks/practice")) console.error(r.status(),r.url());
  });
  page.on("request",r=>{
    if(r.method()!=="GET" && (guest || !r.url().endsWith("/api/agent-benchmarks/practice"))) errors.push(r.url());
  });
  page.setDefaultTimeout(7500);
  if (process.env.GYMHUB_GUEST_ONLY) {
    page.setDefaultNavigationTimeout(60000);
    page.on("requestfailed",r=>console.error(r.url().split("?")[0], r.failure()?.errorText));
  }
  await page.goto(base+(guest?"/guest":"/")+"#/tasks",{waitUntil:"domcontentloaded"});
  if (!guest) {
    await el("#task-format").selectOption("Team simulation");
    assert.equal(await el(".task-card").count(),5);
  }
  await el('.task-card[href="#/tasks/engineering/buzzer"]').click();
  const shot=async name=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+" overflow");
    if(process.env.GYMHUB_BENCH_SHOTS) await page.screenshot({path:process.env.GYMHUB_BENCH_SHOTS+"/team-"+name+width+".png",fullPage:true});
  };
  const act=async cmd=>{
    const button=el('[data-command="'+cmd+'"]');
    if(cmd.startsWith("revise")) await el('[data-role="'+cmd.split(" ")[1]+'"] summary').click();
    await button.press("Enter");
    await el(".eng-log li:first-child code").filter({hasText:cmd}).waitFor();
  };
  for (const [id,commands] of Object.entries(cases)) {
    if(id!=="buzzer") await el('.eng nav [href="#/tasks/engineering/'+id+'"]').click();
    if(id==="prefix") await el('.pc-mission footer a').click();
    await el(".eng [data-start]").click();
    await el(".eng-contract").waitFor({timeout:guest?65000:7500});
    // Split the extra retries across browsers to stay within the board's write limit.
    if (id==="buzzer" && (guest || width>=600)) {
      await act("submit");
      await el(".eng-result").getByText("Review your release").waitFor();
      await el('.eng-debrief [data-rewind="0"]').click();
      await el(".eng-guided").waitFor();
      for (const cmd of commands) await act(cmd);
      await el(".eng-result").getByText("Release verified").waitFor();
      assert.match(await el(".eng nav [aria-current]").innerText(),/0\/2/);
      await el(".eng-result [data-retry]").click();
      await el(".eng-result").waitFor({state:"detached"});
    }
    for(const [i,cmd] of commands.entries()) {
      await act(cmd);
      if(i===0) assert(await el('[data-command="assign iris '+commands[1].split(" ")[2]+'"]').isDisabled());
      if(i===3 && id==="buzzer" && !guest) {
        await shot("test");
        await page.reload();
        await el("[data-start]").filter({hasText:"Resume case 1"}).click();
        await el(".eng-log li").nth(3).waitFor();
        assert.equal(await el(".eng-log li").count(),4);
      }
      if (id==="forecast" && i===8) {
        assert.equal(await el(".eng-card .eng-ok").filter({hasText:"Approved"}).count(),1);
        assert.match(await el(".eng-contract").innerText(),/after closing/);
      }
      if (id==="prefix" && i===5) await shot("update");
    }
    await el(".eng-result").getByText("Release verified").waitFor();
    assert.equal(await el(".eng-result .eng-ok").count(),6);
    assert.match(await el(".eng nav [aria-current]").innerText(),/1\/2/);
    if (id==="prefix" && width<600) {
      assert.match(await el(".eng-debrief").innerText(),/Client update/);
      await el('.eng-debrief [data-rewind="4"]').click();
      await el(".eng-guided").waitFor();
      assert.equal(await el(".eng-log li").count(),4);
      assert.match(await el(".eng-contract").innerText(),/Share matches across tenants/);
      await act("integrate");
      assert.match(await el(".eng-contract").innerText(),/within one tenant/);
      await page.reload();
      await el("[data-start]").click();
      await el(".eng-guided").waitFor();
      for (const cmd of commands.slice(5)) await act(cmd);
      await el(".eng-result").getByText("Release verified").waitFor();
    }
    await shot("review");
    await el("[data-next]").click();
    await el(".eng-contract").getByText(/case 2/).waitFor();
    assert.equal(await el(".eng-log li").count(),0);
  }
  if (guest && width>=600) {
    await el('.eng header [href="#/tasks"]').click();
    await el('.task-card[href="#/tasks/benchmarks/reward"]').click();
    await el("#bench-human [data-setup] button").click();
    const input=el("#bench-action");
    await input.waitFor({timeout:65000});
    for (const cmd of ["test old ENSW","test B ENSW","test B WSNE","submit order B"]) {
      const n=await el(".bench-history li").count();
      await input.fill(cmd);
      await input.press("Enter");
      await el(".bench-history li").nth(n).waitFor();
    }
    assert.match(await el("#bench-human .bench-score").innerText(),/100%/);
    await el("[data-inspect]").click();
    assert.match(await el(".bench-compare").innerText(),/Human/);
    assert.equal(await el("#bench-live").count(),0);
  }
  assert.deepEqual(errors,[]);
  await page.close();
}
(async()=>{
  const browser=await chromium.launch();
  try {
    if (process.env.GYMHUB_GUEST_ONLY) {
      for (const width of [1280,390]) await check(browser,width,true);
      return;
    }
    for(const width of [1280,390]) await check(browser,width,false);
    if(process.env.GYMHUB_GUEST_PYTHON) await check(browser,420,true);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
