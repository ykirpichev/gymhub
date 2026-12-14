// Replay a month of recall in a single browser. All exercise grades are fixtures.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width,height:850}, timezoneId:"America/Los_Angeles",
    colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", r => { if (r.method() !== "GET") errors.push(r.method() + " " + r.url()); });
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const shot = async name => {
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/ml-"+name+width+".png", fullPage:true});
  };
  const review = page.locator(".ml-recall");
  const start = review.locator(".primary");
  const quiz = page.locator(".ml-quiz");
  const result = quiz.locator("[role=status]");
  const profile = review.locator("details").first();
  let uid = "ml-review-test";
  let solved = ["pytorch-numpy/broadcast_shape_answer"];
  await page.route("**/api/me", async route => {
    const response = await route.fetch();
    const data = await response.json();
    data.user.uid = uid;
    await route.fulfill({response, json:data});
  });
  await page.route("**/api/home*", async route => {
    const response = await route.fetch();
    const data = await response.json();
    data.reviews = {due:[]};
    for (const gym of data.gyms) {
      gym.progress = {exercises:{}};
      for (const key of solved) {
        const [id,slug] = key.split("/");
        if (gym.id === id) gym.progress.exercises[slug] = {langs:{python:{first_solved:"2027-03-13T23:55:00"}}};
      }
    }
    if (solved.includes("pytorch-numpy/segment_sum")) {
      data.reviews.due.push({gym:"pytorch-numpy", slug:"segment_sum"}, {gym:"algo", slug:"other"});
    }
    await route.fulfill({response, json:data});
  });
  const day = async n => {
    await page.clock.setFixedTime(new Date(Date.UTC(2027,2,13+n,19)));
    await page.goto(base + "/#/ml100");
    await page.reload();
    await review.waitFor();
  };
  const answer = async index => {
    await quiz.locator("label").nth(index).click();
    await quiz.locator("form button").click();
    await result.locator("h2").waitFor();
  };
  await day(0);
  assert.equal(await start.count(),0);
  assert.match(await review.innerText(), /Tomorrow/);
  await day(1); // US daylight saving change
  await start.click();
  await quiz.getByText("Review later").click();
  await start.click();
  await answer(0);
  assert.match(await result.innerText(),/Retry tomorrow/);
  assert.equal(await result.getByText(/Practice ·/).getAttribute("href"),"#/ml100/pytorch-numpy/broadcast_shape_answer");
  await fits();
  await shot("feedback");
  await page.reload();
  await review.waitFor();
  assert.equal(await start.count(),0);
  await day(2);
  await start.click();
  await answer(1);
  assert.match(await result.innerText(), /Correct/);
  await day(4);
  assert.equal(await start.count(),0);
  await day(5);
  await start.click();
  await answer(0);
  await day(12);
  await start.click();
  await answer(2);
  await day(25);
  assert.equal(await start.count(),0);
  await day(33); // A missed visit leaves the check due.
  await start.click();
  await answer(0);
  assert.match(await result.innerText(), /Review cycle complete/);
  await day(50);
  await profile.locator("summary").click();
  assert.match(await profile.locator(".ml-skill").first().innerText(), /4\/4 recalled/);
  assert.equal(await page.locator(".ml-meter .done").count(),1);
  uid = "another-learner";
  solved.push("pytorch-numpy/segment_sum","ml-fundamentals/ml_workflow_order","ml-fundamentals/ols_objective");
  await page.evaluate(() => {
    localStorage.setItem("gymhub:mistakes:v1:another-learner",JSON.stringify([{kind:"Answer",id:"a",
      route:"#/gym/ml-fundamentals/ols_objective",stage:0,count:1,due:1}]));
  });
  await day(51);
  assert.match(await review.locator("h2").innerText(), /Classical models/);
  assert.match(await start.innerText(), /2 min/);
  await profile.locator("summary").click();
  assert.equal(await profile.locator(".ml-skill").count(),10);
  assert.match(await profile.locator(".ml-skill").first().innerText(), /0\/4 recalled/);
  assert.equal(await review.locator(".ml-retry").count(),2);
  assert.equal(await review.locator(".ml-retry").last().getAttribute("href"),"#/review/pytorch-numpy/segment_sum");
  await fits();
  await shot("profile");
  await start.click();
  await answer(2);
  await result.getByRole("button", {name:"Next check →"}).click();
  await answer(1);
  await day(51);
  assert.equal(await start.count(),0);
  assert.match(await review.innerText(),/two checks are done/);
  await day(52);
  assert.match(await start.innerText(),/1 min/);
  await start.click();
  await page.evaluate(() => { Storage.prototype.setItem = () => { throw new Error("blocked"); }; });
  await answer(1);
  assert.match(await result.innerText(), /couldn’t be saved/);
  await page.reload();
  await quiz.waitFor();
  assert.deepEqual(errors,[]);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1200,390]) await check(browser, process.argv[2], width);
  } finally { await browser.close(); }
})();
