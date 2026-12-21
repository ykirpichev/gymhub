// Use a dev board with ml-coding published. Never send code to a real sandbox.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width, height:900}});
  page.setDefaultTimeout(15000);
  page.setDefaultNavigationTimeout(45000);
  const errors = [], posts = [];
  page.on("pageerror", error => errors.push(error.message));
  if (process.env.GYMHUB_REAL_PYTHON) {
    page.on("requestfailed", request => console.log(request.url(), request.failure().errorText));
    page.on("response", response => {
      if (response.url().includes("/pyodide/")) console.log(response.status(), response.url());
    });
  }
  await page.addInitScript(() => {
    if (window !== top) return;
    const doc = {title:"NumPy", days:[{title:"kNN", steps:["ml-coding/knn_classify"]}]};
    localStorage.setItem("gymhub:plans:v1:local-dev", JSON.stringify([{id:"knn", doc, done:[]}]));
  });
  await page.route("**/api/runners", route => route.fulfill({json:{runners:[]}}));
  let available = true;
  await page.route("**/api/run-targets?*", route => {
    const params = new URL(route.request().url()).searchParams;
    assert.equal(params.get("scratch"), "true");
    assert.equal(params.get("gym"), "ml-coding");
    assert.equal(params.get("slug"), "knn_classify");
    const choices = available ? [{kind:"cloud", target:{cloud:"CPU"}, hardware:"Python on CPU"}] : [];
    return route.fulfill({json:{scratch:true, choices}});
  });
  let cancelled = false;
  await page.route("**/api/jobs**", route => {
    const req = route.request();
    if (req.url().endsWith("/cancel")) {
      cancelled = true;
      return route.fulfill({json:{ok:true}});
    }
    if (req.method() === "POST") {
      posts.push(req.postDataJSON());
      return route.fulfill({json:{id:"test"}});
    }
    return route.fulfill({json:posts.length > 1 ? {status:"queued"} : {status:"done", ok:true, output:"Modal result"}});
  });
  if (!process.env.GYMHUB_REAL_PYTHON) {
    // Keep the default CI check independent of the CDN. Only the scratchpad
    // controls are under test, so display the lesson as escaped plain text.
    await page.route("https://cdn.jsdelivr.net/npm/**", route => route.fulfill({body:"",
      contentType:route.request().resourceType() === "stylesheet" ? "text/css" : "text/javascript"}));
    await page.addInitScript(() => {
      window.marked = {parse:text => text};
      window.DOMPurify = {sanitize:text => new Option(text).innerHTML};
    });
    await page.route("**/static/scratch-worker.js", route => route.fulfill({body:
      'onmessage = ({data}) => postMessage({output:"Browser " + data.source})'}));
  }
  await page.goto(process.argv[2] + "/#/plans/p/knn/step/0");
  const code = page.locator("#scratch-code"), output = page.locator("#scratch-output");
  const picker = page.locator("#scratch-run-on"), pill = page.locator("#runner-pill");
  await page.locator('#scratch-run-on option[value="CPU"]').waitFor({state:"attached"});
  assert.equal(await picker.inputValue(), "");
  await page.evaluate(() => setRunnerPill([]));
  assert.match(await pill.textContent(), /Browser/);
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await code.fill("np.array([0, 1])");
  await code.press("Control+Enter");
  await output.filter({hasText:process.env.GYMHUB_REAL_PYTHON ? "array([0, 1])" : "Browser np.array"})
    .waitFor({timeout:process.env.GYMHUB_REAL_PYTHON ? 305000 : 10000})
    .catch(async error => { throw Error(error.message + " " + await output.textContent()); });
  assert.deepEqual(posts, []);
  await picker.selectOption("CPU");
  assert.equal(await code.inputValue(), "np.array([0, 1])");
  await page.evaluate(() => setRunnerPill([]));
  assert.match(await pill.textContent(), /Modal.*CPU/);
  if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS + "/scratch-" + width + ".png"});
  await code.fill("private = 1\n40 + 2");
  await code.evaluate(area => area.setSelectionRange(12, 18));
  await page.locator("#scratch-run").click();
  await output.filter({hasText:"Modal result"}).waitFor();
  assert.deepEqual(posts, [{gym:"ml-coding", slug:"knn_classify", lang:"python", action:"scratch", target:{cloud:"CPU"}, code:"40 + 2"}]);
  await code.press("Control+Enter");
  await output.filter({hasText:"Waiting for Modal"}).waitFor();
  assert(await picker.isDisabled());
  const stop = page.waitForRequest("**/api/jobs/test/cancel");
  await page.locator("#scratch-run").click();
  await stop;
  assert(cancelled);
  available = false;
  await page.reload();
  await picker.locator("option").filter({hasText:"Modal unavailable"}).waitFor({state:"attached"});
  assert.equal(await picker.inputValue(), "");
  assert(await page.locator("#scratch-run").isEnabled());
  assert.equal(await code.inputValue(), "private = 1\n40 + 2");
  await page.evaluate(() => location.hash = "#/plans");
  await page.waitForFunction(() => /no worker online|runner offline/.test(document.querySelector("#runner-pill").textContent));
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of process.env.GYMHUB_REAL_PYTHON ? [1350] : [1350,390]) await check(browser, width);
    console.log(process.env.GYMHUB_REAL_PYTHON ? "Pyodide scratchpad passed" : "Desktop and mobile scratchpad checks passed");
  } finally { await browser.close(); }
})();
