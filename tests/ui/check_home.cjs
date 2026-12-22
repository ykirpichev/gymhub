// Run the real browser app against a tiny catalog with both available and offline courses.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

async function check(browser, width) {
  const page = await browser.newPage({viewport: {width, height: 900}, colorScheme: width === 390 ? "dark" : "light"});
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const gyms = [
    {id: "gpu", title: "GPU", gradable: false, problem_list: [{slug: "vector", title: "Add vectors", kind: "code", minutes: 8}]},
    {id: "algo", title: "Algorithms", tags: ["graphs"], gradable: true, problem_list: [
      {slug: "intro", title: "Welcome", kind: "lesson"},
      {slug: "walk", title: "Walk <graph>", kind: "code", minutes: 20},
      {slug: "edges", title: "Count edges", kind: "code", minutes: 8},
    ]},
    {id: "other", title: "Other", gradable: true, problem_list: [{slug: "prime", title: "Primes", kind: "code", minutes: 9}]},
  ];
  const origin = "http://gymhub.test";
  let uid = "alice", can_generate_plans = false, reviews;
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.fulfill({body: ""});
    const key = url.pathname;
    if (key === "/api/home" && !url.searchParams.has("view")) errors.push("Home requested full history");
    if (key === "/" || key.startsWith("/static/")) return route.fulfill({path: path.join(process.argv[2], key === "/" ? "index.html" : path.basename(key))});
    if (route.request().method() !== "GET" || key.startsWith("/api/env/")) errors.push(key);
    const fixtures = {
      "/api/me": {user: {name: "Maya", uid}, can_run: true, can_generate_plans, env_tasks: false, auth: "local"},
      "/api/home": {gyms, reviews, runners: []}, "/api/runners": {runners: []}, "/api/my/drafts": {drafts: []},
    };
    return route.fulfill({json: fixtures[key] || {}});
  });
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const courses = page.locator(".home-courses .home-resume");
  const pick = courses.first();
  const goal = page.locator("#week-goal");
  const input = page.getByLabel("What do you want to learn?");
  const find = async text => { await input.fill(text); await input.press("Enter"); };
  const choices = page.locator(".goal-list > a");
  const shot = async name => {
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path: process.env.GYMHUB_UI_SCREENSHOTS+"/home-"+name+width+".png",fullPage:true});
  };
  await page.goto(origin);
  await input.waitFor();
  assert.equal(await page.locator(".home-courses").count(), 0);
  assert.equal(await page.locator('.compute-links a[href="#/compute"]').count(), 1);
  assert.equal(await page.locator(".learning-preview").count(), 0);
  assert(!await goal.isVisible());
  assert(await page.locator("#week-count").isVisible());
  // The front door leads with papers; Arena and the agent story are no longer linked from Home.
  assert(!await choices.count());
  await shot("start");
  assert.equal(await page.locator(".agent-story, .story-jump, .goal-links a[href='#/arena']").count(), 0);
  assert.equal(await page.locator(".main-nav a[href='#/arena']").count(), 0);
  assert.equal(await page.locator(".main-nav a[href='#/papers']").innerText(), "Papers");
  const paper = page.locator(".paper-feature");
  assert.equal(await paper.locator("h2").innerText(), "FlashAttention · 15-minute reading path");
  assert.equal(await paper.locator("a.button").getAttribute("href"), "#/papers/flash-attention/quick");
  await find("FlashAttention paper");
  assert.equal(await choices.first().getAttribute("href"), "#/papers/flash-attention/quick");
  const quick = page.locator('.goal-list a[href="#/papers/flash-attention/quick"]');
  await page.locator("#session-length").selectOption("20");
  assert.equal(await quick.count(), 1, "The quick reader fits a 20-minute session");
  assert.match(await quick.locator("small").innerText(), /15 min$/);
  await page.locator("#session-length").selectOption("10");
  assert.equal(await quick.count(), 0);
  await find("Solve hard problems with AI agents");
  assert.equal(await page.locator('a[href*="tasks/boxoffice"]').count(), 0);
  assert.doesNotMatch(await page.locator(".goal-results").innerText(), /simulat/i);
  await find("I want to practice graphs");
  assert.equal(await choices.first().getAttribute("href"), "#/gym/algo/walk");
  assert.equal(await page.locator(".goal-list graph").count(), 0);
  await shot("matches");
  await page.locator("#session-length").selectOption("10");
  assert.equal(await choices.count(), 1);
  assert.equal(await choices.first().getAttribute("href"), "#/gym/algo/edges");
  await find("I want to add vectors");
  assert.match(await choices.first().innerText(), /Grading unavailable/);
  await find("I want to understand NumPy broadcasting");
  assert.equal(await choices.first().getAttribute("href"), "#/plans/numpy");
  assert.match(await choices.first().innerText(), /Guided lesson · 6 steps · 15 min/);
  assert.equal(await choices.nth(1).getAttribute("href"), "#/plans/practice/broadcast");
  assert.equal(await choices.count(), 2);
  await find("NumPy broadcasting step 3");
  assert.equal(await choices.first().getAttribute("href"), "#/plans/numpy/loss");
  await find("Build a neural classifier");
  assert.equal(await choices.first().getAttribute("href"), "#/plans/numpy/network");
  await find("I want to practice code review");
  assert.equal(await page.locator('a[href="#/tasks/drill/stream"]').count(), 0);
  await find("GPU programming");
  assert.equal(await choices.first().getAttribute("href"), "#/tasks/drill/gpu-layout");
  await find("unknown_keyword");
  await page.locator(".goal-list").getByText(/No matches/).waitFor();
  await input.fill("I want to count edges");
  assert(!await page.locator(".goal-results").isVisible());
  await page.locator(".goal-plan").click();
  assert.equal(await page.locator("#plan-form [name=topics]").inputValue(), "count edges");
  await page.locator("#plan-preview").getByText("Count edges", {exact:true}).first().waitFor();
  can_generate_plans = true;
  await page.locator('[data-nav="home"]').click();
  await page.locator(".learning-preview").getByRole("button", {name: /Personal study plans/}).click();
  assert.match(await page.locator(".preview-window article:visible").innerText(), /15 minutes/);
  assert.equal(await page.locator(".learning-preview header a").getAttribute("href"), "#/plans/numpy");
  const sentence = "Help me get better at graph algorithms";
  await input.fill(sentence);
  await page.locator(".goal-plan").click();
  assert.equal(await page.locator("#agent-goal").inputValue(), sentence);
  assert(!page.url().includes("graph"));
  await page.getByRole("link", {name:"My plans"}).click();
  await page.getByRole("link", {name:"Generate with AI"}).click();
  await page.locator("#plan-generate").waitFor();
  can_generate_plans = false;
  await page.locator('[data-nav="home"]').click();
  await page.locator(".home-activity summary").click();
  await goal.selectOption("3");
  await fits();
  const now = new Date().toISOString();
  gyms[1].progress = {exercises: {intro: {langs: {lesson: {first_solved: new Date(Date.now() - 8 * 86400000).toISOString()}}}, walk: {langs: {python: {last_run: now}}}}};
  await page.reload();
  assert.match(await pick.innerText(), /Resume/);
  assert.equal(await page.locator(".compute-preview, .learning-preview").count(), 0);
  assert.equal(await pick.getAttribute("href"), "#/gym/algo/walk");
  assert.equal(await page.locator(".home-resume graph").count(), 0);
  assert.equal(await goal.inputValue(), "3");
  await page.locator(".home-activity summary").click();
  assert.match(await page.locator("#week-count").innerText(), /1 of 3 days active/);
  assert.equal(await page.locator(".week-marks [aria-current=date] .done").count(), 1);
  await shot("return");
  await fits();
  const later = new Date(Date.now() + 1000).toISOString();
  gyms[1].progress.exercises.walk.langs.python.first_solved = now;
  gyms[0].problem_list[0].kind = "choice";
  gyms[0].progress = {exercises: {vector: {langs: {choice: {last_attempt: later, attempts: 1}}}}};
  await page.reload();
  assert.equal(await pick.getAttribute("href"), "#/gym/gpu/vector");
  assert.match(await pick.innerText(), /Resume/);
  assert.equal(await courses.count(), 2);
  assert.equal(await courses.nth(1).getAttribute("href"), "#/gym/algo/edges");
  assert.match(await courses.nth(1).innerText(), /2 of 3 complete/);
  await fits();
  gyms[0].progress.exercises.vector.langs.choice.first_solved = later;
  await page.reload();
  assert.equal(await pick.getAttribute("href"), "#/gym/algo/edges");
  assert.equal(await courses.count(), 1);
  delete gyms[0].progress;
  const plans = "gymhub:plans:v1:alice";
  const save = async records => page.evaluate(([key, records]) => localStorage.setItem(key, JSON.stringify(records)), [plans, records]);
  const first = {id:"first", done:[], doc:{title:"Graph algorithms",days:[{title:"Basics", steps:["algo/intro","algo/walk"]}]}};
  const second = {id:"second", done:[0], doc:{title:"Working with AI agents",days:[
    {title:"Identifying a task",steps:["other/prime"]},
    {title:"Review",goal:"Decide what evidence you need before accepting an agent’s recommendation.",steps:[
      {title:"Check an agent’s work",minutes:8,lesson:"Read the original request.",question:"What changed?",answer:"The scope."}, "algo/edges"]},
  ]}};
  const tensorPlan = {id:"tensor",done:[],doc:{title:"Interview",days:[{title:"Arrays",steps:["pytorch-numpy/broadcast_bug"]}]}};
  gyms.push({id:"pytorch-numpy",title:"Arrays",problem_list:[{slug:"broadcast_bug",title:"Fix a broadcast",kind:"code",minutes:10}]});
  await save([tensorPlan]);
  await page.evaluate(() => {
    const item = {id:"example",topic:"broadcast"};
    studySkills.track(item,false);
    studySkills.track(item,true);
  });
  await page.reload();
  const followup = page.locator(".plan-check-in a");
  assert.equal(await followup.getAttribute("href"),"#/plans/practice/broadcast");
  await fits();
  await page.evaluate(() => studySkills.track({id:"fresh",topic:"broadcast"},true));
  await page.reload();
  await page.locator(".plan-focus").waitFor();
  assert.equal(await followup.count(),0);
  gyms.pop();
  const extras = ["PyTorch and NumPy", "ML fundamentals", "Distributed GPU programming", "Python"];
  extras.forEach((title, i) => gyms.push({
    id: "course-" + i, title,
    problem_list: [{slug:"intro", title:"Introduction", kind:"lesson"}, {slug:"task", title:"Practice", kind:"code"}],
    progress: {exercises: {intro: {langs: {lesson: {last_attempt: new Date(Date.now() - (i+1)*86400000).toISOString()}}}}},
  }));
  await save([second,first]);
  reviews = {due_count: 2, due: gyms[1].problem_list.slice(1).map(({slug, title}) => ({
    gym: "algo", gym_title: "Algorithms", slug, title, stage: 0, of: 3, solved_at: Date.now() / 1000 - 172800,
  }))};
  await page.reload();
  const action = page.locator(".plan-focus .button");
  assert.equal(await action.getAttribute("href"), "#/plans/p/second/step/1");
  assert(!await input.isVisible());
  assert.equal(await page.locator("#view h1").innerText(), "Check an agent’s work");
  assert.match(await page.locator(".plan-focus").innerText(), /1 of 3 steps complete/);
  const studyTools = page.getByRole("navigation", {name:"Study tools"}).locator("a");
  const shortcuts = await studyTools.evaluateAll(links => links.map(a => a.hash));
  assert.equal(shortcuts.length, 5);
  assert(shortcuts.includes("#/plans/retention"));
  const lesson = await page.locator(".plan-focus").boundingBox();
  const tools = await page.locator(".plan-tools").boundingBox();
  const [left, right] = await page.locator(".review-card").evaluateAll(cards => cards.map(c => c.getBoundingClientRect().toJSON()));
  if (width >= 1200) {
    const daily = await page.locator("[data-today]").boundingBox();
    assert(daily.y + daily.height <= lesson.y && daily.width > lesson.width);
    assert(tools.x > lesson.x + lesson.width && tools.y === lesson.y);
    assert(left.y === right.y && right.right === tools.x + tools.width);
    assert.equal(lesson.x, (await page.locator(".app-header .brand").boundingBox()).x);
  } else {
    assert(right.y >= left.bottom && tools.y >= right.bottom);
  }
  reviews = undefined;
  await fits();
  await shot("plan");
  assert.equal(await page.locator(".home-courses .home-resume:visible").count(), 4);
  await page.locator(".home-courses summary").click();
  assert(await courses.last().isVisible());
  assert.equal(await courses.last().getAttribute("href"), "#/gym/course-3/intro");
  await fits();
  gyms.splice(-extras.length);
  await page.locator(".other-goal summary").click();
  await find("count edges");
  assert.equal(await choices.first().getAttribute("href"), "#/gym/algo/edges");
  await page.locator('[data-nav="plans"]').click();
  const row = page.locator(".plan-row").first();
  const next = row.locator(".plan-next .button");
  assert.equal(await next.getAttribute("href"), "#/plans/p/second/step/1");
  assert.match(await next.innerText(), /Continue/);
  assert.match(await row.innerText(), /Check an agent’s work/);
  assert.equal(await row.locator("progress").getAttribute("value"), "1");
  assert.deepEqual(await studyTools.evaluateAll(links => links.map(a => a.hash)), shortcuts);
  await row.locator("summary").press("Enter");
  await row.locator("[data-delete]").click({trial:true});
  await fits();
  await row.locator("summary").press("Escape");
  assert(!await row.locator("[data-delete]").isVisible());
  assert.equal(await page.locator(".plan-library .primary").count(), 1);
  await fits();
  await shot("library");
  await page.locator('a[href="#/plans/p/first"]').click();
  await page.locator(".prep-head").waitFor();
  await page.locator('[data-nav="home"]').click();
  assert.equal(await action.getAttribute("href"), "#/plans/p/first/step/0");
  await page.evaluate(key => localStorage.setItem(key + ":focus", JSON.stringify({id:"#/plans/p/first",index:1})), plans);
  await page.locator('[data-nav="plans"]').click();
  assert.equal(await next.getAttribute("href"), "#/plans/p/first/step/1");
  assert.match(await next.innerText(), /Resume/);
  assert.equal(await row.locator("graph").count(), 0);
  await page.locator('[data-nav="home"]').click();
  await action.waitFor();
  first.done = [0,1];
  gyms[0].progress = {exercises: {vector: {langs: {choice: {last_attempt: later, attempts: 1}}}}};
  await save([second,first]);
  await page.reload();
  assert.equal(await action.getAttribute("href"), "#/plans/p/second/step/1");
  assert.equal(await courses.count(), 2);
  assert.equal(await pick.getAttribute("href"), "#/gym/gpu/vector");
  await fits();
  delete gyms[0].progress;
  second.done = [0,1,2];
  await save([second]);
  await page.reload();
  assert.match(await action.innerText(), /Review plan/);
  await shot("complete");
  await page.locator('[data-nav="plans"]').click();
  assert.match(await next.innerText(), /Review plan/);
  assert.equal(await next.getAttribute("href"), "#/plans/p/second");
  await page.locator('[data-nav="home"]').click();
  await action.waitFor();
  await save([{id:"missing",done:[],doc:{title:"Private",days:[{title:"Old",steps:["removed/step"]}]}}]);
  await page.reload();
  assert.equal(await action.getAttribute("href"), "#/plans/p/missing");
  await page.locator('[data-nav="plans"]').click();
  assert.match(await next.innerText(), /View plan/);
  assert.equal(await next.getAttribute("href"), "#/plans/p/missing");
  await page.locator('[data-nav="home"]').click();
  await action.waitFor();
  await page.evaluate(key => localStorage.setItem(key,"bad JSON"),plans);
  await page.reload();
  await input.waitFor();
  await save([second]);
  uid = "bob";
  await page.reload();
  await input.waitFor();
  assert(!await action.count());
  assert.equal(await goal.inputValue(), "");
  await page.locator('[data-nav="gyms"]').click();
  await page.locator("#gym-progress").selectOption("started");
  assert.equal(await page.locator(".catalog-grid .gym-row").count(), 1);
  await page.locator("#gym-search").fill("Walk");
  assert.equal(await page.locator(".step-results a").getAttribute("href"), "#/gym/algo/walk");
  assert.equal(await page.locator(".step-results graph").count(), 0);
  await page.locator("#gym-search").fill("unknown_keyword");
  await page.getByText(/No matches/).waitFor();
  await page.locator("#clear-search").click();
  assert.equal(await page.locator(".catalog-grid .gym-row").count(), 3);
  await page.locator("#learn-topic").selectOption("graphs");
  assert.equal(await page.locator(".catalog-grid .gym-row").count(), 1);
  await fits();
  await page.locator("#clear-search").click();
  await page.locator("#gym-search").fill("retry storm");
  await page.locator('.task-card[href="/static/try.html"]').click();
  await page.locator("#budget[aria-valuetext]").waitFor();
  await page.locator("#budget").press("Home");
  await page.locator("#budget").press("ArrowRight");
  assert.equal(await page.locator("#budget").inputValue(), "5");
  assert.equal(await page.locator("#tail").innerText(), "116 ms");
  await page.locator("#reset-policy").click();
  assert.equal(await page.locator("#budget").inputValue(), "30");
  // Every page starts at the logo and is as wide as Home (--page-width).
  if (width > 1000) {
    const place = () => page.evaluate(() => {
      const boxes = [...document.querySelectorAll("#view > *")].map(element => element.getBoundingClientRect()).filter(box => box.width);
      return [document.querySelector(".brand").getBoundingClientRect().left, Math.min(...boxes.map(box => box.left)), Math.max(...boxes.map(box => box.right))].map(Math.round);
    });
    const left = Math.max(24, (width - 1480) / 2);
    for (const [hash, ready] of [["", ".goal-home"], ["gyms", ".catalog"], ["papers", ".papers"], ["plans", ".plan-library"], ["plans/new", "#plan-build"], ["profile", ".member-page"]]) {
      await page.goto(origin + "/#/" + hash);
      await page.locator("#view " + ready).first().waitFor();
      assert.deepEqual(await place(), [left, left, width - left], `#/${hash} does not line up with Home`);
    }
  }
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [2048, 1260, 390, 320]) await check(browser, width); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
