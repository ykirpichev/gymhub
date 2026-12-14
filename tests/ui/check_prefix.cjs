// Drive both the signed-in scorer and the guest Python worker through the guided mission.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
const base = process.argv[2], guest = !!process.env.GYMHUB_GUEST_ONLY;
async function check(browser,width) {
  const page = await browser.newPage({viewport:{width,height:900},colorScheme:width<500?"dark":"light"});
  const errors = [], el=s=>page.locator(s), click=s=>el(s).click();
  page.setDefaultTimeout(guest?65000:9500);
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",r=>{
    if (guest && new URL(r.url()).origin===base && r.method()!=="GET") errors.push(r.url());
  });
  const shot = async name=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+" overflow");
    if (process.env.GYMHUB_BENCH_SHOTS) await page.screenshot({path:process.env.GYMHUB_BENCH_SHOTS+"/prefix-"+name+width+".png",fullPage:true});
  };
  await page.goto(base+(guest?"/guest":"/")+"#/tasks/engineering/prefix",{waitUntil:"domcontentloaded"});
  await el(".pc-cove").getByText("$30").waitFor();
  assert.equal(await el(".eng-log").count(),0);
  await shot("incident");
  await click("[data-test]");
  await el(".pc-feedback").getByText(/still gets/).waitFor();
  await click("[data-field=airline]");
  await el(".pc-cove").getByText("Free",{exact:true}).waitFor();
  await click("[data-field=model]");
  await click("[data-test]");
  await el(".pc-feedback").getByText(/second AI model/).waitFor();
  await click("[data-field=model]");
  await click("[data-test]");
  await click("[data-next]");
  await shot("memory");
  if (!guest) await page.reload();
  await click("[data-block=P]");
  await click("[data-test]");
  await el(".pc-feedback").getByText(/cuts off/).waitFor();
  await click("[data-block=R]");
  await click("[data-test]");
  await el(".pc-feedback").getByText(/two minutes/).waitFor();
  await click("[data-block=Q]");
  await click("[data-test]");
  await click("[data-next]");
  await click("[data-block=Q]");
  await click("[data-test]");
  await el(".pc-status").getByText(/three uses/).waitFor();
  await click("[data-block=R]");
  await click("[data-test]");
  await el(".pc-stage").getByText(/passed all 7 checks/).waitFor();
  await shot("passed");
  await click("[data-reset]");
  await el(".pc-cove").getByText("$30").waitFor();
  await click(".pc-mission footer a");
  await el(".eng [data-start]").waitFor();
  assert.deepEqual(errors,[]);
  console.log(width,"cache walkthrough, incorrect choices, integration and advanced lab passed");
  await page.close();
}
(async()=>{
  const browser=await chromium.launch();
  try { for (const w of [1280,390]) await check(browser,w); }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
