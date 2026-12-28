// Three guided papers, with a real browser and a simulated tutor.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const dir = path.resolve(process.argv[2]);
const origin = "http://gymhub.test";
const preview = process.env.GYMHUB_LESSON_PREVIEW;

async function check(browser,width) {
  const p = await browser.newPage({viewport:{width,height:900},colorScheme:width<600?"dark":"light"});
  const errors = [], messages = [];
  let uid = "reader", revision = "2612.20721v1";
  p.on("pageerror",error=>errors.push(error.message));
  p.setDefaultTimeout(6000);
  await p.route("**/*",route=>{
    const req = route.request(), url = new URL(req.url()), key = url.pathname;
    if (url.origin!==origin) {
      const headers = {"Access-Control-Allow-Origin":"*"};
      if (preview && key.endsWith(".mjs"))
        return route.fulfill({headers,path:path.join(preview,path.basename(key)),contentType:"text/javascript"});
      if (!preview && key.endsWith(".mjs")) return route.fulfill({headers,contentType:"text/javascript",body:`
        export const GlobalWorkerOptions={};
        export function getDocument() {
          return {destroy:async()=>{},promise:Promise.resolve({
            numPages:34,
            getOutline:async()=>[
              {title:"Opening",dest:[0,{name:"XYZ"},0,700]},
              {title:"Analysis",dest:[0,{name:"XYZ"},0,300]}],
            getPage:async()=>({
              getViewport:()=>({width:612,height:792,convertToViewportPoint:(x,y)=>[x,792-y]}),
              getTextContent:async()=>({items:["Intro evidence","Analysis evidence"].map((str,i)=>
                ({str,width:60,height:12,transform:[1,0,0,1,70,640-i*400]}))}),
              render:()=>({promise:Promise.resolve()})
            })
          })};
        }`});
      if (preview && url.hostname==="arxiv.org") {
        const file = {"2205.14135v2":"fa","2612.20507v1":"loop"}[path.basename(key)] || path.basename(key);
        return route.fulfill({headers,path:path.join(preview,"pdfs",file+".pdf"),contentType:"application/pdf"});
      }
      return route.fulfill({body:""});
    }
    if (key==="/static/scratch-worker.js") return route.fulfill({contentType:"text/javascript",body:`
      onmessage=({data:{source}})=>{
        if (!source.includes("print(full, tiled")) return postMessage({error:"Bad source"});
        postMessage({output:source.startsWith("weight = 3")?"7.6 7.6000000000000005 8.88e-16":"8 8 0"});
      };`});
    if (!preview && key==="/static/paper-summary-index.js")
      return route.fulfill({contentType:"text/javascript",body:'const verifiedPaperSummaries={"2612.20721v1":"abc","2612.00001v2":"xyz"};'});
    if (!preview && key==="/api/guest/papers/scheduled")
      return route.fulfill({json:{...require(path.join(dir,"../paper_paths/biseek.json")),id:"scheduled",arxiv:"2612.00003",
        chapterData:{version:"2612.00003v3",writer:"gpt-6-luna",reviewer:"gpt-6-luna",
          tree:[{title:"Results",page:1,top:.1,summary:"Stored after review.",children:[
            {title:"Limits",page:2,top:.2,summary:"Nested result.",children:[]}]}]}}});
    if (!preview && key==="/api/guest/papers/imported")
      return route.fulfill({json:{...require(path.join(dir,"../paper_paths/biseek.json")),id:"imported",arxiv:"2612.00001"}});
    if (!preview && key==="/static/paper-summary-2612.00001v2.json")
      return route.fulfill({json:{version:"2612.00001v2",writer:"gpt-6-luna",reviewer:"gpt-6-luna",
        tree:[{title:"Opening",page:1,top:.1,summary:"Summary for a live import.",children:[]}]}});
    if (!preview && key==="/static/paper-summary-2612.20721v1.json") {
      assert.equal(url.searchParams.get("v"),"abc");
      return route.fulfill({json:{version:revision,writer:"gpt-6.3-astra",reviewer:"gpt-6.2-sol",
        tree:[{title:"Opening",page:1,top:.1,summary:"Verified opening <b>plain text</b>",children:[]},
          {title:"Analysis",page:1,top:.6,children:[]}]}});
    }
    if (key==="/" || key.startsWith("/static/"))
      return route.fulfill({path:path.join(dir,key==="/"?"index.html":path.basename(key))});
    if (key==="/api/plans/chat") {
      messages.push(req.postDataJSON());
      return route.fulfill({json:{text:"Review the ordering constraint on p. 3."}});
    }
    return route.fulfill({json:({
      "/api/me":{user:{uid,name:uid},auth:"local",can_run:true,plan_agent:true},
      "/api/home":{gyms:[],runners:[]}, "/api/runners":{runners:[]},
      "/api/guest/papers/loopserve":require(path.join(dir,"../paper_paths/loopserve.json")),
      "/api/guest/papers/biseek":require(path.join(dir,"../paper_paths/biseek.json"))
    })[key] || {}});
  });
  const guide = p.locator(".pr-guide");
  const fits = async ()=>assert(await guide.evaluate(el=>el.scrollWidth<=el.clientWidth+1),"guide overflow "+width);
  const open = async id=>{
    await p.goto(origin+"/#/papers/"+id+"/guide");
    await p.waitForSelector(".fa-reader");
    await p.waitForSelector("#step-problem[open] .paper-aid");
    assert.equal(await p.locator(".pr-modes, .pl-review, [data-lost]").count(),0);
    assert.equal(await p.locator("[data-pick]:visible").count(),0);
    if (preview) {
      if (width>=600) await p.waitForSelector(".pr-sheet canvas");
      await p.screenshot({path:path.join(preview,id+width+".png")});
    }
    await fits();
  };
  const jump = id=>p.selectOption(".pw-nav select",id);
  await open("flash-attention");
  const tab=name=>p.getByRole("tab",{name,exact:true}).click();
  await p.click("[data-guide-help]");
  assert.equal(await p.locator("#ph-help > .ph-entry").count(),10);
  assert.equal(await p.locator("#ph-help [data-chapter]").count(),31);
  assert.match(await p.innerText("#ph-help"),/A Related Work/);
  assert.equal(await p.locator("#ph-help [data-generate]").count(),0);
  if (width>=1000) {
    await p.click('.ph-outline [data-chapter="4"]');
    assert.equal(await p.inputValue("[data-page-form] input"),"4");
  } else await p.selectOption("#ph-help select","4");
  assert.deepEqual(await p.locator(".ph-tabs button").allTextContents(),["Reading companion","Code"]);
  await p.click('[data-tip="4"]');
  assert.match(await p.innerText("#ph-tip-4"),/1\/6/);
  assert.equal(messages.length,0);
  const text=p.locator('[data-chapter="4"] + .ph-summary');
  await text.evaluate(el=>{
    const start=el.textContent.indexOf("weighted average");
    window.getSelection().setBaseAndExtent(el.firstChild,start,el.firstChild,start+16);
  });
  await p.getByRole("button",{name:"Ask about selection",exact:true}).click();
  await p.waitForSelector("#ph-chat textarea");
  assert.equal(await p.inputValue("#ph-chat textarea"),"“weighted average” ");
  assert.equal(await p.locator("#ph-chat").evaluate(el=>el.closest(".ph-entry").firstChild.dataset.chapter),"4");
  assert.equal(messages.length,0);
  await p.fill("#ph-chat textarea","Draft for chapter three");
  await p.click('[data-ask="0"]');
  await p.waitForSelector("#ph-chat textarea");
  assert.equal(await p.inputValue("#ph-chat textarea"),"");
  assert.equal(await p.innerText('[data-ask="4"]'),"Draft");
  await p.click('[data-ask="4"]');
  await p.waitForSelector("#ph-chat textarea");
  assert.equal(await p.inputValue("#ph-chat textarea"),"Draft for chapter three");
  await p.fill("#ph-chat textarea","What does the running sum track?");
  await p.click("#ph-chat form button.primary");
  await p.waitForSelector("#ph-chat .ps-log article");
  await p.locator("#ph-chat .ps-log article").filter({hasText:"ordering constraint"}).waitFor();
  const sent=messages.pop();
  assert.match(sent.context,/AI chapter summary.*Rescaling/);
  assert.match(sent.context,/Illustrative guide explanation.*1\/6/);
  assert.doesNotMatch(sent.context,/Draft for chapter/);
  await p.click('[data-ask="4"]');
  assert.equal(await p.innerText('[data-ask="4"]'),"1 reply");
  await p.click('[data-ask="4"]');
  await p.waitForSelector("#ph-chat .ps-log article");
  await p.click("#ph-tip-4 [data-try]");
  await p.selectOption("#ph-code select","3");
  await tab("Reading companion");
  assert.match(await p.innerText("#ph-tip-4"),/20.0%/);
  assert.match(await p.innerText("#ph-tip-4"),/1\/5/);
  assert.equal(await p.innerText('[data-ask="4"]'),"Ask");
  await tab("Code");
  for (const value of ["3","4"]) {
    await p.selectOption("#ph-code select",value);
    assert.equal(await p.inputValue("[data-weight]"),value);
    await p.click(".ph-run button");
    await p.waitForSelector("#ph-code table");
  }
  assert.deepEqual(await p.locator("#ph-code tbody tr").nth(2).locator("td").allTextContents(),["7.6","8"]);
  assert(await p.locator(".ps-dialog").evaluate(el=>el.scrollWidth<=el.clientWidth+1));
  await p.click("[data-close-study]");
  await p.waitForSelector(".pr-guide");
  const problem = p.locator("#step-problem");
  await problem.locator('[aria-label="Explain attention"]').click();
  assert.match(await p.innerText(".fa-help"),/Each token/);
  await p.click(".fa-close");
  await p.click('[aria-label="Explain score"]');
  assert.match(await p.innerText(".fa-help"),/1 × 3/);
  assert.doesNotMatch(await p.innerText(".fa-help"),/ℓ|Discuss|I know this/);
  await p.click(".fa-close");
  await p.goto(origin+"/#/papers");
  await p.waitForSelector("#view:not(:has(.fa-reader))");
  // Ratings saved before the simplified reader still transfer to other guides.
  await p.evaluate(()=>{
    const key="gymhub:paper-study:v1:"+JSON.stringify(["reader","flash-attention"]);
    const doc=JSON.parse(localStorage.getItem(key));
    doc.workspace.ratings={attention:{known:true,time:Date.now()}};
    localStorage.setItem(key,JSON.stringify(doc));
  });
  await open("flash-attention");
  assert.equal(await p.locator('[aria-label="Explain attention"]').count(),0);
  await p.click("[data-companion]");
  await p.getByText("Why is it faster?",{exact:true}).click();
  assert.match(await p.innerText(".pt-starters details[open]"),/40.3 → 4.4 GB.*5.7 times/);
  assert.equal(messages.length,0);
  await p.click("[data-close-study]");
  await jump("equation");
  await p.selectOption("[data-weight]","3");
  await p.click("[data-companion]");
  await p.getByText("Why does rescaling work?",{exact:true}).click();
  assert.match(await p.innerText(".pt-starters details[open]"),/1\/5/);
  await p.click("[data-close-study]");
  await p.selectOption("[data-weight]","4");
  await p.click(".pr-derive summary");
  await p.click('#step-equation [aria-label="Explain ℓ"]');
  assert.match(await p.innerText(".fa-help"),/0.25 . 0.25 . 1 = 1.5/);
  await p.click(".fa-close");
  await fits();
  await open("loopserve");
  await p.click('[aria-label="Explain KV cache"]');
  assert.match(await p.innerText(".fa-help"),/earlier tokens/);
  await p.click(".fa-close");
  await jump("method");
  assert.match(await p.innerText(".ps-model"),/2 × 6 − 8 = 4 idle/);
  await p.selectOption("[data-param=A]","4");
  assert.match(await p.innerText(".ps-model"),/saves 0 waves/);
  await p.click("[data-guide-help]");
  assert.equal(await p.locator("#ph-help > .ph-entry").count(),8);
  await tab("Code");
  assert.match(await p.textContent("#ph-code code"),/A = 4/);
  await p.click("[data-close-study]");
  await jump("results");
  await p.waitForSelector("#step-results .pr-chart");
  await fits();
  await open("biseek");
  assert.equal(await problem.locator('[aria-label="Explain attention"]').count(),0);
  await p.click('[aria-label="Explain causal"]');
  assert.match(await p.innerText(".fa-help"),/look back/);
  await p.click(".fa-close");
  await p.selectOption("[data-person]","receiver");
  assert.equal(await p.locator(".pl-target[data-actor='1']").count(),2);
  await p.selectOption("[data-mask]","past");
  assert.equal(await p.locator(".pl-target").count(),0);
  await jump("method");
  assert.match(await p.innerText(".ps-caption"),/Unit 1 only with 6/);
  assert.match(await p.innerText(".pl-invalid"),/Invalid/);
  await p.selectOption("[data-param=s]","7");
  assert.match(await p.innerText(".ps-caption"),/Unit 2 only with 7/);
  await p.selectOption("[data-param=s]","2");
  await p.selectOption("[data-param=e]","0");
  assert.match(await p.innerText(".ps-caption"),/Tie/);
  const method = p.locator("#step-method");
  await method.locator(".fa-check summary").click();
  const prompt=method.locator(".paper-check-q");
  const old=await prompt.innerText();
  await p.click(".paper-step[open] .paper-reveal");
  await p.selectOption("[data-param=s]","7");
  assert.notEqual(await prompt.innerText(),old);
  assert(await method.locator(".paper-feedback").isHidden());
  await p.reload();
  await p.waitForSelector("#step-method[open]");
  assert.equal(await p.inputValue("[data-param=s]"),"7");
  await p.click("[data-companion]");
  const question = p.locator(".ps-dialog textarea");
  assert.equal(await question.inputValue(),"");
  await question.fill("Why does the interval need an ordering constraint?");
  assert.equal(messages.length,0);
  await p.getByText("Send question",{exact:true}).click();
  await p.locator(".ps-log article").filter({hasText:"ordering constraint"}).waitFor();
  assert.equal(messages.length,1);
  assert.match(messages[0].context,/Unit 2 only = 7/);
  await p.click("[data-close-study]");
  await fits();
  if (!preview) {
    await p.click("[data-guide-help]");
    const shared=p.locator("#ph-help .ph-summary");
    await shared.waitFor();
    assert.equal(await shared.innerText(),"Verified opening <b>plain text</b>");
    assert.equal(await shared.locator("b").count(),0);
    assert.match(await p.innerText("#ph-help"),/Checked by Sol/i);
    assert.equal(await p.locator("#ph-help [data-generate]").count(),0);
    assert.equal(messages.length,1);
    revision="2612.20721v2";
    await p.reload();
    await p.click("[data-guide-help]");
    await p.locator("#ph-help [data-chapter='1']").waitFor();
    assert.equal(await shared.count(),0);
    assert.equal(messages.length,1);
    revision="2612.20721v1";
    await p.click("[data-close-study]");
  }
  uid="second";
  await p.reload();
  await p.waitForSelector("#step-problem[open]");
  assert.equal(await p.inputValue("[data-param=s]"),"5");
  assert.equal(await problem.locator('[aria-label="Explain attention"]').count(),1);
  if (!preview) {
    await p.click("[data-guide-help]");
    await p.locator("#ph-help .ph-summary").filter({hasText:"Verified opening"}).waitFor();
    await p.goto(origin+"/#/papers/scheduled");
    await p.locator("#ph-help .ph-summary").filter({hasText:"Stored after review."}).waitFor();
    assert.match(await p.textContent("#ph-help"),/Nested result/);
    assert.equal(messages.length,1);
    // Opening an imported paper skips the guide prediction without answering it.
    await p.goto(origin+"/#/papers/imported");
    await p.locator("#ph-help .paper-tag").filter({hasText:/Second pass by Luna/i}).waitFor();
    await p.locator("#ph-help .ph-summary").filter({hasText:"Summary for a live import."}).waitFor();
    await p.click("[data-close-study]");
    await p.click('[data-pick="-1"]');
    await p.click("[data-guide-help]");
    await p.locator("#ph-help .ph-summary").filter({hasText:"Summary for a live import."}).waitFor();
    assert.equal(messages.length,1);
  }
  assert.deepEqual(errors,[]);
  await p.close();
}

async function checkNamedOutline() {
  const {outline}=require(path.join(dir,"paper-chapters.js"));
  const dest=(page,y)=>[page,{name:"XYZ"},30,y];
  const pages=[["1 Introduction","1.1 Setup"],["2 Results"]];
  const doc={
    numPages:2, getOutline:async()=>null,
    getDestinations:async()=>({"section.2":dest(0,10),"section.1":dest(0,750),
      "subsection.1.1":dest(0,500),"figure.1":dest(0,450)}),
    getPage:async page=>({
      getViewport:()=>({height:800,convertToViewportPoint:(x,y)=>[x,800-y]}),
      getTextContent:async()=>({items:pages[page-1].map((str,i)=>
        ({str,height:12,width:50,transform:[1,0,0,1,30,740-i*250]}))})
    })
  };
  const tree=await outline(doc);
  assert.deepEqual(tree.map(n=>[n.title,n.page]),[["1 Introduction",1],["2 Results",2]]);
  assert.equal(tree[0].children[0].title,"1.1 Setup");
  assert.equal((await outline({numPages:2}))[1].title,"Page 2");
}

(async()=>{
  await checkNamedOutline();
  const browser = await chromium.launch();
  try { for (const width of [1280,390,320]) await check(browser,width); }
  finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
