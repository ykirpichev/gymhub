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
// The production catalog uses the original URL and citation labels.
const openSauce=papers.find(p=>p.arxiv==="2612.17072");
const publishedReads=[
  [["Section 1, Introduction", 2], ["Figure 1, weights vs. skills", 2]],
  [["Section 3.1, Problem formulation", 5], ["Figure 2, example artifacts", 6], ["Section 3.4, Adaptation procedure", 7]],
  [["Table 2, summary of transfer", 10], ["Section 4.2, reliability after first success", 11], ["Table 3, comparison with VLA/WAM", 12]],
  [["Section 2, Skills and experience for agents", 4], ["Section 1, scope statement", 3]],
  []
];
papers.push({...openSauce,id:"opensauce-robot-skills-via-coding-agents",
  steps:openSauce.steps.map((step,i)=>({...step,read:publishedReads[i]}))});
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
    await page.goto(base + (note ? "/guide" : "/skim"));
    if (!note) {
      await page.waitForSelector(".ph-reading");
      await page.getByRole("button",{name:"Open guide"}).click();
    }
    await page.locator(".paper-head h1").filter({hasText:paper.title}).waitFor();
    if (!note) {
      // Newly imported material still has its own evidence and source check.
      if (steps.some(s=>s.prediction)) {
        await page.waitForSelector(".paper-path > .paper-predict");
        assert.equal(await page.locator(".pr-chart,.pr-pdf,.paper-step").count(),0);
        await page.click("[data-pick='-1']");
      }
      const summary=page.locator("article.pr-summary");
      await summary.waitFor();
      assert.equal(await page.locator(".ps-lab .paper-tag").textContent(),"Source check");
      assert.deepEqual(await page.locator(".pw-nodes button span").allTextContents(),
        steps.filter(s=>!s.recall).map(s=>s.title));
      await page.click('[data-node="1"]');
      await page.click("[data-branch]");
      assert.equal(await page.innerText(".ps-dialog blockquote"),await page.innerText(".pw-detail"));
      if (width>=1000) {
        assert(await page.locator(".pr-guide").isHidden());
        await page.reload();
        await summary.waitFor();
        assert(await page.locator(".ps-dialog").isHidden(),"an old discussion covered the guide");
        await page.click("[data-companion]");
        await page.waitForSelector(".ps-dialog blockquote");
        assert(await page.locator(".pr-guide").isHidden());
      }
      await page.click("[data-close-study]");
      assert.equal(await summary.locator(".pr-flow li").count(),3);
      assert((await summary.innerText()).includes(steps[2].claims[0][0]));
      await fits(id);
      continue;
    }
    assert(note.version.startsWith(arxiv+"v"),id);
    for (const step of steps) for (const [title,n] of step.read || [])
      assert(note.anchors[n+" "+title],id+" "+title);
    assert.deepEqual(errors,[],id+" "+errors);
    assert.equal(await page.locator(".paper-step").count(),5,id);
    assert.equal(await page.locator(".pr-summary,.pr-modes,.pw-map,.pl-review,[data-pick]").count(),0,id);
    assert.equal(await page.locator(".fa-check").count(),2,id);
    assert.equal(await page.locator(".ps-lab").count(),1,id);
    assert.equal(await page.locator("[data-companion],[data-notebook],[data-bookmark]").count(),3,id);
    assert.equal(await page.locator("#step-problem[open]").count(),1,id);
    if (width<600) assert.equal(await page.locator(".pr-pdf[open]").count(),0,id);
    const source=async n=>{
      if (!fixtures || width<600) return;
      await page.locator(`.pr-sheet:has(mark) canvas[aria-label$="page ${n}"]`).waitFor();
      assert.equal(await page.locator(".pr-sheet mark").count(),1,id);
      assert(await page.locator(".pr-sheet mark").evaluate(mark=>{
        const rect=mark.getBoundingClientRect(),pane=mark.closest(".pr-pages").getBoundingClientRect();
        return rect.left<pane.right && rect.right>pane.left && rect.top<pane.bottom && rect.bottom>pane.top;
      }),id+" p. "+n);
    };
    await source(steps[0].read[0][1]);
    await fits(id);
    assert(await page.locator(".pl-inline").count()>0,id+" glossary");
    const terms=await page.locator(".pl-inline").allTextContents();
    assert.equal(new Set(terms.map(t=>t.toLowerCase())).size,terms.length,id);
    const titles=await page.locator(".paper-step-title").allTextContents();
    assert(titles.every(title=>title.trim().endsWith("?")),id);
    await page.click("#step-problem [data-continue]");
    const lab=page.locator("#step-method[open] .ps-lab");
    await lab.waitFor();
    const labPage=await page.evaluate(id=>paperExperiments[id].page,arxiv);
    assert(steps[1].read.some(([,page])=>page===labPage),id);
    await source(labPage);
    await fits(id);
    if (fixtures && ["360-jepa","streamjit","biseek"].includes(id))
      await page.screenshot({path:path.join(fixtures,id+width+".png")});
    const failure=await lab.evaluate((box,{arxiv,width})=>{
      const inputs=[...box.querySelectorAll("select")];
      const exp=paperExperiments[arxiv];
      const form=document.querySelector("#step-method form");
      if (!exp.intervals && exp.steps.split("|").length!==exp.rows.length) return ["row notes"];
      if ([...box.querySelectorAll("svg text")].some(t=>getComputedStyle(t).fill==="none")) return ["label"];
      const model=box.querySelector(".ps-model"),start=model.textContent;
      const picture=box.querySelector(".pi-picture");
      const combinations=inputs.reduce((all,el)=>all.flatMap(prefix=>
        [...el.options].map(opt=>[...prefix,opt.value])),[[]]);
      for (const values of combinations) {
        inputs.forEach((el,i)=>el.value=values[i]);
        inputs[0].dispatchEvent(new Event("change"));
        const expected=exp.calculate(...values.map(Number)).map(v=>Number(v.toFixed(4)));
        const text=box.textContent+(picture?.innerHTML || "");
        if (/undefined|NaN|Infinity|width:-/.test(text) || !model.textContent) return ["content",values];
        if (picture && (!picture.innerHTML ||
          !box.querySelector("output").textContent.endsWith(" = "+String(expected.at(-1)).replace("-","−"))))
          return ["picture",values];
        if (width<600 && box.scrollWidth>box.clientWidth+1) return ["overflow",values];
        const q=form.currentCheck;
        if (!q || !Number.isFinite(q.answer) || !q.why || !q.prompt) return ["challenge",values];
      }
      box.querySelector("[data-reset]").click();
      if (model.textContent!==start) return ["reset"];
      box.querySelector("[data-advance]").click();
      if (box.querySelector("[data-count]").textContent!=="2 / "+exp.rows.length) return ["step"];
      box.querySelector("[data-prev]").click();
      form.querySelector(".paper-number").value=form.currentCheck.answer;
      form.requestSubmit();
      if (!form.querySelector(".paper-feedback.good")) return ["answer"];
      return null;
    },{arxiv,width});
    assert.equal(failure,null,id+" "+failure);
    const answers=await page.evaluate(()=>{
      document.querySelector("[data-companion]").click();
      const modal=document.querySelector(".ps-dialog");
      const answers=[...modal.querySelectorAll("[data-topic]")].map(button=>{
        button.click();
        return modal.querySelector(".ps-example pre").textContent;
      });
      modal.querySelector("[data-close-study]").click();
      return answers;
    });
    assert.equal(answers.length,6,id);
    assert(answers.every(s=>s.length>10 && !s.includes("undefined")),id);
    assert(answers[4].includes(note.limit),id);
    await page.click("#step-method [data-continue]");
    await page.waitForSelector("#step-new[open]");
    await fits(id);
    await page.click("#step-new [data-continue]");
    const chart=page.locator("#step-results[open] .pr-chart");
    await chart.waitFor();
    assert.equal(await chart.locator(".pr-bars dt").count(),note.values.length);
    assert.equal(await chart.locator("[data-figure]").getAttribute("href"),
      "https://arxiv.org/pdf/"+note.version+"#page="+note.page);
    if (fixtures && width>=600) {
      await source(note.page);
      await page.click("[data-figure]");
      await source(note.page);
    }
    await fits(id);
    await page.click("#step-results [data-continue]");
    assert((await page.innerText("#step-recall")).includes(note.limit),id);
    await page.click("#step-recall .fa-check summary");
    await page.click("#step-recall .paper-reveal");
    assert(await page.locator("[data-practice]").isHidden());
    await page.click("[data-finish]");
    assert(await page.locator("[data-practice]").isVisible());
    await page.goto(base+"/master/method");
    await page.waitForSelector("#step-method[open]");
    assert.deepEqual(await page.locator(".paper-step-title").allTextContents(),titles,id);
    assert.equal(await page.locator(".paper-step.done").count(),5,id);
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
