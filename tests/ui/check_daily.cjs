const { chromium } = require("playwright");
const assert = require("node:assert/strict");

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
  await panel.locator("select").selectOption("engineering");
  await panel.locator("input[type=number]").fill("20");
  await panel.locator("input[type=checkbox]").check();
  await panel.locator("summary").click();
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
