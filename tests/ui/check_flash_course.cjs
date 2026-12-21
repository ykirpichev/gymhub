// A single student-facing path. The two grading packages keep their saved state.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, base, width) {
  const page = await browser.newPage({viewport:{width,height:960}, colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(12000);
  const errors = [], jobs = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.route("**/api/jobs", route => {
    jobs.push(route.request().postDataJSON());
    return route.abort();
  });
  await page.addInitScript(() => localStorage.setItem("gymhub:editor", "plain"));
  await page.goto(base + "/#/gyms");
  await page.locator("#gym-search").fill("FlashAttention");
  const course = page.locator('.gym-row[href="#/gym/flash-attention"]');
  await course.waitFor();
  assert.equal(await page.locator('.gym-row[href="#/gym/flash-kernels"]').count(), 0);
  const courseText = await course.innerText();
  assert.equal(await page.locator('.task-card[href="#/tasks/benchmarks/flash"]').count(), 1);
  await page.locator("#task-format").selectOption("papers");
  assert.equal(await page.locator('.task-card[href^="#/gym/flash-attention/study/"]').count(), 4);
  await page.locator('.task-card[href="#/gym/flash-attention/study/version_map"]').waitFor();
  assert.equal(await course.count(), 0);
  await page.locator("#task-format").selectOption("");
  await course.click();
  const rows = page.locator(".ft-row");
  await rows.first().waitFor();
  const cpuRows = 18, total = cpuRows + 10;
  const solved = "2 / " + (total - 4) + " exercises solved";
  assert.ok(courseText.includes((total - 4) + " exercises"));
  assert.equal(await rows.count(), total);
  assert.ok((await page.locator(".ft-progress").innerText()).includes(solved));
  await page.getByLabel("Unsolved only").check();
  assert.equal(await rows.count(), total - 2);
  await page.getByLabel("Unsolved only").uncheck();
  assert.equal(await page.locator(".ft-stage").count(), 8);
  assert.equal(await page.locator(".ft-pixels i").count(), 64);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  const output = page.locator(".ft-trace output");
  await page.locator(".ft-step").click();
  const atSix = await output.textContent();
  await page.locator(".ft-step").click();
  assert.notEqual(await output.textContent(), atSix);
  await page.getByLabel("Causal mask").check();
  assert.equal(await output.textContent(), atSix);
  assert.equal(await page.locator(".ft-mask").count(), 28);
  await page.locator("#gym-next a").click();
  await page.locator(".question-page .fa-grid").waitFor();
  assert.match(await page.locator(".question-page").innerText(), /What does attention compute/);
  // The streaming widget explains each tile: the rescale factor when the max rises, and the sums it adds.
  const stream = page.locator('.question-page .widget[data-widget="flash-attention"]');
  assert.match(await stream.innerText(), /m = largest score read so far\. Each key read adds exp\(score − m\) to z/);
  assert.match(await stream.innerText(), /Q4 is the query of token 4, value 1\. Each score is 1 × K\./);
  assert.match(await stream.locator(".fa-step").innerText(), /Nothing read yet/);
  await stream.getByRole("button", {name:"Raise max", exact:true}).click();
  assert.match(await stream.getByRole("status").innerText(), /Correct\. This is the first tile/);
  await stream.getByRole("button", {name:"Next tile", exact:true}).click();
  await stream.getByRole("button", {name:"Next tile", exact:true}).click();
  assert.match(await stream.locator(".fa-step").innerText(),
    /Tile 2 read K2–K3.*New max 5 > 1, so old z and a were multiplied by exp\(1 − 5\) = 0\.018/);
  assert.ok(await stream.evaluate(w => w.scrollWidth <= w.clientWidth + 1));
  await page.locator('.cn-top .cn-next[href$="/memory_traffic"]').click();
  const memory = page.locator(".fa-memory");
  await memory.waitFor();
  assert.match(await memory.innerText(), /32 MiB/);
  await memory.getByLabel("Tokens").selectOption("8192");
  assert.match(await memory.innerText(), /128 MiB/);
  await memory.getByLabel("Keys per tile").selectOption("128");
  assert.match(await memory.innerText(), /16 KiB/);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await page.goto(base + "/#/gym/flash-attention");
  await page.locator('.ft-row[href$="/version_map"]').click();
  const merge = page.locator(".fa-merge");
  await merge.waitFor();
  const values = el => el.locator(".w-stat b").allTextContents();
  assert.deepEqual(await values(merge), ["7.000", "7.000", "0.000"]);
  await merge.getByLabel("Rescale old sums").selectOption("none");
  assert.deepEqual(await values(merge), ["6.000", "7.000", "1.000"]);
  await merge.getByLabel("Last score").selectOption("1");
  assert.deepEqual(await values(merge), ["6.000", "6.000", "0.000"]);
  await merge.getByLabel("Last score").selectOption("8");
  await merge.getByLabel("Rescale old sums").selectOption("both");
  assert.deepEqual(await values(merge), ["8.800", "8.800", "0.000"]);
  await page.goto(base + "/#/gym/flash-attention/overlap_tiles");
  const schedule = page.locator(".fa-schedule");
  await schedule.waitFor();
  assert.deepEqual(await values(schedule), ["18", "15", "3"]);
  assert.match(await schedule.innerText(), /PV starts at 8, 13/);
  await schedule.getByLabel("Softmax").selectOption("6");
  assert.deepEqual(await values(schedule), ["24", "20", "4"]);
  assert.match(await schedule.innerText(), /PV starts at 10, 18/);
  await schedule.getByLabel("Tiles").selectOption("1");
  assert.deepEqual(await values(schedule), ["12", "12", "0"]);
  assert.ok(await schedule.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
  await page.goto(base + "/#/gym/flash-attention");
  await page.locator('.ft-links a[href$="/fa4"]').click();
  const trace = page.locator(".fa-rescale");
  await trace.waitFor();
  assert.equal(await page.locator("#lang").inputValue(), "triton");
  await page.locator(".fa-result").nth(3).waitFor();
  const stat = trace.locator(".w-stat b");
  const result = await stat.allTextContents();
  assert.deepEqual(result, ["2 of 5", "2.9548", "12.2531"]);
  assert.deepEqual(await trace.locator(".fa-active").allTextContents(),
    ["9", "12", "10", "3", "9", "12", "Move", "Move"]);
  await trace.locator('input[type="range"]').press("Home");
  assert.deepEqual(await stat.allTextContents(), ["5 of 5", ...result.slice(1)]);
  await trace.locator('input[type="range"]').press("End");
  assert.deepEqual(await stat.allTextContents(), ["1 of 5", ...result.slice(1)]);
  assert.ok(await trace.evaluate(w => w.scrollWidth <= w.clientWidth + 1));
  await page.goto(base + "/#/gym/flash-attention");
  await page.locator('[data-mode="1"]').click();
  assert.equal(await rows.count(), cpuRows);
  await page.locator('.ft-row[href$="/normalized_row"]').click();
  await page.locator('.cn-top .cn-next[href="#/gym/flash-attention/shard_merge"]').waitFor();
  await page.goto(base + "/#/gym/flash-attention");
  await page.locator(".ft-course").waitFor();
  assert.equal(await rows.count(), cpuRows);
  await page.locator('[data-mode="2"]').click();
  assert.equal(await rows.count(), 10);
  await page.locator('.ft-row[href="#/gym/flash-attention/shard_merge_triton"]').click();
  const shards = page.locator(".fa-shards");
  await shards.waitFor();
  await page.waitForFunction(() => state.editor?.getValue().includes("TODO 1: Replace equal votes"));
  assert.equal(await page.locator("#lang option").count(), 1);
  assert.equal(await page.locator("#lang").inputValue(), "triton");
  assert.deepEqual(await values(shards), ["6.000", "6.000", "0.000"]);
  const scenario = shards.getByLabel("Shard inputs");
  const rule = shards.getByLabel("Merge rule");
  await scenario.selectOption("peak");
  assert.deepEqual(await values(shards), ["6.000", "8.000", "2.000"]);
  await rule.selectOption("size");
  assert.deepEqual(await values(shards), ["6.000", "8.000", "2.000"]);
  await rule.selectOption("lse");
  for (const shift of ["1000", "-1000"]) {
    await shards.getByLabel("Shift all scores").selectOption(shift);
    assert.deepEqual(await values(shards), ["8.000", "8.000", "0.000"]);
    assert.ok(await shards.evaluate(w => w.scrollWidth <= w.clientWidth + 1));
  }
  await scenario.selectOption("count");
  assert.deepEqual(await values(shards), ["8.000", "8.000", "0.000"]);
  await scenario.selectOption("mask");
  assert.deepEqual(await values(shards), ["2.000", "2.000", "0.000"]);
  await scenario.selectOption("empty");
  assert.deepEqual(await values(shards), ["0.000", "0.000", "0.000"]);
  await page.goto(base + "/#/gym/flash-attention");
  await page.locator(".ft-course").waitFor();
  await page.locator('[data-mode="0"]').click();
  await page.locator('.ft-row[href$="/normalized_row"]').click();
  await page.locator('.cn-top .cn-next[href="#/gym/flash-attention/shard_merge"]').click();
  await page.waitForFunction(() => state.editor?.getValue().includes("def solve(shards)"));
  assert.equal(await page.locator("#lang").inputValue(), "python");
  await page.locator('.cn-top .cn-next[href="#/gym/flash-attention/fa1"]').click();
  await page.locator(".fa-compare .fa-result").first().waitFor();
  assert.equal(await page.locator("#lang").inputValue(), "triton");
  await page.waitForFunction(() => state.editor?.getValue().includes("@triton.jit"));
  await page.evaluate(() => state.editor.setValue("# my draft"));
  await page.locator(".cn-toc-button").click();
  assert.equal(await page.locator(".toc-item").count(), total);
  await page.locator(".toc-gym").click();
  await page.locator(".ft-course").waitFor();
  await page.goto(base + "/#/gym/flash-kernels");
  await page.waitForURL("**/#/gym/flash-attention");
  await page.locator(".ft-course").waitFor();
  await page.goto(base + "/#/gym/flash-kernels/fa2");
  await page.locator(".fa-compare .fa-result").first().waitFor();
  assert.equal(new URL(page.url()).hash, "#/gym/flash-attention/fa2");
  await page.goto(base + "/#/gym/flash-kernels/fa1");
  await page.waitForFunction(() => state.editor?.getValue() === "# my draft");
  await page.route("**/api/run-targets?**", route => route.fulfill({json:{choices:["H100","B200"].map(gpu =>
    ({target:{cloud:gpu}, name:gpu, kind:"cloud", hardware:"Modal"}))}}));
  await page.goto(base + "/#/gym/flash-attention/fp16_tiles");
  await page.locator('.fa-result[href$="/blackwell"]').waitFor();
  assert.match(await page.locator(".fa-compare").innerText(), /4096/);
  assert.equal(await page.locator(".fa-device option").count(), 1);
  assert.equal(await page.locator("#lang option").count(), 1);
  await page.locator("#run-on").selectOption(JSON.stringify({cloud:"H100"}));
  await page.locator('.fa-result[href$="/hopper"]').click();
  await page.waitForFunction(() => state.editor?.getValue().includes("TensorDescriptor"));
  assert.equal(await page.locator("#run-on").inputValue(), "");
  await page.locator('.fa-result[href$="/blackwell"]').click();
  await page.waitForFunction(() => state.editor?.getValue().includes("enable on Blackwell"));
  assert.ok(await page.locator(".fa-compare").evaluate(el => el.scrollWidth <= el.clientWidth + 1));

  const answers = [];
  page.on("request", req => {
    if (req.method() === "POST" && req.url().endsWith("/answer")) answers.push(new URL(req.url()).pathname);
  });
  await page.goto(base + "/#/gym/flash-attention");
  const modes = page.getByRole("navigation", {name:"Course mode"});
  const study = modes.getByRole("link", {name:"Study"});
  const practice = modes.getByRole("link", {name:"Practice"});
  await study.click();
  await page.locator(".ft-study .fa-grid").waitFor();
  assert.equal(await study.getAttribute("aria-current"), "page");
  assert.ok((await page.locator(".ft-study header").innerText()).includes(solved));
  const chapters = page.locator(".ft-chapters a");
  assert.equal(await chapters.count(), 11);
  const order = ["attention_basics","memory_traffic","version_map","tile_bounds","overlap_tiles",
    "conditional_rescale","kernel_lab","fp16_tiles","hopper","blackwell","backward"];
  for (const [i, slug] of order.entries()) {
    if (i === 1) await page.locator(".ft-pager [rel=next]").click();
    if (i > 1) await chapters.nth(i).click();
    await page.locator(`.ft-chapters [aria-current][href$="/study/${slug}"]`).waitFor();
    if ([0,1,2,4,5,10].includes(i)) await page.locator(".ft-study .widget").waitFor();
    assert.equal(await page.locator(".ft-read").count(), +[0,1,2,6].includes(i));
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), slug);
    if ([0,2,3,4,5].includes(i)) {
      const diagram = page.locator(".fs-example");
      const before = await diagram.locator("p").innerText();
      await diagram.getByRole("button").last().click();
      assert.notEqual(await diagram.locator("p").innerText(), before);
      if (i) assert.match(await diagram.locator("cite a").getAttribute("href"), /^https:\/\/arxiv.org\/abs\//);
    }
    if (i === 1) {
      await page.locator(".fa-memory").getByLabel("Tokens").selectOption("8192");
      assert.match(await page.locator(".fa-memory").innerText(), /128 MiB/);
    }
  }
  await page.locator('.ft-study article a[href$="/study/attention_basics"]').click();
  await page.locator(".ft-study .fa-grid").waitFor();
  assert.deepEqual(answers, []);
  // The two viewport runs share the fixture. Save a lesson on the last pass only.
  if (width === 390) {
    await page.getByRole("button", {name:"Mark as read"}).click();
    await page.getByRole("button", {name:"Read ✓"}).waitFor();
    await practice.click();
    await page.locator('.ft-row[href$="/attention_basics"] .ft-dot.good').waitFor();
    await study.click();
    await page.getByRole("button", {name:"Read ✓"}).waitFor();
    assert.deepEqual(answers, ["/api/gyms/flash-attention/problems/attention_basics/answer"]);
  }
  await chapters.nth(8).click();
  await page.locator('.ft-study-actions a[href$="/hopper"]').waitFor();
  await page.reload();
  await page.locator('.ft-chapters [aria-current][href$="/study/hopper"]').waitFor();
  await practice.click();
  await rows.first().waitFor();
  assert.equal(await practice.getAttribute("aria-current"), "page");
  assert.equal(await rows.count(), total);
  await study.click();
  await page.locator('.ft-study-actions a[href="#/gym/flash-attention/hopper"]').click();
  await page.waitForFunction(() => state.editor?.getValue().includes("TensorDescriptor"));
  // The editor is populated before the asynchronous course navigation mounts.
  // Let the Hopper route finish before opening the saved problem again.
  await page.locator(".cn-top .cn-toc-button").waitFor();
  await page.goto(base + "/#/gym/flash-attention/fa1");
  await page.locator("#draft-notice").waitFor();
  assert.equal(await page.evaluate(() => state.editor.getValue()), "# my draft");
  assert.deepEqual(jobs, []);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1280,390]) await check(browser, process.argv[2], width);
  } finally { await browser.close(); }
})();
