// Check the new topic libraries against public catalog data, including multi-lesson tracks.
// GYMHUB_REFRESHER_ALL=1 also visits every route instead of one per course and all task briefs.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];
const samples = {
  "python":"build_order", "rust":"sensor_order", "cpp":"order_book", "golang":"fare",
  "rattle":"admit_batch",
  "memory-systems":"lru", "slo":"retry_amplification", "consensus":"quorum_size", "chip-design":"worst_slack",
  "computer-architecture":"stall_unit", "digital-design":"round_even", "quantum-computing":"reduced_qubit",
  "llm":"rms_norm", "llm-fundamentals":"kv_capacity", "ml-fundamentals":"split_with_missing", "ml-system-design":"point_in_time_join",
  "usaaio-round-1":"remove_direction", "usaaio-round-2":"group_folds", "pytorch-numpy":"ddp_hang",
  "gpu":"vector_add", "cuda":"pixel_of_thread", "triton":"row_softmax", "gpu-interview":"occupancy_calculator",
  "distributed-gpu":"weighted_gradient", "flash-attention":"normalized_row", "flash-kernels":"forward"
};

async function check(browser) {
  const page = await browser.newPage({viewport:{width:1280, height:860}});
  page.setDefaultTimeout(10000);
  const failures = [];
  page.on("pageerror", e => failures.push(e.message));
  page.on("request", req => {
    if (req.method() === "POST" && /\/api\/(jobs|env\/sessions)/.test(req.url())) failures.push(req.url());
  });
  await page.addInitScript(() => {
    if (location.href === "about:blank") return;
    localStorage.setItem("gymhub:editor", "plain");
    localStorage.setItem("gymhub:view", "simple");
  });
  await page.goto(base + "/#/gyms");
  const {tasks} = await (await page.request.get(base + "/api/env/tasks")).json();
  assert.equal(tasks.length, 26);
  const drawer = page.locator(".refresher-panel[open]");
  const heading = drawer.locator("article h2, .exercise-note h2");
  for (const gym of [...Object.keys(samples), "teams", "terminal", "terminal-bench"]) {
    const env = tasks.filter(t => t.gym === gym);
    const problems = env.length ? env : (await (await page.request.get(base + "/api/gyms/" + gym)).json()).problems;
    const cards = await page.evaluate(async gym => {
      const lib = (await import("/static/refresher-" + gym + ".js")).default;
      return lib.sections.flatMap(group => Object.entries(group.cards).flatMap(([id, card]) =>
        card.aliases.split(" ").map(slug => {
          if (!quickRefresher.button(gym + "/" + slug) || lib.assignment(slug)?.topic !== id ||
              !card.title || !card.rule || !card.trace || !card.pitfall) throw Error(gym + "/" + slug);
          return {slug, track:group.title, lesson:card.lesson, title:card.title, goal:card.goal};
        })));
    }, gym);
    // Coverage comes from the catalog itself: every activity has a card and every card an activity.
    assert.ok(problems.length > 0, gym + " has no activities");
    assert.deepEqual(cards.map(c=>c.slug).sort(), problems.map(p=>p.slug).sort(), gym);
    const bySlug = new Map(problems.map(p => [p.slug,p]));
    for (const card of cards) {
      const {slug, track, lesson, title, goal} = card;
      const key = gym + "/" + slug;
      assert.equal(bySlug.get(slug).track, track, key);
      if (lesson) {
        assert.equal(bySlug.get(lesson)?.kind, "lesson", key);
        assert.equal(bySlug.get(lesson).track, track, key);
      }
      if (!env.length && !process.env.GYMHUB_REFRESHER_ALL && samples[gym] !== slug) continue;
      const route = (env.length ? "task/" : "gym/") + key;
      await page.goto(base + "/#/" + route);
      const button = page.locator('[data-quick-refresher="' + key + '"]');
      if (env.length) {
        // The board can automatically include a task in the current weekly challenge.
        const mode = page.locator("#env-attempt-mode");
        await button.or(mode).first().waitFor();
        if (await mode.count()) await mode.selectOption("practice");
      }
      await button.waitFor();
      assert.equal(await page.locator("[data-quick-refresher]").count(), 1, key);
      await button.evaluate(b => b.click());
      assert.equal(await heading.innerText(), title, key);
      if (goal) assert.equal(await drawer.locator("tbody td:first-child").innerText(), goal, key);
      if (lesson) assert.equal(await drawer.locator('a[target="_blank"]:visible').getAttribute("href"), "#/gym/" + gym + "/" + lesson, key);
      if (slug === "ddp_hang") {
        const search = drawer.getByRole("searchbox");
        await search.fill("compiler guards");
        await drawer.getByText("Compiler guards", {exact:true}).click();
        await drawer.getByText(/A compiled graph has assumptions/).waitFor();
        await drawer.getByRole("button", {name:"This exercise"}).click();
        assert.equal(await heading.innerText(), title);
      }
      await page.keyboard.press("Escape");
      if (gym === "golang" && slug === "fare") {
        const lab = require("../../gymhub/board/static/go-lab/labs.json").fare;
        const box = page.locator("input[name=q-item]");
        const run = page.locator(".go-lab [data-run]");
        await run.click();
        await page.locator(".go-result .bad").waitFor();
        assert.equal(await box.isChecked(), false);
        await page.setViewportSize({width:390, height:844});
        await page.locator("#go-source").fill(lab.solution);
        assert.equal(await page.evaluate(() => readDraft("golang", "fare", "go")?.code), lab.solution);
        await run.click();
        await page.locator(".go-result .good").waitFor();
        assert.equal(await box.isChecked(), true);
        await page.locator("#q-submit").click();
        await page.locator(".q-head .mark.good").waitFor();
        assert.ok(await page.locator(".go-lab").evaluate(el => el.getBoundingClientRect().right <= innerWidth));
        await page.setViewportSize({width:1280, height:860});
      }
    }
  }
  await page.setViewportSize({width:390, height:844});
  await page.goto(base + "/#/gym/pytorch-numpy");
  const shortcuts = page.getByRole("navigation", {name:"Course shortcuts"});
  await shortcuts.getByText("Token classifier project").waitFor();
  assert.match(await page.locator(".course-stats").innerText(), /graded\s+exercises/);
  await shortcuts.getByText("Idioms index").click();
  const download = page.getByRole("link", {name:"Download the idioms notebook"});
  await download.waitFor();
  const trace = page.locator(".tensor-idioms table").first();
  assert(await trace.evaluate(t => getComputedStyle(t.querySelector("th")).whiteSpace === "nowrap" &&
    t.scrollWidth > t.clientWidth && document.documentElement.scrollWidth <= innerWidth));
  const notebook = await page.request.get(base + await download.getAttribute("href"));
  assert.equal((await notebook.json()).nbformat, 4);
  await page.locator('[data-quick-refresher="pytorch-numpy/idioms_lesson"]').click();
  assert.match(await heading.innerText(), /offset trick/);
  await drawer.getByRole("searchbox").fill("batched counting");
  const histogram = drawer.locator("tbody tr").filter({hasText:"Count IDs per row"});
  assert.match(await histogram.innerText(), /bincount[\s\S]*scatter_add_/);
  assert(await drawer.evaluate(d => d.scrollWidth <= d.clientWidth));
  await page.keyboard.press("Escape");
  await page.getByRole("link", {name:"Gather, sort and search", exact:true}).first().click();
  await page.waitForURL("**/#/gym/pytorch-numpy/idiom_select");
  await page.locator('#course-toc .current[href="#/gym/pytorch-numpy/idiom_select"]').waitFor({state:"attached"});
  // A fresh visit shows context. Navigating within a chapter intentionally omits it.
  await page.goto("about:blank");
  await page.goto(base + "/#/gym/pytorch-numpy/packed_sums");
  await page.locator('[data-quick-refresher="pytorch-numpy/packed_sums"]').waitFor();
  await page.locator(".cn-top").waitFor();
  assert.match(await page.locator(".chapter-opening").innerText(), /sequence boundaries/);
  assert.match(await page.locator("#tab-statement").innerText(), /second sequence end/);
  await page.goto(base + "/#/gym/usaaio-round-2/shifted_boundary");
  await page.locator('[data-quick-refresher="usaaio-round-2/shifted_boundary"]').click();
  assert.match(await heading.innerText(), /odds/);
  await drawer.getByRole("button",{name:"NumPy & PyTorch"}).click();
  await drawer.getByRole("button",{name:"← USAAIO Round 2"}).click();
  assert.match(await heading.innerText(), /odds/);
  assert(await drawer.evaluate(d => d.scrollWidth <= d.clientWidth));
  await page.keyboard.press("Escape");

  // No session or workspace is created. Simulate a task being offered in both modes.
  await page.route("**/api/env/tasks/terminal/log_report", async route => {
    const response = await route.fetch();
    const data = await response.json();
    data.week = {competition_id:"week", title:"Mock week"};
    await route.fulfill({response, json:data});
  });
  await page.goto(base + "/#/task/terminal/log_report");
  const mode = page.locator("#env-attempt-mode");
  await mode.waitFor();
  await page.keyboard.press("Alt+Shift+r");
  assert.equal(await drawer.count(), 0);
  await mode.selectOption("practice");
  await page.keyboard.press("Alt+Shift+r");
  assert.match(await heading.innerText(), /Log aggregation/);
  await page.keyboard.press("Escape");
  await mode.selectOption("challenge");
  assert.equal(await page.locator("[data-quick-refresher], .refresher-panel").count(), 0);
  assert.deepEqual(failures, []);
}

(async () => {
  const browser = await chromium.launch();
  try { await check(browser); } finally { await browser.close(); }
})();
