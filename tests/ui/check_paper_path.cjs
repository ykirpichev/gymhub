// The FlashAttention paper path (papers.js): steps with page links, local checks, the merge lab,
// a folded recall step, saved progress and the graded "prove it" links, on desktop and phone.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

async function check(browser, width) {
  const page = await browser.newPage({viewport: {width, height: 900}});
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const origin = "http://gymhub.test";
  let published = false;
  let uid = "maya";
  const solved = {exercises: {shard_merge: {langs: {python: {first_solved: 1}}}}};
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.fulfill({body: ""});
    const key = url.pathname;
    if (key === "/" || key === "/guest") return route.fulfill({path: path.join(process.argv[2], "index.html")});
    if (key.startsWith("/static/")) return route.fulfill({path: path.join(process.argv[2], path.basename(key))});
    if (route.request().method() !== "GET") errors.push(key);
    if (key.startsWith("/api/gyms/") && url.searchParams.get("view") !== "progress") errors.push(key);
    const fixtures = {
      "/api/me": {user: {name: uid, uid}, can_run: true, env_tasks: false, auth: "local"},
      "/api/home": {gyms: [], runners: []}, "/api/runners": {runners: []},
      "/api/gyms/flash-attention": {progress: solved}, "/api/gyms/flash-kernels": {problems: published ? [{slug:"shard_merge_triton"}] : [], progress: {exercises: {}}},
    };
    return route.fulfill({json: fixtures[key] || {}});
  });
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "overflows at " + width);
  await page.goto(origin + "/#/papers");
  await page.locator(".paper-card").click();
  await page.locator(".paper-path h1").filter({hasText: "FlashAttention"}).waitFor();
  assert.equal(await page.locator(".paper-step").count(), 5);
  assert.equal(await page.locator(".paper-step[open]").count(), 1);
  // Every reading link points at a page of the cited PDF, and claims are labelled as the authors'.
  const pages = await page.locator(".paper-read a").evaluateAll(as => as.map(a => a.href));
  assert(pages.length && pages.every(href => /^https:\/\/arxiv\.org\/pdf\/2205\.14135v2#page=\d+$/.test(href)));
  assert.match(await page.locator(".paper-step[open] .paper-claims").innerText(), /The authors claim/);
  await page.locator('.pr-modes a[href$="/understand"]').click();
  await page.locator(".paper-head > small").filter({hasText:"15 min"}).waitFor();
  const pageLink = page.locator("#step-problem .paper-read a").first();
  assert.equal(await pageLink.getAttribute("href"), "https://arxiv.org/pdf/2205.14135v2#page=6");
  assert.match(await page.locator("#step-problem .paper-claims").innerText(), /forward \+ backward, batch 64/);
  await page.locator("#step-problem [data-skip]").click();
  await page.reload();
  await page.locator("#step-equation[open]").waitFor();
  assert.match(await page.locator("#step-problem > summary").innerText(), /skipped/);
  await page.locator("#step-problem > summary").click();
  // Step 1: a wrong answer does not count, the right one marks the step and offers the next.
  const step1 = page.locator("#step-problem");
  await step1.locator("input[value='1']").check();
  await step1.locator("button.primary").click();
  assert.match(await step1.locator(".paper-feedback").innerText(), /Not quite/);
  await step1.locator("input[value='0']").check();
  await step1.locator("button.primary").click();
  assert.match(await step1.locator(".paper-feedback").innerText(), /40\.3 GB vs 4\.4 GB/);
  await fits();
  await step1.locator(".paper-next").click();
  // Step 2: averaging fails, the merge matches the full softmax.
  const step2 = page.locator("#step-equation");
  await step2.locator(".paper-lab").waitFor();
  assert.equal(await step2.locator("[data-avg]").innerText(), "7");
  assert.match(await step2.locator("[data-merge]").innerText(), /^6 /);
  assert.equal(await step2.locator("[data-exact]").innerText(), "6");
  await step2.locator("[data-score=equal]").click();
  assert.equal(await step2.locator("[data-exact]").innerText(), "7");
  assert.match(await step2.locator("[data-note]").innerText(), /same mass/);
  await step2.locator("[data-score='2']").click();
  assert.notEqual(await step2.locator("[data-exact]").innerText(), "7");
  assert.match(await step2.locator("[data-trace]").innerText(), /Weighted sum/);
  await step2.locator(".paper-lab input").fill("-2");
  assert.equal((await step2.locator("[data-merge]").innerText()).split(" ")[0], await step2.locator("[data-exact]").innerText());
  await step2.locator(".paper-lab input").fill("2");
  assert.equal(await step2.locator("[data-merge]").innerText().then(t => t.split(" ")[0]), await step2.locator("[data-exact]").innerText());
  await step2.locator(".paper-number").fill("7");
  await step2.locator("button.primary").click();
  assert.match(await step2.locator(".paper-feedback").innerText(), /Not yet/);
  await step2.locator(".paper-number").fill("6");
  await step2.locator("button.primary").click();
  await step2.locator(".paper-next").click();
  await page.locator("#step-backward .paper-reveal").click();
  await page.locator("#step-backward .paper-next").click();
  // Resume after a reload: three steps done, step 4 open.
  await page.reload();
  await page.locator("#step-new[open]").waitFor();
  assert.match(await page.locator(".paper-head [role=status]").innerText(), /3 of 5 done/);
  await page.locator("#step-new input[value='0']").check();
  await page.locator("#step-new button.primary").click();
  await page.locator("#step-new .paper-next").click();
  // Recall: only the recall step is open; unfamiliar numbers, two decimals.
  await page.locator("#step-recall[open]").waitFor();
  assert.equal(await page.locator(".paper-step[open]").count(), 1);
  await page.locator("#step-recall .paper-number").fill("3");
  await page.locator("#step-recall button.primary").click();
  assert.match(await page.locator("#step-recall .paper-feedback").innerText(), /Not yet/);
  await page.locator("#step-recall .paper-number").fill("1.85");
  await page.locator("#step-recall button.primary").click();
  assert.match(await page.locator("#step-recall .paper-feedback").innerText(), /1\.85/);
  assert.match(await page.locator("[data-recall]").innerText(), /First prediction missed/);
  // Prove it: graded exercises, the solved one marked.
  const prove = page.locator("#prove a");
  assert.deepEqual(await prove.evaluateAll(as => as.map(a => a.getAttribute("href"))),
    ["#/gym/flash-attention/shard_merge", "#/gym/flash-attention/normalized_row", "#/gym/flash-attention/fa1"]);
  await page.locator("#prove a.solved").filter({hasText: "Merge attention across devices"}).waitFor();
  await fits();
  // The second package can land independently. Simulate both course registration and publication.
  published = true;
  await page.evaluate(() => {
    const runtime = flashCourse.runtime;
    flashCourse.runtime = (id, slug) => slug === "shard_merge_triton" ? "flash-kernels" : runtime(id, slug);
  });
  await page.locator('.pr-modes a[href$="/master"]').click();
  await page.locator('#prove a[href="#/gym/flash-attention/shard_merge_triton"]').waitFor();
  assert.match(await page.locator(".paper-head [role=status]").innerText(), /All reading steps done/);
  await page.locator("#step-recall summary").click();
  assert.match(await page.locator("[data-recall]").innerText(), /First prediction missed/);
  await fits();
  await page.goto(origin + "/#/");
  await page.locator(".paper-feature a.button").filter({hasText: "5 of 5 done"}).waitFor();
  // A different member in the same browser must start fresh, even with unowned legacy data.
  uid = "ben";
  await page.reload();
  assert.match(await page.locator(".paper-feature a.button").innerText(), /Start reading/);
  await page.evaluate(() => localStorage.setItem("gymhub:papers:v1:flash-attention",
    JSON.stringify({done:["problem"], recall:"revealed"})));
  await page.locator(".paper-feature a.button").click();
  await page.locator("#step-problem").waitFor();
  assert.equal(await page.locator(".paper-step.done").count(), 0);
  assert(await page.locator("#step-problem .paper-feedback").isHidden());
  assert.equal(await page.locator("[data-recall]").textContent(), "");
  await page.locator("#step-problem [data-skip]").click();
  await page.reload();
  await page.locator("#step-equation[open]").waitFor();
  await page.goto(origin + "/guest#/papers/flash-attention/quick");
  await page.locator("#step-problem[open]").waitFor();
  assert.equal(await page.locator(".paper-step.done").count(), 0);
  await page.locator("#step-problem .paper-reveal").click();
  await page.reload();
  await page.locator("#step-problem.done").waitFor();
  uid = "maya";
  await page.goto(origin + "/#/papers/flash-attention");
  assert.match(await page.locator(".paper-head [role=status]").innerText(), /All reading steps done/);
  assert.match(await page.locator("[data-recall]").textContent(), /First prediction missed/);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1280, 390]) await check(browser, width);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
