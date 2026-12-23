// "Rerun a claim yourself" in the FlashAttention reader (claim-lab.js). A stand-in worker answers with
// real reports from flash_claim.py, given as JSON in argv[3]. Set GYMHUB_PYODIDE to a folder with the
// pinned Pyodide build to run the program itself in the browser.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

const [,, folder, reports] = process.argv;
const pyodide = process.env.GYMHUB_PYODIDE;

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width, height:Number(process.env.GYMHUB_PREVIEW_HEIGHT) || 900}, colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(pyodide ? 120000 : 6000);
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "clipboard", {value:{writeText: async text => { window.copied = text; }}});
  });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const origin = "http://gymhub.test";
  await page.route("**/*", route => {
    const url = new URL(route.request().url()), key = url.pathname;
    if (pyodide && key.startsWith("/pyodide/")) return route.fulfill({path:path.join(pyodide, path.basename(key)),
      headers:{"Access-Control-Allow-Origin":"*"}});
    if (url.origin !== origin) return route.fulfill({body:""});
    if (key === "/guest") return route.fulfill({path:path.join(folder, "index.html")});
    if (key === "/static/scratch-worker.js" && !pyodide) return route.fulfill({contentType:"text/javascript", body:`
      const reports = ${reports};
      let speedRuns = 0;
      onmessage = ({data:{source}}) => {
        postMessage({stage:"Running…"});
        const settings = JSON.parse(JSON.parse(source.match(/json\\.loads\\((".*?[^\\\\]")\\)/)[1]));
        const key = [settings.claim, settings.merge, settings.scores, settings.n === 300 && 300].filter(Boolean).join("-");
        if (key === "speed" && speedRuns++) {
          reports.speed.report.verdict = ["inconclusive", "The timings are too close to call", "Intervals overlap."];
        }
        // One setting never answers, to test Stop.
        if (settings.merge !== "skip_last") postMessage(reports[key] ? {output:JSON.stringify(reports[key])} : {failed:true, output:"Traceback\\nValueError: no " + key});
      };`});
    if (key.startsWith("/static/")) return route.fulfill({path:path.join(folder, path.basename(key))});
    if (route.request().method() !== "GET") errors.push(key);
    return route.fulfill({json:{}});
  });
  await page.goto(origin + "/guest#/papers/flash-attention/quick/recall");
  const step = page.locator("#step-recall");
  await step.waitFor();
  if (!await step.evaluate(el => el.open)) await step.locator("summary").first().click();
  const lab = page.locator(".cl-lab"), run = lab.locator("[data-run]"), status = lab.locator("[data-status]");
  const verdict = async (kind, shot) => {
    await lab.locator(`[data-verdict="${kind}"]`).waitFor().catch(async e => { throw Error(e.message + await status.textContent()); });
    assert.equal(await run.textContent(), "Run the test");
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert(await lab.evaluate(el => el.scrollWidth <= el.clientWidth + 1), "lab overflows at " + width);
    if (process.env.GYMHUB_LESSON_PREVIEW) await lab.screenshot({path:path.join(process.env.GYMHUB_LESSON_PREVIEW, `claim-${shot}-${width}.png`)});
    return lab.locator("[data-report]").innerText();
  };

  // Opening the page downloads nothing and claims nothing.
  assert.equal(await lab.locator("iframe").count(), 0);
  assert.equal(await lab.locator("[data-verdict]").count(), 0);
  await run.click();
  assert.match(await verdict("agrees", "output"), /3 of 3/);
  assert.match(await lab.locator(".cl-recipe pre").textContent(), /Rerun: python flash_claim\.py --claim output/);

  const comparison = lab.locator(".cl-comparison");
  assert.equal(await comparison.count(), 0);

  // A changed setting removes the old result. The faulty merge is caught, and an easy input is not enough.
  await lab.locator("[data-merge-step]").selectOption("average");
  assert.equal(await lab.locator("[data-verdict]").count(), 0);
  await run.click();
  assert.match(await verdict("caught", "fault"), /The outputs differ/);
  assert.match(await comparison.innerText(), /Merge\s+Algorithm 1\s+average the tile outputs/);
  assert.match(await lab.locator(".cl-recipe details pre").textContent(), /--merge correct/);
  await lab.locator("[data-scores-kind]").selectOption("equal");
  await run.click();
  assert.match(await verdict("inconclusive", "easy"), /too easy/);

  assert.match(await comparison.innerText(), /random scores/);
  assert.match(await lab.locator(".cl-verdict").innerText(), /Try 300 tokens/);
  await lab.locator("[data-tokens]").selectOption("300");
  await run.click();
  await verdict("caught", "short");
  assert.match(await lab.locator(".cl-verdict").innerText(), /44 tokens/);
  assert.match(await comparison.innerText(), /1,024 tokens[\s\S]+300 tokens/);
  const recipe = lab.locator(".cl-recipe");
  await recipe.locator(":scope > summary").click();
  await recipe.getByRole("button", {name:"Copy recipe", exact:true}).click();
  assert.match(await page.evaluate(() => window.copied), /--n 300/);
  await recipe.getByText("Previous recipe", {exact:true}).click();
  await recipe.getByRole("button", {name:"Copy previous recipe"}).click();
  assert.match(await page.evaluate(() => window.copied), /--n 1024/);

  await lab.getByText("Extra memory grows").click();
  assert(await lab.locator(".cl-inputs").isHidden());
  await run.click();
  assert.match(await verdict("agrees", "memory"), /Last doubling/);
  assert.equal(await comparison.count(), 0);
  await lab.getByText("Attention runs faster").click();
  await run.click();
  const speed = pyodide ? lab.locator("[data-verdict]") : null;
  if (speed) { await speed.waitFor(); await verdict(await speed.getAttribute("data-verdict"), "speed"); }
  else await verdict("differs", "speed");
  assert.match(await lab.locator("[data-report]").innerText(), /One A100 GPU/);
  assert.match(await lab.locator(".cl-recipe pre").textContent(), /GPU: Not measured/);
  assert.match(await lab.locator(".cl-recipe pre").textContent(), /Individual CPU timings/);

  if (!pyodide) {
    await run.click();
    await verdict("inconclusive", "speed-repeat");
    assert.match(await comparison.innerText(), /Check the timing spread/);
    // Stop ends the run at once and the next one starts a fresh worker.
    await lab.locator('[value="output"]').check();
    await lab.locator("[data-merge-step]").selectOption("skip_last");
    await run.click();
    await status.filter({hasText:"Running"}).waitFor();
    assert.equal(await run.textContent(), "Stop");
    await run.click();
    assert.equal(await status.textContent(), "Stopped.");
    assert.equal(await lab.locator("iframe").count(), 0);
    await lab.locator("[data-merge-step]").selectOption("no_rescale");
    await run.click();
    await status.filter({hasText:"ValueError: no output-no_rescale"}).waitFor();
    assert.equal(await lab.locator("[data-verdict]").count(), 0);
  }
  // Switching claims, stopping a worker and failed runs must preserve the last completed output.
  await lab.locator('[value="output"]').check();
  await lab.locator("[data-merge-step]").selectOption("average");
  await run.click();
  await verdict("caught", "repeated");
  assert.match(await comparison.innerText(), /settings and verdict match/);
  assert.match(await lab.locator(".cl-recipe details pre").textContent(), /--merge average .*--n 300/);
  await page.reload();
  await lab.locator("[data-run]").waitFor({state:"attached"});
  assert.equal(await comparison.count(), 0);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1280, 390]) await check(browser, width); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
