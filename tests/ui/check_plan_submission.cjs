// A member submits code from a plan step, and the plan follows what they solve in the course.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width, height:900}});
  page.setDefaultTimeout(9000);
  const errors = [], posts = [];
  page.on("pageerror", error => errors.push(error.message));
  let passes = false, solved = [], cpp = false;
  await page.route("**/api/me", async route => {
    const response = await route.fetch();
    await route.fulfill({response, json:{...await response.json(), can_run:true, cloud:{python:true, gpu:true}}});
  });
  await page.route("**/api/home*", async route => {
    const response = await route.fetch(), data = await response.json();
    data.runners = [];
    for (const key of solved) {
      const [id, slug] = key.split("/"), gym = data.gyms.find(g => g.id === id);
      gym.progress = {...gym.progress, exercises:{...gym.progress?.exercises, [slug]:{langs:{python:{first_solved:"2026-12-22T00:00:00"}}}}};
    }
    await route.fulfill({response, json:data});
  });
  await page.route("**/api/gyms/ml-coding/problems/standardize_features", async route => {
    const response = await route.fetch(), data = await response.json();
    if (cpp) Object.assign(data.problem, {langs:["cpp"], starters:{cpp:"int main() {}"}, starter:"int main() {}"});
    await route.fulfill({response, json:data});
  });
  await page.route("**/api/jobs", route => {
    if (route.request().method() !== "POST") return route.continue();
    posts.push(route.request().postDataJSON());
    return route.fulfill({json:{id:"j1"}});
  });
  await page.route("**/api/jobs/j1/events", route => route.fulfill({contentType:"text/event-stream",
    body:"data: " + JSON.stringify({status:"done", ok:passes, output:passes ? "pass  7/7" : "fail <b>1/7</b>"}) + "\n\n"}));

  const openPlan = async (...steps) => {
    await page.goto(base + "/#/plans/open/Plan-" + steps.length + "/" + steps.join("/"));
    await page.locator("#plan-preview button").click();
    await page.locator(".prep-detail").waitFor();
    return page.url().replace(/\/day.*/, "");
  };
  const count = async text => {
    await page.goto(base + "/#/plans");
    await page.goto(base + "/#/");
    await page.locator(".plan-focus").getByText(text).waitFor();
  };

  const plan = await openPlan("ml-coding.standardize_features", "ml-coding.knn_classify", "ml-coding.standardize_features");
  await page.goto(plan + "/step/0");
  const editor = page.locator("#scratch textarea"), submit = page.locator("#plan-submit"), done = page.locator("#plan-done");
  await editor.fill("def solve(train, test):\n    return 1");
  await submit.click();
  await page.locator(".plan-result.incorrect").getByText("fail <b>1/7</b>").waitFor();
  assert.equal(await done.innerText(), "Mark complete");
  assert.deepEqual(posts, [{gym:"ml-coding", slug:"standardize_features", lang:"python", action:"test",
    code:"def solve(train, test):\n    return 1"}]);
  passes = true;
  await submit.click();
  await page.locator(".plan-result.correct").waitFor();
  assert.equal(await done.innerText(), "Undo completion");
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await count("1 of 3 steps complete");
  assert.equal(await page.locator("#runner-pill").textContent(), "Cloud grading");

  // Solving the next exercise in its course completes its step. The later review of the first one stays to do.
  solved = ["ml-coding/standardize_features", "ml-coding/knn_classify"];
  await count("2 of 3 steps complete");
  await page.goto(plan + "/step/1");
  await done.click(); // Undo wins over the course.
  await count("1 of 3 steps complete");

  // What was solved before the plan was made is there to practice again.
  await openPlan("ml-coding.knn_classify", "ml-coding.standardize_features");
  await count("0 of 2 steps complete");

  // The scratchpad runs Python only, so another language opens the course editor.
  cpp = true;
  await page.goto(plan + "/step/0");
  await page.reload();
  const editorLink = page.locator(".study-scratch a.button");
  await editorLink.waitFor();
  assert.match(await editorLink.getAttribute("href"), /ml-coding\/standardize_features$/);
  assert.equal(await page.locator("#scratch, #plan-submit").count(), 0);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { await Promise.all([1280, 390].map(width => check(browser, process.argv[2], width))); }
  finally { await browser.close(); }
})();
