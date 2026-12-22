// Check the original pilot's opening states and exercise every Algo route in the current catalog.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];
const pilot = {
  algo: {
    grid_shortest_path:["Breadth-first"], dijkstra:["Dijkstra"], course_schedule:["Directed dependencies","Topological"],
    critical_path:["Directed dependencies","Critical path"], union_find:["Union-find"],
    percolation_step:["Connected components","Union-find"], kruskal_mst:["Spanning trees","Kruskal"],
    prim_mst:["Prim"], max_spacing_clusters:["Spanning trees","Single-linkage"],
    lru_cache:["Least recently"], prefix_cache:["LRU with a capacity"], prefix_suggestions:["Prefix lookup"],
    autocomplete_ranked:["Prefix lookup","Ranked autocomplete"], bpe_train:["Byte-pair"],
    blocklist_aho_corasick:["Aho"], prompt_suffix_trie:["Suffix trie"], suffix_array_lcp:["Suffix array"],
    corpus_repeats:["What are you indexing","Repeated substrings"], memorized_span_automaton:["Suffix automaton"],
    inverse_bwt:["Burrows"], log_pattern_match:["Pattern matching","NFA"],
  },
  "ml-fundamentals": {
    specificity_calc:["Read a confusion matrix","Sensitivity"], precision_recall_calc:["Read a confusion matrix","Precision"],
    imbalance_metrics:["Class balance","Precision"], roc_multiclass:["Scores and thresholds","ROC"],
    kfold_practice:["What is being estimated","Cross-validation"], confusion_fill:["Read a confusion matrix","Precision"],
  },
  "pytorch-numpy": {
    broadcast_shape_answer:["Broadcast shapes"], broadcast_bug:["Keep it 2D"], einsum_match:["Read einsum labels"],
    pairwise_sq_dists:["Add an axis"], einsum_attention:["Read einsum labels"],
  },
};

async function check(browser, width, ide = false) {
  const page = await browser.newPage({viewport:{width,height:850}, colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(9000);
  const errors = [], requests = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("request", req => {
    requests.push(req.url());
    if (req.url().includes("/api/jobs") && req.method() === "POST") errors.push("Unexpected submission");
  });
  await page.addInitScript(ide => {
    localStorage.setItem("gymhub:editor", ide ? "full" : "plain");
    localStorage.setItem("gymhub:view", ide ? "ide" : "simple");
  }, ide);
  const drawer = page.getByRole("dialog", {name:"Quick refresher"});
  const search = drawer.getByRole("searchbox");
  const heading = drawer.locator("h2");
  const button = page.getByRole("button", {name:"Quick refresher",exact:true});
  const go = async key => {
    await page.goto(base + "/#/gym/" + key);
    await page.locator('[data-quick-refresher="' + key + '"]').waitFor();
    assert.equal(await button.count(), 1);
  };
  const shot = async label => {
    await page.waitForFunction(el => el.scrollWidth <= el.clientWidth && document.documentElement.scrollWidth <= innerWidth,
      await drawer.elementHandle());
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({
      path:process.env.GYMHUB_UI_SCREENSHOTS + "/quick-" + label + width + ".png"
    });
  };
  await go("algo/grid_shortest_path");
  // A runner may have an empty file in the IDE.
  await page.waitForFunction(() => state.editor?.getModel());
  assert(!requests.some(url => url.includes("refresher-algo.js")));
  await page.evaluate(() => state.editor.setValue("# my draft"));
  await page.keyboard.press("Alt+Shift+r");
  await heading.filter({hasText:"Breadth-first"}).waitFor();
  assert(!requests.some(url => url.includes("refresher-metrics.js")));
  await shot("bfs");
  await drawer.locator("summary").click();
  assert.match(await drawer.locator("details code").textContent(), /queue/);
  assert.match(await drawer.locator(".syntax code").textContent(), /popleft/);
  if (ide) {
    // Cover the preview with the reference while keeping the active code editor usable.
    await page.keyboard.press("Escape");
    await page.locator("#ide-side-problems").click();
    await page.locator('.ide-node.file[data-slug="grid_shortest_path"][data-lang="cpp"]').click();
    await page.locator('[data-language="cpp"][data-quick-refresher]').waitFor();
    await button.click();
    await drawer.locator(".syntax code").filter({hasText:"q.front"}).waitFor();
    await shot("cpp");
    await page.keyboard.press("Escape");
    await page.locator('.ide-tree-track[data-track="Deep dive: string indexes"]').click();
    await page.locator('.ide-node.exercise[data-slug="prompt_suffix_trie"]').click();
    await page.locator('[data-quick-refresher="algo/prompt_suffix_trie"]').waitFor();
    await page.locator('.ide-node.file[data-slug="grid_shortest_path"][data-kind="problem"]').click();
    await button.click();
    await heading.filter({hasText:"Suffix trie"}).waitFor();
    await page.locator('.ide-tab[data-tab="grid_shortest_path/python"]').click();
    await heading.filter({hasText:"Breadth-first"}).waitFor();
    assert.equal(await page.evaluate(() => state.editor.getValue()), "# my draft");
    assert.deepEqual(errors, []);
    return page.close();
  }
  if (width > 900) {
    await page.selectOption("#lang", "rust");
    assert.match(await drawer.locator(".syntax code").textContent(), /pop_front/);
    await page.selectOption("#lang", "python");
    await drawer.locator("select").selectOption("cpp");
    assert.equal(await page.inputValue("#lang"), "python");
  }
  await search.fill("fewest steps");
  await drawer.getByRole("button",{name:/Breadth-first/}).click();
  await search.fill("trie");
  await search.press("Enter");
  await heading.filter({hasText:"Trie · shared"}).waitFor();
  await drawer.getByRole("button",{name:/Suffix trie/}).click();
  await heading.filter({hasText:"Suffix trie"}).waitFor();
  await search.fill("substring");
  await drawer.getByRole("button",{name:/Suffix trie/}).click();
  assert.match(await drawer.locator("article").innerText(), /aba/);
  await shot("suffix");
  await search.fill("zzzz");
  await drawer.getByText(/No matches/).waitFor();
  await drawer.getByRole("button",{name:"All topics"}).click();
  assert.equal(await drawer.locator(".chapter").count(), 21);
  await drawer.getByText("Hash maps, caches and tries", {exact:true}).click();
  await drawer.getByRole("button",{name:/Trie · shared/}).click();
  await drawer.getByRole("button",{name:"This exercise"}).click();
  await search.fill("dijkstra");
  await page.keyboard.press("Escape");
  await drawer.waitFor({state:"hidden"});
  await button.click();
  assert.equal(await search.inputValue(), "dijkstra");
  assert.equal(await page.evaluate(() => state.editor.getValue()), "# my draft");
  await page.goto(base + "/#/review/algo/grid_shortest_path");
  await page.locator(".review-note").waitFor();
  await page.keyboard.press("Alt+Shift+r");
  assert.equal(await button.count(), 0);
  assert.equal(await drawer.count(), 0);
  await go("algo/repeated_tokens_mo");
  await button.click();
  await heading.filter({hasText:"Maintaining a range count"}).waitFor();
  assert.doesNotMatch(await drawer.locator("article").innerText(), /Mo’s algorithm/);
  await drawer.getByRole("button", {name:/Show suggested method/}).click();
  await heading.filter({hasText:"Mo’s algorithm"}).waitFor();
  await shot("mo");
  await search.fill("binary indexed tree");
  await search.press("Enter");
  await heading.filter({hasText:"Fenwick tree"}).waitFor();
  await drawer.getByRole("button", {name:"All topics"}).click();
  await shot("topics");
  await page.keyboard.press("Escape");
  await drawer.waitFor({state:"hidden"});
  await go("ml-fundamentals/precision_recall_calc");
  const answer = page.locator("#q-answer");
  await answer.fill("0.123");
  await answer.press("Alt+Shift+r");
  await heading.waitFor();
  assert.doesNotMatch(await drawer.locator("article").innerText(), /24\/31/);
  await shot("matrix");
  await page.keyboard.press("Escape");
  await drawer.waitFor({state:"hidden"});
  await page.waitForFunction(() => document.activeElement.id === "q-answer");
  assert.equal(await answer.inputValue(), "0.123");

  if (width > 900) {
    await button.click();
    const [lesson] = await Promise.all([
      page.waitForEvent("popup"),
      drawer.getByRole("link", {name:/lesson/}).click()
    ]);
    await lesson.locator(".q-statement").waitFor();
    assert(lesson.url().endsWith("/#/gym/ml-fundamentals/evaluation_lesson"));
    await lesson.close();
    const {problems} = await (await page.request.get(base + "/api/gyms/algo")).json();
    const lessons = new Map(problems.filter(p => p.kind === "lesson").map(p => [p.track,p.slug]));
    assert.equal(lessons.size, 21);
    assert.equal(problems.filter(p => p.kind === "code").length, 105);
    const algo = Object.fromEntries(problems.map(p => [p.slug, pilot.algo[p.slug] || []]));
    for (const [gym, tasks] of Object.entries({...pilot, algo})) {
      for (const [slug, [first, deeper]] of Object.entries(tasks)) {
        await go(gym + "/" + slug);
        await button.click();
        await search.waitFor();
        assert.equal(await search.inputValue(), "", slug);
        const lessonLink = drawer.locator('a[target="_blank"]:visible');
        if (gym === "pytorch-numpy") {
          assert.equal(await drawer.locator("tbody tr td:first-child").innerText(), first);
          await drawer.getByRole("button", {name:"Essentials"}).click();
          await drawer.getByRole("button", {name:"This exercise"}).click();
          assert.equal(await drawer.locator("tbody tr td:first-child").innerText(), first);
        } else {
          const opening = await heading.innerText();
          assert(opening && (!first || opening.startsWith(first)), slug);
          if (gym === "algo") {
            const {track} = problems.find(p => p.slug === slug);
            assert.equal(await lessonLink.getAttribute("href"), "#/gym/algo/" + lessons.get(track), slug);
            assert(await drawer.locator("article pre").first().innerText(), slug);
            if (slug === "sweep_configs") assert(await drawer.locator("select").isDisabled());
          }
          if (deeper || await drawer.locator(".suggest").count()) {
            await drawer.locator(".suggest").click();
            const method = await heading.innerText();
            assert(method !== opening && (!deeper || method.startsWith(deeper)), slug);
            if (gym === "algo") {
              const {track} = problems.find(p => p.slug === slug);
              assert.equal(await lessonLink.getAttribute("href"), "#/gym/algo/" + lessons.get(track), slug);
            }
            await drawer.getByRole("button", {name:"This exercise"}).click();
            assert.equal(await heading.innerText(), opening);
          }
        }
        assert((await lessonLink.getAttribute("href")).startsWith("#/gym/" + gym + "/"));
        await drawer.getByRole("button",{name:"Close quick refresher"}).click();
      }
    }
    await page.evaluate(() => localStorage.setItem("gymhub:refresher-pilot","off"));
    await page.goto(base + "/#/gym/algo/grid_shortest_path");
    await page.locator("#editor textarea").waitFor();
    assert.equal(await button.count(), 0);
    await go("pytorch-numpy/pairwise_sq_dists");
    await button.click();
    await drawer.getByText("Inspect shape",{exact:true}).waitFor();
  }
  assert.deepEqual(errors, []);
  await page.close();
}

async function checkRecovery(browser) {
  const page = await browser.newPage();
  page.setDefaultTimeout(9000);
  await page.addInitScript(() => localStorage.setItem("gymhub:editor", "plain"));
  // Keep the failed URL unavailable, as in browsers that cache a failed module load.
  await page.route("**/refresher-algo.js", route => route.abort());
  await page.goto(base + "/#/gym/algo/prefix_suggestions");
  await page.getByRole("button", {name:"Quick refresher", exact:true}).click();
  await page.getByText("Course basics").waitFor();
  await page.getByRole("button", {name:"Retry", exact:true}).click();
  await page.getByRole("heading", {name:"Prefix lookup", exact:true}).waitFor();
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    await checkRecovery(browser);
    await check(browser, 1280);
    await check(browser, 390);
    await check(browser, 1440, true);
  } finally {await browser.close();}
})();
