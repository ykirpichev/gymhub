const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

async function check(browser, width) {
  const page = await browser.newPage({viewport: {width, height: 800}});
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
    if (route.request().method() === "POST") {
      requests.push([key, route.request().postDataJSON()]);
      if (requests.length === 1) return route.fulfill({status:503, json:{detail:"Busy"}});
      return route.fulfill({json:{...requests.at(-1)[1], status:"open", id:"abc123", created_at:123456}});
    }
    const fixtures = {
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
  const open = () => page.getByRole("button", {name:"Report", exact:true}).click();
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
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [390,1280]) await check(browser, width); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
