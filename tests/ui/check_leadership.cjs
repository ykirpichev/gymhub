const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const guest=process.env.GYMHUB_GUEST_ONLY;
const base=process.argv[2]+(guest?"/guest":"/")+"#/tasks/engineering/";

async function check(browser,width) {
  const page=await browser.newPage({viewport:{width,height:900},colorScheme:width<600?"dark":"light"});
  page.setDefaultTimeout(guest?65000:7500);
  const errors=[];
  page.on("pageerror",e=>{errors.push(e.message);console.error(e.message)});
  page.on("request",r=>{
    if (r.method()!=="GET" && (guest||!r.url().endsWith("/api/agent-benchmarks/practice"))) errors.push(r.url());
  });
  if(guest)page.on("requestfailed",r=>console.error(r.url().split("?")[0],r.failure()?.errorText));
  const el=sel=>page.locator(".eng "+sel);
  const click=sel=>el(sel).click();
  const shot=async name=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+" overflow");
    if(process.env.GYMHUB_BENCH_SHOTS) await page.screenshot({path:process.env.GYMHUB_BENCH_SHOTS+"/lead-"+name+width+".png",fullPage:true});
  };
  const go=id=>click('nav a[href="#/tasks/engineering/'+id+'"]');
  await page.goto(base+"sunset",{waitUntil:"domcontentloaded"});
  await click("[data-discuss]");
  assert.equal(await el("[data-offer]").count(),2);
  await click(".sun-huddle article:first-of-type summary");
  await shot("huddle");
  await click('[data-offer="1"]');
  assert.match(await el("[data-move]").innerText(),/1 power/);
  await click("[data-discuss]");
  assert.match(await el("[data-move]").innerText(),/2 power/);
  assert.match(await el(".sun-stats").innerText(),/10 \/ 10/);
  await click("[data-discuss]");
  await click('[data-offer="0"]');
  await click("[data-move]");
  assert.match(await el(".sun-radio").innerText(),/richer/);
  await go("buzzer");
  await click('[data-mode="lab"]');
  await click("[data-start]");
  await el(".eng-contract").waitFor();
  let n=0;
  const advance=async sel=>{
    await el(sel).press("Enter");
    await el(".eng-log li").nth(n++).waitFor();
  };
  const act=async cmd=>{
    if(cmd.startsWith("revise")) await click('[data-role="'+cmd.split(" ")[1]+'"] summary');
    await advance('[data-command="'+cmd+'"]');
  };
  const test=async (role,v)=>{
    const probe='[data-probe="'+role+'"]';
    if(v!==undefined) await el(probe+" input").fill(String(v));
    await advance(probe+' button');
  };
  await act("assign iris clock");
  await act("assign theo gate");
  await test("clock",0);
  assert.match(await el(".eng-observation").innerText(),/Pass/);
  await test("clock",5);
  assert.match(await el(".eng-observation").innerText(),/Fail/);
  await shot("failure");
  await act("revise clock seconds");
  await page.reload();
  await click("[data-start]");
  await el(".eng-log li").nth(4).waitFor();
  assert.equal(await el('[data-probe="clock"] input').inputValue(),"5");
  await test("clock");
  assert.match(await el(".eng-labline").innerText(),/passed after revision/);
  await act("approve clock");
  await test("gate",0);
  await act("revise gate open");
  await test("gate");
  await act("approve gate");
  await act("integrate");
  await act("submit");
  assert.match(await el(".eng-result h2").innerText(),/Release verified/);
  assert.match(await el(".eng-coach").innerText(),/Skill verified/);
  await click(".eng-path summary");
  assert.equal(await el(".eng-path li").count(),5);
  assert.match(await el(".eng-path summary").innerText(),/1\/5/);
  await shot("path");
  await click('.eng-path li a[href="#/tasks/engineering/sunset"]');
  await el(".sun-log").waitFor();
  await click(".sun-log summary");
  assert.match(await el(".sun-log").innerText(),/You chose Iris/);
  await go("buzzer");
  await click('[data-mode="preset"]');
  assert.match(await el("[data-start]").innerText(),/Start case 1/);
  await click('[data-mode="lab"]');
  assert.match(await el("[data-start]").innerText(),/Resume case 1/);
  for (const [task,roles,inputs,patches,updated,fix] of [
    ["forecast",["window","split"],[[4,6],[0,0]],["prior",null],"window","today"],
    ["prefix",["key","evict"],[[0,1],[1,9]],[null,"rare"],"key","tenant"]
  ]) {
    await go(task);
    if (task==="prefix") await page.locator(".pc-mission footer a").click();
    await click('[data-mode="lab"]');
    await click("[data-start]");
    n=0;
    await act("assign iris "+roles[0]);
    await act("assign theo "+roles[1]);
    for (const [i,role] of roles.entries()) {
      const controls=el('[data-probe="'+role+'"] :is(input,select)');
      for (const [j,input] of inputs[i].entries()) {
        const field=controls.nth(j);
        if(await field.evaluate(f=>f.tagName==="SELECT")) await field.selectOption(String(input));
        else await field.fill(String(input));
      }
      await test(role);
      if(patches[i]) {
        await act("revise "+role+" "+patches[i]);
        await test(role);
      }
      await act("approve "+role);
    }
    await act("integrate");
    await act("revise "+updated+" "+fix);
    if(task==="prefix") {
      const key=el('[data-probe="key"] select');
      await key.nth(0).selectOption("1");
      await key.nth(1).selectOption("0");
    }
    await test(updated);
    await act("approve "+updated);
    await act("integrate");
    await act("submit");
    assert.match(await el(".eng-result h2").innerText(),/Release verified/);
  }
  assert.match(await el(".eng-path summary").innerText(),/3\/5/);
  assert.deepEqual(errors,[]);
  await page.close();
}
(async()=>{
  const browser=await chromium.launch();
  try{for(const width of [1280,390])await check(browser,width);}
  finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
