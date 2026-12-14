"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async()=>{
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({viewport:{width:360,height:820}});
    const gym = process.argv[3], base = process.argv[2]+"/#/gym/"+gym+"/diagnostic/";
    const errors = [];
    p.on("pageerror",e=>errors.push(e.message));
    await p.goto(base+"plan");
    await p.getByText("Start with a graded mock").waitFor();
    const result = await p.evaluate(async gym=>{
      const prefix = "/api/gyms/"+gym;
      const course = await api(prefix), form = await api(prefix+"/diagnostic");
      const spec = form.papers.a, code = spec.coding[0], question = spec.questions[0];
      const key = roundReview.key(gym);
      const make = (paper,started,changes={})=>{
        const s = form.papers[paper];
        const results = Object.fromEntries(s.questions.concat(s.coding).map(slug=>[slug,"pass"]));
        return {paper,started,version:s.version,at:started+1,points:150,passed:8,results:{...results,...changes}};
      };
      async function check(history,rows=[]) {
        localStorage.setItem(key+":mock-plan",JSON.stringify({history}));
        localStorage.setItem(key,JSON.stringify(rows));
        await mockPlan.render(gym,course,form);
        const box = document.querySelector("#mock-next");
        return [box.dataset.step,box.querySelector("a")?.hash.split("/").at(-1) || ""];
      }
      const missed = make("a",20,{[code]:"miss"});
      const fix = {at:23,id:"check",source:"coding",ok:true,slug:code};
      const skips = Object.fromEntries(spec.questions.slice(0,5).map(s=>[s,"blank"]));
      const results = [
        await check([make("a",20,{[code]:"pending"})]),
        await check([missed]),
        await check([missed],[{...fix,assisted:true}]),
        await check([missed],[fix]),
        await check([make("a",20,{[question]:"miss"})]),
        await check([make("a",20,skips)]),
        await check([make("a",30),missed]),
        await check(["d","c","b","a"].map((name,i)=>make(name,40-i*3))),
      ];
      return {results,code,question,skips:Object.keys(skips)};
    },gym);
    assert.deepEqual(result.results.slice(0,5),[
      ["pending",""],["review",result.code],["review",result.code],["fresh","mock-b"],["warmup",result.question]
    ]);
    assert.equal(result.results[5][0],"pace");
    assert(result.skips.includes(result.results[5][1]));
    assert.deepEqual(result.results.slice(6),[["fresh","mock-b"],["repeat","mock"]]);
    await p.click("#mock-next a");
    await p.click("#begin");
    await p.goto(base+"plan");
    await p.waitForSelector('#mock-next[data-step="resume"]');
    await p.click("#mock-next a");
    await p.on("dialog",dialog=>dialog.accept());
    await p.click("#finish");
    await p.click("#continue");
    await p.click("#finish");
    await p.goto(base+"plan");
    await p.waitForSelector('#mock-next[data-step="grade"]');
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
