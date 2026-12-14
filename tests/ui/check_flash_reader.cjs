// The public reader must work with a paused board or with the network disconnected.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, url, width) {
  const page = await browser.newPage({viewport:{width,height:900}, colorScheme:width < 600 ? "dark" : "light"});
  const errors = [], requests = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", r => requests.push(r.url()));
  page.setDefaultTimeout(7000);
  await page.goto(url);
  await page.locator(".ft-study").waitFor();
  assert.equal(await page.locator(".ft-chapters [aria-current]").textContent(), "FA2");
  assert.match(await page.locator(".ft-study header").innerText(), /Read-only/);
  const initial = [...requests];
  await page.context().setOffline(true);
  const chapters = page.locator(".ft-chapters a");
  assert.equal(await chapters.count(), 11);
  const papers = ["2205.14135","2307.08691","2407.08608","2603.05451"];
  for (let i=0; i<11; i++) {
    await chapters.nth(i).click();
    await page.waitForFunction(i => document.querySelectorAll(".ft-chapters a")[i].hasAttribute("aria-current"), i);
    if ([0,1,2,4,5,10].includes(i)) await page.locator(".widget").waitFor();
    if (i === 1) {
      await page.locator(".fa-memory").getByLabel("Tokens").selectOption("8192");
      assert.match(await page.locator(".fa-memory").innerText(), /128 MiB/);
    }
    if ([0,2,3,4,5].includes(i)) {
      const figure = page.locator(".fs-example");
      await figure.getByRole("button").last().click();
      const result = await figure.locator("p").innerText();
      assert.ok(result.includes(["= 4",null,"output is 7","21 allowed","finishes at 15","One rescale"][i]), result);
      if (i) assert.equal(await figure.locator("cite a").getAttribute("href"), "https://arxiv.org/abs/" + papers[i-2]);
      assert.ok(await figure.evaluate(el => el.scrollWidth <= el.clientWidth+1));
    }
    assert.equal(await page.locator(".ft-read, textarea, form, .markdown a[href^='#/']").count(), 0);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth+1), "page width " + i);
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(requests, initial);
  assert.ok(!requests.some(url => url.includes("/api/") || url.includes("/static/")));
  await page.close();
}
(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1280,390]) await check(browser, process.argv[2], width);
  } finally { await browser.close(); }
})();
