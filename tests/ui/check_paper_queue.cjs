// Exercise local recommendations and reminders with the real reader and a small public catalog.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const dir = process.argv[2];
const origin = "http://gymhub.test";
const papers = ["rsi-drift", "rsi-compass", "stridekv", "loopserve"].map(id =>
  require(path.join(dir, "../paper_paths", id + ".json")));
const cards = papers.map(p => ({...p, steps:p.steps.length, minutes:15}));
const errors = [];

async function check(browser, width) {
  let uid = "ana";
  const page = await browser.newPage({viewport:{width,height:880}, timezoneId:"America/Los_Angeles",
    colorScheme:width === 390 ? "dark" : "light"});
  page.setDefaultTimeout(7500);
  page.on("pageerror", e => errors.push(e.message));
  await page.clock.install({time:new Date("2026-03-08T07:58:00Z")}); // Sat 23:58 Pacific
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.fulfill({body:""});
    const key = url.pathname;
    if (key === "/" || key === "/guest" || key.startsWith("/static/"))
      return route.fulfill({path:path.join(dir,key.startsWith("/static/") ? path.basename(key) : "index.html")});
    if (route.request().method() !== "GET") errors.push(key);
    const response = {
      "/api/me":{user:{uid,name:uid},auth:"local",can_run:true},
      "/api/home":{gyms:[],runners:[]}, "/api/runners":{runners:[]},
      "/api/guest/papers":{papers:cards}
    }[key] || papers.find(p=>key==="/api/guest/papers/"+p.id);
    return route.fulfill({json:response || {}});
  });
  const fits = async () => assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  const queue = page.locator(".paper-queue:visible");
  const pick = queue.locator("h3");
  const reminder = queue.locator("[data-remind]");
  const cancel = queue.locator("[data-cancel]");
  await page.goto(origin + "/#/papers/flash-attention/guide");
  for (const id of ["problem","new","equation","backward"]) {
    await page.click("#step-"+id+" .paper-next");
    assert.equal(await queue.count(),0);
  }
  await page.click("[data-finish]");
  assert.equal(await pick.innerText(),"StrideKV");
  assert.match(await queue.innerText(),/Related to FlashAttention/);
  await fits();
  await reminder.click();
  const calendar = decodeURIComponent(await queue.locator("[download]").getAttribute("href"));
  assert.match(calendar,/DTSTART:20260308T090000/);
  assert(calendar.includes("URL:"+origin+"/#/papers/stridekv"));
  await cancel.click();
  await reminder.click();
  await page.goto(origin + "/#/");
  assert.equal(await pick.innerText(),"StrideKV");
  assert.equal(await queue.locator(".pq-more a").count(),2);
  assert.equal(await queue.locator('a[href*="flash-attention"]').count(),0);
  await fits();
  assert.equal(await page.locator("#nav-papers[data-reminder]").count(),0);
  await page.clock.fastForward(125000);
  await page.locator("#nav-papers[data-reminder]").waitFor();
  await queue.getByText(/Reading reminder/).waitFor();
  await page.reload();
  assert.match(await queue.innerText(),/Reading reminder/);
  if (process.env.GYMHUB_LESSON_PREVIEW) await queue.screenshot({
    path:path.join(process.env.GYMHUB_LESSON_PREVIEW,"up-next-"+width+".png")});
  uid = "max";
  await page.reload();
  await pick.waitFor();
  assert.doesNotMatch(await queue.innerText(),/Reading reminder/);
  await page.evaluate(() => {
    const entry = {at:Date.now(), due:Date.now()+86400000, stage:0, ok:false, arxiv:"2612.21771"};
    localStorage.setItem("gymhub:research:v1:max",JSON.stringify({"papers/rsi-drift":entry}));
  });
  await page.reload();
  assert.equal(await pick.innerText(),"RSI-Compass");
  assert.match(await queue.innerText(),/Practice a concept from RSI-Drift/);
  await page.goto(origin+"/guest#/papers");
  assert.doesNotMatch(await queue.innerText(),/Reading reminder/);
  await reminder.click();
  assert((await queue.locator("[download]").getAttribute("href")).includes(encodeURIComponent("/guest#/papers/")));
  await cancel.click();
  uid = "ana";
  await page.goto(origin+"/#/papers");
  assert.match(await queue.innerText(),/Reading reminder/);
  await queue.locator(".button").click();
  await page.waitForSelector("#ph-help [data-chapter]");
  assert.equal(await page.locator("#nav-papers[data-reminder]").count(),0);
  await page.click("[data-chapter-finish] > button");
  assert.equal(await pick.innerText(),"LoopServe");
  await fits();
  await page.goto(origin+"/#/papers");
  assert.equal(await pick.innerText(),"LoopServe");
  assert.equal(await page.evaluate(()=>localStorage.getItem("gymhub:paper-reminders:v1:ana")),null);
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem("gymhub:papers:v2:ana:stridekv")).done),[]);
  await reminder.click();
  await page.evaluate(() => {
    localStorage.setItem('gymhub:paper-study:v1:["ana","rsi-drift"]',
      JSON.stringify({saved:true, time:Date.now(), mode:"understand", notes:[]}));
  });
  await page.reload();
  assert.equal(await pick.innerText(),"RSI-Drift");
  assert.match(await queue.innerText(),/Saved for later/);
  assert.match(await queue.locator(".pq-pending").innerText(), /LoopServe/);
  await cancel.click();
  await page.evaluate(()=>{ Storage.prototype.setItem = () => {throw Error("disabled");}; });
  await reminder.click();
  assert.match(await queue.innerText(),/Couldn’t save/);
  assert.equal(await cancel.count(),0);
  await page.close();
}
(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1280,390]) await check(browser,width);
    assert.deepEqual(errors,[]);
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
