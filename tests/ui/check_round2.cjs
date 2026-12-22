"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [375,1280]) {
      const p = await browser.newPage({viewport:{width,height:840}});
      p.setDefaultTimeout(9000);
      const root = process.argv[2]+"/#/gym/usaaio-round-2";
      const errors = [];
      p.on("pageerror", e => errors.push(e.message));
      await p.route("**/api/me", async r => {
        const data = await (await r.fetch()).json();
        await r.fulfill({json:{...data,plan_agent:false,study_chat:true}});
      });
      await p.goto(root);
      await p.click('a[href$="/diagnostic/start"]');
      await p.check("input[value=A]");
      await p.click("#diag-form button[type=submit]");
      for (let i=1; i<14; i++) await p.click("#diag-skip");
      await p.click("#diag-finish");
      await p.waitForSelector(".diagnostic-score");
      assert.equal(await p.locator(".diagnostic-topic").count(),7);
      assert.equal(await p.locator("#diag-session a").first().getAttribute("href"),"#/gym/usaaio-round-2/repeat");
      await p.locator("#diag-session a").first().click();
      await p.click(".study-chat summary");
      await p.getByRole("button",{name:"One hint",exact:true}).click();
      assert.match(await p.locator(".study-chat textarea").inputValue(),/one hint/);
      await p.goto(root+"/diagnostic/readiness");
      await p.waitForSelector("#show-streak");
      assert.equal(await p.locator(".readiness-topic").count(),7);
      assert(await p.evaluate(()=>mistakeBook.entries().every(r=>r.route.includes("usaaio-round-2"))));
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      const lessons = ["audit","repeat","ridge","kernel","backward","batch","attention",
        "blocks","tokens","adapt","boxes","unet","latent","noise","lead","responsible","evidence","constraints",
        "optimizers","positions","cheap_attention","pretraining","decoding","pixels","steer"];
      for (const lesson of lessons) {
        await p.goto(root+"/"+lesson);
        await p.waitForURL("**/"+lesson);
        await p.locator(".q-statement figure.diagram svg").waitFor();
        assert.equal(await p.locator(".q-statement .katex-error").count(),0,lesson);
        assert(await p.locator(".q-statement figure.diagram figcaption").innerText());
        assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),lesson);
      }
      assert.deepEqual(errors,[]);
      await p.close();
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
