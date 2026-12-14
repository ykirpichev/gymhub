// Calendar-based reviews on private plans. No account writes or tutor calls.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];

async function check(browser,width) {
  const page = await browser.newPage({viewport:{width,height:900},colorScheme:width < 500 ? "dark":"light"});
  const errors = [];
  page.on("pageerror",e=>errors.push(e.message));
  page.setDefaultTimeout(8000);
  await page.route("**/*",route=>{
    if (["GET","HEAD"].includes(route.request().method())) return route.continue();
    errors.push(route.request().url());
    return route.abort();
  });
  const at = day=>page.clock.setFixedTime(new Date(2026,0,day,12));
  const plans = base+"/#/plans";
  const open = id=>page.goto(plans+"/p/"+id);
  const box = page.locator(".daily-recall");
  const input = box.locator("input");
  const records = ()=>page.evaluate(()=>JSON.parse(localStorage.getItem("gymhub:plans:v1:local-dev")));
  const history = ()=>page.evaluate(()=>studySkills.read());
  const fits = async name=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/recall-"+name+width+".png"});
  };
  await at(5);
  await page.goto(plans+"/manual");
  await page.locator('[name="topics"]').fill("Broadcasting");
  await page.locator('[name="days"]').fill("1");
  await page.locator('[name="minutes"]').fill("30");
  await page.locator("#plan-build").click();
  await page.locator(".prep-head").waitFor();
  assert.equal((await records())[0].minutes,30);
  assert.deepEqual(await page.evaluate(()=>{
    const marks = [];
    const result = [];
    for (const day of [1,2,3,5,12,26]) {
      marks.push({first:true,firstAt:new Date(2026,0,day,12).getTime()});
      result.push(new Date(studySkills.recall(marks)).getDate());
    }
    return result;
  }),[2,5,5,12,26,9]);
  await page.evaluate(()=>{
    const steps = ["pytorch-numpy/broadcasting_lesson","pytorch-numpy/autograd_lesson"];
    const make = (id,minutes,done=[])=>({id,minutes,done,doc:{title:id,days:[{title:"Arrays",steps}]}});
    localStorage.setItem("gymhub:plans:v1:local-dev",JSON.stringify([make("daily",30),make("old"),make("complete",30,[0,1]),make("short",10)]));
    studySkills.track({topic:"autograd",id:"earlier"},true);
    studySkills.track({topic:"broadcast",id:"miss"},false);
    studySkills.track({topic:"broadcast",id:"repeat"},false);
    studySkills.track({topic:"indexing",id:"unrelated"},false);
  });
  await open("daily");
  await page.locator(".prep-head").waitFor();
  assert.equal(await box.count(),0);
  await at(6);
  await page.goto(base+"/#/");
  await page.locator('.plan-check-in a[href="#/plans/p/daily/day/1"]').click();
  await box.waitFor();
  assert.match(await box.innerText(),/4 min/i);
  assert.match(await box.innerText(),/Broadcasting \+ Autograd/);
  await fits("offer");
  await box.locator("[data-start]").click();
  const prompt = await box.locator("pre").innerText();
  await input.fill("not a tuple");
  await input.press("Enter");
  assert.equal((await history()).length,4);
  await page.reload();
  assert.equal(await box.locator("pre").innerText(),prompt);
  await input.fill("99,99");
  await input.press("Enter");
  await box.locator("[data-next]").click();
  await box.locator("[data-help]").click();
  await page.reload();
  await box.locator(".recall-hint").waitFor();
  await fits("gradient");
  const answer = await page.evaluate(async()=>{
    const {generate} = await import("/static/study-practice.js");
    const {topic,level,seed} = JSON.parse(localStorage.getItem("gymhub:plans:v1:local-dev"))[0].recall.items[1];
    return generate(topic,level,seed).answer;
  });
  await input.fill(String(answer));
  await input.press("Enter");
  await box.getByText("1 of 2 correct").waitFor();
  assert.equal((await history()).at(-1).hint,true);
  assert.match(await box.innerText(),/Jan 7/);
  assert.deepEqual((await records())[0].done,[]);
  assert.equal(await box.getByText("Continue session →").getAttribute("href"),"#/plans/p/daily/step/0");
  await page.reload();
  await page.locator(".prep-head").waitFor();
  assert.equal(await box.count(),0);
  await page.goto(plans+"/mistakes");
  await page.locator('.book-entries a[href*="/daily/review/broadcast/"]').click();
  assert.equal(await page.locator(".drill pre").innerText(),prompt);
  await at(7);
  await open("old");
  await box.waitFor();
  assert.match(await box.innerText(),/2 min/i);
  assert.match(await box.innerText(),/Autograd in one page/);
  await box.locator("[data-skip]").click();
  await page.reload();
  await page.locator(".prep-head").waitFor();
  assert.equal(await box.count(),0);
  await open("short");
  await box.getByText("Review a due skill later →").waitFor();
  assert.equal(await box.locator("[data-start]").count(),0);
  await open("complete");
  await box.locator("[data-start]").click();
  await input.waitFor();
  await fits("completed");
  await page.goto(plans);
  await page.locator('.plan-row').filter({hasText:"daily"}).locator("summary").click();
  page.once("dialog", d=>d.accept());
  await page.locator('[data-delete="daily"]').click();
  await page.locator('[data-delete="daily"]').waitFor({state:"detached"});
  assert.equal((await history()).length,4);
  assert.deepEqual(errors,[]);
  await page.close();
}
(async()=>{
  const browser = await chromium.launch();
  try {for (const width of [1200,390]) await check(browser,width);}
  finally {await browser.close();}
})();
