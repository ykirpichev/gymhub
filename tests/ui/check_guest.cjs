const assert = require("node:assert/strict");
const {chromium} = require("playwright");
const base = process.argv[2];

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width,height:900},colorScheme:width === 390 ? "dark" : "light"});
  page.setDefaultTimeout(9500);
  const errors = [];
  page.on("pageerror", err => errors.push(err.message));
  const shot = async name => {
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name+" overflows at "+width);
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path: process.env.GYMHUB_UI_SCREENSHOTS+"/guest-"+name+width+".png"});
  };
  await page.goto(base + "/#/gyms");
  await page.waitForURL(base + "/gyms");
  await page.evaluate(() => localStorage.setItem("gymhub:editor","plain"));
  await page.locator("#gym-search").fill("Python");
  await page.locator('.gym-row[href="/gyms/basics"]').first().click();
  await page.locator('a[href="/gyms/basics/essay"]').first().click();
  await page.locator(".q-statement strong").filter({hasText: "function"}).waitFor();
  await shot("public-exercise");
  await page.locator("#q-essay").fill("My draft");
  await page.reload();
  assert.equal(await page.locator("#q-essay").inputValue(),"My draft");
  await page.locator("#q-submit").click();
  await page.locator("#q-result a").click();
  await page.locator("#local-form").waitFor();
  await page.goto(base + "/#/gym/basics/double");
  await page.waitForURL(base + "/gyms/basics/double");
  await page.locator("#editor textarea").waitFor();
  await page.goto(base);
  await page.locator(".guest-start").waitFor();
  const headline = await page.locator(".welcome-intro h1").textContent();
  assert.equal(headline, "Understand a paper. Then build its key idea.");
  assert.equal(await page.locator('.welcome-intro a[href="/gyms"]').count(), 1);
  assert.equal(await page.locator('.welcome-intro a[href="/guest#/papers/flash-attention/quick"]').count(), 1);
  assert.match(await page.locator(".welcome-intro").textContent(), /benchmark CUDA kernels on your own GPU/);
  await shot("welcome");
  assert.equal(await page.locator(".agent-story").count(), 0);
  const paper = page.locator(".paper-feature");
  assert.equal(await paper.locator("a.button").getAttribute("href"), "/guest#/papers/flash-attention/quick");
  await paper.locator("a.button").click();
  await page.locator(".paper-path h1").filter({hasText:"FlashAttention"}).waitFor();
  await shot("paper");
  // Guests code the paper's idea in the browser. Only the hidden tests need an account.
  assert.equal(await page.locator("[data-practice] > a.button").getAttribute("href"), "/gyms/flash-attention/shard_merge");
  const exercise = page.locator("#prove .paper-prove-list a").first();
  assert.equal(await exercise.getAttribute("href"), "/gyms/flash-attention/shard_merge");
  await page.evaluate(() => localStorage.removeItem("gymhub:guest:v1:last"));
  await page.goto(new URL("/guest", base).href);
  await page.locator(".goal-banner").waitFor();
  // A new visitor starts with a bug to fix. The front door never promotes the simulations.
  const hunt = page.locator(".bug-hunt");
  assert.equal(await page.locator("h1").count(), 1);
  assert.match(await hunt.locator("h1").innerText(), /This code runs/);
  assert.equal(await page.locator('.guest-library a[href^="#/tasks"]').count(), 0);
  assert.doesNotMatch(await page.locator("#view").innerText(), /simulat/i);
  // None of the featured labs exist on this small board, so their section goes away.
  await page.waitForFunction(() => document.querySelector(".guest-labs").hidden);
  const bugCode = hunt.locator(".bug-editor textarea");
  await hunt.locator('[data-bug="loss"]').click();
  assert.equal(await hunt.locator('[aria-pressed="true"]').count(), 1);
  await hunt.locator("[data-hint]").click();
  assert(await hunt.locator(".bug-hint").isVisible());
  await bugCode.fill("draft = 1");
  await page.reload();
  await hunt.locator('[data-bug="loss"]').click();
  assert.equal(await bugCode.inputValue(), "draft = 1");
  await hunt.locator("[data-reset]").click();
  assert.match(await bugCode.inputValue(), /error = pred - target/);
  if (process.env.GYMHUB_GUEST_PYTHON && width>800) {
    await hunt.locator(".bug-actions .primary").click();
    await hunt.locator(".bug-output").filter({hasText:"Still wrong"}).waitFor({timeout:95000});
    await bugCode.fill((await bugCode.inputValue()).replace("pred - target", "pred - target[:, 0]"));
    await hunt.locator(".bug-actions .primary").click();
    await hunt.locator(".bug-fixed b").waitFor();
    assert.equal(await hunt.locator('[data-bug="loss"].done').count(), 1);
  }
  await shot("home");
  // The simulations stay reachable by link even though the front door no longer promotes them.
  await page.goto(new URL("/guest#/tasks/boxoffice/1/team", base).href);
  await page.locator(".bo h1").filter({hasText:"Last 100 Seats"}).waitFor();
  if (process.env.GYMHUB_GUEST_PYTHON && width>800) {
    await page.locator(".bo-work").waitFor({timeout:95000});
    assert.equal(await page.locator('.bo nav[aria-label="Mode"] [aria-current="page"]').innerText(), "Team lead");
  }
  await page.goto(base);
  await page.locator(".guest-start").waitFor();
  await page.evaluate(() => localStorage.setItem("gymhub:skills:v1:member", "keep"));
  const publicReads = [];
  page.on("request", req => {
    const url = new URL(req.url());
    if (url.origin === base && url.pathname === "/api/guest/paper-practice" &&
        req.method() === "GET" && !url.search && !req.postData()) {
      publicReads.push(req.allHeaders());
      return;
    }
    if (url.origin === base && req.method() === "POST" && url.pathname === "/api/guest/courses/basics/pick/check") {
      publicReads.push(req.allHeaders());
      return;
    }
    if (url.origin === base && (req.method() !== "GET" || (url.pathname.startsWith("/api/") &&
        !url.pathname.startsWith("/api/guest/courses")))) errors.push(req.method()+" "+url.pathname);
  });
  const preview = page.locator(".learning-preview");
  const example = preview.locator("article:visible");
  assert.match(await example.innerText(), /15 minutes/);
  for (const [name, text] of [["Help in context", /compatible/], ["AI Coach", /center_rows/], ["Personal study plans", /15 minutes/]]) {
    const choice = preview.getByRole("button", {name: new RegExp(name)});
    await choice.press("Enter");
    assert.equal(await choice.getAttribute("aria-pressed"), "true");
    assert.equal(await preview.locator('[aria-pressed="true"]').count(), 1);
    assert.match(await example.innerText(), text);
    await shot("preview-" + name.split(" ")[0]);
  }
  assert.equal(await preview.getByRole("link", {name: /NumPy lab/}).getAttribute("href"), "/guest#/plans/numpy");
  assert.equal(await preview.getByRole("link", {name: /planning prompt/}).getAttribute("href"), "/guest#/plans/export");
  // The paper path comes right after the headline that promises it.
  assert.equal(await page.evaluate(() => document.querySelector(".landing-hero").nextElementSibling.className), "studio paper-feature");
  const promptPage = await page.context().browser().newPage();
  await promptPage.goto(base + "/guest#/plans/export");
  await promptPage.locator("#plan-copy").waitFor();
  await promptPage.close();
  await page.getByRole("link", {name: "personal study plan"}).click();
  await page.locator(".signin-card h2:focus").waitFor();
  assert.equal(page.url(), base + "/#/plans");
  await page.locator("#learning-goal").fill("NumPy broadcasting");
  await page.locator(".goal-form button").click();
  await page.locator('.goal-list a[href="/guest#/plans/numpy"]').waitFor();
  await page.locator("#learning-goal").fill("One loss per example");
  await page.locator(".goal-form button").click();
  assert.equal(await page.locator(".goal-list > a").first().getAttribute("href"), "/guest#/plans/numpy/loss");
  await page.locator("#learning-goal").fill("Check your work");
  await page.locator(".goal-form button").click();
  await page.locator('.goal-list [href="/gyms/basics/pick"]').waitFor();
  await page.locator("#learning-goal").fill("Python basics");
  await page.locator(".goal-form button").click();
  assert.equal(await page.locator(".goal-overview").getAttribute("href"), "/gyms/basics");
  assert.match(await page.locator(".goal-overview").innerText(), /View full course/);
  await shot("course");
  await page.locator("#learning-goal").fill("I want to double a number");
  await page.locator(".goal-form button").click();
  assert.equal(await page.locator(".goal-list > a").first().getAttribute("href"), "/gyms/basics/double");
  await shot("matches");
  await page.locator(".goal-list > a").first().click();
  await page.locator("#editor textarea").waitFor();
  await page.locator('.main-nav [data-nav="gyms"]').click();
  await page.locator("#gym-search").waitFor();
  const nav = page.locator(".main-nav");
  assert.deepEqual(await nav.locator("a:visible").allTextContents(), ["Home","Plans","Learn","Papers"]);
  assert.equal(await nav.locator("[aria-current=page]").innerText(), "Learn");
  await shot("library");
  await nav.locator('[data-nav="home"]').click();
  await page.locator(".goal-banner").waitFor();
  assert.equal(await nav.locator("[aria-current=page]").innerText(), "Home");
  assert.equal(await page.locator(".home-resume").getAttribute("href"), "#/gym/basics/double");
  assert.equal(await page.locator("h1").innerText(), "Home"); // Someone with work in progress picks up there first.
  await shot("resume");
  await page.locator("#learning-goal").fill("double");
  await page.locator(".goal-form button").click();
  await page.locator('.goal-list a[href="/gyms/basics/double"]').waitFor();
  await page.locator(".goal-plan").click();
  assert.equal(await page.locator("#plan-form [name=topics]").inputValue(), "double");
  await nav.locator('[href="#/"]').click();
  await page.locator('.guest-library a[href="#/plans/numpy"]').click();
  await page.locator(".np-hero").waitFor();
  await page.locator(".np-today a").first().click();
  await page.getByLabel("Prediction").waitFor();
  await page.locator("#user a").first().click();
  await page.locator('.guest-heading a[href="#/papers"]').waitFor();
  await page.goto(new URL("/guest#/arena", base).href);
  await page.locator(".arena-row").first().waitFor();
  assert.equal(await page.locator(".arena-row").count(), 2);
  await shot("arena");
  if (process.env.GYMHUB_GUEST_PYTHON && width>800) {
    await page.locator("[data-setup] button").click();
    await page.locator("#bench-action").waitFor({timeout:60000});
    await page.locator("#bench-action").fill("submit order B");
    await page.locator("#bench-action").press("Enter");
    await page.locator(".arena-row").filter({hasText:"Your trial"}).waitFor();
    assert.equal(await page.locator("[data-enter]").count(), 0);
  }
  await page.locator('.open-arena header a[href="#/"]').click();
  await page.goto(new URL("/guest#/tasks", base).href);
  await nav.locator('[href="#/gyms"][aria-current="page"]').waitFor();
  await page.locator('a[href="#/tasks/benchmarks/reward"]').click();
  assert.equal(await page.locator("#bench-live").count(),0);
  if (process.env.GYMHUB_GUEST_PYTHON && width>800) {
    await page.locator("#bench-human [data-setup] button").click();
    await page.locator("#bench-action").waitFor({timeout:60000});
    for (const cmd of ["test old ENSW","test B ENSW","test B WSNE","submit order B"]) {
      await page.locator("#bench-action").fill(cmd);
      await page.locator("#bench-action").press("Enter");
      await page.locator(".bench-history code").filter({hasText:cmd}).waitFor();
    }
    assert.match(await page.locator("#bench-human .bench-score").innerText(),/100%/);
  }
  await page.locator('.bench header a[href="#/tasks"]').click();
  await page.locator('a[href="#/tasks/lab/abyss"]').click();
  await page.locator(".visual-lab").waitFor();
  assert.equal(await page.locator(".lab-tutor .study-chat").count(), 0);
  await page.locator("[data-run]").click();
  await page.locator("[data-run]:enabled").waitFor();
  assert.equal(await page.locator(".lab-editor [role=alert]").innerText(), "");
  await page.locator(".visual-lab > a").click();
  await page.locator('a[href="#/tasks/lab/abyss"]').getByText(/Best/).waitFor();
  await page.locator('a[href="#/tasks/drill/double-charge"]').click();
  for (const n of [1,0,1]) {
    await page.locator('[data-choice="'+n+'"]').click();
    await page.locator("#drill-turn .primary").click();
  }
  await page.getByText("Personal best · 3/3").waitFor();
  await page.locator(".agent-drill header a").click();
  await shot("simulations");
  await page.locator('[href*="try.html"]').click();
  await page.locator("#budget").fill("5");
  await page.locator("#verdict.solved a").click();
  await page.getByText("✓ Recovered").waitFor();
  await page.locator(".guest-back").click();
  await page.locator('.guest-tools [href="#/plans/map"]').click();
  await page.locator(".skill-focus .button.primary").click();
  await page.locator("#skill-answer").fill("999,999");
  await page.locator(".plan-check button").click();
  await page.locator(".plan-feedback.incorrect").waitFor();
  await page.locator(".plan-feedback [data-book-link]").click();
  await page.locator(".book-entries article").waitFor();
  await page.locator("#user a").first().click();
  await page.locator('.guest-tools [href="#/plans/scratch"]').click();
  await page.locator("#scratch textarea").fill("40 + 2");
  await shot("scratch");
  if (process.env.GYMHUB_GUEST_PYTHON && width>800) {
    await page.locator("#scratch-run").click();
    await page.locator("#scratch-output").filter({hasText:"42"}).waitFor({timeout:80000});
  }
  await page.locator(".guest-back").click();
  await nav.locator('[href="#/plans"]').click();
  const update = page.locator(".plan-update");
  await update.locator(":scope > summary").click();
  assert(!await update.locator("details p").isVisible());
  await update.locator("details summary").click();
  assert(await update.locator("details p").isVisible());
  assert.match(await update.locator("a").getAttribute("href"), /^https:\/\/pytorch\.org\/blog\//);
  await shot("study-update");
  await page.locator('a[href="#/plans/new"]').click();
  await page.locator('#plan-form [name="topics"]').fill("double");
  await page.locator("#plan-build").click();
  await page.locator(".prep-head a").click();
  assert.match(await page.locator("#scratch textarea").inputValue(),/def solve/);
  await page.locator("#plan-done").click();
  await page.reload();
  assert.equal(await page.locator("#plan-done").innerText(),"Undo completion");
  await page.locator("#user a").first().click();
  await page.locator(".plan-focus").waitFor();
  await shot("plan");
  await nav.locator('[href="#/gyms"]').click();
  await page.locator('.gym-row[href="/gyms/basics"]').click();
  await page.locator('[href="/gyms/basics/intro"]').first().click();
  await page.locator("#q-submit").click();
  await page.reload();
  assert.equal(await page.locator("#q-submit").innerText(),"Read ✓");
  await page.locator(".cn-top .cn-next").click();
  const code = "def solve(x):\n    return x * 2";
  await page.locator("#editor textarea").fill(code);
  await page.reload();
  assert.equal(await page.locator("#editor textarea").inputValue(),code);
  await shot("python");
  if (process.env.GYMHUB_GUEST_PYTHON && width>800) {
    await page.locator("#btn-run").click();
    await page.waitForFunction(()=>document.querySelector("#btn-run").textContent==="Run examples",null,{timeout:95000});
    assert.match(await page.locator("#output").textContent(),/1\/1 examples passed/);
    await shot("passed");
  }
  await page.locator("#btn-test").click();
  assert.equal(await page.locator("#banner a").getAttribute("href"),base+"/?signin=1#/gym/basics/double");
  await page.locator('[data-tab="tutor"]').click();
  await page.locator('#tab-tutor a').waitFor();
  await page.locator('[data-tab="hints"]').click();
  await page.locator('#btn-hint').click();
  await page.reload();
  await page.locator('[data-tab="hints"]').click();
  await page.getByText("Try multiplication.").waitFor();
  await page.locator(".cn-top .cn-next").click();
  await page.locator("#q-form input").first().check();
  await page.reload();
  assert(await page.locator("#q-form input").first().isChecked());
  await nav.locator('[data-nav="gyms"]').click();
  await page.locator("#gym-search").fill("Check your work");
  await page.locator('#gym-lists [href="/gyms/basics/pick"]').first().click();
  await page.getByLabel("Five").check();
  await page.locator("#q-submit").click();
  await page.locator("#q-result .bad").waitFor();
  await page.getByLabel("Four").check();
  await page.locator("#q-submit").click();
  await page.locator("#q-result .good").waitFor();
  await page.reload();
  assert(await page.getByLabel("Four").isChecked());
  await page.locator(".q-head .good").waitFor();
  await nav.locator('[data-nav="gyms"]').click();
  await page.locator("#gym-search").fill("double");
  await page.locator('#gym-lists [href="/gyms/basics/double"]').first().waitFor();
  page.once("dialog",dialog=>dialog.accept());
  await page.locator("#guest-clear").click();
  await page.waitForFunction(()=>!Object.keys(localStorage).some(k=>k.startsWith("gymhub:guest:")));
  assert.equal(await page.evaluate(()=>localStorage.getItem("gymhub:skills:v1:member")),"keep");
  assert(publicReads.length > 0, "The guest reader loads the public practice deck");
  for (const headers of await Promise.all(publicReads)) {
    assert(!headers.cookie && !headers.authorization, "The public practice deck must omit credentials");
  }
  assert.deepEqual(errors,[]);
  await page.close();
}

// Stub the browser's Python to check what a guest sees after passing and failing every example.
async function solved(browser, width) {
  const page = await browser.newPage({viewport:{width,height:900}});
  page.setDefaultTimeout(9500);
  await page.addInitScript(() => localStorage.setItem("gymhub:editor","plain"));
  await page.route("**/static/scratchpad.js*", route => route.fulfill({contentType:"text/javascript", body:`
    const reply = (receive, {source}) => receive({report:{passed:+source.includes("x * 2"), total:1, text:"\\n"}});
    export const session = (box, receive) => ({start:async r => reply(receive,r), send:r => reply(receive,r), close() {}});`}));
  await page.goto(base + "/gyms/basics/double");
  const banner = page.locator("#banner"), code = page.locator("#editor textarea");
  await code.fill("def solve(x):\n    return x");
  await page.click("#btn-run");
  await page.locator("#lang-status").filter({hasText:"1 try so far"}).waitFor();
  assert.equal(await banner.innerText(), "");
  await code.fill("def solve(x):\n    return x * 2");
  await page.click("#btn-run");
  await banner.getByText("Every example passes.").waitFor();
  assert.equal(await banner.locator("span a").getAttribute("href"), base + "/?signin=1#/gym/basics/double");
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "The pass banner overflows at " + width);
  const next = await banner.locator(".button.primary").getAttribute("href");
  assert.match(next, /^\/gyms\/basics\/(?!double$)/);
  await banner.locator(".button.primary").click();
  await page.waitForURL(base + next);
  await page.close();
}

(async () => {
  const browser=await chromium.launch();
  try { for (const width of [1280,390]) { await solved(browser,width); await check(browser,width); } }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exit(1);});
