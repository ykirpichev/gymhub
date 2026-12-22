const assert = require("node:assert/strict");
const {chromium} = require("playwright");
const path = require("node:path");

const staticDir = process.argv[2];
const index = require(path.join(staticDir, "discovery.json"));
const cards = index.papers.map(p => ({...p, id:p.id.slice(7), topic:p.topics[0], steps:5}));
const paper = require(path.join(staticDir,"../paper_paths/rsi-drift.json"));
const drift = index.papers.find(d=>d.id === "papers/rsi-drift");
const origin = "http://gymhub.test";

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width,height:900}, colorScheme:width===390?"dark":"light"});
  page.setDefaultTimeout(6000);
  const errors = [];
  let uid="alice", offline=false;
  page.on("pageerror", e => errors.push(e.message));
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.fulfill({body:""});
    const key = url.pathname;
    if (route.request().method() !== "GET" || url.href.includes("entangle")) errors.push(url.href);
    if (key === "/static/discovery.json" && offline) return route.abort();
    if (key === "/" || key.startsWith("/static/")) return route.fulfill({path:path.join(staticDir,key==="/"?"index.html":path.basename(key))});
    const fixtures = {
      "/api/me":{user:{uid,name:uid}, auth:"local", can_run:true, env_tasks:false},
      "/api/home":{gyms:[{id:"quantum-computing",title:"Quantum computing",problem_list:[
        {slug:"bell_pair",title:"Make a Bell pair",kind:"lesson"}]}],runners:[]},
      "/api/guest/papers":{papers:cards},
      "/api/guest/paper-practice":{papers:[{id:"arxiv-2612-00001", arxiv:"2612.00001",
        title:"Speculative Widgets", topic:"llm", tags:[], steps:5, minutes:25,
        prediction:{...drift.prediction, prompt:"Will verification latency fall?"}, transfer:drift.transfer}]},
      "/api/guest/papers/rsi-drift":paper,
    };
    return route.fulfill({json:fixtures[key]||{}});
  });
  const shot = async name => {
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name);
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:path.join(process.env.GYMHUB_UI_SCREENSHOTS,name+width+".png")});
  };
  const find = async q => {
    await page.fill("#learning-goal",q);
    await page.press("#learning-goal","Enter");
    await page.waitForSelector(".goal-list");
  };
  await page.goto(origin);
  await find("2612.00001");
  assert.equal(await page.locator(".research-round:visible h3").innerText(),"Will verification latency fall?");
  assert.equal(await page.locator(".research-round:visible .research-top a").getAttribute("href"),"#/papers/arxiv-2612-00001");
  await find("How do I entangle two qubits?");
  assert.equal(await page.locator(".goal-list a").first().getAttribute("href"),"#/gym/quantum-computing/bell_pair");
  await find("CPU forwarding");
  assert.equal(await page.locator('a[href*="computer-architecture/bypass"]').count(),0);
  assert.equal(await page.getByText("Request material on GitHub", {exact:false}).getAttribute("href"),"https://github.com/ykirpichev/gymhub/issues/new?template=learning.yml");
  await find("recursive self improvement");
  const round = page.locator(".research-round:visible");
  assert.equal(await round.locator("h3").innerText(),drift.prediction.prompt);
  assert.equal(await round.locator(".research-result").innerText(),"");
  await shot("predict");
  await round.locator("[data-option='0']").click();
  assert.match(await round.innerText(), /Walk through the method/);
  assert.equal(await round.locator(".research-result span a").first().getAttribute("href"),"https://arxiv.org/pdf/2612.21771#page=6");
  await shot("result");
  await round.locator(".research-result a.primary").click();
  await page.locator("#step-method[open]").waitFor();
  assert.equal(await page.locator("#step-results .paper-evidence[hidden]").count(),0);
  // Related questions still appear at the end of a completed guide.
  await page.evaluate(p => localStorage.setItem("gymhub:papers:v2:alice:" + p.id,
    JSON.stringify({done:p.steps.map(step => step.id)})), paper);
  await page.reload();
  // The guide's practice sits in its last step, which is folded once the reading is done.
  await page.locator(".paper-step").last().evaluate(step => { step.open = true; });
  const related = await round.locator(".research-top a").getAttribute("href");
  assert.notEqual(related,"#/papers/rsi-drift");
  assert(index.papers.find(d=>"#/"+d.id===related).topics.some(t=>drift.topics.includes(t)));
  const saved = () => page.evaluate(()=>JSON.parse(localStorage.getItem("gymhub:research:v1:alice"))["papers/rsi-drift"]);
  const first = await saved();
  assert.equal(first.ok,false);
  assert.equal(first.due-first.at,86400000);
  await page.goto(origin+"/#/papers");
  await page.locator("[data-cards] .paper-card").first().waitFor();
  await page.getByLabel("Show summaries").check();
  assert.equal(await page.locator(".papers .research-round, .papers .paper-practice, .papers [data-round], .papers [data-practice-set]").count(),0);
  assert.doesNotMatch(await page.locator(".papers").innerText(),/Predict the result|Quick practice/i);
  await shot("paper-library");
  uid="bob";
  await page.goto(origin);
  await find("recursive self improvement");
  assert.equal(await round.locator("h3").innerText(),drift.prediction.prompt);
  uid="alice";
  await page.clock.setFixedTime(new Date(first.due+10));
  await page.goto(origin);
  await page.waitForSelector("#learning-goal");
  await page.evaluate(() => research.load());
  assert.equal(await page.locator("[data-paper-recall], .research-round").count(), 0);
  assert.deepEqual(await saved(), first);
  // The scheduled question remains available when the learner searches for the paper.
  await find("recursive self improvement");
  await round.getByText("Recall due").waitFor();
  assert.equal(await round.locator("h3").innerText(),drift.transfer.prompt);
  await shot("recall");
  await round.locator('[data-option="2"]').click();
  assert.equal((await saved()).stage,1);
  assert.equal((await saved()).first,false);
  await page.reload();
  await page.waitForSelector("#learning-goal");
  assert.equal(await round.count(),0);
  await find("reduce agent token costs");
  await round.locator('[data-option="0"]').click();
  await find("reduce agent token costs");
  await round.locator("input").fill("bad");
  await round.locator("button.primary").click();
  assert.equal(await round.locator(".research-result").innerText(),"");
  await round.locator("input").fill("40");
  await round.locator("button.primary").click();
  assert.match(await round.innerText(),/Correct/);
  offline=true;
  await page.reload();
  await find("Bell pair");
  assert.equal(await page.locator(".goal-list a").first().getAttribute("href"),"#/gym/quantum-computing/bell_pair");
  assert.deepEqual(errors,[]);
  await page.close();
}

(async () => {
  const browser=await chromium.launch();
  try { for (const w of [1280,390]) await check(browser,w); }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
