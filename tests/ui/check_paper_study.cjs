const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const dir = path.resolve(process.argv[2]);
const origin = "http://gymhub.test";
const loop = require(path.join(dir,"../paper_paths/loopserve.json"));
const stream = require(path.join(dir,"../paper_paths/streamjit.json"));

async function check(browser,width) {
  const p = await browser.newPage({viewport:{width,height:900},colorScheme:width===390?"dark":"light"});
  const errors = [], chats = [];
  let user = "member";
  p.setDefaultTimeout(5500);
  p.on("pageerror",e=>errors.push(e.message));
  p.on("dialog",dialog=>dialog.accept());
  await p.route("**/*",route=>{
    const req = route.request(), url = new URL(req.url()), key = url.pathname;
    if (url.origin !== origin) return route.fulfill({body:""});
    if (key === "/" || key.startsWith("/static/"))
      return route.fulfill({path:path.join(dir,key==="/"?"index.html":path.basename(key))});
    if (key === "/api/plans/chat") {
      chats.push(req.postDataJSON());
      return route.fulfill({json:{text:"An illustrative example. [p. 6]"}});
    }
    if (req.method()!=="GET") errors.push(key);
    return route.fulfill({json:({
      "/api/me":{user:{uid:user,name:user},auth:"local",can_run:true,plan_agent:user==="another",study_chat:true},
      "/api/home":{gyms:[],runners:[]}, "/api/runners":{runners:[]},
      "/api/guest/papers/loopserve":loop,
      "/api/guest/papers/streamjit":stream,
      "/api/guest/papers":{papers:[{...loop,steps:5}]}
    })[key] || {}});
  });
  const fit = async () => assert(await p.evaluate(()=>document.documentElement.scrollWidth <= innerWidth+1));
  const select = async () => {
    const el = p.locator(".fa-reader #step-problem .paper-aid p,article.pr-summary > p").first();
    await el.scrollIntoViewIfNeeded();
    await el.evaluate(node=>{
      const range = new Range();
      range.selectNodeContents(node);
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
    });
    await p.waitForSelector(".ps-select:visible");
  };
  const modal = p.locator(".ps-dialog");
  const close = () => modal.locator("[data-close-study]").click();
  const notebook = () => p.click("[data-notebook]");
  const flash = origin + "/#/papers/flash-attention/";
  await p.goto(flash+"guide");
  await p.click("[data-bookmark]");
  await p.selectOption(".pw-nav select","new");
  assert.equal(await p.locator(".ps-lab").count(),0);
  await p.click("[data-advance]");
  await p.click("[data-prev]");
  assert.equal(await p.locator(".fa-matrix .first").count(),6);
  await fit();
  await p.selectOption(".pw-nav select","problem");
  await select();
  await p.getByRole("button",{name:"Add note",exact:true}).click();
  await modal.locator("textarea").fill("Private <img src=x> reminder");
  await modal.getByText("Save note").click();
  await p.reload();
  await p.locator("[data-notebook]").filter({hasText:"(1)"}).waitFor();
  assert.equal(await p.evaluate(()=>CSS.highlights.get("paper-notes").size),1);
  await notebook();
  assert.equal(await modal.locator("img").count(),0);
  await modal.getByText("Edit",{exact:true}).click();
  await modal.locator("textarea").fill("Private revision");
  await modal.getByText("Save note").click();
  await select();
  await p.locator(".ps-select").getByText("Explain",{exact:true}).click();
  await p.waitForSelector(".fa-help");
  assert(!await modal.isVisible());
  assert.match(await p.innerText(".fa-help"),/3 × 3 = 9.*1,048,576/);
  await p.click(".fa-close");
  await p.locator("#step-problem .paper-aid p").last().evaluate(el=>window.getSelection().selectAllChildren(el));
  await p.locator(".ps-select").getByText("Explain",{exact:true}).click();
  assert.match(await p.innerText(".fa-help"),/4 × 2 \+ 10/);
  await p.click(".fa-close");
  await select();
  await p.locator(".ps-select").getByText("Explain",{exact:true}).click();
  await p.click("[data-followup]");
  assert(!await modal.locator("[data-role]").isVisible());
  assert.equal(await modal.locator("[data-compare]").count(),0);
  assert.equal(chats.length,0);
  await modal.getByText("Work an example",{exact:true}).click();
  assert.match(await modal.locator("textarea").inputValue(),/selected passage.*small numbers/);
  assert.equal(chats.length,0);
  await modal.getByText("Send question").click();
  await modal.locator(".ps-log article").filter({hasText:"illustrative example"}).waitFor();
  assert.equal(await modal.locator(".ps-log article button").count(),1);
  assert.equal(await modal.locator(".ps-log article button").innerText(),"View p. 6");
  assert.equal(chats[0].paper,"flash-attention");
  assert.equal(chats[0].gym,"flash-attention");
  assert.match(chats[0].context,/Selected text.*Imagine a passage/);
  assert(!JSON.stringify(chats).includes("Private"));
  await modal.locator("textarea").fill("Why?");
  await modal.getByText("Send question").click();
  await modal.locator(".ps-log article").nth(1).filter({hasText:"illustrative example"}).waitFor();
  assert.equal(chats[1].history.length,1);
  // A source never discards the discussion, including on mobile where the PDF is modal.
  await modal.locator(".ps-log article button").first().click();
  await p.waitForSelector(".pr-pdf[open]");
  if(width>=1000) {
    assert(await modal.isVisible());
    assert(await p.locator(".pr-guide").isHidden(),"a citation opened a third pane");
  }
  await p.click(".pr-pdf [data-close]");
  if(width<1000) await p.click("[data-companion]");
  assert.equal(await modal.locator(".ps-log article").count(),2);
  const tools=async()=>{
    await notebook();
    await modal.getByText("Saved discussions and tools",{exact:true}).click();
  };
  await close();
  await tools();
  await modal.locator("[data-compare]").click();
  assert.equal(chats.length,2);
  await modal.locator("textarea").fill("Where could this fail?");
  await modal.getByText("Send to both").click();
  await modal.locator(".ps-log article").nth(3).filter({hasText:"illustrative example"}).waitFor();
  assert.equal(chats.length,4);
  assert.match(chats[2].question,/^Tutor.*[\s\S]*Where could this fail/);
  assert.match(chats[3].question,/^Reviewer.*[\s\S]*Where could this fail/);
  assert.equal(chats[2].history.length,2);
  assert.equal(chats[3].history.length,0);
  assert.equal(chats[2].context,chats[3].context);
  assert(!JSON.stringify(chats).includes("Private"));
  await modal.locator("[data-compare]").click();
  await modal.getByText("Explore this reply").last().click();
  assert.equal(await modal.locator(".ps-log article").count(),0);
  await modal.locator("textarea").fill("Branch draft");
  await modal.locator("[data-pin-thread]").click();
  await p.reload();
  await tools();
  await modal.locator("[data-parent]").waitFor();
  assert.equal(await modal.locator("textarea").inputValue(),"Branch draft");
  assert.equal(await modal.locator("[data-pin-thread]").getAttribute("aria-pressed"),"true");
  await modal.locator("[data-parent]").click();
  assert.equal(await modal.locator(".ps-log article").count(),3);
  await modal.locator("[data-role]").selectOption("2");
  assert.equal(await modal.locator(".ps-log article").count(),1);
  await close();
  await p.goto(flash+"master/equation");
  await p.waitForSelector("#step-equation[open]");
  await p.selectOption("[data-weight]","4");
  await p.click(".pr-derive summary");
  await p.locator(".fa-merge > p").filter({hasText:"paper calls"}).evaluate(node=>{
    const range=new Range();
    range.selectNodeContents(node);
    window.getSelection().removeAllRanges();
    window.getSelection().addRange(range);
  });
  await p.locator(".ps-select").getByText("Ask",{exact:true}).click();
  assert.equal(chats.length,4);
  assert.match(await modal.locator(".pt-context pre").textContent(),/weights 1, 1 and 4.* = 8/);
  await close();
  await tools();
  await modal.getByText("Show code").click();
  assert.match(await modal.locator(".ps-example").innerText(),/1.38629.*# 8/);
  await close();
  await notebook();
  await modal.getByText("Go to passage").click();
  await p.waitForSelector("#step-problem[open]");
  await p.waitForFunction(()=>CSS.highlights.get("paper-notes")?.size === 1);
  await notebook();
  await modal.getByText("Delete").click();
  await close();
  assert.equal(await p.evaluate(()=>CSS.highlights.get("paper-notes").size),0);
  await p.goto(origin+"/#/papers/loopserve/guide");
  await p.waitForSelector("#step-problem[open] .paper-aid");
  await p.click("#step-method > summary");
  assert.match(await p.innerText(".ps-caption"),/2 fewer waves/);
  await p.locator("[data-param=A]").selectOption("4");
  await p.locator("[data-param=C]").selectOption("1");
  assert.match(await p.innerText(".ps-caption"),/finish together/);
  await p.click("[data-reset]");
  await p.locator(".ps-wave input").fill("3");
  assert.match(await p.innerText(".ps-caption"),/idle.*C1/);
  await fit();
  await p.click("[data-companion]");
  assert.equal(await modal.locator("textarea").count(),0);
  await modal.getByText("Challenge the claim").click();
  assert.match(await modal.locator(".ps-example").innerText(),/exit policy/);
  await close();
  await notebook();
  await modal.getByText("New note").click();
  await modal.locator("textarea").fill("Try different exit lengths");
  await modal.getByText("Save note").click();
  await p.goto(origin+"/#/papers");
  await p.locator(".ps-history a").filter({hasText:"Saved for later"}).waitFor();
  await p.locator(".ps-history a").filter({hasText:"LoopServe"}).click();
  await p.getByRole("button",{name:"Open five-question guide"}).click();
  await p.waitForSelector("#step-method[open]");
  user = "another";
  await p.reload();
  await p.waitForSelector("#step-problem[open]");
  assert.equal(await p.locator("[data-pick]").count(),0);
  await p.locator("[data-notebook]").filter({hasText:"(0)"}).waitFor();
  await p.goto(origin+"/#/papers/streamjit/guide");
  await p.click("[data-bookmark]");
  await select();
  await p.locator(".ps-select").getByText("Highlight").click();
  await p.click("#step-method > summary");
  await p.selectOption("[data-param=a]","1");
  await p.selectOption("[data-param=b]","1");
  assert.match(await p.innerText(".ps-lab output"),/Exactly one = 0/);
  await p.click("[data-companion]");
  await modal.getByText("What happens with my inputs?",{exact:true}).click();
  assert.match(await modal.innerText(".pt-starters details[open]"),/Exactly one = 0/);
  await modal.locator("textarea").fill("Why does this produce zero alerts counted as correct?");
  assert.equal(await modal.getByText("Work an example",{exact:true}).isVisible(),false);
  await modal.getByText("Send question").click();
  await modal.locator(".ps-log article").filter({hasText:"illustrative example"}).waitFor();
  assert.equal(chats.at(-1).paper,"streamjit");
  assert.match(chats.at(-1).context,/GymHub illustration only[\s\S]*Exactly one = 0/);
  assert(!chats.at(-1).gym);
  await close();
  await p.goto(origin+"/#/papers");
  const history = p.locator(".ps-history");
  await history.getByText("StreamJIT",{exact:true}).waitFor();
  assert(!((await history.innerText()).includes("FlashAttention")));
  await history.locator("a").filter({hasText:"1 notebook item"}).click();
  await p.getByRole("button",{name:"Open five-question guide"}).click();
  await p.waitForSelector("#step-method[open]");
  await p.click("#step-problem > summary");
  await p.waitForFunction(()=>CSS.highlights.get("paper-notes")?.size===1);
  await notebook();
  assert.equal(await modal.locator("blockquote").count(),1);
  assert.deepEqual(errors,[]);
  await p.close();
}
(async()=>{
  const browser = await chromium.launch();
  try { for (const width of [1280,390]) await check(browser,width); }
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
