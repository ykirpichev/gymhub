const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function testUpdate(page,panel,act){
  await page.clock.setFixedTime(new Date("2026-12-14T01:00:00Z"));
  assert(await page.evaluate(()=>{
    const x={topic:"attention",goal:"engineering",platform:"study"};
    const {queue,rank}=studyUpdates;
    const [c]=queue;
    const lower={...c,source:"other",goals:["gpu","engineering"]};
    return rank(x,[lower,c,c]).length===2 && rank(x,[lower,c])[0]===c &&
      !rank({...x,goal:"interview"}).length && !rank({...x,platform:"other"}).length &&
      !rank(x,[c,{...c,status:"retracted"}]).length && !rank(x,[{...c,status:"pending"}]).length &&
      !rank(x,queue,Date.parse("2027-01-15")).length && !rank(x,queue,Date.now(),{}).length;
  }));
  await act("Edit goal");
  await panel.locator("[name=goal]").selectOption("engineering");
  await panel.locator("[name=minutes]").fill("5");
  await panel.getByText("Optional technology updates").click();
  await panel.locator("[name=updates]").check();
  await act("Preview session");
  await act("Use this session");
  await panel.locator("[data-swap]").click();
  await act("Restore practice");
  assert.match(await panel.innerText(),/5 min left of 5 min/);
  await panel.locator("[data-swap]").click();
  for(const [i,n] of [1,0,2].entries()) await panel.locator(`[name=u${i}][value="${n}"]`).check();
  await act("Check prediction");
  assert.match(await panel.innerText(),/3\/3 correct/);
  assert.match(await panel.innerText(),/0 min left/);
  await page.reload();
  await panel.getByText(/3\/3 correct/).waitFor();
  await act("Undo");
  await page.evaluate(()=>studyUpdates.queue[0].status="retracted");
  await act("Edit goal");
  await act("Cancel");
  assert.match(await panel.innerText(),/3\/3 correct/);
  assert.equal(await panel.locator("[data-swap]").count(),0);
  await act("Edit goal");
  await act("Remove goal");
  await page.reload();
  await act("Choose a goal");
  await panel.locator("[name=goal]").selectOption("gpu");
  await panel.getByText("Optional technology updates").click();
  await panel.locator("[name=updates]").check();
  await act("Preview session");
  await act("Use this session");
  await act("Dismiss update");
  await page.reload();
  await panel.locator("[data-edit]").waitFor();
  assert.equal(await panel.locator("[data-swap]").count(),0);
}

async function check(browser, guest) {
  const page = await browser.newPage({viewport:{width:guest?390:1200,height:800}});
  const errors = [];
  page.on("pageerror", e=>errors.push(e.message));
  page.on("request", r=>{if(r.method()==="POST") errors.push(r.url());});
  page.setDefaultTimeout(12000);
  const base=process.argv[2]+(guest?"/guest":"/");
  await page.goto(base+"#/");
  const panel=page.locator("[data-today]");
  const act=name=>panel.getByRole("button",{name,exact:true}).first().click();
  await act("Choose a goal");
  await panel.locator("[name=goal]").selectOption("engineering");
  await panel.locator("input[type=number]").fill("20");
  await panel.locator("[name=browser]").check();
  await panel.locator("summary").first().click();
  await panel.locator('[name=q0][value="0"]').check();
  await act("Preview session");
  assert.match(await panel.innerText(), /Attention scores · Review/);
  assert.equal(await page.evaluate(()=>studySkills.read().length),0);
  await act("Change choices");
  await act("Preview session");
  await act("Use this session");
  const first=panel.locator("li a").first();
  assert.equal(await first.getAttribute("href"),"#/plans/practice/attention");
  await act("Swap");
  assert.notEqual(await first.getAttribute("href"),"#/plans/practice/attention");
  await act("Done");
  await page.reload();
  await act("Undo");
  await act("Skip");
  await act("Restore skipped steps");
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const pinned=await first.getAttribute("href");
  await act("Pin");
  await act("Edit goal");
  await panel.locator("input[type=number]").fill("10");
  await panel.locator("[name=deadline]").fill("2099-04-01");
  await act("Preview session");
  assert.match(await panel.innerText(), /Previous session/);
  await act("Use this session");
  assert.equal(await first.getAttribute("href"),pinned);
  await act("Undo plan change");
  assert.match(await panel.innerText(), /of 20 min/);
  await act("Unpin");
  await first.click();
  await page.locator("#skill-answer").waitFor();
  const evidence=await page.evaluate(()=>{
    const graded=ok=>({action:"test",status:"done",ok});
    studySkills.noteHelp("answer/#/gym/llm/causal_attention",location.hash,"hint");
    studySkills.graded("llm","causal_attention",graded(false));
    studySkills.graded("llm","causal_attention",graded(true));
    studySkills.graded("ml-coding","attention_bugs",graded(true));
    const records=studySkills.read();
    const rows=[];
    for(const goal of ["interview","engineering","gpu","competition","lead"]) {
      for(const minutes of [5,10,15,30,120]) {
        const agenda=dailyPractice.choices({goal,minutes,swap:{},skip:[],done:[],browser:true},null,records);
        rows.push(agenda.length>0 && agenda.reduce((n,r)=>n+r.minutes,0)<=minutes && new Set(agenda.map(r=>r.href)).size===agenda.length);
      }
    }
    const due=[{title:"Review code",gym:"llm",slug:"causal_attention",mastery_check:true}];
    const settings={goal:"engineering",minutes:20,swap:{},skip:[],done:[]};
    {
      rows.push(dailyPractice.choices(settings,null,records,due)[0].href==="#/review/llm/causal_attention");
      rows.push(!dailyPractice.choices({...settings,browser:true},null,records,due).some(r=>r.slot==="Review"));
    }
    const learner={goal:"interview",minutes:10,swap:{},skip:[],done:[],browser:true};
    const easy=[{topic:"shapes",ok:false,first:false}];
    const hard=["broadcast","autograd","einsum"].flatMap(topic=>[0,1].map(id=>({id,topic,ok:true,first:true})));
    const fresh=dailyPractice.choices(learner,null,easy);
    rows.push(fresh[0].why.includes("prerequisite"));
    rows.push(dailyPractice.choices(learner,null,hard)[0].href.endsWith("/3"));
    rows.push(JSON.stringify(fresh)===JSON.stringify(dailyPractice.choices(learner,{step:{missing:true}},easy)));
    rows.push(!studySkills.classify({catalogKey:"unrelated/attention",title:"Attention"}));
    return [records.filter(x=>x.topic==="attention").map(x=>[x.first,x.ok,x.count,x.hint]),rows.every(Boolean)];
  });
  assert.deepEqual(evidence,[[[false,false,1,false],[false,true,2,true],[true,true,1,false]],true]);
  await page.goto(base+"#/plans/map/attention");
  await page.locator(".skill-history summary").click();
  assert.match(await page.locator(".skill-history").innerText(),/Hint used/);
  await page.goto(base+"#/");
  await act("Edit goal");
  await act("Remove goal");
  await panel.locator("[data-edit]").waitFor();
  await act("Choose a goal");
  await panel.locator("[name=goal]").selectOption("interview");
  await act("Preview session");
  assert.match(await panel.innerText(),/Placement skipped/);
  await act("Use this session");
  assert.match(await panel.innerText(), /ML interview/);
  await testUpdate(page,panel,act);
  assert.deepEqual(errors,[]);
  await page.close();
}
(async()=>{
  const browser=await chromium.launch();
  try {
    if(!process.env.GYMHUB_GUEST_ONLY) await check(browser,false);
    await check(browser,true);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
