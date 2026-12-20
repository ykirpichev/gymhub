// Real board rendering with isolated inference and workspace responses. No paid calls.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];
async function check(browser,width) {
  const page = await browser.newPage({viewport:{width,height:780},colorScheme:width === 390 ? "dark" : "light"});
  page.setDefaultTimeout(6500);
  const errors = [], prompts = [], requests = [];
  let remote = false, tutor = true, fail = false, hosted = false;
  const url = base + "/#/task/terminal/fix_rate_limiter";
  const messages = [];
  const session = {session_id:"test-pair", mode:"practice", state:"running", where:"remote", entrant:{humans:1}, entrant_id:"ann",
    agents:[{id:"copilot", name:"Test <agent>", heard_at:1234}], terminal_url:base+"/demo-terminal", pair_messages:messages};
  page.on("pageerror",e=>errors.push(e.message));
  await page.route("**/api/me",async route=>{
    const response = await route.fetch();
    const models = [{id:"deepseek",name:"DeepSeek",default:true},{id:"kimi",name:"Kimi"}];
    return route.fulfill({response, json:{...await response.json(), plan_agent:tutor,
      hosted_agents:{launch_available:hosted,models}}});
  });
  await page.route("**/demo-terminal",route=>route.fulfill({body:"Test workspace",contentType:"text/html"}));
  await page.route("**/api/env/tasks/terminal/fix_rate_limiter",async route=>{
    const response = await route.fetch(), data = await response.json();
    return route.fulfill({response,json:{...data,remote:{available:true},sessions:remote?[session]:[],
      week:{title:"Week 50",competition_id:"weekly"}}});
  });
  await page.route("**/api/plans/chat",route=>{
    prompts.push(route.request().postDataJSON());
    if (fail) return route.fulfill({status:429,json:{detail:"Try again later"}});
    return route.fulfill({contentType:"application/x-ndjson",body:[{text:"Use a boundary case.\n"},{text:"```py\nassert allowed(t)\n```\n<img src=x>"},{done:true}].map(x=>JSON.stringify(x)+"\n").join("")});
  });
  await page.route("**/api/env/sessions/**",route=>{
    if (route.request().method()==="GET") return route.fulfill({json:{session}});
    requests.push(route.request().url());
    messages.push({role:"human",seq:messages.length+1,text:route.request().postDataJSON().text});
    return route.fulfill({json:{messages}});
  });
  const fits = async () => assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const chat = page.locator(".pair-chat");
  const input = chat.locator("textarea");
  const open = async () => {
    await page.locator(".pair-chat").waitFor({state:"attached"});
    if (await page.locator(".pair-toggle").isVisible()) await page.locator(".pair-toggle").click();
    else if(width<=940) await page.locator(".pair-tabs button").last().click();
    await chat.waitFor();
  };
  await page.goto(url);
  await page.locator(".pair-modes").waitFor();
  await fits();
  await page.locator(".pair-modes button").nth(2).click();
  assert(await page.locator("#env-start").isVisible());
  await page.locator(".pair-modes button").first().click();
  assert(await page.locator("form[data-quick] button.primary").isVisible());
  assert.equal(await page.locator("#env-attempt-mode").inputValue(),"challenge");
  await page.locator("#env-attempt-mode").selectOption("practice");
  await page.locator(".pair-rules > summary").click();
  assert.match(await page.locator("#env-attempt-policy").innerText(),/Practice/i);
  await page.locator(".pair-rules > summary").click();
  await open();
  if (width > 940) {
    await page.locator(".pair-collapse").click();
    assert(!await chat.isVisible());
    await page.locator(".pair-collapse").click();
  }
  await chat.getByText("Give me a hint").click();
  assert.equal(prompts.length,0);
  await input.press("Enter");
  await chat.getByText("Copy code").first().waitFor();
  assert.equal(await chat.locator("img").count(),0);
  assert.match(prompts[0].practice_task,/terminal__fix_rate_limiter/);
  assert.deepEqual(prompts[0].history,[]);
  await chat.getByText("Explain code").click();
  await chat.locator("input[type=file]").setInputFiles({name:"limiter.py",mimeType:"text/plain",buffer:Buffer.from("return count <= limit")});
  await page.waitForFunction(()=>document.querySelector(".pair-composer textarea").value.includes("limiter.py"));
  await input.press("Enter");
  await chat.getByText("Copy code").nth(1).waitFor();
  assert.equal(prompts[1].history.length,1);
  await fits();
  await input.fill("Keep my draft");
  await page.reload();
  await open();
  assert.equal(await input.inputValue(),"Keep my draft");
  assert.equal(await chat.locator(".pair-log pre").count(),2);
  fail = true;
  await input.press("Enter");
  await chat.getByText("Try again later").waitFor();
  assert.equal(await input.inputValue(),"Keep my draft");
  remote=true;
  session.ide_url = base + "/demo-editor/?folder=/app";
  session.deadline = Math.floor(Date.now()/1000)+2700;
  await page.route("**/demo-editor/?folder=*",route=>route.fulfill({body:"Test VS Code",contentType:"text/html"}));
  await page.addInitScript(() => {
    window.EventSource = class {
      constructor(url) { if (String(url).includes("gymhub/help")) window.editorEvents = this; }
      close() { this.closed = true; }
    };
  });
  await page.reload();
  const editor = page.locator('iframe[title="VS Code"]');
  await editor.waitFor();
  assert(!await chat.isVisible());
  const initial = await editor.boundingBox();
  assert(initial.width >= width - 28 && initial.height > 600, JSON.stringify(initial));
  await page.evaluate(()=>{
    window.frame0=document.querySelector("#env-work iframe");
    window.editorEvents.onopen();
  });
  await page.locator(".pair-bar [data-quick-refresher]").click();
  await page.getByRole("heading", {name:"Rate limits and clocks"}).waitFor();
  await page.keyboard.press("Escape");
  await page.locator(".pair-task").click();
  await page.locator("dialog .repo-brief").waitFor();
  await page.keyboard.press("Escape");
  await page.locator(".pair-setup").click();
  await page.locator("dialog #env-solo-agents").waitFor();
  await page.keyboard.press("Escape");
  await page.locator(".pair-finish").click();
  await page.locator("#env-solo-cost").waitFor();
  await page.keyboard.press("Escape");
  await page.locator(".pair-focus").click();
  assert((await editor.boundingBox()).height > initial.height);
  await page.locator(".pair-focus").click();
  await page.locator('.env-ws-tab[data-pane="term"]').click();
  await page.locator('iframe[title="Terminal"]').waitFor();
  await page.locator('.env-ws-tab[data-pane="ide"]').click();
  await open();
  await fits();
  if (width>940) {
    const reduced = (await editor.boundingBox()).width;
    assert(reduced < initial.width && reduced > width*.62);
    await page.locator(".pair-divider").press("ArrowLeft");
    assert((await editor.boundingBox()).width < reduced);
  } else assert(!await editor.isVisible());
  await input.fill("Existing draft");
  await chat.locator(".pair-close").click();
  const explain = (kind,text) => page.evaluate(item=>window.editorEvents.onmessage({data:JSON.stringify(item)}),{kind,text});
  await explain("code","limiter.py:4\n<svg onload=alert(1)>");
  assert.equal(await input.inputValue(),"Existing draft");
  assert.equal(await chat.locator(".pair-preview svg").count(),0);
  await chat.getByText("Dismiss").click();
  await input.fill("");
  await explain("structure","Project files\nlimiter.py\ntest.py");
  await chat.getByText("Add to question").click();
  assert.match(await input.inputValue(),/project structure.*limiter.py/s);
  await chat.getByText("Implement a fix").click();
  assert.equal(requests.length,0);
  await input.press("Enter");
  await chat.locator(".pair-turn.mine").waitFor();
  await page.waitForFunction(()=>!document.querySelector(".pair-composer textarea").readOnly);
  assert.deepEqual(requests,[base+"/api/env/sessions/test-pair/chat"]);
  assert.match(messages[0].text,/Don’t submit/);
  assert.match(messages[0].text,/Project files.*limiter.py/s);
  assert.equal(prompts.length,3);
  await input.fill("Second question");
  messages.push({role:"agent",seq:2,text:"Ready for review"});
  await chat.getByLabel("Refresh agent messages").click();
  await chat.getByText("Ready for review").waitFor();
  assert.equal(await input.inputValue(),"Second question");
  assert(await page.evaluate(()=>window.frame0 && window.frame0===document.querySelector("#env-work iframe")));
  await chat.getByText("Private tutor",{exact:true}).click();
  assert.equal(await input.inputValue(),"Keep my draft");
  await chat.getByText("Workspace agent",{exact:true}).click();
  assert.equal(await input.inputValue(),"Second question");
  await fits();
  await chat.locator(".pair-close").click();
  await editor.waitFor();
  assert.equal((await editor.boundingBox()).width,initial.width);
  messages.push({role:"agent",seq:3,text:"Another reply"});
  await page.evaluate(session=>pairWorkspace.update(session),session);
  await page.getByLabel("Agent chat, new reply").click();
  await chat.getByText("Another reply").waitFor();
  assert.equal(await input.inputValue(),"Second question");
  await chat.getByText("Private tutor",{exact:true}).click();
  await explain("code","limiter.py:4\nreturn count < limit");
  await chat.getByText("Add to question").click();
  fail = false;
  await input.press("Enter");
  await chat.getByText("Copy code").nth(2).waitFor();
  assert.match(prompts.at(-1).question,/Keep my draft.*limiter.py:4.*return count/s);
  assert.equal(requests.length,1);
  await input.fill("Keep my draft");
  delete session.ide_url;
  session.agents[0].heard_at = 0;
  await page.reload();
  await page.locator('iframe[title="Terminal"]').waitFor();
  await open();
  assert.equal(await input.inputValue(),"Keep my draft");
  await fits();
  remote=false; tutor=false;
  await page.reload();
  await open();
  assert(await chat.getByText("Copy prompt").isVisible());
  assert.equal(await chat.locator(".pair-log pre").count(),0);
  // Model selection should follow this particular team attempt without launching inference.
  await page.route("**/api/env/tasks/teams/prefix_cache_serving",route=>route.fulfill({json:{
    task:{id:"cache",title:"Cache the prompt",modes:["practice"],statement:"Compare tokens.",
      env:{limits:{wall_sec:2700}},team:{parts:[{id:"cache",title:"Cache",weight:1}]}},
    sessions:[],remote:{available:true}
  }}));
  const calls = [];
  await page.route("**/api/env/entrants/quick",route=>{
    calls.push(route.request().postDataJSON());
    return route.fulfill({json:{entrant:{entrant_id:"hosted-team"}}});
  });
  await page.route("**/api/env/sessions",route=>{
    calls.push(route.request().postDataJSON());
    return route.fulfill({json:{session:{session_id:"hosted-session"}}});
  });
  await page.goto(base+"/#/task/teams/prefix_cache_serving");
  await page.getByRole("heading",{name:"Cache the prompt"}).waitFor();
  assert.equal(await page.locator("[data-hosted-quick]").count(),0);
  hosted=true;
  await page.reload();
  const model = page.getByLabel("Modal model");
  assert.equal(await model.inputValue(),"deepseek");
  await model.selectOption("kimi");
  await fits();
  assert.equal(calls.length,0);
  await page.getByRole("button",{name:"Set up hosted agent"}).click();
  await page.waitForFunction(()=>sessionStorage.getItem("gymhub:hosted-model:hosted-session")==="kimi");
  assert.equal(calls.length,2);
  assert.deepEqual(calls[0],{agents:[{kind:"opencode"}],include_me:true});
  assert.equal(calls[1].where,"remote");
  assert.equal(calls[1].entrant_id,"hosted-team");
  assert.equal(requests.length,1); // Only the earlier workspace chat.
  assert.deepEqual(errors,[]);
  await page.close();
}
(async()=>{
  const browser=await chromium.launch();
  try { for(const width of [1280,390]) await check(browser,width); }
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
