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
  async function openGuide() {
    await page.waitForSelector("#ph-help [aria-current]");
    assert.equal(await page.locator("#ph-help [data-chapter]").count(),31);
    await fits();
    await page.getByRole("button",{name:"Open five-question guide"}).click();
    await page.waitForSelector(".pr-guide");
  }
  await page.goto(origin + "/#/papers");
  await page.locator(".paper-card").click();
  await page.waitForSelector("#ph-help [aria-current]");
  if (width>=1000) await page.click('.ph-outline [data-chapter="4"]');
  else await page.selectOption("#ph-help select","4");
  await page.goto(origin+"/#/papers/flash-attention/understand/problem");
  await page.waitForSelector('#ph-help [data-chapter="4"][aria-current]');
  await page.reload();
  await page.waitForSelector('#ph-help [data-chapter="4"][aria-current]');
  await page.goto(origin+"/#/papers");
  await page.locator(".ps-history a").first().click();
  await page.waitForSelector('#ph-help [data-chapter="4"][aria-current]');
  await openGuide();
  await page.locator(".paper-path h1").filter({hasText: "FlashAttention"}).waitFor();
  assert.equal(await page.locator(".paper-step").count(), 5);
  assert.equal(await page.locator(".paper-step[open]").count(), 1);
  const links=await page.locator(".paper-read a").evaluateAll(els=>els.map(el=>el.href));
  assert(links.length && links.every(href=>/^https:\/\/arxiv\.org\/pdf\/2205\.14135v2#page=\d+$/.test(href)));
  assert.equal(await page.locator(".pr-modes,.pl-review,.pw-map,.paper-check:visible,.paper-claims").count(),0);
  assert.match(await page.innerText("#step-problem"),/1,048,576/);
  assert.match(await page.innerText(".pr-chart"),/40.3 GB/);
  const first=page.locator("#step-problem");
  assert.equal(await page.locator(".fa-check").count(),2);
  assert.equal(await page.locator(".paper-step-title small").count(),0);
  await first.locator(".paper-next").click();
  const demo=page.locator(".fa-demo");
  const capture=async (locator,name)=>{
    if (process.env.GYMHUB_LESSON_PREVIEW) await locator.screenshot({
      path:path.join(process.env.GYMHUB_LESSON_PREVIEW,"flash-"+name+width+".png")});
  };
  assert.equal(await demo.locator(".scores").count(),18);
  assert.equal(await demo.locator(".first").count(),6);
  assert(await demo.evaluate(el=>{
    const note=el.querySelector("figcaption").getBoundingClientRect();
    return [...el.querySelectorAll(".fa-memory-column *")].every(child=>child.getBoundingClientRect().bottom<=note.top);
  }));
  await demo.locator("[data-advance]").click();
  assert.equal(await demo.locator(".fa-strips").count(),1);
  await capture(demo,"memory");
  await demo.locator("[data-advance]").click();
  assert.equal(await demo.locator(".last").count(),3);
  await demo.locator("[data-advance]").click();
  assert.equal(await demo.locator(".output").count(),2);
  await fits();
  await demo.locator("[data-advance]").click();
  assert(await demo.locator("[data-prev]").isDisabled());
  const memory=page.locator("#step-new");
  await memory.locator(".fa-check summary").click();
  await memory.locator("input[value='0']").check();
  await memory.locator(".paper-check .primary").click();
  assert.match(await memory.locator(".paper-feedback").innerText(),/next tile/);
  await memory.locator("input[value='1']").check();
  await memory.locator(".paper-check .primary").click();
  assert.match(await memory.locator(".paper-feedback").innerText(),/running output/);
  await memory.locator(".paper-next").click();
  const merge=page.locator("#step-equation");
  await merge.locator(".pr-derive summary").click();
  for (const k of [1,2,3,5,6,7,8,4]) {
    await merge.locator("[data-weight]").selectOption(String(k));
    const expected=(8+10*k)/(2+k);
    for (const selector of ["[data-merge]","[data-derive]"]) {
      assert(Math.abs(Number((await merge.locator(selector).innerText()).split(" ").pop())-expected)<0.001);
    }
    assert.equal(await merge.locator("tbody tr:last-child td").nth(2).innerText(),k+"/"+(2+k));
    assert.equal(await merge.locator("tbody tr:last-child td").last().innerText(),"1");
    await fits();
  }
  assert.match(await merge.locator("[data-scale]").innerText(),/0.25 ÷ 1.5 = 1\/6/);
  assert.deepEqual(await merge.locator("tbody tr").nth(1).locator("td").allTextContents(),["0.25","0.25","1","1.5"]);
  await capture(merge.locator(".fa-table"),"weights");
  await merge.locator(".fa-check summary").click();
  assert(!((await merge.locator(".paper-check-q").innerText()).includes("$")));
  await merge.locator(".paper-number").fill("3");
  await merge.locator(".paper-check .primary").click();
  assert.match(await merge.locator(".paper-feedback").innerText(),/exp/);
  await merge.locator(".paper-number").fill("1.85");
  await merge.locator(".paper-check .primary").click();
  assert.match(await merge.locator(".paper-feedback.good").innerText(),/1.85/);
  assert.match(await page.innerText("[data-recall]"),/First prediction missed/);
  await merge.locator(".paper-next").click();
  await page.reload();
  await page.waitForSelector("#step-backward[open]");
  assert.match(await page.innerText("[data-recover]"),/0.25.*1.5.*1\/6/);
  await page.click("[data-adjust]");
  assert(await page.locator("[data-weight]").evaluate(el=>el===document.activeElement));
  assert.equal(await page.locator("[data-weight]").inputValue(),"4");
  await page.selectOption("[data-weight]","1");
  await merge.locator(".paper-next").click();
  assert.match(await page.innerText("[data-recover]"),/1\/3/);
  await page.click("#step-backward .paper-next");
  await page.waitForSelector("#step-recall[open]");
  assert.equal(await page.locator(".paper-step[open]").count(),1);
  assert(await page.locator("[data-practice] a").first().isHidden());
  await page.click("[data-finish]");
  assert(await page.locator("[data-practice] > a").isVisible());
  assert.equal(await page.locator("#prove a:visible").count(),0);
  await page.click("#step-recall .fa-extra summary");
  await page.locator("#prove a.solved").filter({hasText:"Merge attention across devices"}).waitFor();
  await fits();
  published=true;
  await page.goto(origin+"/#/papers/flash-attention/master/recall");
  await page.locator('#prove a[href="#/gym/flash-attention/shard_merge_triton"]').waitFor({state:"attached"});
  assert.match(await page.innerText(".paper-head"),/5 of 5 read/);
  await page.goto(origin + "/#/");
  await page.locator(".paper-feature a.button").filter({hasText: "5 of 5 done"}).waitFor();
  // A different member in the same browser must start fresh, even with unowned legacy data.
  uid = "ben";
  await page.reload();
  assert.match(await page.locator(".paper-feature a.button").innerText(), /Start reading/);
  await page.evaluate(() => localStorage.setItem("gymhub:papers:v1:flash-attention",
    JSON.stringify({done:["problem"], recall:"revealed"})));
  await page.locator(".paper-feature a.button").click();
  await openGuide();
  await page.locator("#step-problem").waitFor();
  assert.equal(await page.locator(".paper-step.done").count(), 0);
  assert(await page.locator("#step-problem .paper-feedback").isHidden());
  assert.equal(await page.locator("[data-recall]").textContent(), "");
  await page.locator("#step-problem .paper-next").click();
  await page.reload();
  await page.locator("#step-new[open]").waitFor();
  // Reading the whole guide without answering a question is a complete path.
  for (const id of ["new","equation","backward"]) await page.click("#step-"+id+" .paper-next");
  await page.click("[data-finish]");
  assert.match(await page.innerText("[data-finished]"),/Reading finished/);
  assert.equal(await page.locator(".fa-check[open]").count(),0);
  assert.equal(await page.locator("[data-recall]").textContent(),"");
  await page.reload();
  await page.locator(".paper-head").filter({hasText:"5 of 5 read"}).waitFor();
  await page.goto(origin + "/guest#/papers/flash-attention/quick");
  await openGuide();
  await page.locator("#step-problem[open]").waitFor();
  assert.equal(await page.locator(".paper-step.done").count(), 0);
  await page.click("#step-problem .paper-next");
  await page.click("#step-new .fa-check summary");
  await page.locator("#step-new .paper-reveal").click();
  await page.reload();
  await page.locator("#step-problem.done").waitFor();
  uid = "maya";
  await page.goto(origin + "/#/papers/flash-attention");
  await openGuide();
  assert.match(await page.locator(".paper-head > [role=status]").innerText(), /5 of 5 read/);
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
