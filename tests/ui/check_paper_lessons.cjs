// Three guided papers, with a real browser and a simulated tutor.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const dir = path.resolve(process.argv[2]);
const origin = "http://gymhub.test";
const preview = process.env.GYMHUB_LESSON_PREVIEW;

async function check(browser,width) {
  const p = await browser.newPage({viewport:{width,height:900},colorScheme:width<600?"dark":"light"});
  const errors = [], messages = [];
  let uid = "reader";
  p.on("pageerror",error=>errors.push(error.message));
  p.setDefaultTimeout(6000);
  await p.route("**/*",route=>{
    const req = route.request(), url = new URL(req.url()), key = url.pathname;
    if (url.origin!==origin) {
      const headers = {"Access-Control-Allow-Origin":"*"};
      if (preview && key.endsWith(".mjs"))
        return route.fulfill({headers,path:path.join(preview,path.basename(key)),contentType:"text/javascript"});
      if (preview && url.hostname==="arxiv.org") {
        const file = {"2205.14135v2":"fa","2612.20507v1":"loop"}[path.basename(key)] || path.basename(key);
        return route.fulfill({headers,path:path.join(preview,"pdfs",file+".pdf"),contentType:"application/pdf"});
      }
      return route.fulfill({body:""});
    }
    if (key==="/" || key.startsWith("/static/"))
      return route.fulfill({path:path.join(dir,key==="/"?"index.html":path.basename(key))});
    if (key==="/api/plans/chat") {
      messages.push(req.postDataJSON());
      return route.fulfill({json:{text:"Review the ordering constraint on p. 3."}});
    }
    return route.fulfill({json:({
      "/api/me":{user:{uid,name:uid},auth:"local",can_run:true,plan_agent:true},
      "/api/home":{gyms:[],runners:[]}, "/api/runners":{runners:[]},
      "/api/guest/papers/loopserve":require(path.join(dir,"../paper_paths/loopserve.json")),
      "/api/guest/papers/biseek":require(path.join(dir,"../paper_paths/biseek.json"))
    })[key] || {}});
  });
  const guide = p.locator(".pr-guide");
  const fits = async ()=>assert(await guide.evaluate(el=>el.scrollWidth<=el.clientWidth+1),"guide overflow "+width);
  const open = async id=>{
    await p.goto(origin+"/#/papers/"+id+"/understand");
    if (id!=="flash-attention") await p.locator(".pr-modes [aria-current][href$='/"+id+"/understand']").waitFor();
    await p.waitForSelector("#step-problem[open] .paper-aid");
    assert.equal(await p.locator(".pl-scene:visible, [data-lost]:visible").count(),0);
    assert.equal(await p.locator("[data-pick]:visible").count(),0);
    if (preview) {
      if (width>=600) await p.waitForSelector(".pr-sheet canvas");
      await p.screenshot({path:path.join(preview,id+width+".png")});
    }
    await fits();
    if (id==="flash-attention") return;
    await p.click("#step-problem .pl-story > summary");
    await p.waitForSelector(".pl-scene");
  };
  const jump = id=>p.selectOption(".pw-nav select",id);
  await open("flash-attention");
  const problem = p.locator("#step-problem");
  await problem.locator('[aria-label="Explain attention"]').click();
  assert.match(await p.innerText(".fa-help"),/Each token/);
  await p.click(".fa-close");
  await p.click('[aria-label="Explain score"]');
  assert.match(await p.innerText(".fa-help"),/1 × 3/);
  assert.doesNotMatch(await p.innerText(".fa-help"),/ℓ|Discuss|I know this/);
  await p.click(".fa-close");
  await p.goto(origin+"/#/papers");
  await p.waitForSelector("#view:not(:has(.fa-reader))");
  // Ratings saved before the simplified reader still transfer to other guides.
  await p.evaluate(()=>{
    const key="gymhub:paper-study:v1:"+JSON.stringify(["reader","flash-attention"]);
    const doc=JSON.parse(localStorage.getItem(key));
    doc.workspace.ratings={attention:{known:true,time:Date.now()}};
    localStorage.setItem(key,JSON.stringify(doc));
  });
  await open("flash-attention");
  assert.equal(await p.locator('[aria-label="Explain attention"]').count(),0);
  await jump("equation");
  await p.selectOption("[data-weight]","4");
  await p.click(".pr-derive summary");
  await p.click('#step-equation [aria-label="Explain ℓ"]');
  assert.match(await p.innerText(".fa-help"),/0.25 . 0.25 . 1 = 1.5/);
  await p.click(".fa-close");
  await fits();
  await open("loopserve");
  await p.selectOption("[data-refill]","no");
  assert.match(await p.innerText(".pl-scene output"),/wave 6/);
  await jump("method");
  assert.match(await p.innerText(".ps-model"),/2 × 6 − 8 = 4 idle/);
  await p.selectOption("[data-param=A]","4");
  assert.match(await p.innerText(".ps-model"),/saves 0 waves/);
  await jump("results");
  await p.waitForSelector("#step-results .pr-chart");
  await p.click("#step-results .pl-guess summary");
  await p.click("[data-pick='-1']");
  await p.waitForSelector("#step-results .pr-chart");
  await fits();
  await open("biseek");
  assert.match(await problem.locator("[data-term=attention]").textContent(),/✓/);
  await problem.locator(".pl-help summary").click();
  await problem.locator("[data-lost]").click();
  assert.match(await problem.locator(".pl-definition").innerText(),/Start here · causal/);
  await p.selectOption("[data-person]","receiver");
  assert.equal(await p.locator(".pl-target[data-actor='1']").count(),2);
  await p.selectOption("[data-mask]","past");
  assert.equal(await p.locator(".pl-target").count(),0);
  await jump("method");
  assert.match(await p.innerText(".ps-caption"),/Unit 1 only with 6/);
  assert.match(await p.innerText(".pl-invalid"),/Invalid/);
  await p.selectOption("[data-param=s]","7");
  assert.match(await p.innerText(".ps-caption"),/Unit 2 only with 7/);
  await p.selectOption("[data-param=s]","2");
  await p.selectOption("[data-param=e]","0");
  assert.match(await p.innerText(".ps-caption"),/Tie/);
  const method = p.locator("#step-method");
  await method.locator(".pl-help summary").click();
  await method.locator("[data-coach='1']").click();
  const question = p.locator(".ps-dialog textarea");
  assert.match(await question.inputValue(),/cited passage/);
  assert.match(await p.innerText(".ps-example"),/View p\. [0-9]+/);
  assert.doesNotMatch(await p.innerText(".pt-context pre"),/GymHub illustration only/);
  await p.click("[data-close-study]");
  const answer = p.locator(".pl-review textarea");
  await jump("@review");
  await answer.fill("My handoff example needs a legal interval.");
  await p.click("[data-review]");
  await p.locator("[data-rubric] input").first().check();
  await p.reload();
  await answer.waitFor();
  assert.match(await answer.inputValue(),/My handoff/);
  await p.click("[data-review]");
  assert(await p.locator("[data-rubric] input").first().isChecked());
  await p.click("[data-revisit=method]");
  await p.waitForSelector("#step-method[open]");
  await jump("recall");
  await p.click("[data-feedback]");
  assert.match(await question.inputValue(),/My handoff/);
  assert.equal(messages.length,0);
  await p.getByText("Send question",{exact:true}).click();
  await p.locator(".ps-log article").filter({hasText:"ordering constraint"}).waitFor();
  assert.equal(messages.length,1);
  assert.match(messages[0].question,/misconceptions/);
  assert(!messages[0].context.includes("My handoff"));
  await p.click("[data-close-study]");
  await fits();
  uid="second";
  await p.reload();
  await answer.waitFor();
  assert.equal(await answer.inputValue(),"");
  assert.doesNotMatch(await problem.locator("[data-term=attention]").textContent(),/✓/);
  assert.deepEqual(errors,[]);
  await p.close();
}

(async()=>{
  const browser = await chromium.launch();
  try { for (const width of [1280,390,320]) await check(browser,width); }
  finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
