const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];

async function verify(browser,width,guest) {
  const page = await browser.newPage({viewport:{width,height:920},colorScheme:guest ? "dark":"light"});
  const errors = [];
  page.on("pageerror",err=>errors.push(err.message));
  page.setDefaultTimeout(7000);
  await page.route("**/*",route=>{
    if (["GET","HEAD"].includes(route.request().method())) return route.continue();
    errors.push(route.request().url());
    return route.abort();
  });
  const plans = base+(guest ? "/guest":"") + "#/plans";
  const shot = async name=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth),name+" overflow");
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/debug-"+name+width+".png"});
  };
  await page.goto(plans+"/map/broadcast");
  await page.getByText("Debug a case").click();
  const guess = page.locator(".case-guess");
  const result = page.locator(".case-stage .plan-feedback");
  const history = ()=>page.evaluate(()=>studySkills.read());
  await guess.fill("1+1");
  await guess.press("Enter");
  assert.equal((await history()).length,0);
  await guess.fill("8");
  await guess.press("Enter");
  await result.filter({hasText:"Try again"}).waitFor();
  await guess.press("Enter");
  assert.equal((await history())[0].count,1);
  await page.locator(".case-actions [data-hint]").click();
  await page.reload();
  await page.locator(".case-hint").waitFor();
  await guess.fill("3");
  await guess.press("Enter");
  const next = page.locator(".case-stage [data-next]");
  await next.click();
  await shot("why");
  await page.reload();
  const submit = page.locator(".case-actions button.primary");
  const choose = async text=>{
    await page.locator("fieldset label").filter({hasText:text}).click();
    await submit.click();
  };
  await choose("offset varies by column");
  await next.click();
  await choose("offset.sum()");
  await result.filter({hasText:"total of both offsets"}).waitFor();
  await choose("offset[:, None]");
  await next.click();
  await choose("[4, 4]");
  await result.filter({hasText:"Both versions print 4"}).waitFor();
  await choose("[-2, 5]");
  await next.click();
  await page.locator(".case-result h2").filter({hasText:"1 of 4"}).waitFor();
  const marks = await history();
  assert.deepEqual(marks.map(x=>[x.first,x.ok,x.topic]),[[false,true,"broadcast"]]);
  const tests = page.locator(".case-tests");
  await tests.getByText("4 of 4 tests pass").waitFor();
  await tests.locator('[data-input="2"]').click();
  await page.locator('.case-compare input[value="1"]').check();
  await tests.getByText("2 of 4 tests pass").waitFor();
  assert.equal(await tests.getByText("Fail").count(),2);
  await page.locator(".case-values").filter({hasText:"hides the original bug"}).waitFor();
  await tests.locator('[data-input="3"]').click();
  await page.locator(".case-values").filter({hasText:"selected fix fails here"}).waitFor();
  assert.match(await page.locator(".case-source").innerText(),/\[-2, 5\]/);
  await shot("fixes");
  await page.locator("[data-copy]").click();
  assert.match(await page.locator("#scratch textarea").inputValue(),/offset\[None, :\]/);
  await page.locator("[data-replay]").click();
  await guess.fill("3");
  await guess.press("Enter");
  await next.waitFor();
  assert.deepEqual(await history(),marks);
  await page.goto(plans+"/debug");
  await page.locator(".case-row").first().waitFor();
  assert.equal(await page.locator(".case-row").count(),6);
  await shot("list");
  const data = await page.evaluate(async()=> (await import("/static/tensor-cases.js")).cases);
  for (const item of data.slice(1)) {
    await page.goto(plans+"/debug/"+item.id);
    await guess.fill(String(item.tests[0][1][0]));
    await guess.press("Enter");
    await next.click();
    for (const answer of [item.cause[0][0],item.patches[0][0],item.tests[3][0]]) {
      await choose(answer);
      await next.click();
    }
    await page.locator(".case-result h2").filter({hasText:"4 of 4"}).waitFor();
    await tests.scrollIntoViewIfNeeded();
    for (const patch of [1,2,0]) {
      await page.locator('.case-compare input[value="'+patch+'"]').check();
      const passes = item.tests.filter(([,v])=>v[patch+1] === v[1]).length;
      assert.equal(await tests.locator("caption").innerText(),passes+" of 4 tests pass");
    }
    await shot(item.id);
  }
  assert.equal((await history()).length,6);
  await page.goto(plans+"/debug");
  await page.getByText("6 of 6 cases complete").waitFor();
  assert.deepEqual(errors,[]);
  await page.close();
}

(async()=>{
  const browser = await chromium.launch();
  try {await verify(browser,1200,false);await verify(browser,390,true);}
  finally {await browser.close();}
})();
