// Use an isolated browser context. No account writes, models or runner jobs.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
const base = process.argv[2];

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width,height:900}});
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.route("**/*", route => {
    const req = route.request();
    if (req.method() === "GET" || req.method() === "HEAD") return route.continue();
    errors.push(req.url());
    return route.abort();
  });
  const url = base + "/guest#/plans";
  await page.goto(url+"/practice/broadcast/1/123");
  const input = page.locator("#skill-answer");
  const submit = async value => {
    await input.fill(value);
    await input.press("Enter");
  };
  const history = () => page.evaluate(() => studySkills.read());
  await submit("not a shape");
  assert.deepEqual(await history(), []);
  await submit("99,99");
  const [miss] = await history();
  assert.equal(miss.first, false);
  await page.getByText("Show solution",{exact:true}).click();
  const shape = (await page.locator(".plan-feedback details b").innerText()).split(" · ")[1];
  await submit(shape);
  await page.reload();
  await input.waitFor();
  const [fix] = await history();
  assert.equal(fix.firstAt,miss.firstAt);
  assert(fix.lastAt >= fix.firstAt);
  assert.deepEqual([fix.first,fix.ok,fix.count],[false,true,2]);
  assert(!JSON.stringify(fix).includes("np.zeros"));
  await page.goto(url+"/map");
  await page.locator(".skill-focus h2").filter({hasText:"Broadcasting"}).waitFor();
  await page.locator(".skill-evidence").filter({hasText:"0 of 1 correct on the first try · 1 corrected on retry"}).waitFor();
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/map-"+width+".png"});
  await page.getByRole("link",{name:"Check a weighted loss →"}).click();
  await page.waitForURL("**/weights-v2");
  const applied = page.url();
  const code = await page.locator(".drill pre").innerText();
  const n = Number(code.match(/reshape\((\d+),/)[1]);
  await submit(String(n*n));
  await page.locator(".plan-feedback.correct").waitFor();
  await page.reload();
  assert.equal(await page.locator(".drill pre").innerText(),code);
  assert.equal(page.url(),applied);
  await page.goto(url+"/map/broadcast");
  await page.locator(".skill-evidence").filter({hasText:"1 of 2 correct on the first try"}).waitFor();
  assert.equal(await page.locator(".skill-reason").count(),0);

  // Exercise the storage boundaries without signing into or modifying an account.
  const result = await page.evaluate(() => {
    state.guest = false;
    state.me = {user:{uid:"test-a"}};
    const log = studySkills;
    const record = (id, ok) => log.track({id:"question",catalogKey:"ml-coding/unbroadcast_grad",confidence:ok ? "unsure":"sure",
      route:"#/plans/p/"+id+"/step/0",attempt:"private-answer",prompt:"private-code"},ok);
    const before = log.read();
    log.noteHelp("question","#/plans/p/plan-a/step/0","hint");
    log.noteHelp("private-code","#/plans/p/plan-a/step/0","output");
    record("plan-a",false);
    record("plan-b",true);
    const both = log.read();
    const pendingKey = "gymhub:skills:v1:test-a:pending";
    const raw = localStorage.getItem("gymhub:skills:v1:test-a")+localStorage.getItem(pendingKey);
    mistakeBook.removePlan("plan-a");
    const pending = localStorage.getItem(pendingKey);
    const after = log.read();
    state.me.user.uid = "test-b";
    const other = log.read();
    const key = "gymhub:skills:v1:test-b";
    localStorage.setItem(key, JSON.stringify([{topic:"broadcast",ok:false,id:log.fingerprint("old")},null,{topic:"bogus"}]));
    log.track({topic:"broadcast",id:"old"},true);
    const legacy = log.read();
    for (let i=0; i<110; i++) log.track({id:"test"+i,topic:"shapes"},true);
    const bounded = log.read().length;
    localStorage.setItem(key,"bad JSON");
    const damaged = log.read();
    state.guest = true;
    return {before,both,after,other,legacy,bounded,damaged,raw,pending,guest:log.read().length,
      unrelated:log.classify({catalogKey:"ml-coding/gradient_boosting_step",slug:"gradient_boosting_step"})};
  });
  assert.deepEqual([result.before,result.other,result.damaged],[[],[],[]]);
  assert.equal(result.both.length,1);
  assert.deepEqual(result.both.map(x=>[x.topic,x.first,x.ok,x.count]),[["broadcast",false,true,2]]);
  assert.deepEqual(result.after.map(x=>[x.first,x.count]),[[true,1]]);
  assert.deepEqual(result.both.map(x=>[x.confidence,x.hint]),[["sure",true]]);
  assert.deepEqual(result.after.map(x=>[x.confidence,x.hint]),[["unsure",false]]);
  assert.equal(result.pending,null);
  assert.doesNotMatch(result.raw,/private-|plan-[ab]/);
  assert.deepEqual(result.legacy.map(x=>[x.first,x.ok,x.count]),[[null,true,null]]);
  assert.deepEqual([result.bounded,result.guest,result.unrelated],[100,2,null]);

  const latest=(await history()).at(-1);
  assert.deepEqual([latest.family,latest.version,latest.provenance],["weights",2,"template"]);
  const box=page.locator(".plan-feedback aside");
  await page.goto(url+"/practice/broadcast/1/250000");
  await submit("99,99");
  assert.match(await box.innerText(),/from the right/);
  await box.locator("summary").click();
  assert.match(await box.innerText(),/copy itself/);
  await box.getByText("Dismiss").click();
  assert.equal(await box.count(),0);
  for (const seed of [400000,650000]) {
    await page.goto(url+"/practice/broadcast/1/"+seed);
    await submit("incompatible");
  }
  assert.match(await box.innerText(),/singleton can stretch/);
  await box.locator("a").click();
  await page.waitForURL(/broadcast\/1\/\d+$/);
  await submit("99,99");
  assert.equal((await history()).at(-1).hint,true);

  await page.goto(url+"/practice/indexing/1/123");
  await input.waitFor();
  await page.evaluate(() => Object.defineProperty(window,"localStorage",{get(){throw Error("blocked");}}));
  await submit("8");
  await page.locator(".plan-feedback.correct").filter({hasText:"couldn’t be saved"}).waitFor();
  assert.deepEqual(errors,[]);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1200,390]) await check(browser,width); }
  finally { await browser.close(); }
})();
