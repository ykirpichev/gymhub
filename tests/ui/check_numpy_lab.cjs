const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width,height:900},colorScheme:width===390?"dark":"light"});
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on("pageerror", e=>errors.push(e.stack));
  page.on("request", r=>{if (r.method()!=="GET" && r.url().startsWith(base)) errors.push(r.url());});
  const el = s => page.locator(s);
  const go = async route => {
    await page.goto(base+"/#/plans/numpy"+route);
    await el(route ? ".np-task" : ".np-hero").waitFor();
  };
  const shot = async name => {
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+" overflows "+width);
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/lab-"+name+width+".png", fullPage:true});
  };
  await page.goto(base);
  await el("#learning-goal").fill("numpy");
  await el(".goal-form button").click();
  await el(".goal-drills a[href='#/plans/numpy']").click();
  await el(".np-hero").waitFor();
  await shot("start");
  await el('.np-library a[href="#/plans/numpy/sliding-windows"]').click();
  const demo = el(".windows");
  await demo.waitFor();
  const shape = demo.locator(".window-shape");
  const position = demo.getByRole("slider");
  const cells = selector => demo.locator(selector).allTextContents();
  assert.equal(await shape.textContent(), "(3, 4, 2, 2)");
  await demo.getByRole("button", {name:"Next window"}).click();
  assert.deepEqual(await cells(".input-grid .inside"), ["2", "3", "7", "8"]);
  assert.deepEqual(await cells(".patch-grid span"), await cells(".input-grid .inside"));
  assert.equal(await demo.locator(".window-slice").textContent(), "out[0, 1] = x[0:2, 1:3]");
  await shot("patch");
  await demo.getByLabel("Step").selectOption("2");
  assert.equal(await shape.textContent(), "(2, 2, 2, 2)");
  assert.match(await demo.locator(".window-numpy").textContent(), /\[::2, ::2\]/);
  await position.press("End");
  assert.deepEqual(await cells(".patch-grid span"), ["13", "14", "18", "19"]);
  await demo.getByLabel("Slide over").selectOption("row");
  assert.equal(await shape.textContent(), "(4, 2, 2)");
  assert.match(await demo.locator(".window-torch").textContent(), /x\.unfold\(1, 2, 2\)/);
  await demo.getByRole("button", {name:"Play"}).click();
  await demo.locator(".window-index").getByText("out[0, 1]", {exact:true}).waitFor();
  await demo.getByRole("button", {name:"Pause"}).click();
  await demo.getByLabel("Width").selectOption("3");
  assert.equal(await shape.textContent(), "(4, 2, 3)");
  await demo.getByLabel("Slide over").selectOption("both");
  await demo.getByLabel("Height").selectOption("3");
  assert.equal(await shape.textContent(), "(1, 2, 3, 3)");
  await el(".np-detail header a").first().click();
  await el(".np-hero").waitFor();
  await page.getByLabel("Practice format").selectOption("Mini project");
  assert.equal(await el(".np-library a:visible").count(),3);
  await el(".np-hero a").click();
  await el('[data-dimension="1"]').selectOption("5");
  await el('[data-dimension="3"]').selectOption("4");
  assert.match(await el(".np-readout").innerText(),/conflict/);
  await el('[data-dimension="1"]').selectOption("1");
  assert.equal(await el(".np-c button").count(),12);
  await el(".np-c button").last().click();
  assert.match(await el(".np-readout").innerText(),/3 \+ 13 = 16/);
  await shot("explore");
  await el(".np-actions button").click();
  const input = page.getByLabel("Prediction");
  await input.fill("0");
  await el(".np-task form button").click();
  await el(".np-miss").waitFor();
  const missed = page.url();
  await el(".np-feedback [data-book-link]").click();
  await el(".book-entries a.primary").first().click();
  await input.waitFor();
  assert.equal(page.url(),missed);
  const dims = (await el(".np-task pre").innerText()).match(/\d+/g);
  await input.fill(dims[0]+","+dims.at(-1));
  await el(".np-task form button").click();
  await el(".np-pass .primary").click();
  await el("[data-editor] textarea").waitFor();
  await shot("debug");
  if (width>800 && process.env.GYMHUB_LAB_PYTHON) {
    const run = async code => {
      if (code) await el("[data-editor] textarea").fill(code);
      await el("[data-run]").click();
      await page.waitForFunction(()=>document.querySelector("[data-run]").textContent!=="Stop",null,{timeout:100000});
      assert.equal(await el("[data-status]").textContent(),"");
      if (code) assert(await el(".np-pass").isVisible(),await el(".np-feedback").innerText()+" "+errors.join(" "));
    };
    await run();
    assert.match(await el(".np-miss").innerText(),/shape/);
    await run("def solve(pred, labels):\n    return (pred[:,0] - labels)**2");
    await el(".np-pass .primary").click();
    await page.waitForURL("**/numpy/distance");
    await el(".np-detail h1").filter({hasText:"Pairwise distances"}).waitFor();
    const distance = "def solve(x,y):\n    return ((x[:,None,:]-y)**2).sum(-1)";
    await run(distance);
    await el(".np-pass .primary").click();
    await page.waitForURL("**/numpy/speed-distance");
    await el(".np-detail h1").filter({hasText:"Race the distance loop"}).waitFor();
    await run(distance);
    await el(".np-race").waitFor();
    await shot("race");
    await el(".np-pass .primary").click();
    await input.waitFor();
    const n = +(await el(".np-task pre").innerText()).match(/ones\(\((\d+),/)[1];
    await input.fill(String(n*n));
    await el(".np-task form button").click();
    await el(".np-pass .primary").click();
    await el(".np-hero").getByText("6 of 6 complete").waitFor();
    await go("/image");
    await run("def solve(image):\n    return np.lib.stride_tricks.sliding_window_view(image,(3,3)).mean((2,3))");
    assert.equal(await el(".np-images figure").count(),2);
    await shot("blur");
  }
  await go("/mastery/broadcast/1/7");
  assert.match(await el(".np-task pre").innerText(), /arange\(1, 11\)/);
  await input.fill("110");
  await el(".np-task form button").click();
  assert.match(await el(".np-miss").innerText(), /stops before 11.*10 rows × 10 columns = 100/);
  await input.fill("100");
  await el(".np-task form button").click();
  await el(".np-pass").waitFor();
  assert(await input.isDisabled());
  await go("/slice/indexing/2/0");
  await page.getByLabel("Row slice").selectOption("1");
  await page.getByLabel("Column slice").selectOption("1");
  await el(".np-task form button").click();
  await el(".np-pass").waitFor();
  await shot("slice");
  await go("");
  await el(".np-today a").first().click();
  await input.waitFor();
  const daily = page.url();
  await page.reload();
  await input.waitFor();
  assert.equal(page.url(), daily);
  const expected = await page.evaluate(async () => {
    const {generate} = await import("/static/study-practice.js");
    const [topic,level,seed] = location.hash.split("/").slice(-3);
    return String(generate(topic,Number(level),Number(seed)).answer);
  });
  await input.fill(expected);
  await el(".np-task form button").click();
  await el(".np-pass .primary").click();
  await el(".np-today").getByText(/Daily challenge · Complete/).waitFor();
  if (width===390) await page.clock.install();
  await go("/interview");
  await el("[data-start]").click();
  assert(await el("[data-editor] textarea").isVisible());
  await shot("interview");
  if (width===390) {
    await page.clock.fastForward(601000);
    await el("[data-status]").filter({hasText:"Time is up"}).waitFor();
    assert(await el("[data-run]").isDisabled());
    await el("[data-start]").click();
    assert(await el("[data-run]").isEnabled());
  }
  if (width>800 && process.env.GYMHUB_LAB_PYTHON) {
    await el("[data-editor] textarea").fill("def solve(x,centers):\n    return ((x[:,None,:]-centers)**2).sum(-1).argmin(1)");
    await el("[data-run]").click();
    await el("#np-follow").waitFor({timeout:95000});
    await el("#np-follow").fill("512");
    await el(".np-task form button").click();
    await el(".np-pass").waitFor();
    await go("/attention");
    await el(".np-detail h1").filter({hasText:"Causal attention"}).waitFor();
    await el("[data-editor] textarea").fill("def solve(q,k,v):\n    scores = q@k.T/np.sqrt(q.shape[1])\n    scores = np.where(np.tri(len(q)), scores, -np.inf)\n    p = np.exp(scores-scores.max(1,keepdims=True))\n    return (p/p.sum(1,keepdims=True)) @ v");
    await el("[data-run]").click();
    await el("#np-follow").waitFor({timeout:95000});
    await el("#np-follow").fill("5");
    await el(".np-task form button").click();
    await el(".np-miss").waitFor();
    await el("#np-follow").fill("3.5");
    await el(".np-task form button").click();
    await el(".np-pass").waitFor();
  }
  await go("");
  await el(".np-today a").first().click();
  await input.waitFor();
  assert.equal(page.url(),daily);
  if (width!==390) {
    await el('[data-nav="gyms"]').click();
    await el("#task-format").selectOption("Skill round");
    assert.equal(await el(".task-card").count(),4);
    for (const [slug,answers] of Object.entries({"torch-grad":[1,0,1], "ml-threshold":[0,1,0], "algo-bound":[1,0,1], "gpu-layout":[0,1,0]})) {
      await el('a[href="#/tasks/drill/'+slug+'"]').click();
      for (const answer of answers) {
        await el('[data-choice="'+answer+'"]').click();
        await el("#drill-turn .primary").click();
      }
      assert.match(await el(".drill-result h2").innerText(), /3 of 3/);
      await shot(slug);
      await el(".agent-drill header a").click();
      await el("#task-format").waitFor();
    }
  }
  assert.deepEqual(errors,[]);
  await page.close();
}
(async () => {
  const browser = await chromium.launch();
  try {for (const width of [1260,390,320]) await check(browser,width);}
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
