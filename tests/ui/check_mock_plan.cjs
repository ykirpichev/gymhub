"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async()=>{
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:375,height:850}});
    p.setDefaultTimeout(9000);
    p.on("dialog",d=>d.accept());
    const errors = [];
    p.on("pageerror",e=>errors.push(e.message));
    const gym = process.argv[3], base = process.argv[2]+"/#/gym/"+gym+"/diagnostic/";
    await p.goto(base+"plan");
    await p.getByText("Start with a graded mock").waitFor();
    await p.click('a[href$="/mock-b"]');
    await p.click("#begin");
    await p.check(".q-choice input[value=a]");
    await p.click("#finish");
    await p.click("#continue");
    await p.click("#finish");
    await p.click("#grade");
    await p.click('a[href$="/plan"]');
    await p.waitForSelector("#plan-steps li");
    const [result, profiles] = await p.evaluate(async gym=>{
      const prefix = "/api/gyms/"+gym;
      const course = await api(prefix), form = await api(prefix+"/diagnostic");
      const [r] = JSON.parse(localStorage.getItem(roundReview.key(gym)+":mock-plan")).history;
      const spec = form.papers.b, code = spec.coding[0];
      const correct = {...r,results:Object.fromEntries(Object.keys(r.results).map(s=>[s,"pass"]))};
      const variants = (value)=>({...correct,results:{...correct.results,[code]:value}});
      const groups = (...records)=>mockPlan.curriculum(course,form,records,[]);
      const missed = variants("miss"), errors = groups(missed);
      const clean = groups(correct,missed);
      const reserved = Object.values(form.papers).flatMap(x=>x.questions.concat(x.coding));
      return [r,{
        miss:errors[0].candidates.some(x=>x.p.slug===code),
        updated:clean.every(x=>!x.misses && !x.blanks),
        untouched:clean.every(x=>x.candidates.length && x.candidates.every(c=>!reserved.includes(c.p.slug))),
        pending:groups(variants("pending")).reduce((n,x)=>n+x.right,0),
        blank:groups(variants("blank"))[0].blanks,
        bounded:[15,30,45,60].every(t=>mockPlan.session(errors,t).reduce((s,x)=>s+x.cost,0)<=t),
        count:clean.length
      }];
    },gym);
    assert.deepEqual(profiles,{miss:true,updated:true,untouched:true,pending:27,blank:1,bounded:true,count:7});
    assert.equal(result.paper,"b");
    assert.equal(Object.keys(result.results).length,28);
    assert(!("answers" in result || "code" in result));
    const slug = Object.keys(result.results).find(k=>result.results[k]==="miss");
    assert(slug);
    const retry = p.locator('#plan-steps a[href$="/'+slug+'"]');
    await retry.waitFor();
    await p.selectOption("#plan-minutes","15");
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    for (const assisted of [true,false]) {
      await p.evaluate(({gym,slug,assisted})=>{
        if (assisted) roundReview.help();
        roundReview.record(gym,{slug},true,"retry-"+assisted,"question");
      },{gym,slug,assisted});
      await p.reload();
      await p.waitForSelector("#plan-steps li");
      assert.equal(await p.inputValue("#plan-minutes"),"15");
      assert.equal(await retry.count(),assisted?1:0);
    }
    await p.getByText(/1 corrected/).waitFor();
    await p.click('a[href$="/mock-b"]');
    await p.click("#reset");
    await p.click('a[href$="/plan"]');
    await p.waitForSelector("#plan-steps li");
    assert.equal(await p.evaluate(gym=>JSON.parse(localStorage.getItem(roundReview.key(gym)+":mock-plan")).history.length,gym),1);
    await p.getByText("Data in this browser").click();
    await p.click("#clear-plan");
    await p.getByText("Start with a graded mock").waitFor();
    // Reopening a cleared report must not restore history. Keep only the last
    // twelve attempts, even if a partial code grade later becomes final.
    const archive = await p.evaluate(async gym=>{
      const form = await api("/api/gyms/"+gym+"/mock?paper=d");
      const key = roundReview.key(gym)+":mock-plan";
      const read = ()=>JSON.parse(localStorage.getItem(key));
      const t = read().cleared;
      const code = form.coding[0].slug;
      const run = {section:"finished",score:{marks:{},points:30},code:{[code]:"draft"},outcomes:{}};
      mockPlan.remember(gym,form,{...run,started:t-2,finished:t-1});
      const before = read().history.length;
      for (let i=1; i<=14; i++) {
        run.started = t+i;
        mockPlan.remember(gym,form,run);
      }
      const pending = read().history[0].results[code];
      run.outcomes[code] = true;
      mockPlan.remember(gym,form,run);
      const history = read().history;
      return [before,history.length,history.at(-1).started-t,pending,history[0].passed,history[0].results[code]];
    },gym);
    assert.deepEqual(archive,[0,12,3,"pending",1,"pass"]);
    assert.deepEqual(errors,[]);
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
