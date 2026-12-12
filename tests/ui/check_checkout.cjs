// Exercise the real page with local API fixtures. Any request to paid execution fails this test.
"use strict";
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const dir = process.argv[2];
const origin = "http://gymhub.test";
const slug = "checkout_ledger";
const task = {...require(path.resolve(dir, "../../../gyms/teams/problems/checkout_ledger/problem.json")),
  id:"ledger-v1", gym_id:"teams", task_id:slug, modes:["practice"], statement:"Read TEAM.md", hints:["Check money."]};
const result = {status:"failed", tier:"trusted_worker", reward:0.2, elapsed_ms:134000, usage:{cost_usd:0.021161},
  components:{part_money:1, part_payments:0, part_pricing:0, part_ledger:0, system:0}};

async function check(browser, width) {
  const page = await browser.newPage({viewport:{width, height:900}, colorScheme:width === 390 ? "dark" : "light"});
  page.setDefaultTimeout(6000);
  const errors = [], posts = [];
  const me = {user:{name:"Engineer",uid:"ann"}, env_tasks:true, auth:"local", can_run:true,
    hosted_agents:{launch_available:true, models:[{name:"DeepSeek", default:true}]}};
  const data = {task, sessions:[], remote:{available:true}, week:{title:"Weekly",competition_id:"arena"},
    attempt_policy:{id:"arena-policy"}, weekly_task:{id:task.id,team:true}};
  page.on("pageerror", e=>errors.push(e.message));
  await page.route("**/*", route=>{
    const req = route.request(), url = new URL(req.url()), key = url.pathname;
    if (url.origin !== origin) return route.fulfill({body:""});
    if (key === "/" || key.startsWith("/static/"))
      return route.fulfill({path:path.join(dir,key === "/" ? "index.html" : path.basename(key))});
    if (req.method() !== "GET") {
      posts.push({key, body:req.postDataJSON()});
      if (key === "/api/env/entrants/quick") return route.fulfill({json:{entrant:{entrant_id:"hosted"}}});
      return route.fulfill({status:409,json:{detail:"Test workspace unavailable"}});
    }
    const fixtures = {
      "/api/auth/config":{mode:"local"}, "/api/me":me, "/api/home":{gyms:[]}, "/api/runners":{runners:[]},
      "/api/env/tasks":{tasks:[{gym:"teams",slug,team:true,title:task.title}]},
      "/api/env/tasks/teams/checkout_ledger":data, "/api/env/entrants":{entrants:[]},
    };
    return route.fulfill({json:fixtures[key] || {}});
  });
  const guide = page.locator(".cl-guide");
  const button = name=>guide.getByRole("button",{name,exact:true});
  const fits = async()=>assert(await guide.evaluate(el=>el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth));
  const capture = async state=>{
    if (process.env.CHECKOUT_SHOTS) await guide.screenshot({path:path.join(process.env.CHECKOUT_SHOTS,state+"-"+width+".png")});
  };
  await page.goto(origin+"/#/tasks");
  await page.getByText("Guided review · 2 min free").waitFor();
  await page.getByRole("link",{name:task.title,exact:true}).click();
  await button("Approve patch").waitFor();
  await fits();
  await capture("review");
  await button("Approve patch").press("Enter");
  await guide.getByText(/caught a 1¢ error/).waitFor();
  await button("2 to 1").click();
  await button("Request changes").click();
  await guide.getByText(/Find a split/).waitFor();
  await button("1 to 2").click();
  assert.match(await guide.innerText(),/B is short/);
  await button("Request changes").press("Enter");
  await guide.getByText(/All three splits pass/).waitFor();
  await button("Approve revised patch").click();
  await button("Open practice workspace").waitFor();
  await page.reload();
  await button("Open practice workspace").waitFor();
  await guide.getByText(/second pass/).waitFor();
  await fits();
  await capture("done");
  assert.deepEqual(posts,[]);
  assert.equal(await page.locator("#env-attempt-mode").inputValue(),"challenge");
  await button("Open practice workspace").click();
  await guide.getByText("Test workspace unavailable").waitFor();
  assert.deepEqual(posts,[
    {key:"/api/env/entrants/quick",body:{agents:[{kind:"opencode"}],include_me:true}},
    {key:"/api/env/sessions",body:{gym:"teams",slug,entrant_id:"hosted",where:"remote",practice_version:task.id}},
  ]);
  await button("Try again").click();
  await button("1 to 2").click();
  await button("Request changes").click();
  await button("Approve revised patch").click();
  await guide.getByText(/before approval/).waitFor();
  data.sessions = [{session_id:"previous",task_version_id:task.id,state:"completed",mode:"practice",result}];
  me.hosted_agents.launch_available = false;
  await page.reload();
  await guide.getByText("1 of 5 checks passed").waitFor();
  assert.match(await guide.innerText(),/Try next · Payments/);
  assert.match(await guide.innerText(),/2m 14s/);
  assert.equal(await guide.locator("[data-hosted-quick]").count(),0);
  assert.match(await page.locator("#env-work").innerText(),/reward 0.2/);
  await capture("result");
  await button("View full task and start options ↓").click();
  assert(await page.locator("#env-attempt-mode").isVisible());
  assert(await page.getByText("Read TEAM.md").isVisible());
  await fits();
  data.sessions[0].task_version_id = "previous-version";
  await page.reload();
  await guide.waitFor();
  assert.equal(await guide.locator(".cl-progress").count(),0);
  // Live provisional checks and the chat draft are local, even across repeated polls.
  const live = await page.evaluate(components=>{
    const target = document.createElement("div"), input = document.createElement("input");
    input.id = "env-room-text";
    document.body.append(target,input);
    checkoutUpdate(target,{components:{}});
    const initial = target.innerText;
    checkoutUpdate(target,{components});
    target.querySelector("button").click();
    const draft = input.value;
    input.value = "my own draft";
    checkoutUpdate(target,{components});
    target.querySelector("button").click();
    return {initial,draft,preserved:input.value};
  },result.components);
  assert.match(live.initial,/Unchecked/);
  assert.match(live.draft,/Payments/);
  assert.equal(live.preserved,"my own draft");
  assert.equal(posts.length,2);
  assert.deepEqual(errors,[]);
  await page.close();
}

(async()=>{
  const browser = await chromium.launch();
  try { for (const width of [1100,390,320]) await check(browser,width); }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
