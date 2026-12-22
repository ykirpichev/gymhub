// Exercise both editor surfaces. Intercept inference only, using a real local board for checks.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

async function check(browser, base, ide) {
  const page = await browser.newPage({viewport:ide ? {width:1512,height:934} : {width:390,height:844}, hasTouch:!ide});
  const errors = [], requests = [], jobs = [];
  page.on("pageerror", e => errors.push(e.stack));
  page.on("request", req => { if (req.url().endsWith("/api/jobs")) jobs.push(req.postDataJSON()); });
  page.setDefaultTimeout(12000);
  await page.addInitScript(ide => {
    localStorage.setItem("gymhub:view", ide ? "ide" : "simple");
    localStorage.setItem("gymhub:editor", ide ? "full" : "plain");
  }, ide);
  await page.route("**/api/me", async route => {
    const response = await route.fetch();
    await route.fulfill({response, json:{...await response.json(),plan_agent:true}});
  });
  await page.route("**/api/ai/models", route => route.fulfill({json:{
    models:[{id:"planner", label:"DeepSeek V4.1 Flash", model:"deepseek", efforts:["fast","deep"], usd_per_answer:{}, surfaces:["chat"]},
            {id:"claude", label:"Claude Sonnet 5.5", model:"claude-sonnet-5-5", efforts:["fast","balanced","deep"],
             usd_per_answer:{fast:0.013, balanced:0.02, deep:0.034}, surfaces:["chat","tutor"]}],
    defaults:{chat:"planner", tutor:"claude"}, budget:null, usage:{usd:0},
    efforts:[{id:"fast", label:"Fast", hint:"Answers at once"}, {id:"balanced", label:"Balanced", hint:"Thinks briefly first"},
             {id:"deep", label:"Deep", hint:"Thinks it through"}]}}));
  if (ide) {
    await page.route("**/api/gyms/algo?view=course", async route => {
      const response = await route.fetch(), data = await response.json();
      data.gym.tutor = true;
      await route.fulfill({response, json:data});
    });
  }
  await page.exposeFunction("recordCoach", body => requests.push(body));
  await page.addInitScript(() => {
    const fetch = window.fetch;
    window.fetch = async (url, opts) => {
      if (url !== "/api/plans/chat" && url !== "/api/gyms/algo/problems/merge_intervals/tutor") return fetch(url, opts);
      const body = JSON.parse(opts.body);
      await window.recordCoach({...body, url});
      if (location.hash.startsWith("#/review/")) return Response.json({text:"Check the boundary case."});
      const action = body.action || body.coach_action;
      const replies = {interview:"What is your invariant?", feedback:"Try a tiny input."};
      if (action in replies) return Response.json({text:replies[action]});
      if (new Headers(opts.headers).get("accept") !== "application/x-ndjson") throw Error("Expected a stream");
      // Hold the final bytes until the test sees the first chunk on screen.
      return new Response(new ReadableStream({start(controller) {
        const send = event => controller.enqueue(new TextEncoder().encode(JSON.stringify(event) + "\n"));
        send({text:"Use the built-in.\n```python\ndef solve(a):\n    return sum"});
        window.finishReply = () => {
          if (action === "review") {
            send({text:"(a)\n```"});
            send({done:true, model:{model:"test", seconds:2, first_token_seconds:1, output_tokens:10, usd:0.01}});
          } else send({error:"Reply interrupted."});
          controller.close();
        };
      }}), {headers:{"Content-Type":"application/x-ndjson"}});
    };
  });
  const path = "#/gym/algo/merge_intervals";
  await page.goto(base + "/" + path);
  const coach = page.locator(".exercise-coach");
  const toggle = page.locator(ide ? "#ide-side-coach" : '[data-tab="tutor"]');
  try {
    await page.locator(ide ? "#ide-editor .monaco-editor" : "#editor textarea").waitFor();
    const code = "def solve(a):\n    pass # my draft";
    await page.evaluate(code => state.editor.setValue(code), code);
    const offer = page.getByRole("button", {name:"Review with Coach"});
    await page.locator(ide ? "#ide-run" : "#btn-run").click();
    await page.getByRole("button", {name:/Submit & next/}).waitFor();
    assert.equal(await offer.count(), 0);
    await page.locator(ide ? "#ide-submit" : "#btn-test").click();
    await offer.waitFor();
    assert(await offer.evaluate(el => el.getBoundingClientRect().bottom <= innerHeight && document.documentElement.scrollWidth <= innerWidth + 1));
    if (process.env.COACH_SHOTS) await page.screenshot({path:process.env.COACH_SHOTS + (ide ? "-offer-ide.png" : "-offer-phone.png")});
    await offer.click();
    const reviewButton = coach.getByRole("button", {name:"Review my approach"});
    assert(await reviewButton.evaluate(el => el === document.activeElement));
    assert(await coach.getByText(/Requests to the model/).isVisible());
    if (!ide) {
      const intro = await coach.locator(".coach-intro").boundingBox();
      const tabs = await page.locator("#tabs").boundingBox();
      assert(intro.y >= tabs.y + tabs.height, "Coach instructions should clear the sticky tabs");
    }
    if (process.env.COACH_SHOTS) await page.screenshot({path:process.env.COACH_SHOTS + (ide ? "-focus-ide.png" : "-focus-phone.png")});
    assert.equal(requests.length, 0);
    await reviewButton.click();
    await coach.locator(".coach-log pre code").waitFor();
    assert.equal(requests[0].action || requests[0].coach_action, "review");
    assert((requests[0].code || requests[0].context).includes(code));
    await page.evaluate(() => window.finishReply());
    await coach.getByText("Copy code").waitFor();
    assert.equal(await page.evaluate(() => state.editor.getValue()), code);
    const compare = coach.getByRole("button", {name:"Compare performance"});
    await page.evaluate(() => state.editor.setValue("newer draft"));
    await compare.click();
    const dialog = page.getByRole("dialog", {name:"Compare performance"});
    assert.equal(await dialog.getByLabel("Original code").inputValue(), code);
    const alternative = dialog.getByLabel("Alternative code");
    assert.equal((await alternative.inputValue()).trim(), "def solve(a):\n    return sum(a)");
    assert.equal(jobs.filter(j => j.action === "compare").length, 0);
    await dialog.getByText("Run both").click();
    await dialog.getByText(/50.0% less time/).waitFor();
    assert.deepEqual(await dialog.locator("dd").allTextContents(), ["4 KiB","32 MiB","8 KiB","32 MiB"]);
    assert.match(await dialog.getByRole("status").innerText(), /Python peak was 100.0% higher/);
    await dialog.getByText("How memory is measured").click();
    await dialog.getByText(/some native library allocations/).waitFor();
    await dialog.getByText("How memory is measured").click();
    assert.deepEqual(await dialog.locator("strong").allTextContents(), ["2.0000 ms", "1.0000 ms"]);
    assert.deepEqual(jobs.filter(j => j.action === "compare").map(j => j.code), [code, await alternative.inputValue()]);
    assert(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
    if (process.env.COACH_SHOTS) await page.screenshot({path:process.env.COACH_SHOTS + (ide ? "-compare-ide.png" : "-compare-phone.png")});
    await alternative.fill("broken");
    assert.equal(await dialog.locator("dd").count(), 0);
    assert.equal(await dialog.getByText(/less time/).count(), 0);
    await dialog.getByText("Run again").click();
    await dialog.getByText("Wrong result").waitFor();
    assert.equal(await dialog.getByText(/Python peak was/).count(), 0);
    assert.equal(await dialog.getByText(/less time/).count(), 0);
    const count = jobs.length;
    let release;
    const hold = new Promise(resolve => { release = resolve; });
    await page.route("**/api/jobs", async route => {
      const response = await route.fetch();
      await hold;
      await route.fulfill({response});
    }, {times:1});
    await dialog.getByText("Run again").click();
    await dialog.getByText("Cancel run").click();
    release();
    await dialog.getByText("Comparison stopped.").waitFor();
    assert.equal(jobs.length, count + 1, "Stop before the alternative is queued");
    await dialog.getByRole("button", {name:"Close comparison"}).click();
    assert.equal(await page.evaluate(() => state.editor.getValue()), "newer draft");
    assert(await page.evaluate(() => {
      const a = {ok:true, host:"first", measurement:{kind:"suite", ms:2, min:1, max:3, runs:7}};
      a.measurement.peak_bytes = {cuda:0};
      return compareTimings(a, {...a, host:"second"}).includes("differ")
        && compareTimings(a, a).includes("Extra CUDA peak was unchanged")
        && memoryChange(a.measurement, {peak_bytes:{cuda:1024}}).includes("1 KiB higher")
        && memoryChange(a.measurement, {peak_bytes:{rss:1024}}).includes("No matching")
        && formatPeak(0) === "0 B" && formatPeak(null) === "Unavailable"
        && compareTimings(a, {...a, measurement:null}).includes("Missing")
        && compareTimings(a, a).includes("ranges overlap")
        && compareTimings(a, a).includes("test suite");
    }));
    await coach.locator("[data-clear]").click();
    await page.evaluate(code => state.editor.setValue(code + " "), code);
    assert.equal(await offer.count(), 0);
    await page.evaluate(code => state.editor.setValue(code), code);
    requests.length = 0;
    jobs.length = 0;
    await coach.locator(".ai-pick").getByText(ide ? "Claude Sonnet 5.5" : "DeepSeek V4.1 Flash").waitFor();
    await coach.getByText("Interview me").click();
    await coach.getByText("What is your invariant?").waitFor();
    assert.equal(requests[0].url, ide ? "/api/gyms/algo/problems/merge_intervals/tutor" : "/api/plans/chat");
    if (!ide) assert.equal(requests[0].exercise, "merge_intervals");
    // The coach answers with the model picked in its composer (ai-picker.js); the board's default until then.
    assert.deepEqual([requests[0].provider, requests[0].effort], [ide ? "claude" : "planner", "fast"]);
    assert((requests[0].code || requests[0].context).includes("my draft"));
    await coach.locator("textarea").fill("I keep the intervals ordered.");
    await coach.getByText("Check my reasoning").click();
    await coach.getByText("Try a tiny input.").waitFor();
    assert((requests[1].previous || requests[1].context).includes("What is your invariant?"));
    await reviewButton.click();
    await coach.locator(".coach-log pre code").filter({hasText:"return sum"}).waitFor();
    assert.equal(await coach.getByText("Copy code").count(), 0);
    assert.equal(await compare.count(), 0);
    assert(await coach.getByRole("button", {name:"Review my approach"}).isDisabled());
    await page.evaluate(() => window.finishReply());
    await coach.locator(".coach-log pre code").filter({hasText:"return sum(a)"}).waitFor();
    assert(await coach.getByText("Copy code").isVisible());
    assert.equal(requests[2].action || requests[2].coach_action, "review");
    assert.equal(await page.evaluate(() => state.editor.getValue()), code);
    await coach.getByText(/first token 1s/).waitFor();
    const question = coach.locator("textarea");
    await question.fill("Can you explain why?");
    await coach.getByRole("button", {name:"Ask coach"}).click();
    await coach.locator(".coach-log pre code").nth(1).waitFor();
    await page.evaluate(() => window.finishReply());
    await coach.getByText("Reply interrupted.").waitFor();
    assert.equal(await question.inputValue(), "Can you explain why?");
    assert(await question.isEditable());
    assert.equal(await coach.locator(".coach-log pre code").count(), 1);
    assert((requests[3].previous || requests[3].context).includes("return sum(a)"));
    if (process.env.COACH_SHOTS) await page.screenshot({path:process.env.COACH_SHOTS + (ide ? "-ide.png" : "-phone.png")});
    if (process.env.COACH_SHOTS) {
      await coach.locator(".ai-pick").click();
      await coach.locator("form").scrollIntoViewIfNeeded();
      await page.screenshot({path:process.env.COACH_SHOTS + (ide ? "-picker.png" : "-picker-phone.png")});
      await page.keyboard.press("Escape");
    }
    await coach.locator("[data-hints]").click();
    await page.locator(ide ? "#ide-preview .hint" : "#tab-hints .hint").first().waitFor();
    if (!ide) {
      assert(await page.getByRole("button", {name:"Help", exact:true}).isVisible());
      await toggle.click();
      assert(await coach.isVisible());
    }
    if (ide) {
      await page.locator("#ide-side-problems").click();
      await page.locator('.exercise[data-slug="gpu_busy_time"]').click();
      await toggle.click();
      await coach.getByText(/gpu_busy_time ·/).waitFor();
      assert.equal(await coach.locator(".coach-log").innerText(), "");
      await page.locator('.ide-tab[data-tab^="merge_intervals/"]').click();
      await coach.getByText("What is your invariant?").waitFor();
    }
    await coach.locator(".coach-check").click();
    await page.locator(".review-note").waitFor();
    assert.equal(await page.locator('[data-tab="hints"], [data-tab="history"], [data-tab="tutor"], .excerpt-tools, .study-chat').count(), 0);
    assert(!await page.evaluate(() => state.editor.getValue().includes("my draft")));
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await page.evaluate(() => state.editor.setValue("a scratch attempt"));
    await page.locator(ide ? "#editor .monaco-editor" : "#editor textarea").click();
    await page.keyboard.press("Control+s");
    assert(!jobs.some(job => job.action === "save"));
    await page.reload();
    await page.waitForFunction(() => state.editor?.getValue() === "a scratch attempt");
    const banner = page.locator("#banner");
    const advance = banner.getByRole("button", {name:/Submit & next/});
    await page.locator("#btn-run").click();
    await advance.waitFor();
    if (process.env.COACH_SHOTS) await page.screenshot({path:process.env.COACH_SHOTS + (ide ? "-run.png" : "-run-phone.png")});
    assert(!jobs.some(job => job.action === "test"));
    assert(await advance.evaluate(el => el.getBoundingClientRect().bottom <= innerHeight));
    await page.evaluate(() => state.editor.setValue("try again"));
    assert.equal(await advance.count(), 0);
    await page.locator("#btn-run").click();
    await advance.click();
    await page.locator("#job-status .bad").waitFor();
    assert.equal(await banner.innerText(), "");
    assert.equal(await page.locator('[data-tab="tutor"], .excerpt-tools, .study-chat').count(), 0);
    assert(await page.locator("#btn-test").isEnabled());
    await page.evaluate(() => state.editor.setValue("a scratch attempt"));
    await page.locator("#btn-test").click();
    await banner.getByText(/Independent/).waitFor();
    assert.equal(await offer.count(), 0);
    assert(await page.locator("#btn-test").isDisabled());
    const next = banner.getByRole("link", {name:/Next problem/});
    assert.equal(await next.getAttribute("href"), "#/gym/algo/gpu_busy_time");
    if (process.env.COACH_SHOTS) await page.screenshot({path:process.env.COACH_SHOTS + (ide ? "-next.png" : "-next-phone.png")});
    assert(await next.evaluate(el => el.getBoundingClientRect().bottom <= innerHeight && document.documentElement.scrollWidth <= innerWidth + 1));
    const chat = banner.getByRole("button", {name:"Chat with Coach"});
    if (!ide) assert.equal((await chat.boundingBox()).y, (await next.boundingBox()).y);
    assert(await page.locator('[data-tab="tutor"]').isVisible());
    if (ide) {
      await page.locator("#more-menu summary").click();
      await page.getByRole("button", {name:"Toggle problem pane"}).click();
    }
    await chat.click();
    assert(await question.evaluate(el => el === document.activeElement));
    assert.equal(await coach.locator(".coach-check").isVisible(), false);
    assert.equal(requests.length, 4, "Opening chat should not send anything");
    await question.fill("How can I simplify my code?");
    await coach.getByRole("button", {name:"Ask coach"}).click();
    await coach.getByText("Check the boundary case.").waitFor();
    if (process.env.COACH_SHOTS) await page.screenshot({path:process.env.COACH_SHOTS + (ide ? "-chat.png" : "-chat-phone.png")});
    assert.equal(requests[4].exercise, "merge_intervals");
    assert(requests[4].context.includes("a scratch attempt") && !requests[4].context.includes("my draft"));
    await page.locator('[data-tab="statement"]').click();
    const general = page.locator(".study-chat");
    await general.getByText("Ask about this problem").click();
    await general.locator("textarea").fill("What are overlapping intervals?");
    await general.getByRole("button", {name:"Send"}).click();
    await general.getByText("Check the boundary case.").waitFor();
    assert.equal(requests[5].exercise, "merge_intervals");
    assert(!requests[5].context.includes("a scratch attempt"));
    await page.evaluate(() => {
      const editor = state.editor;
      if (editor.textarea) {
        editor.textarea.focus();
        editor.textarea.setSelectionRange(2, 9);
      } else {
        editor.focus();
        editor.setSelection({startLineNumber:1, startColumn:3, endLineNumber:1, endColumn:10});
      }
    });
    await page.getByRole("button", {name:"Ask about selection"}).click();
    assert.equal(await page.locator(".excerpt-panel blockquote").innerText(), "scratch");
    await page.getByRole("button", {name:"Close tutor"}).click();
    assert.equal(await page.evaluate(() => state.editor.getValue()), "a scratch attempt");
    await page.locator(".review-note a").click();
    await page.waitForFunction(() => state.editor?.getValue()?.includes("my draft"));
    if (ide) {
      await page.locator("#ide-run").click();
      await page.locator(".ide-toast").getByRole("button", {name:/Submit & next/}).click();
    } else {
      await page.locator("#btn-test").click();
      await next.click();
    }
    await page.waitForURL("**/#/gym/algo/gpu_busy_time");
    if (!ide) {
      // Let the new editor mount before starting a separate review navigation.
      await page.waitForFunction(() => state.editor?.textarea?.isConnected && state.selectionScope?.reading?.slug === "gpu_busy_time");
      await page.route("**/api/home?view=home", route => route.fulfill({json:{reviews:{due:[
        {gym:"algo", slug:"merge_intervals"}, {gym:"algo", slug:"meeting_rooms", title:"Meeting rooms"}
      ]}}}));
      await page.goto(base + "/#/review/algo/merge_intervals");
      await page.locator(".review-note").waitFor();
      await page.evaluate(() => state.editor.setValue("a scratch attempt"));
      await page.locator("#btn-run").click();
      await advance.click();
      await page.waitForURL("**/#/review/algo/meeting_rooms");
      await page.locator(".review-note").waitFor();
      assert.equal(await page.locator('[data-tab="tutor"], .excerpt-tools, .study-chat').count(), 0);
      assert(!await page.evaluate(() => state.editor.getValue().includes("a scratch attempt")));
      // A late recommendation must not navigate away from a new edit.
      await page.route("**/api/home?view=home", async route => {
        await page.evaluate(() => state.editor.setValue("new edit"));
        await route.fulfill({json:{reviews:{due:[{gym:"algo", slug:"peak_memory", title:"Peak memory"}]}}});
      });
      await page.evaluate(() => state.editor.setValue("a scratch attempt"));
      await page.locator("#btn-run").click();
      await advance.click();
      const review = banner.getByRole("link", {name:/Next review/});
      assert.equal(await review.getAttribute("href"), "#/review/algo/peak_memory");
      assert.equal(await page.evaluate(() => state.editor.getValue()), "new edit");
      await review.click();
      await page.waitForURL("**/#/review/algo/peak_memory");
    }
    assert.equal(requests.length, 6);
    assert.deepEqual(errors, []);
  } catch (e) {
    console.error(errors, (await page.locator("body").innerText()).slice(0,950));
    throw e;
  } finally { await page.close(); }
}
(async () => {
  const browser = await chromium.launch();
  try { for (const ide of [false, true]) await check(browser, process.argv[2], ide); }
  finally { await browser.close(); }
})().catch(err => {console.error(err); process.exitCode = 1;});
