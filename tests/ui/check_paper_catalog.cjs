// All bundled paths must have a reviewed comparison. Set GYMHUB_CATALOG_FIXTURES
// to a local PDF.js build plus pdfs/<version>.pdf to render the real pages.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {chromium} = require("playwright");
const dir = path.resolve(process.argv[2]);
const fixtures = process.env.GYMHUB_CATALOG_FIXTURES;
const origin = "http://gymhub.test";
const paths = path.join(dir,"../paper_paths");
const papers = fs.readdirSync(paths).filter(f => f.endsWith(".json") && f !== "loopserve.json")
  .map(f => require(path.join(paths,f)));
const notes = require(path.join(dir,"paper-guides.json"));

async function check(browser,width) {
  const page = await browser.newPage({viewport:{width,height:900}, colorScheme:width === 390 ? "dark" : "light"});
  const errors = [];
  page.on("pageerror",e => errors.push(e.message));
  page.setDefaultTimeout(12000);
  const extra = {...papers[0],id:"future",arxiv:"2701.10000",pdf:"https://arxiv.org/pdf/2701.10000"};
  await page.route("**/*", route => {
    const url = new URL(route.request().url()), key = url.pathname;
    if (url.origin === origin) {
      if (key === "/" || key.startsWith("/static/"))
        return route.fulfill({path:path.join(dir,key === "/" ? "index.html" : path.basename(key))});
      if (key.startsWith("/api/guest/papers/")) return route.fulfill({json:[extra,...papers].find(p=>key.endsWith("/"+p.id))});
      return route.fulfill({json:({
        "/api/me":{user:{uid:"ana",name:"Ana"},auth:"local",can_run:true},
        "/api/home":{gyms:[],runners:[]}, "/api/runners":{runners:[]}
      })[key] || {}});
    }
    const headers = {"Access-Control-Allow-Origin":"*"};
    if (fixtures && key.endsWith(".mjs"))
      return route.fulfill({headers,contentType:"text/javascript",path:path.join(fixtures,path.basename(key))});
    if (url.hostname === "arxiv.org") {
      if (key==="/pdf/"+extra.arxiv) return route.abort();
      if (!fixtures) errors.push("Unexpected PDF request " + key);
      else return route.fulfill({headers,path:path.join(fixtures,"pdfs",path.basename(key)+".pdf"),contentType:"application/pdf"});
    }
    return route.fulfill({body:""});
  });
  const fits = async id => assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),id);
  for (const paper of [...papers,extra]) {
    const {id,arxiv,steps} = paper;
    const note = notes[arxiv];
    const base = origin + "/#/papers/" + id;
    await page.goto(base + "/skim");
    await page.locator(".paper-head h1").filter({hasText:paper.title}).waitFor();
    if (steps.some(s=>s.prediction)) {
      if (note) {
        await page.locator(".pl-story").waitFor();
        assert.equal(await page.locator(".pr-chart:visible").count(),1,id);
        assert.equal(await page.locator(".pl-scene:visible, [data-pick]:visible").count(),0,id);
        await page.click(".pl-guess summary");
      } else assert.equal(await page.locator(".pr-chart,.pr-pdf,.paper-step").count(),0);
      await page.click("[data-pick='-1']");
    }
    const summary = page.locator("article.pr-summary");
    await summary.waitFor();
    assert.equal(await page.locator(".paper-check").count(),0);
    if (width<600) assert.equal(await page.locator(".pr-pdf[open]").count(),0,id);
    else await page.locator(".pr-split .pr-pdf[open]").waitFor();
    if (fixtures && note && width===1280) {
      const first=steps[0].read[0][1];
      await page.locator(`.pr-sheet canvas[aria-label$="page ${first}"]`).waitFor();
    }
    await fits(id);
    assert.equal(await page.locator("[data-companion], [data-notebook], [data-bookmark]").count(),3,id);
    const skimLab = page.locator(".ps-lab");
    const ref = Number(await skimLab.locator("[data-lab-source]").getAttribute("data-source"));
    assert(steps[1].read.some(([,page])=>page===ref),id);
    assert.equal(await skimLab.locator(".paper-tag").textContent(),note ? "Interactive lab" : "Source check",id);
    assert.deepEqual(await page.locator(".pw-nodes button span").allTextContents(),
      steps.filter(s=>!s.recall).map(s=>s.title),id);
    if (id === "future") {
      await page.click('[data-node="1"]');
      await page.click("[data-branch]");
      assert((await page.innerText(".ps-dialog blockquote"))===(await page.innerText(".pw-detail")));
      await page.click("[data-close-study]");
      assert.equal(await summary.locator(".pr-flow li").count(),3);
      assert((await summary.innerText()).includes(steps[2].claims[0][0]));
    } else {
      assert(note?.version.startsWith(arxiv + "v"),id);
      assert.equal(await summary.locator(".pr-chart .pr-bars dt").count(),note.values.length);
      assert((await summary.innerText()).includes(note.limit),id);
      assert.equal(await summary.locator("[data-figure]").getAttribute("href"),
        "https://arxiv.org/pdf/"+note.version+"#page="+note.page);
      if (fixtures && width === 1280) {
        await page.click("[data-figure]");
        await page.locator(`.pr-sheet:has(mark) canvas[aria-label$="page ${note.page}"]`).waitFor();
        assert.equal(await page.locator(".pr-sheet mark").count(),1,id);
        await fits(id);
        if (["lento-1-0","valen-decision-1-5","colorgui","scalemore"].includes(id))
          await page.screenshot({path:path.join(fixtures,id+".png")});
        await page.click("[data-close]");
        await skimLab.locator("summary").click();
        await page.click("[data-lab-source]");
        await page.waitForSelector(`.ps-text[data-page="${ref}"] span`);
        assert.equal(await page.locator(".pr-sheet mark").count(),1,id+" lab anchor");
        await page.click("[data-close]");
      }
    }
    await page.goto(base + "/understand");
    await page.locator('.pr-modes [aria-current][href$="/understand"]').waitFor();
    assert.equal(await page.locator(".paper-check").count(),steps.length,id);
    assert.match(await page.locator(".paper-head > small").innerText(),/15 min/);
    assert.equal(await page.locator("#step-method .ps-lab").count(),1,id);
    // The explanation leads. No map or notice may push it below the first screen.
    assert.equal(await page.locator(".pw-map").count(),0,id);
    if (note) {
      const first = page.locator("#step-problem .pl-story");
      await first.waitFor();
      const top = await page.locator("#step-problem .paper-evidence > .paper-aid").evaluate(el=>el.getBoundingClientRect().top);
      assert.equal(await first.locator(".pl-scene").isVisible(),false,id);
      assert(await first.evaluate(el=>el.getBoundingClientRect().top)>top,id);
      assert(top<600,id+" explanation starts at "+top);
      assert.equal(await page.locator(".pl-review [data-revisit]").count(),4,id);
      assert.equal(await page.locator(".pl-help").count(),4,id);
      const intro = page.locator("#step-problem .pl-help");
      await intro.locator("summary").click();
      await intro.locator("[data-lost]").click();
      await intro.locator("[data-level='2']").click();
      assert((await intro.locator(".pl-definition p").first().textContent()).length>15,id);
      await intro.locator("[data-return]").click();
      if (id!=="biseek") {
        await first.locator("summary").click();
        assert(await first.locator(".pl-inline").count()>0,id+" inline glossary");
        if (width===1280) {
          // Exercise every allowed setting, including zeroes, ties and extremes.
          const failure = await page.evaluate(()=>{
            const scene=document.querySelector(".pl-scene");
            const controls=[...scene.querySelectorAll("select")];
            const method=document.querySelector("#step-method .ps-lab");
            const params=[...method.querySelectorAll("select")];
            const picture=scene.querySelector(".pi-picture");
            const output=scene.querySelector("output");
            const combinations=controls.reduce((all,el)=>
              all.flatMap(prefix=>[...el.options].map(opt=>[...prefix,opt.value])),[[]]);
            for (const inputs of combinations) {
              controls.forEach((el,i)=>{
                el.value=inputs[i];
                el.dispatchEvent(new Event("change"));
              });
              const work=method.querySelector(".pi-work");
              if (!picture.innerHTML || /undefined|NaN|Infinity|width:-/.test(work.textContent+picture.innerHTML) ||
                  params.some((el,i)=>el.value!==inputs[i]) ||
                  !output.textContent.endsWith(" = "+work.querySelector(":scope > div:last-of-type b").textContent))
                return inputs;
            }
            method.querySelector("[data-reset]").click();
            return null;
          });
          assert.equal(failure,null,id+" example at "+failure);
        }
        const live = await page.evaluate(()=>{
          const pull = sel=>document.querySelector(sel);
          const scene=pull(".pl-scene"), method=pull("#step-method .ps-lab");
          const initial = scene.querySelector("output").textContent;
          const input=scene.querySelector("select");
          input.value=[...input.options].find(o=>o.value!==input.value).value;
          input.dispatchEvent(new Event("change"));
          const match = input.value===method.querySelector("select").value;
          const work=method.querySelector(".pi-work").textContent;
          const picture=scene.querySelector(".pi-picture").innerHTML;
          method.querySelector("[data-reset]").click();
          return {match,work,picture,reset:initial===scene.querySelector("output").textContent,
            width:scene.scrollWidth-scene.clientWidth};
        });
        assert(live.match && live.reset && live.picture.length>30,id+" synchronized scene");
        assert(!/undefined|NaN|Infinity/.test(live.work+live.picture),id);
        assert(live.width<=1,id+" scene overflow "+live.width);
      }
    }
    const short = await page.locator("#step-method .paper-evidence > .paper-aid").textContent();
    await page.goto(base + "/master");
    await page.locator('.pr-modes [aria-current][href$="/master"]').waitFor();
    assert.equal(await page.locator(".paper-step").count(),steps.length,id);
    await page.click("#step-method > summary");
    const lab = page.locator("#step-method .ps-lab");
    await lab.waitFor();
    const check = await lab.evaluate(el=>{
      const model = el.querySelector(".ps-model"), start = model.textContent;
      const input = el.querySelector("select");
      const opt = [...input.options].find(o=>o.value!==input.value);
      input.value = opt.value;
      input.dispatchEvent(new Event("change"));
      const changed = model.textContent;
      el.querySelector("[data-explain-lab]").click();
      const modal = document.querySelector(".ps-dialog");
      const answers = [...modal.querySelectorAll("[data-topic]")].map(button=>{
        button.click();
        return modal.querySelector(".ps-example pre").textContent;
      });
      modal.close();
      el.querySelector("[data-reset]").click();
      return {answers, start, changed, reset:model.textContent, setting:input.dataset.param+" = "+opt.value};
    });
    assert(!/undefined|NaN|Infinity/.test(check.start + check.changed),id);
    assert.equal(check.start,check.reset,id);
    assert.equal(check.answers.length,6,id);
    assert(check.answers.every(s=>s.length>10 && !s.includes("undefined")),id);
    assert(check.answers[5].includes(check.setting),id+" live Python inputs");
    if (note) {
      assert.notEqual(check.start,check.changed,id+" responsive chart");
      assert(check.answers[4].includes(note.limit),id);
      assert.notEqual(await page.locator("#step-method .paper-aid").textContent(),short,id);
      for (const step of steps) for (const [title,n] of step.read || [])
        assert(note.anchors[n+" "+title],id + " " + title);
      assert.equal(await page.locator("#step-results .pr-chart").count(),1,id);
      const equation = steps.find(s=>s.id==="method").aid.includes("$$");
      assert.equal(await page.locator("#step-method .pr-derive").count(), Number(equation), id);
      if (equation) {
        await page.click(".pr-derive summary");
        assert.equal(await page.locator(".pr-derive p").innerText(),note.walkthrough);
      }
    }
    await fits(id);
  }
  assert.deepEqual(errors,[]);
  await page.close();
}

(async()=>{
  const browser = await chromium.launch();
  try { for (const width of [1280,390]) await check(browser,width); }
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
