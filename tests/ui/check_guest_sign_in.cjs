// Use real local auth and a temporary database. No Google account or live jobs.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];
const guest = "gymhub:guest:v1:";
const member = "gymhub:plans:v1:l_learner";
const code = "def solve(x):\n    return x + x";
const password = "practice-only";

async function check(browser) {
  const page = await browser.newPage({viewport:{width:390,height:844}});
  page.setDefaultTimeout(12000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", req => {
    const url = new URL(req.url());
    if (url.origin === base && req.method() !== "GET" && !url.pathname.startsWith("/api/auth/")) errors.push(url.pathname);
  });
  const read = name => page.evaluate(key => localStorage.getItem(key),name);
  const shot = async name => {
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    if (process.env.GYMHUB_UI_SCREENSHOTS) await page.screenshot({path:process.env.GYMHUB_UI_SCREENSHOTS+"/"+name+".png"});
  };
  const login = async () => {
    await page.fill('[name=username]',"learner");
    await page.fill('[name=password]',password);
    await page.click('#local-form button');
  };
  await page.goto(base);
  await page.click(".goal-plan");
  await page.fill("#plan-form [name=topics]","basics");
  await page.fill("#plan-form [name=planName]","My guest curriculum");
  await page.click("#plan-build");
  await page.click(".prep-head a");
  await page.fill("#scratch textarea","print(123)");
  await page.click("#plan-done");
  await page.getByText("Undo completion",{exact:true}).waitFor();
  const [plan] = JSON.parse(await read(guest+"plans"));
  assert.deepEqual(plan.done,[0]);
  assert.equal(await read(guest+"plans:"+plan.id+":0"),"print(123)");
  await page.goto(base+"/guest#/gym/basics/intro");
  await page.click("#guest-check button");
  await page.click(".guest-activity footer .button");
  await page.fill("#guest-editor textarea",code);
  await page.goto(base+"/#/invite/guest-transfer");
  await page.locator("#local-form button").filter({hasText:"Create account"}).waitFor();
  await login();
  await page.locator(".guest-transfer").waitFor();
  await shot("claim");
  await page.getByText("Leave separate",{exact:true}).click();
  await page.locator(".user-menu").waitFor();
  assert.equal(await read(member),null);
  assert(await read(guest+"plans"));
  await page.click(".user-menu summary");
  await page.click("#sign-out");
  await page.locator("#local-form").waitFor();
  await page.goto(base);
  await page.locator(".guest-mode .plan-focus").waitFor();
  await page.evaluate(key => {
    localStorage.setItem(key,JSON.stringify([{id:"existing",doc:{title:"Original",days:[{title:"Day",steps:["basics/intro"]}]},done:[0]}]));
    localStorage.setItem("gymhub:plans:v1:l_other","other learner");
    localStorage.setItem("gymhub:guest:v1:skills",JSON.stringify([{id:1,topic:"broadcast",ok:false}]));
    localStorage.setItem("gymhub:skills:v1:l_learner",JSON.stringify([{id:2,topic:"strides",ok:true}]));
    localStorage.setItem("gymhub:guest:v1:numpy:draft:loss","np.mean(x)");
    localStorage.setItem("gymhub:guest:v1:scratch","print(42)");
    localStorage.setItem("gymhub:guest:v1:today",JSON.stringify({v:1,goal:"gpu",minutes:20,deadline:"",browser:true}));
  },member);
  await page.click("#user .button");
  await login();
  await page.locator(".guest-transfer").waitFor();
  // Simulate a full browser. Guest work and pre-existing plans survive a retry.
  await page.evaluate(() => {
    const set = Storage.prototype.setItem;
    Storage.prototype.setItem = function(k,v) {
      if (k.startsWith("gymhub:browser:")) throw new DOMException("Full","QuotaExceededError");
      return set.call(this,k,v);
    };
    window.restoreStorage = () => { Storage.prototype.setItem = set; };
  });
  await page.click(".guest-transfer .primary");
  await page.locator(".guest-transfer [role=status]").filter({hasText:"Couldn’t move"}).waitFor();
  assert(await read(guest+"plans"));
  assert.equal(JSON.parse(await read(member)).length,1);
  await page.evaluate(() => window.restoreStorage());
  await page.click(".guest-transfer .primary");
  await page.locator(".user-menu").waitFor();
  await page.goto(base);
  await page.locator(".user-menu").waitFor();
  await page.locator(".plan-focus").filter({hasText:"My guest curriculum"}).waitFor();
  await shot("member-home");
  const saved = JSON.parse(await read(member));
  assert.equal(saved.length,2);
  assert.deepEqual(saved[0],plan);
  assert.equal(saved[1].id,"existing");
  assert.equal(await read(member+":"+plan.id+":0"),"print(123)");
  assert.equal(await read("gymhub:plans:v1:l_other"),"other learner");
  assert.equal(await read("gymhub:numpy:v1:l_learner:draft:loss"),"np.mean(x)");
  assert.equal(await read("gymhub:browser:v1:l_learner:scratch"),"print(42)");
  assert.equal(JSON.parse(await read("gymhub:today:v1:l_learner")).goal,"gpu");
  assert.deepEqual(JSON.parse(await read("gymhub:skills:v1:l_learner")).map(x=>x.id),[2,1]);
  assert.equal(await read(guest+"plans"), null);
  assert.equal(await read(guest+"draft:basics/double"), null);
  await page.click(".browser-practice a[href='#/browser/basics/double']");
  assert.equal(await page.inputValue("#guest-editor textarea"),code);
  await page.click(".guest-back");
  await page.locator(".guest-count").filter({hasText:"1/3"}).waitFor();
  await page.goto(base+"/guest");
  await page.locator(".guest-mode .goal-banner").waitFor();
  assert.equal(await page.locator(".plan-focus, .user-menu").count(),0);
  assert.deepEqual(errors,[]);
}
(async()=>{
  const browser=await chromium.launch();
  try { await check(browser); } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
