// Static fixtures by default. Set GYMHUB_READER_FIXTURES to a directory with
// pdf.min.mjs, pdf.worker.min.mjs and pdfs/{fa,loop}.pdf for a real rendering run.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const dir = path.resolve(process.argv[2]);
const fixtures = process.env.GYMHUB_READER_FIXTURES;
const origin = "http://gymhub.test";
const loop = require(path.join(dir, "../paper_paths/loopserve.json"));

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width,height:900}, hasTouch:width<600, colorScheme:width < 600 ? "dark" : "light"});
  page.setDefaultTimeout(8500);
  const errors = [], requests = [], messages = [];
  page.on("pageerror", e => errors.push(e.message));
  let fail = false;
  await page.route("**/*", route => {
    const url = new URL(route.request().url()), key = url.pathname;
    if (url.origin === origin) {
      if (key==="/api/plans/chat") {
        messages.push(route.request().postDataJSON());
        return route.fulfill({json:{text:"The score matrix is stored on p. 4."}});
      }
      if (key === "/" || key.startsWith("/static/"))
        return route.fulfill({path:path.join(dir,key === "/" ? "index.html" : path.basename(key))});
      return route.fulfill({json:({
        "/api/me":{user:{uid:"ana",name:"Ana"}, auth:"local", can_run:true, plan_agent:true},
        "/api/home":{gyms:[], runners:[]}, "/api/runners":{runners:[]},
        "/api/guest/papers/loopserve":loop
      })[key] || {}});
    }
    const headers = {"Access-Control-Allow-Origin":"*"};
    if (url.hostname === "arxiv.org") {
      requests.push(key);
      if (fail) return route.abort();
      if (!fixtures) return route.fulfill({headers,body:'mock PDF'});
      const file = key === "/pdf/2205.14135v2" ? "fa" : "loop";
      return route.fulfill({headers,path:path.join(fixtures,"pdfs",file+".pdf"),contentType:"application/pdf"});
    }
    if (key.endsWith(".mjs")) {
      if (fixtures) return route.fulfill({headers,contentType:"text/javascript",path:path.join(fixtures,path.basename(key))});
      return route.fulfill({headers,contentType:"text/javascript",body:`
        export const GlobalWorkerOptions = {};
        export function getDocument({url}) {
          return {destroy: async () => {}, promise: fetch(url).then(() => ({
            numPages: 34, getPage: async n => ({
              getViewport: () => ({width:612,height:792,scale:1,convertToViewportPoint:(x,y)=>[x,792-y]}),
              getTextContent: async () => ({items:[{str:"Attention",width:58,height:12,transform:[1,0,0,1,73,n===4?600:685]}]}),
              render: () => ({promise:Promise.resolve()})
            })
          }))};
        }`});
    }
    return route.fulfill({body:""});
  });
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth+1));
  async function drag(handle,dx,dy=0) {
    const box=await handle.boundingBox();
    const x=box.x+box.width/2, y=box.y+box.height/2;
    await page.mouse.move(x,y);
    await page.mouse.down();
    await page.mouse.move(x+dx,y+dy,{steps:6});
    await page.mouse.up();
  }
  const shot = async label => {
    await fits();
    if (fixtures) await page.screenshot({path:path.join(fixtures,label+width+".png")});
  };
  const source = async n => {
    const canvas=page.locator(".pr-sheet:has(mark) canvas[aria-label$='page "+n+"']");
    await canvas.waitFor();
    await page.waitForFunction(n=>document.querySelector("[data-page-form] input").valueAsNumber===n,n);
    assert(await page.locator(".pr-sheet mark").evaluate(el=>{
      const rect=el.getBoundingClientRect(), pane=el.closest(".pr-pages").getBoundingClientRect();
      return rect.top<pane.bottom && rect.bottom>pane.top;
    }));
    assert.equal(await page.locator(".pr-sheet mark").count(),1);
    assert.equal(await page.locator(".pr-pdf").evaluate(el => el.matches(":modal")),false);
    if (fixtures) assert(await canvas.evaluate(c =>
      c.getContext("2d").getImageData(0,0,c.width,c.height).data.some(v=>v<100)));
  };
  await page.goto(origin + "/#/papers/loopserve/guide");
  await page.waitForSelector("#step-problem[open]");
  assert.equal(await page.locator(".pr-modes,.pw-map,.pl-review,[data-pick]").count(),0);
  if (width<600) assert.deepEqual(requests,[]);
  assert.equal(await page.locator(".paper-check").count(),2);
  // A phone starts with the explanation. The PDF waits for a citation or its button.
  if (width<600) {
    assert.equal(await page.locator(".pr-pdf[open]").count(),0);
    await page.click("[data-open-paper]");
  }
  await source(4);
  await shot("skim");
  const grip=page.locator(".pw-pdf-grip");
  const hide=page.getByRole("button",{name:"Hide companion",exact:true});
  const show=page.getByRole("button",{name:"Show companion",exact:true});
  async function collapse() {
    await hide.click();
    assert.equal(await show.getAttribute("aria-expanded"),"false");
    assert(await page.locator(".ps-dialog").isHidden());
    assert(await page.locator(".pr-guide").isHidden());
    assert(await grip.isHidden());
    assert(await page.locator(".pr-pdf").evaluate(el=>el.offsetWidth===el.parentElement.clientWidth));
    await fits();
  }
  assert.equal(await grip.getAttribute("aria-orientation"),width<800?"horizontal":"vertical");
  const [left,right]=await page.locator(".pr-pdf,.pr-guide").evaluateAll(els=>els.map(el=>el.getBoundingClientRect()));
  assert(width<800 ? left.bottom<=right.top && left.x===right.x : left.right<=right.x && left.top===right.top);
  assert(right.bottom<=900 && right.bottom>850);
  if (width<800) {
    await grip.press("ArrowDown");
    assert.equal(await grip.getAttribute("aria-valuenow"),"44");
    await grip.press("Home");
  }
  await page.selectOption(".pw-nav select","method");
  await source(7);
  await page.selectOption(".pw-nav select","results");
  assert.match(await page.innerText("#step-results"),/1.32×[\s\S]*0.84×/);
  await page.click("[data-figure]");
  await source(11);
  await shot("loop");
  await page.click("[data-zoom]");
  await source(11);
  // One continuous scroll crosses a page boundary, with both pages visible.
  const pane = page.locator(".pr-pages");
  await pane.evaluate(el=>el.scrollTop=el.querySelector(".pr-sheet:nth-child(12)").offsetTop-el.clientHeight/2);
  await page.waitForFunction(()=>[11,12].every(n=>{
    const rect=document.querySelector(".pr-sheet:nth-child("+n+") canvas")?.getBoundingClientRect();
    const pane=document.querySelector(".pr-pages").getBoundingClientRect();
    return rect && rect.top<pane.bottom && rect.bottom>pane.top;
  }));
  await pane.evaluate(el=>{
    const next=el.querySelector(".pr-sheet:nth-child(12)");
    el.scrollTop=next.offsetTop-parseFloat(getComputedStyle(next).marginTop)+10;
  });
  await page.waitForFunction(()=>document.querySelector("[data-page-form] input").value==="12");
  assert(await page.locator(".pr-sheet canvas").count()<=5);
  assert.equal(await page.locator(".ps-text[data-page='4']").count(),0);
  await page.locator(".pr-sheet canvas[aria-label$='page 12']").waitFor();
  await page.click("[data-close]");
  await page.selectOption(".pw-nav select","method");
  await page.waitForSelector("#step-method[open]");
  assert.equal(await page.locator(".pr-pdf[open]").count(),0);
  await page.click("[data-open-paper]");
  await source(7);
  await page.selectOption(".pw-nav select","problem");
  await page.locator("#step-problem[open]").waitFor();
  await source(4);
  // Follow the step's passages from the PDF. The matching citation stays marked in the guide.
  const tour = page.locator(".pr-tour"), marked = page.locator(".pr-guide a[aria-current=true]");
  assert.match(await tour.innerText(),/1 of 2 · Section 3.1/);
  assert.equal(await marked.count(),1);
  await tour.locator("button").last().click();
  assert.match(await tour.innerText(),/2 of 2/);
  assert.equal(await marked.count(),1);
  await tour.locator("button").first().click();
  await source(4);
  assert.equal(await page.locator(".pw-nav option").first().textContent(),"Question 1 of 5");
  await page.click("[data-back]");
  await page.waitForSelector("#step-method[open]");
  await page.click("[data-forward]");
  await page.waitForSelector("#step-problem[open]");
  assert.match(await page.locator(".paper-head").innerText(),/15 min/);
  await page.click("#step-problem .paper-next");
  await page.waitForSelector("#step-method[open]");
  assert.match(await page.locator(".paper-head").innerText(),/15 min[\s\S]*1 of 5 read/);
  await page.click("#step-method .fa-extra summary");
  await page.waitForSelector("#step-method .fa-extra .paper-aid");
  await page.selectOption(".pw-nav select","problem");
  await source(4);
  if (width >= 1000) {
    await page.click("[data-pin]");
    await page.selectOption(".pw-nav select","results");
    await page.waitForSelector("#step-results[open]");
    await source(4);
    await page.locator(".pw-pdf-grip").press("ArrowRight");
    assert.equal(await page.getAttribute(".pw-pdf-grip","aria-valuenow"),"57");
    await page.fill("[data-page-form] input","7");
    await page.press("[data-page-form] input","Enter");
    await page.waitForSelector('.ps-text[data-page="7"]');
    await page.click("[data-pdf-back]");
    await source(4);
    await page.click("[data-pdf-forward]");
    await page.waitForSelector('.ps-text[data-page="7"]');
    if (await page.innerText("[data-zoom]")==="Zoom") await page.click("[data-zoom]");
    await page.waitForSelector('.ps-text[data-page="7"]');
    // The text layer mounts one animation frame before the scroll position is restored.
    const atPageSeven = offset => page.waitForFunction(offset=>{
      const pane=document.querySelector(".pr-pages");
      return Math.abs(pane.scrollTop-pane.querySelector(".pr-sheet:nth-child(7)").offsetTop-offset)<=1;
    },offset);
    await atPageSeven(0);
    const guide = page.locator(".pr-guide");
    await guide.evaluate(el=>el.scrollTop=200);
    const top = await guide.evaluate(el=>el.scrollTop);
    // The empty print margins of earlier pages can be trimmed as they render.
    // Measure relative to the actual source page, not the entire scroll surface.
    await pane.evaluate(el=>el.scrollTop=el.querySelector(".pr-sheet:nth-child(7)").offsetTop+95);
    assert.equal(await guide.evaluate(el=>el.scrollTop),top);
    await page.reload();
    await page.waitForSelector('.ps-text[data-page="7"]');
    assert.equal(await page.getAttribute("[data-pin]","aria-pressed"),"true");
    assert.equal(await page.getAttribute(".pw-pdf-grip","aria-valuenow"),"57");
    assert.equal(await page.innerText("[data-zoom]"),"Fit");
    assert.equal(await guide.evaluate(el=>el.scrollTop),top);
    await atPageSeven(95);
    await page.click("[data-pin]");
    await page.selectOption(".pw-nav select","problem");
    await page.waitForSelector('.ps-text[data-page="4"]');
    await page.click("#step-results summary");
    await source(11);
    await shot("split");
    await page.click("#step-recall summary");
    await source(10);
  } else await page.click("[data-close]");
  // Older versions used the notebook explanation field for popup dimensions.
  await page.evaluate(width=>{
    const key="gymhub:paper-study:v1:"+JSON.stringify(["ana","flash-attention"]);
    const explanation=width<600 ? "My saved explanation" : {width:360,height:205};
    localStorage.setItem(key,JSON.stringify({mode:"quick",notes:[],workspace:{version:"2205.14135v2",explanation,pdfThree:26,chatThree:33}}));
  },width);
  await page.goto(origin + "/#/papers/flash-attention/guide");
  await page.locator(".pr-chart").filter({hasText:"40.3 GB"}).waitFor();
  if (width<600) await page.click("[data-open-paper]");
  await source(6);
  await page.locator("#step-problem .paper-read a").last().click();
  await source(4);
  await page.click("[data-figure]");
  await source(6);
  await shot("fa");
  // A wide viewer shows the entire figure. A phone frames the cited panel.
  const scale = () => page.locator(".pr-roll").evaluate(el=>el.offsetWidth/el.parentElement.clientWidth);
  if (width>=1000) {
    assert.equal(await scale(),1);
    await page.click("[data-zoom]");
    assert(await scale()>1.8);
    await source(6);
    await page.click("[data-zoom]");
    assert.equal(await scale(),1);
  } else assert(await scale()>2);
  assert(await page.locator("[data-close] svg").isVisible());
  assert(await page.locator(".pw-nav button:visible").evaluateAll(buttons=>buttons.every(b=>b.offsetHeight<=36)));
  await page.selectOption(".pw-nav select","recall");
  await page.getByRole("link",{name:/Table 2 · GPT/}).click();
  await source(8);
  const region = async (start,end)=>assert(await page.locator(".pr-sheet mark").evaluate((m,[a,b])=>{
    const y=Number.parseFloat(m.style.top)*7.92;
    return y>=a && y<=b;
  },[start,end]));
  await region(105,115);
  await page.selectOption(".pw-nav select","backward");
  await page.getByRole("link",{name:/Algorithm 4/}).click();
  await source(21);
  await region(332,341);
  await page.selectOption(".pw-nav select","problem");
  await source(6);
  if (width>=1000) {
    const guide=page.locator(".pr-guide"), pdf=page.locator(".pr-pdf");
    const before=await pdf.boundingBox();
    await page.click("[data-companion]");
    await page.waitForSelector(".ps-dialog[open]");
    assert(await guide.isHidden());
    assert.equal(await page.locator(".pr-reader > .pw-grip").count(),1);
    assert.deepEqual(await pdf.boundingBox(),before);
    await shot("discussion");
    const bounds = await page.locator(".pr-reader > :is(.pr-guide,.pr-pdf,.ps-dialog):visible").evaluateAll(els=>
      els.map(el=>[el.getBoundingClientRect().bottom,el.scrollWidth-el.clientWidth]));
    assert.equal(bounds.length,2);
    assert(bounds.every(([bottom,overflow])=>bottom<=900 && overflow<=1));
    await grip.press("ArrowRight");
    assert((await pdf.boundingBox()).width>before.width);
    await grip.press("Home");
    await page.getByRole("tab",{name:"Code"}).click();
    await collapse();
    await show.press("Enter");
    assert(await page.locator("#ph-code").isVisible());
    await page.waitForFunction(()=>{
      const mark=document.querySelector(".pr-sheet mark"), pane=document.querySelector(".pr-pages");
      return mark && mark.getBoundingClientRect().top<pane.getBoundingClientRect().bottom &&
        mark.getBoundingClientRect().bottom>pane.getBoundingClientRect().top;
    });
    await source(6);
    assert(await guide.isHidden());
    await page.getByRole("tab",{name:"Reading companion"}).click();
    assert(await guide.isHidden());
    await page.click("[data-close-study]");
    await guide.waitFor();
    assert.deepEqual(await pdf.boundingBox(),before);
  }
  const passage = page.locator(".ps-text[data-page='6'] span").filter({hasText:/[a-z]{3}/i}).first();
  await passage.scrollIntoViewIfNeeded();
  await passage.evaluate(node=>window.getSelection().selectAllChildren(node));
  await page.getByRole("button",{name:"Explain",exact:true}).click();
  const explanation = page.locator(".fa-floating");
  await explanation.waitFor();
  assert(await explanation.evaluate(el=>{
    const r=el.getBoundingClientRect();
    return r.left>=0 && r.right<=innerWidth && r.top>=0 && r.bottom<=innerHeight &&
      el.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));
  }));
  const corner=explanation.getByRole("button",{name:"Resize explanation"});
  const before=await explanation.boundingBox();
  if (width>=1000) assert.equal(before.height,205);
  const title=explanation.getByRole("button",{name:"Move explanation"});
  if (width<600) {
    const touch=await page.context().newCDPSession(page);
    const {x,y}=await title.boundingBox();
    const dy=before.y>120 ? -90 : 90;
    for (const [type,offset] of [["touchStart",0],["touchMove",dy],["touchEnd",dy]])
      await touch.send("Input.dispatchTouchEvent",{type,touchPoints:type==="touchEnd"?[]:[{x:x+25,y:y+15+offset}]});
    await touch.detach();
    assert(Math.abs((await explanation.boundingBox()).y-before.y-dy)<1);
  } else {
    await drag(title,140,80);
    assert.deepEqual(await explanation.boundingBox(),{...before,x:before.x+140,y:before.y+80});
  }
  await title.press("Home");
  assert.deepEqual(await explanation.boundingBox(),before);
  await drag(title,-width,-900);
  assert.deepEqual(await explanation.boundingBox(),{...before,x:8,y:8});
  await title.press("ArrowRight");
  const movedX=Math.min(24,width-before.width-8);
  assert.equal((await explanation.boundingBox()).x,movedX);
  const dx=width<600 ? -60 : 90;
  await drag(corner,dx,40);
  await corner.press("ArrowDown");
  const resized=await explanation.boundingBox();
  assert.equal(resized.width,before.width+dx);
  assert.equal(resized.x,movedX);
  assert.equal(resized.y,8);
  assert(Math.abs(resized.height-before.height-56)<=1);
  assert(resized.x>=0 && resized.y>=0 && resized.x+resized.width<=width && resized.y+resized.height<=900);
  await explanation.locator(".fa-close").click();
  await passage.evaluate(node=>window.getSelection().selectAllChildren(node));
  await page.getByRole("button",{name:"Explain",exact:true}).click();
  assert.deepEqual(await explanation.boundingBox(),resized);
  await corner.dblclick();
  assert.equal((await explanation.boundingBox()).width,before.width);
  await explanation.locator("[data-followup]").click();
  const context=await page.locator(".pt-context pre").textContent();
  if (width>=1000) assert(await page.locator(".pr-guide").isHidden());
  assert.match(context,/Selected text on p. 6/);
  assert.match(context,/GymHub guide, Why is attention expensive/);
  await page.click("[data-close-study]");
  await passage.evaluate(node=>window.getSelection().selectAllChildren(node));
  await page.click(".ps-select button:first-child");
  await page.click("[data-close]");
  for (const reload of [false,true]) {
    if (reload) await page.reload();
    await page.click("[data-notebook]");
    assert.equal(await page.getByText("My saved explanation",{exact:true}).count(),width<600?1:0);
    assert.equal(await page.getByText("[object Object]",{exact:true}).count(),0);
    await page.getByText("Go to passage",{exact:true}).click();
    await page.waitForSelector(".pr-pdf[open] .ps-text[data-page='6']");
    await page.waitForFunction(()=>CSS.highlights.get("paper-notes")?.size===1);
    await page.click("[data-close]");
  }

  await page.click("#step-equation summary");
  await page.click(".pr-derive summary");
  await page.click("[data-decomposition]");
  await source(5);
  assert(requests.includes("/pdf/2205.14135v2"));
  assert(requests.includes("/pdf/2612.20507v1"));
  await page.click("[data-close]");
  fail = true;
  await page.goto(origin+"/#/papers/flash-attention/guide/problem");
  await page.waitForSelector("#step-problem[open]");
  await page.click("[data-open-paper]");
  await page.locator(".pr-pages button").waitFor();
  assert.match(await page.locator("[data-external]").getAttribute("href"),/2205.14135v2#page=6/);
  fail = false;
  await page.click(".pr-pages button");
  await source(6);
  await page.click("[data-close]");
  await page.goto(origin + "/#/papers/flash-attention/guide");
  await page.locator(".paper-head > small").filter({hasText:"15 min"}).waitFor();
  assert.equal(await page.locator(".pr-modes").count(),0);
  if (width>=1000) {
    await page.goto(origin+"/#/papers/flash-attention");
    const outline=page.getByRole("separator",{name:"Resize outline"});
    const sizes=()=>page.evaluate(()=>[".pr-pdf",".ps-dialog",".ph-outline",".pr-pages"]
      .map(selector=>document.querySelector(selector).offsetWidth));
    await page.click('.ph-outline [data-chapter="4"]');
    await page.waitForSelector('.ps-text[data-page="4"]');
    const [pdf,companion]=await sizes();
    await drag(grip,96);
    const [wider,narrower,nav,pages]=await sizes();
    assert(wider>pdf+85 && narrower<companion-85);
    await drag(outline,70);
    const resized=await sizes();
    assert.deepEqual(resized,[wider,narrower,nav+70,pages-70]);
    assert.equal(await page.inputValue("[data-page-form] input"),"4");
    await page.click(".ph-toggle");
    assert(await outline.isHidden());
    assert((await sizes())[3]>pages);
    await page.click(".ph-toggle");
    await shot("resized");
    await collapse();
    assert(await outline.isVisible());
    await page.click(".ph-toggle");
    assert(await outline.isHidden());
    await shot("full-width");

    // Each paper owns both visibility settings. Returning via a reading
    // link or reloading should also restore the individual panel widths.
    async function panels(companionOpen,outlineOpen) {
      await page.waitForSelector(".ph-outline [aria-current]",{state:"attached"});
      await page.waitForSelector(".pr-pdf[open] .ps-text");
      assert.equal(await page.locator(".ph-toggle").getAttribute("aria-expanded"),String(outlineOpen));
      assert.equal(await page.locator(".ph-outline").isVisible(),outlineOpen);
      assert.equal(await outline.isVisible(),outlineOpen);
      assert.equal(await page.locator(".ph-companion").getAttribute("aria-expanded"),String(companionOpen));
      assert.equal(await page.locator("#ph-help").isVisible(),companionOpen);
      assert.equal(await grip.isVisible(),companionOpen);
      assert(await page.locator(".pr-guide").isHidden());
      if (!companionOpen) assert(await page.locator(".pr-pdf").evaluate(el=>el.offsetWidth===el.parentElement.clientWidth));
    }
    await page.goto(origin+"/#/papers/loopserve");
    await page.waitForSelector("#ph-help .ph-entry");
    await panels(true,true);
    await page.goto(origin+"/#/papers/flash-attention/quick");
    await show.waitFor();
    await panels(false,false);
    await show.click();
    await page.reload();
    await panels(true,false);
    await page.click(".ph-toggle");
    await collapse();
    // At this width the outline defaults to closed, but we chose to show it.
    await page.setViewportSize({width:1100,height:900});
    await page.reload();
    await panels(false,true);
    await page.setViewportSize({width,height:900});
    await show.click();
    assert.equal(await hide.getAttribute("aria-expanded"),"true");
    assert.deepEqual(await sizes(),resized);
    assert(await grip.isVisible());
    assert.equal(await page.inputValue("[data-page-form] input"),"4");
    const quote=page.locator(".ps-text[data-page='4'] span").filter({hasText:/Attention/i}).first();
    async function explainQuote() {
      await quote.scrollIntoViewIfNeeded();
      await quote.evaluate(node=>window.getSelection().selectAllChildren(node));
      await page.getByRole("button",{name:"Explain",exact:true}).click();
      return explanation.boundingBox();
    }
    // The page 6 position survives a size reset and a different passage on page 4.
    const next=await explainQuote();
    assert.equal(next.x,movedX);
    assert.equal(next.y,8);
    await drag(corner,100,55);
    await drag(title,width,900);
    const moved=await explanation.boundingBox();
    assert(Math.abs(moved.x+moved.width-width+8)<1 && Math.abs(moved.y+moved.height-900+8)<1);
    await shot("explanation");
    await page.reload();
    await page.waitForSelector(".ph-outline [aria-current]");
    assert.deepEqual(await sizes(),resized);
    await page.click('.ph-outline [data-chapter="4"]');
    assert.deepEqual(await explainQuote(),moved);
    await page.setViewportSize({width:1100,height:600});
    await page.waitForFunction(()=>{
      const box=document.querySelector(".fa-floating").getBoundingClientRect();
      return box.right<=innerWidth && box.bottom<=innerHeight;
    });
    await page.setViewportSize({width,height:900});
    await page.waitForFunction(x=>document.querySelector(".fa-floating").getBoundingClientRect().x===x,moved.x);
    assert.deepEqual(await explanation.boundingBox(),moved);
    await title.dblclick();
    const reset=await explanation.boundingBox();
    assert(reset.x<moved.x && reset.width===moved.width);
    await corner.press("Escape");
    const reopened=await explainQuote();
    assert.equal(reopened.x,reset.x);
    assert.equal(reopened.width,reset.width);
    // A PDF follow-up belongs under its summary, even when several sections share p. 4.
    const pdfTop=await pane.evaluate(el=>el.scrollTop);
    await explanation.locator("[data-followup]").click();
    assert(await page.locator("#ph-help").isVisible(),"PDF follow-up hid the chapter summaries");
    const chat=page.locator("#ph-help .ph-thread #ph-chat");
    await chat.locator("textarea").waitFor();
    assert(await page.locator(".pr-guide").isHidden());
    assert(await outline.isVisible());
    assert.deepEqual(await sizes(),resized);
    assert.equal(await pane.evaluate(el=>el.scrollTop),pdfTop);
    assert.equal(await chat.evaluate(el=>el.closest(".ph-entry").firstChild.dataset.chapter),"3");
    assert.match(await chat.locator(".pt-context pre").textContent(),/Selected text on p. 4.*Attention/i);
    assert.match(await chat.locator(".pt-context pre").textContent(),/AI chapter summary/);
    assert.match(await chat.locator("textarea").inputValue(),/plain language|What does/);
    assert.equal(messages.length,0);
    const draft=await chat.locator("textarea").inputValue();
    await collapse();
    await show.click();
    assert.deepEqual(await sizes(),resized);
    assert.equal(await chat.locator("textarea").inputValue(),draft);
    await page.waitForFunction(top=>Math.abs(document.querySelector(".pr-pages").scrollTop-top)<=2,pdfTop);
    await shot("followup");
    await chat.locator("form button.primary").click();
    await chat.getByText(/The score matrix is stored/).waitFor();
    assert.equal(messages.length,1);
    assert.match(messages[0].context,/2.2 Standard Attention Implementation/);
    assert.doesNotMatch(messages[0].context,/GymHub guide, Why is attention expensive/);
    assert.deepEqual(await sizes(),resized);
    await page.click('#ph-help [data-ask="3"]');
    await collapse();
    await quote.scrollIntoViewIfNeeded();
    await quote.evaluate(node=>window.getSelection().selectAllChildren(node));
    await page.locator(".ps-select").getByRole("button",{name:"Ask",exact:true}).click();
    await chat.locator("textarea").waitFor();
    assert(await page.locator(".pr-guide").isHidden());
    assert.deepEqual(await sizes(),resized);
    await page.click('#ph-help [data-ask="3"]');
    // Asking temporarily reveals the companion without changing the preference.
    await page.reload();
    await panels(false,true);
    await page.setViewportSize({width:980,height:900});
    await page.waitForSelector(".ps-dialog:modal #ph-help");
    await page.setViewportSize({width,height:900});
    await show.waitFor();
    await panels(false,true);
    await show.click();
    await page.waitForSelector(".ps-dialog:not(:modal) #ph-help");
    assert(await page.locator(".pr-guide").isHidden());
    assert.deepEqual(await sizes(),resized);
    await outline.press("ArrowLeft");
    assert.equal((await sizes())[2],nav+54);
    await grip.press("Home");
    await outline.dblclick();
    assert.equal((await sizes())[0],pdf);
    await drag(grip,-500);
    assert((await sizes())[3]>=280);
    assert(await hide.isVisible());
    assert(await page.locator(".pr-tools").evaluate(el=>el.scrollWidth<=el.clientWidth && el.clientHeight<65));
    await collapse();
    await page.click('.ph-outline [data-chapter="0"]');
    await page.waitForSelector('.ps-text[data-page="1"]');
    assert(await show.isVisible());
    await show.click();
    await page.waitForSelector('#ph-help [data-chapter="0"][aria-current]');
    assert(await page.locator("#ph-help [data-chapter='0']").evaluate(el=>{
      const box=el.getBoundingClientRect(),pane=el.closest("dialog").getBoundingClientRect();
      return box.top>=pane.top && box.bottom<=pane.bottom;
    }));
    await drag(grip,850);
    assert((await sizes())[1]>=330);
    await fits();
  } else {
    await page.goto(origin+"/#/papers/flash-attention");
    assert(await hide.isHidden());
    await page.selectOption("#ph-help select","3");
    await page.click('#ph-help [data-chapter="3"]');
    const quote=page.locator(".ps-text[data-page='4'] span").filter({hasText:/Attention/i}).first();
    await quote.scrollIntoViewIfNeeded();
    await quote.evaluate(node=>window.getSelection().selectAllChildren(node));
    await page.getByRole("button",{name:"Explain",exact:true}).click();
    await explanation.locator("[data-followup]").click();
    await page.waitForSelector('#ph-help .ph-thread #ph-chat textarea');
    assert(await page.locator('#ph-help [data-chapter="3"] + .ph-summary').isVisible());
    assert.equal(messages.length,0);
    await fits();
  }
  assert.deepEqual(errors,[]);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1280,390]) await check(browser,width);
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
