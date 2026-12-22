const {chromium} = require("playwright");
const assert = require("node:assert/strict");

async function compare(browser, base, width) {
  const page = await browser.newPage({viewport:{width, height:900}});
  page.setDefaultTimeout(12000);
  const errors = [], jobs = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.route("**/api/jobs", route => {
    jobs.push(route.request().postDataJSON());
    return route.abort();
  });
  await page.goto(base + "/#/gym/flash-kernels/fa1");
  const panel = page.locator(".fa-compare");
  const row = stage => panel.locator('.fa-result[href$="/' + stage + '"]');
  const device = panel.locator(".fa-device");
  const reference = panel.locator(".fa-reference");
  await row("fa1").waitFor();
  await page.waitForFunction(() => state.editor?.getValue().includes("@triton.jit"));
  assert.match(await row("fa2").innerText(), /2\.0000 ms\s*4\.00×/);
  assert.equal(await panel.locator(".fa-fast b").first().textContent(), "FA2");
  assert.ok(await panel.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
  await reference.selectOption("fa2");
  assert.match(await row("fa3").innerText(), /0\.50×/);
  assert.match(await row("fa4").innerText(), /0\.67×/);
  await reference.selectOption("fa4");
  assert.match(await row("fa2").innerText(), /1\.50×/);
  await device.selectOption("A100");
  assert.match(await row("fa1").innerText(), /Awaiting bench/);
  assert.match(await row("fa2").innerText(), /0\.5000 ms/);
  await reference.selectOption("fa1");
  assert.match(await row("fa2").innerText(), /—/);
  await page.locator("#lang").selectOption("cuda");
  await row("fa1").waitFor();
  assert.match(await panel.innerText(), /0\/4 measured/);
  assert.doesNotMatch(await panel.innerText(), /2\.0000 ms/);
  await device.selectOption({label:"Example · T4"});
  assert.match(await row("fa1").innerText(), /82\.7703 ms/);
  assert.match(await row("fa4").innerText(), /7\.8247 ms/);
  assert.match(await panel.innerText(), /median of 7 runs/);
  await row("fa3").click();
  await page.locator('.fa-result[aria-current="step"][href$="/fa3"]').waitFor();
  assert.equal(await page.locator("#lang").inputValue(), "cuda");
  await page.locator("#lang").selectOption("triton");
  await panel.getByText(/4\/4 measured/).waitFor();
  assert.match(await row("fa3").innerText(), /4\.0000 ms/);
  if (width > 1000) {
    await page.evaluate(() => localStorage.setItem("gymhub:view", "ide"));
    await page.reload();
    await page.locator("#ide-preview .fa-fast").waitFor();
    assert.match(await row("fa2").innerText(), /2\.0000 ms/);
    await page.locator("#ide-side-problems").click();
    await page.locator('.ide-node[data-slug="fa3"][data-lang="cuda"]').click();
    await panel.getByText(/0\/4 measured/).waitFor();
  }
  assert.deepEqual(jobs, []);
  if (width < 1000) {
    // Simulate a passing benchmark and verify the panel updates without reloading.
    await page.route("**/api/jobs", route => {
      jobs.push(route.request().postDataJSON());
      return route.fulfill({json:{id:"mock-bench"}});
    });
    await page.route("**/api/jobs/mock-bench/events", route => {
      const job = {action:"bench", lang:"triton", status:"done", ok:true, output:"passed"};
      return route.fulfill({contentType:"text/event-stream", body:"data: " + JSON.stringify(job) + "\n\n"});
    });
    await page.route("**/api/gyms/flash-kernels/problems/fa3", async route => {
      const response = await route.fetch();
      const data = await response.json();
      data.bests.triton.T4.ms = 1;
      await route.fulfill({response, json:data});
    });
    if (!await page.locator("#btn-bench").isVisible()) await page.locator("#more-menu summary").click();
    await page.locator("#btn-bench").click();
    await row("fa3").getByText("1.0000 ms").waitFor();
    assert.match(await row("fa3").innerText(), /8\.00×/);
    assert.deepEqual(jobs.map(j => [j.action, j.slug, j.lang]), [["bench", "fa3", "triton"]]);
  }
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1280, 390]) await compare(browser, process.argv[2], width);
  } finally { await browser.close(); }
})();
