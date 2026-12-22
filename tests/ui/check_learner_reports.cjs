const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

async function check(browser, width) {
  const page = await browser.newPage({viewport: {width, height: width === 390 ? 844 : 900}});
  page.setDefaultTimeout(5000);
  const errors = [], requests = [];
  page.on("pageerror", error => errors.push(error.message));
  const origin = "http://gymhub.test";
  await page.addInitScript(() => {
    // The fixture's one plain-text lesson needs no external Markdown scripts.
    window.marked = {parse: text => text};
    window.DOMPurify = {sanitize: text => text};
    const step = {title:"Example", minutes:3, lesson:"Private lesson", question:"What?", answer:"Secret"};
    const doc = {title:"Private goal", days:[{title:"Day", steps:[step]}]};
    localStorage.setItem("gymhub:plans:v1:ann", JSON.stringify([{id:"local", doc, minutes:20, done:[]}]));
  });
  await page.route("**/*", route => {
    const url = new URL(route.request().url()), key = url.pathname;
    if (url.origin !== origin) return route.fulfill({body: ""});
    if (key === "/" || key.startsWith("/static/")) return route.fulfill({path: path.join(process.argv[2], key === "/" ? "index.html" : path.basename(key))});
    const resolved = {id:"existing", activity:"gym/demo/task", category:"grader", note:"Old report",
      version:"abc0", status:"resolved", resolution:"Check the updated example", receipt_revision:1, created_at:123456};
    if (route.request().method() === "POST") {
      requests.push([key, route.request().postDataJSON()]);
      if (key === "/api/learner-reports/existing") {
        if (requests.length === 6) return route.fulfill({status:503,json:{detail:"Try again"}});
        return route.fulfill({json:{...resolved, status:"verified", checked_version:"abc1", receipt_revision:2}});
      }
      if (requests.length === 1) return route.fulfill({status:503, json:{detail:"Busy"}});
      return route.fulfill({json:{...requests.at(-1)[1], status:"open", id:"abc123", created_at:123456}});
    }
    const fixtures = {
      "/api/learner-reports": [resolved],
      "/api/me": {user:{name:"Ann", uid:"ann"}, can_run:true, auth:"local"},
      "/api/home": {gyms:[], runners:[]}, "/api/gyms":{gyms:[]}, "/api/runners":{runners:[]},
      "/api/gyms/demo/problems/task": {gym:{title:"Demo"}, problem:{slug:"task", kind:"lesson",
        statement:"Sample", title:"Reading", report_version:"abc1"}, jobs:[], progress:{}, tests_changed:{}}
    };
    return route.fulfill({json:fixtures[key] || {}});
  });
  await page.goto(origin + "/#/plans/p/local/step/0");
  const notes = page.locator("#scratch-code");
  await notes.fill("private code");
  const {feedback} = require("./learner_controls.cjs");
  const open = () => feedback(page);
  const dialog = page.locator("dialog.learner-reports");
  const click = name => dialog.getByRole("button", {name}).click();
  await open();
  await dialog.locator("select").selectOption("too_hard");
  await dialog.locator("textarea").fill("Split this <b>step</b>");
  await click("Preview private report");
  assert((await dialog.innerText()).includes("<b>step</b>"));
  assert(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth));
  await click("Send privately");
  await click("Retry");
  await dialog.getByText(/open · #abc/).waitFor();
  assert.deepEqual(requests[0], requests[1]);
  const [url, body] = requests[0];
  assert.equal(url, "/api/learner-reports");
  assert.match(body.activity, /^plan\/[0-9]+\/0$/);
  assert.match(body.version, /^[0-9a-f]+$/);
  assert.deepEqual(body, {activity:body.activity, version:body.version, category:"too_hard", note:"Split this <b>step</b>"});
  await click("Close");
  assert.equal(await notes.inputValue(), "private code");
  await page.goto(origin + "/#/gym/demo/task");
  await page.locator("#q-form").waitFor();
  await open();
  await click("Preview private report");
  await click("Send privately");
  await dialog.getByText(/open · #abc/).waitFor();
  assert.deepEqual(requests[2][1], {activity:"gym/demo/task", version:"abc1", category:"unclear", note:""});
  await click("Close");
  const comment = page.locator("dialog.content-comment:has([name=quote])");
  await feedback(page, "Comment on content");
  assert.equal(await comment.locator("[name=quote]").inputValue(), "");
  await comment.locator("[name=comment]").fill("Add a worked example");
  await comment.locator("[data-send]").click();
  await comment.getByText("Sent", {exact:true}).waitFor();
  assert.equal(requests[3][0], "/api/content-feedback");
  assert.equal(requests[3][1].quote, "");
  await comment.locator("[data-close]").first().click();
  await page.locator(".q-statement").evaluate(el => {
    const text = el.lastChild;
    window.getSelection().setBaseAndExtent(text, 0, text, text.length);
  });
  await feedback(page, "Comment on selection");
  assert.equal(await comment.locator("[name=quote]").inputValue(), "Sample");
  await comment.locator("[name=comment]").fill("Explain this example");
  await comment.locator("[data-send]").click();
  await comment.getByText("Sent", {exact:true}).waitFor();
  assert.equal(requests[4][0], "/api/content-feedback");
  assert.equal(requests[4][1].quote, "Sample");
  assert.equal(requests[4][1].comment, "Explain this example");
  await comment.locator("[data-close]").first().click();
  await open();
  await click("My reports");
  await dialog.getByText(/Revision changed since/).waitFor();
  await click("Confirm fix on revision abc1");
  await dialog.getByText("Try again").waitFor();
  await click("Confirm fix on revision abc1");
  await dialog.getByText(/You confirmed this fix on revision abc1/).waitFor();
  assert.deepEqual(requests[5], ["/api/learner-reports/existing", {action:"verify", receipt_revision:1, checked_version:"abc1"}]);
  assert.deepEqual(requests[5], requests[6]);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [390,1440]) await check(browser, width); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
