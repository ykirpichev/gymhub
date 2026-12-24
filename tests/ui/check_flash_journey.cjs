// Run against the disposable dev board with both FlashAttention packages installed.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport: {width, height: width === 390 ? 844 : 900}});
  page.setDefaultTimeout(10000);
  await page.addInitScript(() => localStorage.setItem("gymhub:editor", "plain"));
  const errors = [], submissions = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", request => {
    const path = new URL(request.url()).pathname;
    if (request.method() !== "POST") return;
    if (path === "/api/learner-reports") submissions.push(request.postDataJSON());
    if (["/api/content-feedback", "/api/jobs"].includes(path)) errors.push(path);
  });
  const reader = base + "/#/papers/flash-attention";
  const {feedback} = require("./learner_controls.cjs");
  const dialog = page.locator("dialog.learner-reports");
  const step = dialog.locator("[name=step]");
  const preview = dialog.getByRole("button", {name:"Preview private report"});
  const close = () => dialog.getByRole("button", {name:"Close"}).click();
  async function send(activity) {
    await preview.click();
    assert((await dialog.innerText()).includes(activity + " · revision"));
    await dialog.locator("[data-submit]").click();
    await dialog.locator("article").filter({hasText:"open · #"}).waitFor();
    const payload = submissions.at(-1);
    assert.deepEqual(Object.keys(payload).sort(), ["activity", "category", "note", "version"]);
    assert.equal(payload.activity, activity);
    assert.match(payload.version, /^[a-f0-9]+$/);
    return payload;
  }

  await page.goto(reader + "/quick");
  await page.getByRole("button",{name:"Open five-question guide"}).click();
  await page.locator("#step-equation > summary").click();
  await page.click("#step-equation .fa-check summary");
  await page.locator("#step-equation .paper-number").fill("123.45");
  const title = page.locator("#step-equation .paper-step-title b");
  await title.evaluate(node => window.getSelection().selectAllChildren(node));
  await feedback(page, "Comment on selection");
  assert.equal(await page.locator(".content-comment [name=quote]").inputValue(), await title.innerText());
  await page.keyboard.press("Escape");
  await feedback(page);
  assert.equal(await dialog.locator("textarea").inputValue(), "");
  assert.equal(await step.inputValue(), "2"); // The reader opens just one step at a time.
  await close();
  await page.locator("#step-equation > summary").click();
  await feedback(page);
  assert.equal(await step.inputValue(), ""); // No step open. Don't guess which one.
  await step.selectOption("2");
  await dialog.locator("textarea").fill("Explain the units " + width);
  await preview.click();
  await dialog.getByRole("button", {name:"Edit", exact:true}).click();
  assert.equal(await step.inputValue(), "2");
  const first = await send("paper/flash-attention/quick/equation");
  assert.equal(first.note, "Explain the units " + width);
  await close();
  assert.equal(await page.locator("#step-equation .paper-number").inputValue(), "123.45");

  await page.goto(reader+"/master/problem");
  await page.getByRole("button",{name:"Open five-question guide"}).click();
  await page.locator("#step-problem[open]").waitFor();
  await feedback(page);
  assert.equal(await step.inputValue(), "0");
  assert(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth));
  await step.selectOption("2");
  await dialog.locator("textarea").fill("Check the notation " + width);
  const full = await send("paper/flash-attention/full/equation");
  assert.equal(full.version, first.version); // Both legacy routes display the same material.
  await dialog.locator("[data-inbox]").click();
  const ticket = dialog.locator("article").filter({hasText:first.note});
  await ticket.locator("textarea").fill("Updated the units.");
  await ticket.getByRole("button").click();
  await ticket.getByText("Resolved", {exact:true}).waitFor();
  await dialog.locator("[data-mine]").click();
  await ticket.getByText("Resolution: Updated the units.").waitFor();
  // Return to the reported step. Checking a different step must not offer confirmation.
  assert.equal(await ticket.locator("[data-action=verify]").count(), 0);
  await ticket.getByText("Open reported activity").click();
  await page.locator("#step-equation[open]").waitFor();
  await feedback(page);
  await dialog.locator("[data-mine]").click();
  await ticket.getByText(/Same revision as reported/).waitFor();
  await ticket.getByRole("button", {name:/Confirm fix/}).click();
  await ticket.getByText(/You confirmed this fix/).waitFor();
  await ticket.getByText("Still having trouble?").click();
  const followUp = "Check <em>both</em> sums " + width;
  await ticket.locator("textarea").fill(followUp);
  await ticket.getByRole("button", {name:"Reopen privately"}).click();
  await ticket.getByText(/open · #/).waitFor();
  await dialog.locator("[data-inbox]").click();
  await ticket.getByText(followUp).waitFor();
  await dialog.getByText("Recent report outcomes").click();
  await dialog.getByText(/Reopened at least once .*100\.0%/).waitFor();
  assert.equal(await ticket.locator("em").count(), 0);
  await ticket.locator("textarea").fill("Both sums now included.");
  await ticket.getByRole("button", {name:"Resolve privately"}).click();
  await ticket.getByText("Resolved", {exact:true}).waitFor();
  assert.equal(await ticket.getByText(/open · #/).count(), 0);
  await ticket.getByText("Resolution: Both sums now included.").waitFor();
  await dialog.locator("[data-mine]").click();
  await ticket.getByText("Resolution: Both sums now included.").waitFor();
  assert(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth));
  await close();

  for (const [gym, slug, lang] of [["flash-attention","shard_merge","python"], ["flash-kernels","shard_merge_triton","triton"]]) {
    await page.goto(reader + "/quick");
    await page.getByRole("button",{name:"Open five-question guide"}).click();
    await page.selectOption(".pw-nav select","recall");
    if (await page.isVisible("[data-finish]")) await page.click("[data-finish]");
    await page.click("#step-recall .fa-extra > summary");
    await page.locator('#prove a[href$="/shard_merge_triton"]').waitFor();
    await page.locator('#prove a[href$="/' + slug + '"]').click();
    assert.equal(await page.locator("#lang").inputValue(), lang);
    await feedback(page);
    assert.equal(await step.count(), 0);
    await dialog.locator("[name=category]").selectOption("grader");
    await dialog.locator("textarea").fill("Fixture " + width);
    await send("gym/" + gym + "/" + slug);
    await close();
  }
  assert.equal(submissions.length, 4);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1440, 390]) await check(browser, process.argv[2], width);
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
