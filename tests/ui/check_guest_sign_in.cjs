// Real local authentication and disposable exercises. The only writes to the board are for sign-in.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];
const guest = "gymhub:guest:v1:";
async function check(browser, width) {
  const page = await browser.newPage({viewport:{width,height:850}});
  page.setDefaultTimeout(8500);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", req => {
    const url = new URL(req.url());
    if (url.origin === base && req.method() !== "GET" && !url.pathname.startsWith("/api/auth/")) errors.push(url.pathname);
  });
  const name = "learner" + width, other = "second" + width;
  const uid = "l_" + name;
  const read = key => page.evaluate(k => localStorage.getItem(k), key);
  const login = async user => {
    await page.fill("#local-form [name=username]",user);
    await page.fill("#local-form [name=password]","practice-only");
    await page.click("#local-form button");
  };
  const menu = () => page.click(".user-menu summary");
  const logout = async () => {
    await menu();
    await page.click("#sign-out");
    await page.waitForSelector("#local-form");
    await page.goto("about:blank");
  };
  const editor = page.locator("#editor textarea");
  const course = "/gyms/basics/double";
  const member = "/?signin=1#/gym/basics/double";
  const claim = page.locator(".guest-transfer");
  const accept = () => claim.getByText("Keep my work").click();
  for (const user of [name,other]) {
    await page.goto(base + "/#/invite/guest-transfer");
    await login(user);
    // Home replaces the initial account menu after refreshing the member's usage.
    await page.waitForSelector(".goal-home");
    await logout();
  }
  await page.goto(base + member);
  await page.evaluate(() => {
    localStorage.setItem("gymhub:editor","plain");
    localStorage.setItem("gymhub:draft:basics:double:python",JSON.stringify({code:"# unknown owner",base:""}));
  });
  await login(other);
  assert.match(await editor.inputValue(), /^def solve/);
  await editor.fill("# second member");
  await page.click("#more-menu summary");
  await page.click("#btn-cases");
  await page.fill(".cases-editor textarea", '[{"x":42}]');
  await logout();
  await page.goto(base + member);
  await login(name);
  assert.match(await editor.inputValue(), /^def solve/);
  assert.equal(await page.inputValue(".cases-editor textarea"),"[]");
  await logout();

  await page.goto(base + "/guest#/plans/new");
  await page.fill('#plan-form [name=topics]',"double");
  await page.click("#plan-build");
  await page.click(".prep-head a");
  await page.fill("#scratch textarea","print(123)");
  await page.click("#plan-done");
  await page.getByText("Undo completion",{exact:true}).waitFor();
  const [plan] = JSON.parse(await read(guest+"plans"));
  await page.goto(base + "/gyms/basics/essay");
  await page.fill("#q-essay","Unsubmitted guest essay");
  await page.goto(base + "/gyms/basics/review");
  await page.locator("#q-form input").first().check();
  await page.goto(base + course);
  await editor.fill("# guest python");
  await page.selectOption("#lang","cpp");
  await editor.fill("// guest cpp");
  await page.click("#btn-test");
  await page.click("#banner a");
  await login(name);
  await claim.getByText("Leave separate").click();
  assert.match(await editor.inputValue(), /^def solve/);
  assert.equal(await read(guest+"draft:basics/double"),"# guest python");
  const library = "gymhub:plans:v1:" + uid;
  assert.equal(await read(library),null);
  await page.evaluate(key => {
    localStorage.setItem(key,JSON.stringify([{id:"old",doc:{title:"Previous",days:[{title:"One",steps:["basics/intro"]}]},done:[]}]));
  },library);
  await menu();
  await page.click("#keep-guest");
  await page.evaluate(() => {
    const set = Storage.prototype.setItem;
    let count = 0;
    Storage.prototype.setItem = function(k,v) {
      if (++count === 3) throw new DOMException("Full","QuotaExceededError");
      return set.call(this,k,v);
    };
    window.restoreStorage = () => { Storage.prototype.setItem = set; };
  });
  await accept();
  await claim.getByText(/Couldn’t move/).waitFor();
  assert.equal(JSON.parse(await read(library)).length,1);
  assert.equal(await read("gymhub:draft:"+uid+":basics:double:python"),null);
  assert.equal(await read("gymhub:draft:"+uid+":basics:double:cpp"),null);
  assert(await read(guest+"plans"));
  await page.evaluate(() => window.restoreStorage());
  await accept();
  await claim.waitFor({state:"detached"});
  await page.waitForFunction(()=>document.querySelector("#editor textarea")?.value === "// guest cpp");
  assert.equal(await page.locator("#lang").inputValue(),"cpp");
  await page.selectOption("#lang","python");
  assert.equal(await editor.inputValue(),"# guest python");
  assert.equal(await read(guest+"draft:basics/double"),null);
  assert.deepEqual(JSON.parse(await read(library)).map(r=>r.id),[plan.id,"old"]);
  assert.equal(await read(library+":"+plan.id+":0"),"print(123)");
  await page.goto(base + "/#/");
  await page.locator(".guest-history summary").click();
  assert.match(await page.innerText('.guest-history a[href="#/gym/basics/review"]'),/Attempts 1/);
  await page.goto(base + "/#/gym/basics/essay");
  assert.equal(await page.inputValue("#q-essay"),"Unsubmitted guest essay");
  await page.goto(base + "/#/gym/basics/review");
  assert(await page.locator("#q-form input").first().isChecked());
  assert.equal(await page.locator(".q-head .mark.good").count(),0);
  await logout();

  // A paper alone must trigger an offer and retain its place, notebook and bookmark.
  const paper = "gymhub:papers:v2:" + uid + ":flash-attention";
  const notebook = "gymhub:paper-study:v1:" + JSON.stringify([uid,"flash-attention"]);
  await page.goto(base + "/guest#/papers/flash-attention/quick");
  await page.getByRole("button",{name:"Open five-question guide"}).click();
  await page.evaluate(([paper,notebook]) => {
    localStorage.setItem(paper,JSON.stringify({done:["new"],recall:"missed",predictions:{problem:0}}));
    localStorage.setItem(notebook,JSON.stringify({mode:"master",time:1,
      workspace:{version:"2205.14135v2",explanation:"Member explanation",ratings:{mass:{known:true,time:1}},threads:[{id:"old-thread",channels:{},role:0}]},
      notes:[{id:"old",text:"member note",area:"overview",mode:"master",label:"Overview"}]}));
  },[paper,notebook]);
  await page.click('[aria-label="Explain attention"]');
  assert.equal(await page.locator("[data-known]").count(),0);
  await page.click(".fa-close");
  await page.click("[data-companion]");
  await page.click("[data-close-study]");
  await page.click("#step-problem .paper-next");
  await page.selectOption(".pw-nav select","equation");
  await page.waitForSelector("#step-equation[open]");
  await page.click("[data-bookmark]");
  await page.click("[data-notebook]");
  await page.click("[data-new-note]");
  await page.fill(".ps-dialog textarea","Compare the two masses");
  await page.getByText("Save note",{exact:true}).click();
  await page.click("#user .button");
  await login(name);
  await accept();
  await page.waitForSelector("#step-equation[open]");
  assert.match(page.url(), /#\/papers\/flash-attention\/quick\/equation$/);
  assert.equal(await page.locator("#step-problem.done").count(),1);
  assert.match(await page.innerText("[data-notebook]"),/\(2\)/);
  const progress = JSON.parse(await read(paper));
  assert.deepEqual(progress.done,["new","problem"]);
  assert.equal(progress.recall,"missed");
  assert.equal(progress.predictions.problem,0);
  assert.equal(JSON.parse(await read(notebook)).notes[0].text,"member note");
  const threads = JSON.parse(await read(notebook)).workspace.threads;
  assert.equal(threads.length,2);
  const workspace=JSON.parse(await read(notebook)).workspace;
  assert.equal(workspace.explanation,"Member explanation");
  assert(workspace.ratings.mass.known);
  await page.click("[data-notebook]");
  assert.match(await page.innerText(".ps-dialog"),/Member explanation/);
  await page.click("[data-close-study]");
  assert(threads.some(t=>t.id==="old-thread"));
  assert.equal(await read(guest+"paper-study:flash-attention"),null);
  assert.equal(await page.getAttribute("[data-bookmark]","aria-pressed"),"true");
  await logout();

  // A member can also return from guest practice with an existing session.
  await page.goto(base + "/?signin=1");
  await login(name);
  await page.waitForSelector(".goal-home");
  await page.goto(base + "/guest#/plans/scratch");
  await page.fill("#scratch textarea","print(456)");
  await page.evaluate(prefix => {
    localStorage.setItem(prefix+"retry","1");
    localStorage.setItem(prefix+"numpy:draft:axes","x.T");
    localStorage.setItem(prefix+"drill:one","7");
    localStorage.setItem(prefix+"paper-goal","5");
    localStorage.setItem(prefix+"paper-reminders",JSON.stringify({loopserve:"20300101"}));
    localStorage.setItem(prefix+"research",JSON.stringify({"papers/flash-attention":{ok:true,at:10,due:20,stage:1}}));
  }, guest);
  await page.click("#user .button");
  await claim.waitFor();
  // An edit in a second tab must invalidate the offer.
  await page.evaluate(() => localStorage.setItem("gymhub:guest:v1:scratch","print(789)"));
  await accept();
  await claim.getByText(/Couldn’t move/).waitFor();
  await claim.getByText("Leave separate").click();
  assert.doesNotMatch(await page.inputValue("#scratch textarea"),/print/);
  await menu();
  await page.click("#keep-guest");
  await accept();
  await page.waitForFunction(()=>document.querySelector("#scratch textarea")?.value === "print(789)");
  assert.equal(await read(guest+"scratch"),null);
  assert.equal(await read(guest+"retry"),"1");
  assert.equal(await read("gymhub:numpy:v1:"+uid+":draft:axes"),"x.T");
  assert.equal(await read("gymhub:agent-drill:"+uid+":one"),"7");
  assert.equal(await read("gymhub:paper-goal:v1:"+encodeURIComponent(uid)), "5");
  assert.equal(JSON.parse(await read("gymhub:paper-reminders:v1:"+encodeURIComponent(uid))).loopserve,"20300101");
  assert.equal(JSON.parse(await read("gymhub:research:v1:"+uid))["papers/flash-attention"].stage,1);
  assert.equal(await page.locator("#keep-guest").count(),0);
  await logout();

  // A different account already has a draft. Both versions must remain recoverable.
  await page.goto(base + course);
  await editor.fill("# conflict");
  await page.click("#user .button");
  await login(other);
  await accept();
  await claim.getByText("Continue",{exact:true}).click();
  assert.equal(await editor.inputValue(),"# second member");
  assert.equal(await page.inputValue(".cases-editor textarea"),'[{"x":42}]');
  assert.equal(await read(guest+"draft:basics/double"),"# conflict");
  await page.goto(base + "/#/papers/flash-attention/quick");
  await page.getByRole("button",{name:"Open five-question guide"}).click();
  await page.waitForSelector("#step-problem[open]");
  assert.match(await page.innerText("[data-notebook]"),/\(0\)/);
  assert.deepEqual(errors,[]);
  await page.close();
}
(async()=>{
  const browser = await chromium.launch();
  try { for (const width of [390,1280]) await check(browser,width); }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
