// Run against a local board seeded with the Rattle course. No compute jobs are submitted.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const {readFile} = require("node:fs/promises");

async function check(browser, base) {
  const page = await browser.newPage();
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const submissions = [];
  let finishStop;
  const stopped = new Promise(resolve => { finishStop = resolve; });
  await page.route("**/api/jobs/example-3/cancel", route => {
    finishStop();
    return route.fulfill({json:{ok:true}});
  });
  await page.route("**/api/jobs", route => {
    submissions.push(route.request().postDataJSON());
    if (submissions.length === 4) return route.fulfill({status:503, json:{detail:"No Modal lesson runner is online."}});
    return route.fulfill({json:{id:"example-" + submissions.length}});
  });
  await page.route("**/api/jobs/example-*/events", async route => {
    if (submissions.length === 3) {
      await stopped;
      return route.fulfill({contentType:"text/event-stream", body:'data: {"status":"cancelled"}\n\n'});
    }
    const ok = submissions.length === 1;
    const output = ok ? "Rattle · checking theorem\nRattle · checking verdict\nRattle · running main.rt\n9\n"
      : "main.rt:9:32 unexpected <tag>";
    const event = JSON.stringify({action:"run", status:"done", ok, output});
    return route.fulfill({contentType:"text/event-stream", body:`data: ${event}\n\n`});
  });
  const catalog = await page.request.get(base + "/api/gyms/rattle");
  const lessons = (await catalog.json()).problems.filter(item => item.kind === "lesson");
  assert.equal(lessons.length, 100);
  for (const {slug} of lessons) {
    await page.goto(base + "/#/gym/rattle/" + slug);
    await page.locator(`[data-quick-refresher="rattle/${slug}"]`).waitFor();
    const statement = page.locator(".q-statement");
    const source = statement.locator("pre > code.language-rattle");
    const original = await source.textContent();
    const reasoning = statement.locator("details").filter({hasText:"Show the reasoning"});
    assert.ok(await source.isVisible() && await reasoning.locator("p").isHidden(), slug);
    await reasoning.locator("summary").click();
    assert.ok(await reasoning.locator("p").isVisible(), slug);
    const toggle = page.locator(".lesson-tools > summary", {hasText:"Rattle scratchpad"});
    const example = page.locator(".lesson-tools .rattle-example");
    assert.equal(await example.count(), 0, slug);
    await toggle.click();
    const editor = example.getByRole("textbox", {name:"Rattle program in main.rt"});
    const code = await editor.inputValue();
    assert.equal(code, original, slug);
    const run = example.getByRole("button", {name:"Run", exact:true});
    const reset = example.getByRole("button", {name:"Reset"});
    assert.ok(await run.isEnabled() && await reset.isDisabled(), slug);
    const colors = example.locator(".scratch-highlight");
    const numbers = example.locator(".scratch-lines span");
    assert.equal(await colors.textContent(), code, slug);
    assert.equal((await numbers.textContent()).split("\n").length, code.split("\n").length, slug);
    assert.ok(await colors.locator(".py-keyword").count() > 0, slug);
    assert.match(code, /fn main\(\)/, slug);
    const link = example.getByRole("link", {name:"Download main.rt"});
    const url = await link.getAttribute("href");
    assert.equal(decodeURIComponent(url.split(",")[1]), code, slug);
    const output = await statement.locator("pre > code.language-text").innerText();
    assert.ok(output.trim(), slug);
    const steps = statement.getByText("Step by step", {exact:true});
    assert.equal(await steps.isVisible(), true, slug);
    if (slug === "first_program") {
      assert.equal(await colors.locator(".py-builtin").first().textContent(), "u8");
      assert.ok((await colors.locator(".py-string").allTextContents()).includes('"{}"'));
      await editor.scrollIntoViewIfNeeded();
      const suggestions = page.getByRole("listbox", {name:"Code suggestions"});
      // plain-suggestions.js loads after the editor appears; keys typed before that get no list.
      await example.locator('textarea[aria-autocomplete="list"]').waitFor();
      async function accept(before, prefix, expected, manual = false) {
        await editor.fill(before);
        if (manual) await editor.press("Control+Space");
        else await editor.pressSequentially(prefix);
        await suggestions.waitFor();
        const selection = suggestions.locator('[aria-selected="true"]');
        assert.equal(await selection.evaluate(el => el.firstChild.textContent), expected);
        await editor.press("Tab");
        assert.equal(await editor.inputValue(), manual ? before.slice(0, -prefix.length) + expected : before + expected);
      }
      await accept("let n: u8 = 1;\nn.", "saturating_a", "saturating_add");
      await accept("std::net::", "TcpS", "TcpStream");
      await accept("#[", "unc", "unconfined");
      await accept("fn load(items: u8) { ite", "ite", "items", true);
      await accept("", "ensu", "ensures");
      await accept("λ now. now.i ", "\\equ", "≡");
      for (const start of ["// ", 'println!("', "/* nested /* proof */ "]) {
        await editor.fill(start);
        await editor.pressSequentially("pri");
        await editor.press("Control+Space");
        assert.ok(await suggestions.isHidden());
      }
      await editor.fill('fn main() {\n    // <img src=x>\n    println!("ok");\n}');
      assert.equal(await numbers.textContent(), "1\n2\n3\n4");
      assert.equal(await colors.locator(".py-comment").textContent(), "// <img src=x>");
      assert.equal(await colors.locator("img").count(), 0);
      const edited = code.replace("unpack(3)", "unpack(4)");
      await editor.fill(edited);
      await toggle.click();
      assert.equal(await source.textContent(), original);
      assert.equal(submissions.length, 0);
      const check = statement.locator("details").filter({hasText:"Check your answer"});
      await check.locator("summary").click();
      assert.match(await check.innerText(), /first call returns 7/);
      await toggle.click();
      assert.equal(await editor.inputValue(), edited);
      await editor.press("Control+Enter");
      await example.getByText("Program output", {exact:true}).waitFor();
      assert.deepEqual(submissions, [{gym:"rattle", slug, action:"rattle_lesson", lang:"rattle", code:edited}]);
      assert.equal((await example.locator("pre").textContent()).trim(), "9");
      await page.reload();
      await toggle.click();
      assert.equal(await editor.inputValue(), edited);
      await editor.fill(" ");
      assert.ok(await run.isDisabled());
      await editor.fill(edited.replace("unpack(4)", "unpack(;)"));
      await run.click();
      await example.getByText("Run failed", {exact:true}).waitFor();
      assert.equal(await example.locator("pre").textContent(), "main.rt:9:32 unexpected <tag>");
      await example.getByRole("button", {name:"Go to line 9"}).click();
      assert.match(await editor.evaluate(el => el.value.slice(el.selectionStart, el.selectionEnd)), /unpack\(;\)/);
      await reset.click();
      assert.equal(await editor.inputValue(), code);
      assert.ok(await example.locator(".rt-console").isHidden());
      await run.click();
      assert.ok(await run.isDisabled());
      await example.getByRole("button", {name:"Stop"}).click();
      await example.getByText("Stopped", {exact:true}).waitFor();
      await run.click();
      await example.getByText("No Modal lesson runner is online.", {exact:true}).waitFor();
      assert.ok(await run.isEnabled());
    }
    if (slug === "native_proof") {
      const [download] = await Promise.all([page.waitForEvent("download"), link.click()]);
      assert.equal(download.suggestedFilename(), "main.rt");
      assert.equal(await readFile(await download.path(), "utf8"), code);
    }
    if (slug === "wakeup_driver") {
      await page.setViewportSize({width:390, height:844});
      await editor.fill("let value = 0;\n".repeat(80) + "// " + "x".repeat(120));
      await editor.press("Control+End");
      await page.waitForFunction(() => {
        const area = document.querySelector(".rattle-example textarea");
        const lines = document.querySelector(".rattle-example .scratch-lines span");
        const mirror = document.querySelector(".rattle-example .scratch-highlight .plain-editor");
        const shift = el => new DOMMatrix(getComputedStyle(el).transform).m42;
        return area.scrollTop > 0 && shift(lines) === -area.scrollTop && shift(mirror) === -area.scrollTop &&
          getComputedStyle(mirror).lineHeight === getComputedStyle(lines).lineHeight &&
          getComputedStyle(lines).lineHeight === getComputedStyle(area).lineHeight;
      }, null, {timeout:4000});
      await reset.click();
      await example.getByText(/Compute charges may apply/).waitFor();
      assert.ok(await statement.evaluate(el => el.scrollWidth <= el.clientWidth + 1), slug);
      assert.ok(await example.evaluate(el => el.scrollWidth <= el.clientWidth + 1), slug);
    }
  }
  assert.equal(submissions.length, 4);

  // A worker claims "finishing" before it publishes the proof verdict.
  // Leave the final poll pending so we can inspect that intermediate state.
  await page.setViewportSize({width:1280, height:860});
  await page.goto(base + "/#/gym/rattle/syntax_units");
  const interim = {action:"run", lang:"rattle", status:"finishing", ok:null};
  let release;
  const verdict = new Promise(resolve => { release = resolve; });
  await page.route("**/api/jobs/example-5/events", route => route.fulfill({
    contentType:"text/event-stream", body:"data: " + JSON.stringify(interim) + "\n\n",
  }));
  await page.route("**/api/jobs/example-5", async route => {
    await verdict;
    return route.fulfill({json:{...interim, status:"done", ok:true, output:"7/7 passed"}});
  });
  const run = page.locator("#btn-run");
  await page.locator("#editor .monaco-editor").waitFor();
  await run.click();
  await page.locator("#job-status .badge", {hasText:"finishing"}).waitFor();
  assert.ok(await run.isDisabled() && await page.locator("#btn-test").isDisabled());
  assert.ok(await page.locator("#btn-cancel").isHidden());
  release();
  await page.locator("#job-status .badge", {hasText:"pass"}).waitFor();
  assert.ok(await run.isEnabled());
  assert.deepEqual(errors, []);
}

(async () => {
  const browser = await chromium.launch();
  try { await check(browser, process.argv[2]); } finally { await browser.close(); }
})();
