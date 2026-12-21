// Imported paper paths (papers.js library + admin panel): published cards on the list, a path with quoted
// claims, no graded build, a hint on a wrong number; admins paste a digest and draft only the new papers.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

const PATH = {
  id: "lento", title: "Lento 1.0", full: "Lento 1.0: Real-time robot agents", arxiv: "2612.18627", pdf: "https://arxiv.org/pdf/2612.18627",
  authors: "A. One, B. Two et al. · 2026", topic: "robotics", blurb: "A small interface for real-time robot agents.",
  claimsNote: "(as stated in the paper; quotes checked against the PDF, results not re-run by GymHub)",
  drafted: {model: "claude-sonnet-5-5"},
  steps: [
    {id: "problem", title: "The problem", minutes: 5, read: [["Section 1", 1]], aid: "Agents are slow.",
     claims: [["Lento runs at 10 Hz.", 2, "Lento runs the control loop at 10 Hz"]],
     check: {kind: "choice", prompt: "Why?", why: "Fewer tokens per action.", choices: [["Wrong one", false], ["Fewer tokens per action", true], ["Also wrong", false]]}},
    {id: "method", title: "Method", minutes: 8, read: [["Figure 2", 3]], aid: "Minimal-complete.", claims: [],
     prediction: {prompt: "Which loop is faster?", options: ["A", "B"], correct: 1, why: "B has fewer tokens."},
     check: {kind: "number", prompt: "Actions per second at 10 Hz?", answer: 10, tolerance: 0, why: "One per tick.", hint: "One action per control tick."}},
    {id: "recall", title: "Recall", minutes: 4, recall: true, aid: "No notes.",
     check: {kind: "number", prompt: "At 20 Hz for 3 s?", answer: 60, tolerance: 0, why: "20 × 3."}},
  ],
};

async function check(browser, width, admin) {
  const page = await browser.newPage({viewport: {width, height: 900}});
  page.setDefaultTimeout(6000);
  const errors = [], posts = [];
  page.on("pageerror", error => errors.push(error.message));
  const origin = "http://gymhub.test";
  const more = Array.from({length:9}, (_,i) => ({
    id: "vision-" + i, title: "Vision " + (i+1), arxiv: "2612.1000" + i, topic: "vision",
    blurb: "A visual benchmark.", steps: 3, minutes: 15 - i
  }));
  await page.addInitScript(() => {
    localStorage.setItem("gymhub:papers:v2:maya:vision-0", JSON.stringify({done:["problem"]}));
    localStorage.setItem("gymhub:papers:v2:maya:vision-1", JSON.stringify({done:["problem","method","recall"]}));
  });
  await page.route("**/*", async route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.fulfill({body: ""});
    const key = url.pathname;
    if (key === "/" || key.startsWith("/static/")) return route.fulfill({path: path.join(process.argv[2], key === "/" ? "index.html" : path.basename(key))});
    if (route.request().method() !== "GET") {
      const body = route.request().postDataJSON();
      posts.push([key, body]);
      if (key === "/api/admin/papers/links") return route.fulfill({json: {papers: [{arxiv: "2612.18627", id: "lento"}, {arxiv: "2612.16318", id: null}]}});
      if (key === "/api/papers/read") return route.fulfill({json: {id: "lento", status: "fresh", new: true}});
      if (key === "/api/admin/papers/draft") return route.fulfill({json: {id: "lingsante", title: "LingSante", status: "draft", report: {claims_kept: 4}}});
      return route.fulfill({json: {}});
    }
    const fixtures = {
      "/api/me": {user: {name: "Maya", uid: "maya", is_admin: admin}, can_run: true, env_tasks: false, auth: "local"},
      "/api/home": {gyms: [], runners: []}, "/api/runners": {runners: []},
      "/api/guest/papers": {papers: [{id: "lento", title: "Lento 1.0", arxiv: "2612.18627", topic: "robotics", tags: ["harnesses"], blurb: PATH.blurb, steps: 3, minutes: 17}, ...more]},
      "/api/guest/papers/lento": PATH,
      "/api/guest/papers/first": {...PATH, id: "first", prediction_first: true},
      "/api/admin/papers": {papers: [{id: "lento", title: "Lento 1.0", arxiv: "2612.18627", status: "published", report: {claims_kept: 1, claims_dropped: [{step: "problem", text: "x", page: 2, why: "quote not found on page 2"}], usd: 0.2}}],
        model: {id: "claude", label: "Claude Sonnet 5.5"}, daily_limit: 40, drafted_today: 1},
    };
    if (!(key in fixtures)) return route.fulfill({status: 404, json: {detail: "missing"}});
    return route.fulfill({json: fixtures[key]});
  });
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "overflows at " + width);
  await page.goto(origin + "/#/papers");
  await page.locator(".paper-card").filter({hasText: "Lento 1.0"}).waitFor();
  assert.match(await page.locator(".paper-card").filter({hasText: "Lento 1.0"}).innerText(), /Robotics/);
  const search = page.getByRole("searchbox", {name: "Search papers"});
  const rows = page.locator("[data-cards] a");
  const pager = page.getByRole("navigation", {name:"Paper pages"});
  const topic = page.getByLabel("Filter by topic");
  const progress = page.getByLabel("Filter by progress");
  const sort = page.getByLabel("Sort papers");
  const summaries = page.getByLabel("Show summaries");
  assert.equal(await rows.count(), 8);
  assert.equal(await rows.first().locator(".paper-blurb").isVisible(), false);
  await fits();
  await pager.getByText("Next").click();
  assert.equal(await rows.count(), 3);
  assert(await pager.getByText("Next").isDisabled());
  await summaries.check();
  assert(await rows.first().locator(".paper-blurb").isVisible());
  await fits();
  await topic.selectOption("vision");
  assert.equal(await rows.count(), 8);
  await sort.selectOption("time");
  assert.match(await rows.first().innerText(), /Vision 9/);
  await progress.selectOption("started");
  assert.equal(await rows.count(), 1);
  assert.match(await rows.innerText(), /1 of 3 steps done/);
  await progress.selectOption("done");
  assert.match(await rows.innerText(), /Completed/);
  await search.fill("unknown");
  assert.equal(await rows.count(), 0);
  assert(!await pager.isVisible());
  await page.getByText("Clear filters", {exact:true}).click();
  assert.equal(await search.inputValue(), "");
  assert.equal(await topic.inputValue(), "");
  assert.equal(await progress.inputValue(), "");
  await sort.selectOption("title");
  assert.match(await rows.first().innerText(), /FlashAttention/);
  await search.fill("2205.14135");
  assert.equal(await rows.count(), 1);
  await search.fill("");
  // The shortest-first list places Lento on the last page. Back should restore it.
  await sort.selectOption("time");
  await pager.getByText("Next").click();
  await rows.filter({hasText:"Lento 1.0"}).click();
  await page.locator(".paper-path").waitFor();
  await page.goBack();
  await pager.getByText("Page 2 of 2").waitFor();
  assert.equal(await sort.inputValue(), "time");
  assert(await summaries.isChecked());
  await pager.getByText("Previous").click();
  await fits();
  await search.fill("harnesses");
  await page.getByLabel("Filter by topic").selectOption("harnesses");
  assert.equal(await page.locator("[data-cards] a").count(), 1);
  await search.fill("unknown");
  assert.equal(await page.locator("[data-cards] a").count(), 0);
  await search.fill("2612.18");
  await page.getByLabel("Filter by topic").selectOption("robotics");
  assert.equal(await page.locator("[data-cards] a").count(), 1);
  if (admin) {
    await page.locator(".paper-admin").waitFor();
    assert.match(await page.locator(".paper-admin-list").innerText(), /1 claims kept, 1 dropped/);
    await page.locator(".paper-admin textarea").first().fill("* [LingSante](https://huggingface.co/papers/2612.16318?utm_source=digest)\n* https://huggingface.co/papers/2612.18627");
    await page.locator(".paper-admin [data-go]").click();
    await page.locator(".paper-admin-progress").filter({hasText: "drafted LingSante"}).waitFor();
    assert.match(await page.locator(".paper-admin-progress").innerText(), /2612\.18627: already imported/);
    assert.deepEqual(posts.filter(([key]) => key === "/api/admin/papers/draft").map(([, body]) => body), [{arxiv: "2612.16318"}]);
    await fits();
  } else {
    assert.equal(await page.locator(".paper-admin").count(), 0);
    // A member opens any paper by link: the board finds or drafts its path, then the reader opens it.
    await page.getByRole("button", {name: "Open by link"}).click();
    await page.locator("[data-any] input").fill("https://huggingface.co/papers/2612.18627");
    await page.locator("[data-any] button").click();
    await page.locator(".paper-path h1").filter({hasText: "Lento 1.0"}).waitFor();
    assert.deepEqual(posts.filter(([key]) => key === "/api/papers/read").map(([, body]) => body), [{arxiv: "https://huggingface.co/papers/2612.18627"}]);
    await page.goto(origin + "/#/papers");
  }
  await page.locator(".paper-card").filter({hasText: "Lento 1.0"}).click();
  await page.locator(".paper-path h1").filter({hasText: "Lento 1.0"}).waitFor();
  assert.equal(await page.locator(".paper-step").count(), 3);
  assert.match(await page.locator(".paper-drafted").innerText(), /quoted word for word/);
  const links = await page.locator(".paper-step[open] a[href*='#page=']").evaluateAll(as => as.map(a => a.href));
  assert.deepEqual(links, ["https://arxiv.org/pdf/2612.18627#page=1", "https://arxiv.org/pdf/2612.18627#page=2"]);
  assert.match(await page.locator(".paper-step[open] .paper-claims").innerText(), /quotes checked against the PDF[\s\S]*Lento runs the control loop at 10 Hz/);
  await page.locator("#step-problem input[value='1']").check();
  await page.locator("#step-problem button.primary").click();
  await page.locator("#step-problem .paper-next").click();
  assert.equal(await page.locator("#step-method .paper-evidence").isVisible(), false);
  await page.locator(admin ? "[data-pick='0']" : "[data-pick='-1']").click();
  assert.match(await page.locator(".paper-predict [role=status]").innerText(), /B has fewer tokens/);
  assert.equal(await page.locator("#step-method.done").count(), 0);
  await page.reload();
  await page.locator("#step-method .paper-number").fill("5");
  await page.locator("#step-method button.primary").click();
  assert.match(await page.locator("#step-method .paper-feedback").innerText(), /Not yet\. One action per control tick\./);
  // No graded build for this paper: the last panel points at more papers instead.
  assert.equal(await page.locator("#prove a").getAttribute("href"), "#/papers");
  await fits();
  await page.goto(origin + "/#/papers/first/method");
  await page.locator(".paper-predict [data-pick]").first().waitFor();
  assert.equal(await page.locator(".paper-step, .paper-path a[href*=arxiv]").count(), 0);
  assert.doesNotMatch(await page.locator(".paper-path").innerText(), /B has fewer tokens|Lento runs|Figure 2/);
  await fits();
  await page.locator(admin ? "[data-pick='1']" : "[data-pick='-1']").click();
  await page.locator("#step-method[open] .paper-evidence").waitFor();
  assert.equal(await page.locator(".paper-head a[href*=arxiv]").count(), 1);
  assert.equal(await page.locator("#step-problem a[href*='#page=']").count(), 2);
  assert.match(await page.locator("#step-method .paper-predict").innerText(), /B has fewer tokens/);
  await page.reload();
  await page.locator("#step-method[open] .paper-evidence").waitFor();
  assert.equal(await page.locator("[data-pick]").count(), 0);
  await fits();
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    await check(browser, 1280, true);
    await check(browser, 390, true);
    await check(browser, 1280, false);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
