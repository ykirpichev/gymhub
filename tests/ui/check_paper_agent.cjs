// Reading with an agent (paper-agent.js) against a simulated agent: plan, explanation, explain-back, questions,
// sources that move the PDF, the evidence check, errors, stop, and what is kept after a reload. Desktop and phone.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

const step = (agent, kind, label, more) => ({step: {agent, kind, label, ...more}});
const stops = [1, 2, 3].map(n => ({title: "Idea " + n, page: n + 1, quote: "exact words number " + n, why: "Matters " + n, minutes: 3, question: "Why does idea " + n + " work?"}));
const audit = {summary: "Trust it for small loads.", at: 1798000000, model: "Test model", settle_it: "A larger test.", incomplete: false, rows: [
  {claim: "It is faster", verdict: "holds", why: "The table agrees.", agents: ["Numbers"], sources: [{page: 8, quote: "faster in the table", ok: true}], calculations: [{what: "speedup", code: "4/2", result: "2"}]},
  {claim: "<img src=x onerror=window.hacked=1>", verdict: "not_shown", why: "No test.", agents: ["Skeptic"], sources: [], calculations: []}]};

async function check(browser, width) {
  const page = await browser.newPage({viewport: {width, height: 900}});
  page.setDefaultTimeout(6000);
  const errors = [], sent = [];
  page.on("pageerror", error => errors.push(error.message));
  const origin = "http://gymhub.test";
  let verdict = "partly", fail = null, hold = null, agent = true, evidence = null;
  await page.route("**/*", async route => {
    const url = new URL(route.request().url()), key = url.pathname;
    if (url.origin !== origin) return route.fulfill({body: ""});
    if (key === "/" || key === "/guest") return route.fulfill({path: path.join(process.argv[2], "index.html")});
    if (key.startsWith("/static/")) return route.fulfill({path: path.join(process.argv[2], path.basename(key))});
    if (key === "/api/papers/agent") {
      const body = route.request().postDataJSON();
      sent.push(body);
      if (hold) await hold;
      if (fail) return route.fulfill({status: 429, json: {detail: fail}}).catch(() => {});
      const lines = {
        plan: [step("Reader", "read", "Read all 11 pages"), {done: true, plan: {gist: "What it does.", know_first: [{term: "KV cache", plain: "Saved keys."}], stops}}],
        teach: [{text: "Draft…"}, {reset: true}, step("Reader", "look", "Looked at page 4", {page: 4}),
          {text: 'It works [p. 4: "exact'}, {done: true, text: "It works [[1]] and \\(x^2\\).", sources: [{page: 4, quote: "exact words", ok: true}]}],
        check: [{done: true, feedback: {verdict, right: "You have the start.", gap: verdict === "got_it" ? "" : "The order.", idea: verdict === "got_it" ? "" : "ordering",
          look: {page: 5, quote: "the order matters here"}, next: "What if one fails?"}}],
        ask: [step("Reader", "calculate", "Calculated the share", {code: "30/77", result: "0.38961"}),
          {done: true, text: "About 39% [[1]], maybe [[2]], see [[3]]. <script>window.hacked=1</script>", sources: [{page: 7, quote: "30 of 77", ok: true}, {page: 2, quote: "not there", ok: false},
            {arxiv: "2401.12345", page: 3, quote: "other paper", ok: true}]}],
        audit: [step("Numbers", "calculate", "Calculated speedup", {code: "4/2", result: "2"}), step("Skeptic", "failed", "Could not finish"), step("Editor", "read", "Comparing 2 findings"), {done: true, audit}],
      }[body.task];
      return route.fulfill({contentType: "application/x-ndjson", body: lines.map(l => JSON.stringify(l) + "\n").join("")}).catch(() => {});
    }
    const fixtures = {
      "/api/me": {user: {name: "maya", uid: "maya"}, can_run: true, env_tasks: false, auth: "local", paper_agent: agent},
      "/api/home": {gyms: [], runners: []}, "/api/runners": {runners: []}, "/api/guest/papers": {papers: []},
      "/api/papers/agent/2612.15490v1": {title: "StreamJIT", full: "StreamJIT: Duplex", authors: "A. One", arxiv: "2612.15490v1", path: "streamjit", model: agent ? "Test model" : null, evidence},
    };
    return route.fulfill({json: fixtures[key] || {}});
  });
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "overflows at " + width);
  const pdfPage = () => page.locator("[data-page-form] input").inputValue();

  // From the library: any link opens the agent.
  await page.goto(origin + "/#/papers");
  await page.locator("#paper-any-link").fill("not a link");
  await page.locator("[data-agent]").first().click();
  assert.match(await page.innerText("[data-any-status]"), /one arXiv paper/);
  await page.locator("#paper-any-link").fill("https://arxiv.org/abs/2612.15490v1");
  await page.locator("[data-any] [data-agent]").click();
  await page.locator(".pa-start").waitFor();
  assert.equal(new URL(page.url()).hash, "#/papers/read/2612.15490v1");
  await fits();

  // A failed plan says why and can be retried.
  fail = "Too many today.";
  await page.locator("label", {hasText: "Implement it"}).click();
  await page.locator(".pa-known textarea").fill("I know transformers");
  await page.getByRole("button", {name: "Plan my reading"}).click();
  await page.locator(".pa-error", {hasText: "Too many today."}).waitFor();
  fail = null;
  let planned;
  hold = new Promise(resolve => { planned = resolve; });
  await page.getByRole("button", {name: "Plan my reading"}).click();
  await page.locator(".pa-working").waitFor();
  assert(await page.evaluate(() => document.querySelector(".pa-working").getBoundingClientRect().bottom <= document.querySelector(".pa-ask").getBoundingClientRect().top), "the progress is hidden behind the question box");
  hold = null;
  planned();
  await page.locator(".pa-stops li").nth(2).waitFor();
  assert.deepEqual([sent.at(-1).goal, sent.at(-1).background], ["build", "I know transformers"]);

  // The first idea: explanation with a checked source, then explain it back.
  await page.locator(".pa-page .button.primary[data-stop]").click();
  await page.locator("[data-lesson] .pa-source").waitFor();
  assert.equal(await page.locator("[data-lesson]").innerText().then(t => t.includes("Draft")), false);
  assert.deepEqual(sent.at(-1).stop, {title: "Idea 1", page: 2, quote: stops[0].quote, question: stops[0].question});
  await page.locator("[data-lesson] .pa-source").click();
  assert.equal(await pdfPage(), "4");
  await page.locator("[data-check] textarea").fill("Because of the order");
  await page.getByRole("button", {name: "Check my explanation"}).click();
  await page.locator(".pa-feedback.partly").waitFor();
  assert.match(await page.innerText("[data-question]"), /What if one fails/);
  await fits();
  verdict = "got_it";
  await page.locator("[data-check] textarea").fill("Now I see");
  await page.getByRole("button", {name: "Check my explanation"}).click();
  await page.locator(".pa-feedback.got_it").waitFor();
  assert.deepEqual([sent.at(-1).question, sent.at(-1).gaps], ["What if one fails?", ["ordering"]]);
  assert.equal(await page.locator(".pa-nav .done").count(), 1);

  // A question keeps its place, shows how it was found, and marks a quote that is not in the paper.
  const box = page.getByLabel("Ask about this paper");
  await box.fill("How many?");
  await box.press("Enter");
  const turn = page.locator(".pa-turn");
  await turn.locator(".pa-source.unsure").waitFor();
  assert.equal(sent.at(-1).stop.title, "Idea 1");
  assert.equal(await turn.locator("a.pa-source").getAttribute("href"), "https://arxiv.org/pdf/2401.12345#page=3");
  assert.equal(await turn.locator(".pa-how li").count(), 1);
  await box.fill("And then?");
  await box.press("Enter");
  await turn.nth(1).locator(".pa-source.unsure").waitFor();
  assert.deepEqual(sent.at(-1).history.map(h => h.question), ["How many?"]);
  assert(!sent.at(-1).history[0].answer.includes("[["));
  // The finished answer is where the reader is looking: its question at the top, right under the plan.
  const below = await page.evaluate(() => [...document.querySelectorAll(".pa-turn")].at(-1).getBoundingClientRect().top - document.querySelector(".pa-nav").getBoundingClientRect().bottom);
  assert(below > -4 && below < 40, "the answer is " + below + " px below the plan");
  assert.equal(await page.evaluate(() => { scrollTo(0, 500); return scrollY; }), 0, "the window scrolls behind the reader");

  // Text selected on the page goes along with the question.
  await page.evaluate(() => getSelection().selectAllChildren(document.querySelector(".pa-stop h2")));
  await page.locator("[data-explain]").click();
  await turn.nth(2).locator(".pa-source.unsure").waitFor();
  assert.equal(sent.at(-1).selection.quote, "Idea 1");

  // Stop, and leaving a page while an answer is on its way.
  let release;
  hold = new Promise(resolve => { release = resolve; });
  await box.fill("Slow one");
  await box.press("Enter");
  await page.locator(".pa-working", {hasText: "Working"}).waitFor();
  await page.locator(".pa-ask button", {hasText: "Stop"}).click();
  await page.locator(".pa-error", {hasText: "Stopped."}).waitFor();
  assert.equal(await box.inputValue(), "Slow one");
  await box.press("Enter");
  await page.locator(".pa-ask button", {hasText: "Stop"}).waitFor();
  await page.locator('[data-go="overview"]').click();
  hold = null;
  release();
  await page.locator(".pa-ask button", {hasText: "Ask"}).waitFor();
  await page.locator('[data-go="0"]').click();
  assert.equal(await turn.count(), 4);

  // The evidence check: each agent's work, then rows with sources and the calculation that ran.
  await page.locator('[data-go="evidence"]').click();
  await page.locator("[data-check-evidence]").click();
  await page.locator(".pa-claims > li").nth(1).waitFor();
  assert.match(await page.innerText(".pa-claims"), /Holds up[\s\S]*Not shown/);
  await page.locator(".pa-claims .pa-source").click();
  assert.equal(await pdfPage(), "8");
  await fits();
  if (process.env.GYMHUB_LESSON_PREVIEW) await page.screenshot({path: path.join(process.env.GYMHUB_LESSON_PREVIEW, "agent-" + width + ".png")});

  // Everything is still there after a reload, without asking the agent again.
  const asked = sent.length;
  evidence = audit;
  await page.reload();
  await page.locator(".pa-claims > li").first().waitFor();
  await page.locator('[data-go="0"]').click();
  await page.locator("[data-lesson] .pa-source").waitFor();
  assert.equal(await turn.count(), 4);
  assert.equal(sent.length, asked);
  assert.equal(await page.evaluate(() => window.hacked), undefined);

  // A day later the plan offers to recall a finished idea from memory.
  await page.evaluate(() => {
    const key = Object.keys(localStorage).find(k => k.startsWith("gymhub-paper-agent:maya")), doc = JSON.parse(localStorage.getItem(key));
    doc.at -= 2 * 864e5; doc.stops[0].at -= 2 * 864e5; doc.page = "overview";
    localStorage.setItem(key, JSON.stringify(doc));
  });
  await page.reload();
  await page.locator("[data-recall]").click();
  assert.match(await page.innerText("[data-lesson]"), /hidden/);
  assert.equal(sent.length, asked);

  // The library offers to continue.
  await page.goto(origin + "/#/papers");
  await page.locator(".paper-any a", {hasText: "StreamJIT"}).click();
  await page.locator(".pa-stop").waitFor();

  // No model on this board: the PDF opens and nothing pretends to work.
  agent = false;
  await page.reload();
  await page.locator(".pa-ask textarea:disabled").waitFor();
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { await Promise.all([check(browser, 1280), check(browser, 390)]); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });
