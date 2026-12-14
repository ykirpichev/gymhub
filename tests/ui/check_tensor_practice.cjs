// Interactive practice needs no grading runner or account writes.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width,height:900},colorScheme:width < 500 ? "dark" : "light"});
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror", e=>errors.push(e.message));
  await page.route("**/*", route=>{
    if (["GET","HEAD"].includes(route.request().method())) return route.continue();
    errors.push(route.request().url());
    return route.abort();
  });
  const shot = async name => {
    assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth),name+" overflows");
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/tensor-"+name+width+".png"});
  };
  const board = page.locator(".tensor-board");
  const input = page.locator("#skill-answer");
  const feedback = page.locator(".plan-feedback");
  const go = async (topic,level=1,seed=123)=>{
    await page.goto(base+"/#/plans/practice/"+topic+"/"+level+"/"+seed);
    await board.waitFor();
    await shot(topic);
  };
  const submit = async value => {
    if (value !== undefined) await input.fill(value);
    await input.press("Enter");
  };
  await page.clock.setFixedTime(new Date("2026-01-05T12:00:00"));
  await page.goto(base+"/#/gym/pytorch-numpy");
  await page.locator('[data-focus="PyTorch"]').click();
  await shot("course");
  await page.locator(".tensor-entry .primary").click();
  await page.waitForURL("**/practice/autograd/1/*");
  await board.getByRole("button",{name:/loss/}).press("Enter");
  assert.match(await board.locator("output").innerText(),/slope/);
  await page.getByText("Get a hint",{exact:true}).click();
  assert.equal(await page.evaluate(()=>studySkills.read().length),0);
  await page.locator(".tensor-levels a").nth(1).click();
  await page.waitForURL("**/autograd/2/*");
  await go("autograd",2);
  const x = Number((await board.locator("button").nth(1).textContent()).slice(1));
  await submit(String(2*x));
  assert.match(await feedback.innerText(),/dx\/dw/);
  assert(!await feedback.locator("details b").count());
  await submit();
  assert.equal(await page.evaluate(()=>studySkills.read()[0].count),1);
  await page.goto(base+"/#/plans/map");
  await page.reload();
  await page.locator('[data-focus="PyTorch"][aria-pressed="true"]').waitFor();
  await page.locator(".skill-focus h2").filter({hasText:"Autograd"}).waitFor();
  await go("autograd",2);
  await submit("24");
  await page.getByText("Try a detached target →").click();
  await page.waitForURL("**/detach");
  await page.reload();
  await board.getByRole("button",{name:/constant/}).click();
  await submit();
  await feedback.filter({hasText:"Correct"}).waitFor();
  await page.goto(base+"/#/plans/map");
  await page.locator('[data-focus="NumPy"]').click();
  assert.match(await page.locator(".skill-focus h2").innerText(),/Shapes/);
  await go("indexing");
  await board.locator('[data-cell="8"]').click();
  assert.equal(await input.inputValue(),"8");
  await submit();
  await feedback.filter({hasText:"Next recall"}).waitFor();
  const firstDate = await feedback.locator("p.small").innerText();
  await go("indexing",1,12345);
  await submit("1");
  assert.equal(await feedback.locator("p.small").innerText(),firstDate);
  await page.clock.setFixedTime(new Date("2026-01-06T12:00:00"));
  await page.goto(base+"/#/plans/map");
  await page.locator(".skill-reason").filter({hasText:"revisit"}).waitFor();
  assert.equal(await page.locator(".skill-focus h2").innerText(),"Indexing");
  await page.locator(".skill-focus .primary").click();
  await page.waitForURL("**/indexing/2/*");
  const expected = await page.evaluate(async () => (await import("/static/study-practice.js")).generate("indexing",2,Number(location.hash.split("/").at(-1))).answer);
  await submit(String(expected));
  assert.match(await feedback.locator("p.small").innerText(),/Jan 9/);
  await go("broadcast");
  await board.locator("[data-fail]").click();
  assert.equal(await input.inputValue(),"incompatible");
  await board.locator("[data-clear]").click();
  await board.locator("[data-axis]").first().click();
  await board.locator("[data-axis]").last().click();
  await board.locator("[data-undo]").click();
  await board.locator("[data-axis]").last().click();
  await submit();
  await feedback.filter({hasText:"Correct"}).waitFor();
  await shot("success");
  const translate = page.locator(".tensor-translate");
  await translate.locator("summary").click();
  await translate.getByText("cat",{exact:true}).click();
  await translate.locator(".incorrect").filter({hasText:"Concatenation"}).waitFor();
  await translate.getByText("add",{exact:true}).click();
  await translate.getByText(/PyTorch result/).waitFor();
  await shot("translation");
  await page.locator("#scratch textarea").fill("draft = 1");
  await translate.locator("[data-copy]").click();
  assert.match(await page.locator("#scratch textarea").inputValue(),/^draft = 1\n\nimport torch[\s\S]*torch.add/);
  await page.locator("[data-experiment]").click();
  assert(await page.locator("#scratch textarea").evaluate(el=>el === document.activeElement));
  await page.locator(".drill footer a").click();
  await page.locator(".tensor-lesson a[href$='/einsum']").click();
  await board.waitFor();
  for (const topic of ["einsum","attention"]) {
    await go(topic,3);
    await board.locator("button").first().click();
    assert.match(await input.inputValue(),/^\(\d+\)$/);
  }
  for (const topic of ["strides","shapes"]) {
    await go(topic,3,9876);
    await board.locator(".tensor-switch button").last().click();
    await board.locator("[data-cell]").first().click();
    assert.match(await board.locator("output").innerText(),/x\[.*offset/);
  }
  await go("accumulation",1);
  for (const term of await board.locator("[data-term]").all()) await term.click();
  await submit();
  await feedback.filter({hasText:"Correct"}).waitFor();
  await translate.locator("summary").click();
  await translate.getByText("terms[start:].sum()",{exact:true}).click();
  await translate.getByText(/NumPy result/).waitFor();
  await go("batching",3);
  for (const term of await board.locator("[data-term]").all()) await term.click();
  await board.locator("select").selectOption({index:1});
  await submit();
  await feedback.filter({hasText:"Correct"}).waitFor();
  // Only the first valid check sets confidence. Reload keeps evidence of help.
  await go("strides",2);
  const confidence = page.locator("#skill-confidence");
  await page.locator("[data-hint]").click();
  // Exercise the real frame with a local mock of the downloadable runtime.
  await page.route("**/static/scratch-worker.js",route=>route.fulfill({contentType:"text/javascript",
    body:'onmessage = () => postMessage({output:"example output"})'}));
  await page.locator("#scratch-run").click();
  await page.locator("#scratch-output").filter({hasText:"example output"}).waitFor();
  await page.reload();
  await confidence.selectOption("sure");
  await submit("oops");
  assert(await confidence.isEnabled());
  await submit("99,99");
  await feedback.filter({hasText:"felt confident"}).waitFor();
  await page.goto(base+"/#/plans/map");
  await page.locator(".skill-reason").filter({hasText:"felt confident"}).waitFor();
  await go("strides",2);
  assert(await confidence.isDisabled());
  assert.equal(await confidence.inputValue(),"sure");
  const strides = await page.evaluate(async () => (await import("/static/study-practice.js")).generate("strides",2,123).answer);
  await submit(strides.join(","));
  await feedback.filter({hasText:"Correct"}).waitFor();
  await page.goto(base+"/#/plans/map/strides");
  const recent = page.locator(".skill-history");
  await recent.locator("summary").click();
  assert.match(await recent.innerText(),/Jan 6, 2026[\s\S]*Corrected on retry[\s\S]*Confident · Hint used · Scratchpad output seen/);
  await shot("history");
  await page.clock.setFixedTime(new Date("2026-01-09T12:00:00"));
  await go("indexing",3,318);
  await confidence.selectOption("unsure");
  const index = await page.evaluate(async () => (await import("/static/study-practice.js")).generate("indexing",3,318).answer);
  await submit(String(index));
  await feedback.filter({hasText:"Right while unsure"}).waitFor();
  assert.match(await feedback.locator("p.small").innerText(),/Jan 10/);
  await page.goto(base+"/#/plans/map/indexing");
  await page.locator(".skill-reason").filter({hasText:"right while unsure"}).waitFor();
  await recent.locator("summary").click();
  assert.match(await recent.innerText(),/Correct\s+Unsure/);
  // Course hints go through the usual reveal action. Intercept both writes.
  let hints = 0;
  await page.route("**/problems/broadcast_shape_answer/answer", route=>
    route.fulfill({json:{ok:false,feedback:"Try again."}}));
  await page.route("**/api/jobs", route=>{
    assert.equal(route.request().postDataJSON().action,"hint");
    hints++;
    return route.fulfill({json:{}});
  });
  await page.goto(base+"/#/gym/pytorch-numpy/broadcast_shape_answer");
  await page.locator("#q-answer").fill("1,2");
  await page.locator("#q-submit").click();
  const hint = page.locator("#q-result button").filter({hasText:"Get a hint"});
  await hint.waitFor();
  assert.equal(hints,0);
  await hint.click();
  await page.locator("#q-tab-hints h4").first().waitFor();
  await page.locator("#q-result a[href$='/practice/broadcast']").click();
  await board.waitFor();
  assert.equal(hints,1);
  assert.deepEqual(errors,[]);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1200,390]) await check(browser,width); }
  finally { await browser.close(); }
})();
