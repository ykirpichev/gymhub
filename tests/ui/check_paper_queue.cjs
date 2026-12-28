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
  let uid = "ana", prefs;
  const writes = [];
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
    if (key === "/api/me/reading-email" && prefs) {
      const request = route.request();
      assert.equal(request.headers()["x-gymhub"], "1");
      writes.push(request.method());
      if (request.method() === "PUT") prefs = {...request.postDataJSON(),enabled:true,subscription:"test"};
      if (request.method() === "PATCH") {
        assert.equal(request.postDataJSON().subscription,prefs.subscription);
        prefs.progress = request.postDataJSON().progress;
      }
      if (request.method() === "DELETE") prefs = {enabled:false};
      return route.fulfill({json:prefs});
    }
    if (route.request().method() !== "GET") errors.push(key);
    const response = {
      "/api/me":{user:{uid,name:uid,email:uid+"@example.org"},auth:prefs ? "app" : "local",can_run:true,reading_email:prefs},
      "/api/home":{gyms:[],runners:[]}, "/api/runners":{runners:[]},
      "/api/guest/papers":{papers:cards}
    }[key] || papers.find(p=>key==="/api/guest/papers/"+p.id);
    return route.fulfill({json:response || {}});
  });
  const fits = async () => assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  const queue = page.locator(".paper-queue:visible");
  const pick = queue.locator("h3");
  const goal = queue.getByLabel("Weekly reading goal");
  const progress = queue.locator(".pq-week-track b");
  const goalMessage = queue.locator(".pq-week [role=status]");
  const history = queue.locator(".pq-week details");
  const preview = async name => {
    if (!process.env.GYMHUB_LESSON_PREVIEW) return;
    await queue.evaluate(el=>el.scrollIntoView({block:"center"}));
    await queue.screenshot({path:path.join(process.env.GYMHUB_LESSON_PREVIEW,name+"-"+width+".png")});
  };
  await page.goto(origin + "/#/");
  assert.equal(await progress.innerText(),"0 of 3 papers");
  await goal.selectOption("2");
  assert.equal(await page.locator("#week-goal").inputValue(),"");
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
  assert.equal(await progress.innerText(),"1 of 2 papers");
  assert.match(await goalMessage.innerText(),/Finish StrideKV/);
  assert.equal(await goal.inputValue(),"2");
  assert.equal(await history.locator("ol").isVisible(),false);
  await preview("finish");
  await fits();
  await reminder.click();
  const calendar = decodeURIComponent(await queue.locator("[download]").getAttribute("href"));
  assert.match(calendar,/DTSTART:20260308T090000/);
  assert(calendar.includes("URL:"+origin+"/#/papers/stridekv"));
  await cancel.click();
  await reminder.click();
  await page.goto(origin + "/#/");
  assert.equal(await pick.innerText(),"StrideKV");
  assert.equal(await progress.innerText(),"1 of 2 papers");
  assert.equal(await queue.locator(".pq-more a").count(),2);
  assert.equal(await queue.locator('a[href*="flash-attention"]').count(),0);
  await fits();
  assert.equal(await page.locator("#nav-papers[data-reminder]").count(),0);
  await page.clock.fastForward(125000);
  await page.locator("#nav-papers[data-reminder]").waitFor();
  await queue.getByText(/Reading reminder/).waitFor();
  await page.reload();
  assert.match(await queue.innerText(),/Reading reminder/);
  await preview("up-next");
  assert.equal(await progress.innerText(),"1 of 2 papers");
  uid = "max";
  await page.reload();
  await pick.waitFor();
  assert.equal(await progress.innerText(),"0 of 3 papers");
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
  assert.equal(await progress.innerText(),"0 of 3 papers");
  await goal.selectOption("0");
  assert.equal(await queue.getByRole("progressbar").count(),0);
  await page.reload();
  assert.equal(await goal.inputValue(),"0");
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
  assert.equal(await progress.innerText(),"2 of 2 papers");
  assert.match(await goalMessage.innerText(),/Goal met/);
  await fits();
  await page.goto(origin+"/#/papers");
  assert.equal(await pick.innerText(),"LoopServe");
  await history.locator("summary").click();
  assert.match(await history.innerText(),/FlashAttention/);
  assert.match(await history.innerText(),/StrideKV/);
  await preview("history");
  await fits();
  await goal.selectOption("1");
  assert.match(await goalMessage.innerText(),/1 paper beyond/);
  assert.equal(await queue.getByRole("progressbar").getAttribute("aria-valuenow"),"1");
  await goal.selectOption("2");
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
  // Restarting a guide keeps its credit, including when the same paper is finished twice.
  await page.goto(origin+"/#/papers/flash-attention/guide");
  await page.locator(".paper-reset").click();
  await page.waitForSelector("#step-problem:not(.done)");
  await page.goto(origin+"/#/papers");
  assert.equal(await progress.innerText(),"2 of 2 papers");
  await page.goto(origin+"/#/papers/flash-attention/guide");
  for (const id of ["problem","new","equation","backward"]) await page.click("#step-"+id+" .paper-next");
  await page.click("[data-finish]");
  assert.equal(await progress.innerText(),"2 of 2 papers");
  // Sunday is 23 hours long. Monday midnight must still start a fresh week.
  await page.goto(origin+"/#/");
  assert.equal(await progress.innerText(),"2 of 2 papers");
  await page.clock.fastForward(23*60*60*1000);
  assert.equal(await progress.innerText(),"0 of 2 papers");
  await history.locator("summary").click();
  assert.match(await history.locator("li").nth(1).innerText(),/2 papers/);
  await page.evaluate(()=>{ Storage.prototype.setItem = () => {throw Error("disabled");}; });
  await goal.selectOption("4");
  assert.equal(await goal.inputValue(),"2");
  assert.match(await queue.locator("[role=alert]").innerText(),/Couldn’t save/);
  await reminder.click();
  assert.match(await queue.innerText(),/Couldn’t save/);
  assert.equal(await cancel.count(),0);
  // A full browser store still shows the finish for this session.
  await page.goto(origin+"/#/papers/rsi-drift");
  await page.click("[data-chapter-finish] > button");
  assert.equal(await progress.innerText(),"1 of 2 papers");
  assert.match(await queue.locator("[role=alert]").innerText(),/until reload/);

  await page.reload();
  // Existing dated completions count even with an exhausted queue. Alternate
  // IDs for the same source and undated legacy progress must not inflate it.
  await page.evaluate(items => {
    for (const card of items)
      localStorage.setItem("gymhub:papers:v2:ana:"+card.id, JSON.stringify({done:[], finishedAt:Date.now()}));
    localStorage.setItem("gymhub:papers:v2:ana:other-path", JSON.stringify({done:[],finishedAt:Date.now(),
      reading:{arxiv:items[0].arxiv+"v2",title:"Alternate copy"}}));
    localStorage.setItem("gymhub:papers:v2:ana:old", JSON.stringify({done:["recall"]}));
  },cards);
  await page.goto(origin+"/#/papers");
  await page.reload();
  assert.equal(await progress.innerText(),"4 of 2 papers");
  assert.equal(await pick.count(),0);
  assert.equal(await queue.locator(".reading-toggle").count(),0);

  uid = "g_1";
  prefs = {enabled:false};
  await page.reload();
  const emails = queue.locator("[data-reading-email]");
  await emails.getByText("Weekly email reminders · Off").click();
  assert.match(await emails.innerText(),/g_1@example.org/);
  await emails.getByLabel("Reading reminder day").selectOption("4");
  await fits();
  await preview("email");
  assert.deepEqual(writes,[]);
  const next = (await queue.locator(".pq-main a.button").getAttribute("href")).split("/").pop();
  await emails.getByText("Turn on weekly emails").click();
  await emails.getByText("Weekly email reminders · On").waitFor();
  assert.deepEqual(writes,["PUT"]);
  assert.equal(prefs.zone,"America/Los_Angeles");
  assert.equal(prefs.weekday,4);
  assert.equal(prefs.uid,uid);
  assert.deepEqual(prefs.progress,{week:"2026-03-09",completed:0,goal:3,paper:next});
  const patch = () => page.waitForResponse(r=>r.request().method()==="PATCH");
  await Promise.all([patch(),goal.selectOption("1")]);
  assert.equal(prefs.progress.goal,1);
  await page.goto(origin+"/#/papers/rsi-drift");
  await Promise.all([patch(),page.click("[data-chapter-finish] > button")]);
  assert.equal(prefs.progress.completed,1);
  assert.notEqual(prefs.progress.paper,"rsi-drift");
  await fits();
  await page.evaluate(()=>localStorage.removeItem("gymhub:reading-email:v1:g_1"));
  await page.goto(origin+"/#/papers");
  await emails.locator(".reading-toggle").click();
  assert.match(await emails.innerText(),/another browser/);
  await goal.selectOption("4");
  await page.goto(origin+"/#/settings");
  await page.getByText("Turn off weekly emails").click();
  await page.getByText("Weekly email reminders · Off").waitFor();
  assert.deepEqual(writes,["PUT","PATCH","PATCH","DELETE"]);
  await page.close();
}
(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1280,390]) await check(browser,width);
    assert.deepEqual(errors,[]);
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
