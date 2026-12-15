"use strict";
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const base = process.argv[2];
const solutions = {
  windshield: `function project({x,z,vx,vz,lag,f}) {
    z += vz * lag;
    const u = 450 + (x + vx*lag) * f/z;
    const v = 170 + 1.5 * f/z;
    return z > 0 && u >= 0 && u < 900 && v < 450 ? [u,v] : null;
  }`,
  abyss: `function step({s,dx,dy,blocked}) {
    const out = {...s,reward:0};
    if (s.done) return out;
    if (!blocked) {out.x += dx; out.y += dy;}
    if (!s.sample && out.x===4 && out.y===4) {out.sample=true; out.reward=5;}
    if (out.sample && !out.x && !out.y) {out.reward=10; out.done=true;}
    if (--out.energy===0) out.done=true;
    return out;
  }`,
};

async function check(browser, width) {
  const page=await browser.newPage({viewport:{width,height:960}});
  page.setDefaultTimeout(9000);
  const errors=[];
  page.on("pageerror", e=>errors.push(e.message));
  page.on("request", req=>{ if (req.method()!=="GET") errors.push(req.method()+" "+req.url()); });
  const el=s=>page.locator(s);
  const capture=async name=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth), name+" overflows at "+width);
    if (process.env.GYMHUB_LAB_SHOTS) await page.screenshot({path:process.env.GYMHUB_LAB_SHOTS+"/"+name+width+".png"});
  };
  await page.route("**/api/me", async route => {
    const response = await route.fetch();
    await route.fulfill({response,json:{...await response.json(),plan_agent:width>800}});
  });
  await page.goto(base+"/#/tasks");
  await el("#task-format").waitFor();
  await capture("library");
  await el("#task-format").selectOption("Interactive lab");
  assert.equal(await el('.task-card[href^="#/tasks/lab/"]').count(),2);
  assert.equal(await el('.task-card[href="#/plans/numpy"]').count(),1);
  for (const [id,code] of Object.entries(solutions)) {
    const card=el('.task-card[href="#/tasks/lab/'+id+'"]');
    await card.click();
    await el(".visual-lab").waitFor();
    await capture(id);
    assert.equal(await el(".lab-tutor .study-chat").count(),width>800 ? 1 : 0);
    const run=async()=>{
      await el("[data-run]").click();
      await el("[data-run]:enabled").waitFor();
      assert.equal(await el(".lab-editor [role=alert]").textContent(),"");
    };
    await el("[data-play]").click();
    await el(".lab-monitor select").selectOption("1");
    await el(".lab-controls input").press("End");
    await el(".lab-checks summary").first().click();
    await capture(id+"-fail");
    const editor=el(".lab-editor > textarea");
    const starter=await editor.inputValue();
    await run();
    assert(await el(".lab-checks summary").count()>0);
    for (const i of [0,1]) {
      await el(".lab-editor > details > summary").nth(i).click();
      await el("[data-patch]").nth(i).click();
      await run();
      assert(await el(".lab-checks summary").count()>0);
      await el("[data-reset]").click();
      assert.equal(await editor.inputValue(),starter);
    }
    if (width>800 && id==="windshield") {
      for (const body of ["return document.cookie", "while(true){}"]) {
        await editor.fill("function project(){"+body+"}");
        await el("[data-run]").click();
        await el(".lab-editor [role=alert]").filter({hasText:/document|time limit/i}).waitFor();
      }
    }
    await editor.fill(code);
    await run();
    assert.equal(await el(".lab-checks summary").count(),0);
    await el(".lab-monitor a").waitFor();
    await el(".lab-monitor select").selectOption("0");
    if (id==="abyss") await el(".lab-controls input").press("End");
    assert.match(await el("[data-metric]").innerText(),id==="abyss"?/Ended · 15 points/:/0.0 px error/);
    await capture(id+"-solved");
    if (id==="abyss") {
      await el(".lab-route summary").click();
      await el(".lab-route input").fill("RRRRDDDDWW");
      await run();
      assert.match(await el("[data-metric]").innerText(),/Moving · 5 points/);
      assert.equal(await el(".lab-monitor select").inputValue(),"3");
      await el(".lab-route input").fill("U");
      await run();
      assert.match(await el("[data-metric]").innerText(),/Moving · 0 points/);
    }
    await el(".visual-lab > a").click();
    await card.waitFor();
    assert.match(await card.innerText(), /Best (\d+)\/\1/);
  }
  assert.deepEqual(errors,[]);
  await page.close();
}
(async()=>{
  const browser=await chromium.launch();
  try {for (const width of [1360,390]) await check(browser,width);}
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
