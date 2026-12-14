"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
(async()=>{
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:360,height:800}});
    p.setDefaultTimeout(10000);
    const errors=[];
    p.on("dialog",d=>d.accept());
    p.on("pageerror",e=>errors.push(e.message));
    const gym = process.argv[3];
    const base = process.argv[2]+"/#/gym/"+gym+"/diagnostic/";
    await p.goto(base+"plan");
    await p.getByText("Start with a graded mock").waitFor();
    const seed = await p.evaluate(async gym=>{
      const prefix = "/api/gyms/"+gym;
      const course = await api(prefix), form = await api(prefix+"/diagnostic");
      const a = form.papers.a;
      const track = course.problems.find(p=>p.slug===form.topics[1].lesson).track;
      const target = course.problems.find(p=>p.track===track && a.questions.includes(p.slug)).slug;
      const results = Object.fromEntries([...a.questions,...a.coding].map(s=>[s,s===target?"miss":"pass"]));
      const data = JSON.stringify({history:[{paper:"a",version:a.version,results,started:100,at:200,points:142.5,passed:8}]});
      const key = roundReview.key(gym);
      localStorage.setItem(key+":mock-plan",data);
      return {key,data,reserved:Object.values(form.papers).flatMap(s=>[...s.questions,...s.coding])};
    },gym);
    await p.click('a[href$="/quiz"]');
    await p.waitForSelector("#quiz-focus");
    assert.equal(await p.inputValue("#quiz-focus"),"1");
    await p.click("#quiz-start");
    await p.waitForSelector("#quiz-time");
    assert.equal(await p.locator(".q-panel h1").count(),1);
    assert.equal(await p.locator(".q-panel h2").count(),1);
    assert.equal(await p.locator(".markdown h2").count(),1);
    const read = ()=>p.evaluate(key=>JSON.parse(localStorage.getItem(key+":quiz")).run,seed.key);
    const start = await read();
    assert.equal(start.until-start.started,600000);
    assert.equal(new Set(start.slugs).size,3);
    assert(start.slugs.every(s=>!seed.reserved.includes(s)));
    await p.fill("#q-answer","002");
    await p.reload();
    await p.waitForSelector("#q-answer");
    assert.equal((await read()).until,start.until);
    assert.equal(await p.inputValue("#q-answer"),"002");
    await p.click("#quiz-next");
    await p.click("#quiz-finish");
    await p.click("#quiz-grade");
    await p.waitForSelector("#quiz-score");
    assert.match(await p.innerText("#quiz-score"),/2 blank/);
    assert.equal(await p.evaluate(key=>localStorage.getItem(key+":mock-plan"),seed.key),seed.data);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.click("#quiz-new");
    if (gym.endsWith("1")) {
      await p.selectOption("#quiz-focus","0");
      assert.match(await p.innerText("#quiz-mix"),/other topics/);
      await p.selectOption("#quiz-focus","1");
    }
    await p.click("#quiz-start");
    await p.waitForSelector("#quiz-time");
    assert((await read()).slugs.every(s=>!start.slugs.includes(s)));
    await p.evaluate(key=>{
      const data = JSON.parse(localStorage.getItem(key+":quiz"));
      data.run.until=Date.now()-10;
      localStorage.setItem(key+":quiz",JSON.stringify(data));
    },seed.key);
    await p.reload();
    await p.click("#quiz-grade");
    await p.waitForSelector("#quiz-score");
    assert.match(await p.innerText("#quiz-score"),/0 of 3 correct · 3 blank/);
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
