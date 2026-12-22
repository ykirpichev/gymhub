const {chromium} = require("playwright");
const assert = require("node:assert/strict");

async function check(browser, width) {
  const page = await browser.newPage({viewport: {width, height: 880}});
  page.setDefaultTimeout(16000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  async function expand(track) {
    await track.locator("summary").waitFor();
    if (!await track.evaluate(el => el.open)) await track.locator("summary").click();
  }
  const lab = "#/gym/distributed-gpu";
  await page.goto(process.argv[2] + "/#/gyms");
  const totals = {};
  for (const course of ["gpu-interview", "pytorch-numpy", "distributed-gpu"]) {
    totals[course] = await page.locator(`#gym-lists a[href="#/gym/${course}"] .gym-row-progress`).getAttribute("title");
    assert.match(totals[course], /^1 of /);
  }
  await page.locator("#gym-search").fill("All-reduce an uneven batch");
  assert.equal(await page.locator('#gym-lists a[href*="/dist_gradient"]').count(), 1);
  await page.goto(process.argv[2] + "/#/gym/cuda");
  await expand(page.locator(`.course-track:has(.track-info a[href="${lab}"])`));
  await page.locator(`.track-info a[href="${lab}"]`).waitFor();
  await page.goto(process.argv[2] + "/#/gym/llm-fundamentals");
  for (const slug of ["sharded_sgd", "row_parallel", "vocab_softmax", "expert_exchange"]) {
    await expand(page.locator(`.course-track:has(.track-info a[href="${lab}/${slug}"])`));
    await page.locator(`.track-info a[href="${lab}/${slug}"]`).waitFor();
  }
  await fits();
  for (const [course, anchor, count] of [["pytorch-numpy", "ddp_lesson", 106], ["gpu-interview", "parallelism_lesson", 117]]) {
    await page.goto(process.argv[2] + "/#/gym/" + course);
    const track = page.locator(`.course-track:has(a[href="#/gym/${course}/${anchor}"]) + .course-track`);
    await expand(track);
    const gradient = track.locator(`.ex-row[href="${lab}/dist_gradient/in/${course}"]`);
    await track.locator(`.ex-row[href="${lab}/dist_transformer_recover/in/${course}"]`).waitFor();
    await gradient.locator(".mark.good").waitFor();
    assert.equal((await page.locator(".gym-intro .studio-progress").innerText()).trim(), totals[course]);
    assert.equal(await track.locator(".ex-row").count(), count);
    assert.equal(await track.locator('.ex-row[href*="_quiz/in/"]').count(), course === "pytorch-numpy" ? 33 : 35);
    assert.equal(await track.locator(".ex-row").first().getAttribute("href"), `${lab}/dist_intro/in/${course}`);
    assert.match(await track.locator(".lab-chapter").first().innerText(), /Intro/);
    await fits();
    await gradient.click();
    await page.locator(`.cn-prev[href="${lab}/dist_process_quiz/in/${course}"]`).first().waitFor();
    await page.locator(`.cn-next[href="${lab}/dist_linear/in/${course}"]`).first().waitFor();
    await page.locator(".cn-toc-button").click();
    await page.locator(".toc-track[open] .lab-chapter").filter({hasText: "Study · Ranks"}).waitFor();
    assert.equal(await page.locator(".toc-gym").getAttribute("href"), "#/gym/" + course);
    await page.locator(".toc-gym").click();
    await expand(track);
    await track.locator(`a[href="${lab}"]`).waitFor();
    if (course === "gpu-interview") await track.locator(`a[href="${lab}"]`).click();
  }
  await page.locator(".gym-intro h2").filter({hasText: "Distributed GPU programming"}).waitFor();
  assert.equal(await page.locator(".ex-row").count(), 117);
  assert.match(totals["distributed-gpu"], /^1 of 78 /);
  await fits();
  await expand(page.locator(`.course-track:has(.ex-row[href="${lab}/dist_gradient"])`));
  await page.locator(`.ex-row[href="${lab}/dist_gradient"] .mark.good`).waitFor();
  const shot = async (node, name) => {
    if (process.env.GYMHUB_UI_SCREENSHOTS) await node.screenshot({path: `${process.env.GYMHUB_UI_SCREENSHOTS}/${name}-${width}.png`});
  };
  const cover = page.locator(".gpu-cover");
  assert.match(await cover.evaluate(node => getComputedStyle(node, "::after").backgroundImage), /distributed-gpu\.webp/);
  await page.evaluate(async () => {
    const image = new Image();
    image.src = "/static/distributed-gpu.webp";
    await image.decode();
  });
  await shot(cover, "cover");
  const opening = page.locator(".course-track .track-head h3");
  assert.deepEqual((await opening.allTextContents()).slice(0, 3).map(s => s.split(" · ")[0]), ["Intro", "Study", "Practice"]);
  await page.locator(`#gym-next a[href="${lab}/dist_intro"]`).click();
  await page.locator(".q-statement").getByText(/Compute classification accuracy for eight images/).waitFor();
  await fits();
  await shot(page.locator(".q-statement"), "intro");
  if (width === 390) {
    await page.locator("#q-submit").click();
    await page.locator("#q-submit").filter({hasText:"Read ✓"}).waitFor();
    await page.goto(process.argv[2] + "/" + lab);
    const resume = page.locator(`#gym-next a[href="${lab}/dist_collectives"]`);
    await resume.waitFor();
    assert.equal((await page.locator(".gym-intro .studio-progress").innerText()).trim(), totals["distributed-gpu"]);
    await resume.click();
  } else {
    await page.locator(`.cn-bottom .cn-next[href="${lab}/dist_collectives"]`).click();
  }
  const counts = page.locator(".dg-counts");
  await counts.waitFor();
  const outputs = () => counts.locator(".dg-hot").allTextContents();
  assert.deepEqual(await outputs(), ["[4, 8]", "[4, 8]"]);
  await page.getByRole("button", {name:"All-gather", exact:true}).click();
  assert.deepEqual(await outputs(), ["[3, 4, 1, 4]", "[3, 4, 1, 4]"]);
  await shot(page.locator(".widget:has(.dg-counts)"), "counts");
  await page.getByRole("button", {name:"Reduce-scatter", exact:true}).click();
  assert.deepEqual(await outputs(), ["[4]", "[8]"]);
  await fits();
  await page.locator(`.cn-bottom .cn-next[href="${lab}/rank_basics"]`).click();
  await page.locator(`.cn-bottom .cn-next[href="${lab}/dist_groups_quiz"]`).click();
  await page.locator(`.cn-bottom .cn-next[href="${lab}/rank_groups"]`).waitFor();
  const blanks = page.locator(".q-blank");
  assert.equal(await blanks.count(), 3);
  await fits();
  await shot(page.locator(".q-panel"), "quiz");
  if (width === 390) {
    for (const [i, answer] of ["0", "3", "6"].entries()) await blanks.nth(i).fill(answer);
    await page.locator("#q-submit").click();
    await page.locator("#q-result .badge.bad").waitFor();
    assert.match(await page.locator(".q-feedback").innerText(), /2 of 3/);
    await blanks.last().fill("12");
    await page.locator("#q-submit").click();
    await page.locator("#q-result .badge.good").waitFor();
    assert.match(await page.locator(".q-feedback").innerText(), /both ranks in row A/);
    await page.locator(`.cn-bottom .cn-next[href="${lab}/rank_groups"]`).click();
    await page.locator(".dg-mesh").waitFor();
    await page.goto(process.argv[2] + "/" + lab);
    await expand(page.locator(`.course-track:has(.ex-row[href="${lab}/dist_groups_quiz"])`));
    await page.locator(`.ex-row[href="${lab}/dist_groups_quiz"] .mark.good`).waitFor();
    assert.match(await page.locator(".gym-intro .studio-progress").innerText(), /2 of 78/);
  }
  await page.goto(process.argv[2] + "/" + lab + "/model_quiz");
  await page.locator(".q-match").waitFor();
  await fits();
  for (const [study, quiz, exercise, answers] of [
    ["dist_post_study", "dist_post_quiz", "dist_ring", ["Post the send of chunk 0"]],
    ["dist_mlp_study", "dist_mlp_quiz", "dist_mlp", [6,12,0]],
    ["dist_moe_study", "dist_moe_quiz", "dist_moe", [0,5,2]],
    ["dist_overlap_study", "dist_overlap_quiz", "dist_overlap", ["Both launch A with zeros"]],
    ["dist_adam_study", "dist_adam_quiz", "dist_adamw", ["The new raw m is 0.054"]],
    ["dist_accumulate_study", "dist_accumulate_quiz", "dist_accumulate", [2,0,256]],
    ["dist_recompute_study", "dist_recompute_quiz", "dist_recompute", [100,250,24]],
    ["dist_ulysses_study", "dist_ulysses_quiz", "dist_ulysses", [2,1024,75]],
    ["dist_mesh_study", "dist_mesh_quiz", "dist_mesh", [5,1,2,5]],
    ["dist_pipeline_study", "dist_pipeline_quiz", "dist_pipeline_schedule", [64,37.5,18.75]],
    ["dist_link_study", "dist_link_quiz", "dist_link", [21,15,6]],
    ["dist_algorithm_study", "dist_algorithm_quiz", "dist_algorithm", [14,42,60]],
    ["dist_topology_study", "dist_topology_quiz", "dist_topology", [40,60]],
    ["dist_bucket_study", "dist_bucket_quiz", "dist_bucket", [8,12,3]],
    ["dist_scale_study", "dist_scale_quiz", "dist_scale", [100,3200,80]],
    ["dist_memory_study", "dist_memory_quiz", "dist_memory", [400,1100,1250]],
    ["dist_transformer_study", "dist_transformer_quiz", "dist_transformer_forward", [5,6,120]],
    ["dist_transformer_grad_study", "dist_transformer_grad_quiz", "dist_transformer_backward", ["SUM the MLP input contributions"]],
    ["dist_transformer_step_study", "dist_transformer_step_quiz", "dist_transformer_train", [152,1824,106]],
    ["dist_transformer_text_study", "dist_transformer_text_quiz", "dist_transformer_text", [22,2,4]],
    ["dist_transformer_resume_study", "dist_transformer_resume_quiz", "dist_transformer_resume", [8,4,7]],
    ["dist_transformer_profile_study", "dist_transformer_profile_quiz", "dist_transformer_profile", [3000,25,75]],
    ["dist_transformer_recover_study", "dist_transformer_recover_quiz", "dist_transformer_recover", [9,3,8]],
    ["dist_training_study", "dist_ddp_quiz", "dist_ddp", ["Remove g.div_", "Keep the first division"]],
    ["dist_fsdp_study", "dist_training_quiz", "dist_fsdp", []],
    ["dist_backward_study", "dist_backward_quiz", "dist_attention_backward", ["Sum the partial dQ"]],
    ["dist_ring_study", "dist_ring_quiz", "dist_ring_attention", ["Keep its running maximum", "Send tile 3"]],
  ]) {
    await page.goto(process.argv[2] + "/" + lab + "/" + study);
    const next = slug => page.locator(`.cn-bottom .cn-next[href="${lab}/${slug}"]`);
    await next(quiz).waitFor();
    const widget = page.locator('.widget[data-widget="flash-attention"]');
    if (study === "dist_transformer_study") {
      await widget.locator("select").first().selectOption({label:"Causal"});
      await widget.locator("select").nth(1).selectOption({label:"Q0"});
      await widget.getByRole("button", {name:"Next tile"}).click();
    }
    if (study === "dist_backward_study") {
      await widget.locator("select").nth(1).selectOption({label:"Q1"});
      await widget.getByRole("button", {name:"Negative"}).click();
      await widget.locator(".fa-response.good").waitFor();
      await widget.getByRole("button", {name:"Next key"}).click();
      await widget.getByRole("button", {name:"Positive"}).click();
      await widget.locator(".fa-response.good").waitFor();
    }
    if (study === "dist_ring_study") {
      await widget.locator("select").first().selectOption({label:"log(4)"});
      await widget.locator("select").last().selectOption({label:"Only z"});
      assert.match(await widget.locator(".w-readout").innerText(), /12\.000/);
      await widget.locator("select").last().selectOption({label:"Both"});
      assert.match(await widget.locator(".w-readout").innerText(), /8\.000/);
    }
    if (study === "dist_overlap_study") {
      const slider = page.locator('.widget[data-widget="streams"] input[type=range]').first();
      await slider.focus();
      await slider.press("ArrowRight");
      assert.equal(await slider.inputValue(), "2");
    }
    await shot(page.locator(".q-statement"), study);
    await fits();
    await next(quiz).click();
    await next(exercise).waitFor();
    const numeric = typeof answers[0] === "number";
    await page.locator(numeric ? ".q-blank" : answers.length ? ".q-choices" : ".q-order").first().waitFor();
    if (width === 390 && answers.length) {
      for (const [i, answer] of answers.entries()) {
        if (numeric) {
          await blanks.nth(i).fill(String(answer));
          continue;
        }
        await page.locator(".q-choice").filter({hasText:answer}).click();
      }
      await page.locator("#q-submit").click();
      await page.locator("#q-result .badge.good").waitFor();
    }
    await fits();
    if (exercise.startsWith("dist_transformer_")) {
      await next(exercise).click();
      await page.locator(`.transformer-project [aria-current="step"][href$="/${exercise}"]`).waitFor();
      await page.waitForFunction(() => state.editor?.getValue?.().includes("def solve("));
      assert.equal(await page.locator(".transformer-project a").count(), 7);
      if (exercise === "dist_transformer_recover") {
        const panel = page.locator(".transformer-project");
        await panel.getByRole("button", {name:"Verify project"}).waitFor();
        await panel.evaluate(node => {
          const reports = [1, 2, 3].map(n => ({
            ranks:n, rates:[100*n, 120*n, 110*n], share:n*18, memory:15552/n, slow:n-1, tokens:180
          }));
          for (const id of ["trial-a", "trial-b"]) {
            if (id === "trial-b") reports[1].rates = [390, 450, 400];
            const output = reports.map(row => "  | Rank 0: BENCHMARK " + JSON.stringify(row))
              .concat(["2->3","3->2"].map(pair =>
                "  | VERIFIED " + pair + " windows=16 weights=ok moments=ok losses=ok sample=ok")).join("\n");
            node.onJob({slug:"dist_transformer_recover", id, action:"run", status:"done", ok:true, output},
              state.editor.getValue());
          }
        });
        await panel.getByText(/Project verified/).waitFor();
        await panel.getByText(/2 workers at 400/).waitFor();
        await panel.getByLabel("Compare benchmark with").selectOption("0");
        await panel.getByText(/Previous 220/).waitFor();
        await panel.getByLabel("Benchmark metric").selectOption("share");
        await panel.getByText(/Slowest worker · rank 2/).waitFor();
        await panel.getByLabel("Memory budget per rank").selectOption({label:"6 KiB"});
        await panel.getByText(/3 workers at 330/).waitFor();
        await panel.getByLabel("Benchmark metric").selectOption("memory");
        await fits();
        await shot(panel, "verification");
        await page.reload();
        await panel.getByText(/Project verified/).waitFor();
        await page.evaluate(() => state.editor.setValue(state.editor.getValue() + "\n# changed"));
        assert.equal(await panel.locator(".project-bench").count(), 0);
      }
      await fits();
    }
  }
  await page.goto(process.argv[2] + "/" + lab + "/dist_attention_study");
  await page.locator('.widget[data-widget="flash-attention"]').waitFor();
  await fits();
  await page.goto(process.argv[2] + "/" + lab);
  await expand(page.locator(`.course-track:has(.ex-row[href="${lab}/dist_layout"])`));
  await page.locator(`.ex-row[href="${lab}/dist_layout"]`).click();
  await page.getByText("Choose what crosses the network", {exact:true}).filter({visible:true}).first().waitFor();
  await page.getByText(/Gathering all float32 logits/).first().waitFor();
  await fits();
  await page.goto(process.argv[2] + "/" + lab + "/dist_ring_attention");
  await page.waitForFunction(() => state.editor?.getValue?.().includes("def solve(q, k, v):"));
  await fits();
  const diagram = page.locator('.widget[data-widget="distributed-gpu"]').first();
  for (const slug of ["rank_basics", "rank_groups", "expert_exchange", "dist_moe", "dist_ring"]) {
    await page.goto(process.argv[2] + "/" + lab + "/" + slug);
    await page.waitForFunction(slug => location.hash.endsWith("/" + slug) &&
      document.querySelector('.widget[data-widget="distributed-gpu"]'), slug);
    await diagram.waitFor();
    if (slug.startsWith("rank")) {
      await diagram.getByRole("button", {name: /Rank 1/}).click();
      assert.match(await diagram.innerText(), slug === "rank_groups" ? /Data group \[1, 4\]/ : /Data group \[1, 3\]/);
    } else if (slug === "dist_ring") {
      for (let i = 1; i <= 6; i++) {
        await diagram.getByRole("button", {name: "Next"}).click();
        if (i === 2) await shot(diagram, "transfer");
      }
      const values = () => diagram.locator(".dg-card span").allTextContents();
      assert.deepEqual(await values(), Array(4).fill(["10","20","30","40"]).flat());
      await diagram.getByRole("button", {name: "Back"}).click();
      assert.match(await diagram.innerText(), /5 \/ 6/);
    } else {
      await diagram.getByRole("button", {name: /Token 3/}).click();
      assert(await diagram.locator(".dg-route svg").evaluate(svg =>
        Math.abs(svg.getBoundingClientRect().height - svg.parentNode.getBoundingClientRect().height) < 1));
      assert.match(await diagram.innerText(), /maps 3 to 30.*rank 0, position 1/);
    }
    await shot(diagram, slug);
    await fits();
    await page.goto(process.argv[2] + "/" + lab);
    await cover.waitFor();
  }
  await expand(page.locator(`.course-track:has(.ex-row[href="${lab}/torchrun_lab"])`));
  await page.locator(`.ex-row[href="${lab}/torchrun_lab"]`).click();
  const starter = page.locator('a[href="/static/distributed_gpu.py"]');
  await starter.waitFor();
  await fits();
  const response = await page.request.get(await starter.evaluate(a => a.href));
  assert.equal(response.status(), 200);
  assert.match(await response.text(), /def gradient\(mean, count\)/);
  await page.locator(`.q-statement a[href="${lab}/dist_gradient"]`).first().click();
  await page.waitForFunction(() => state.editor?.getValue?.().includes("def solve(mean, count)"));
  await page.goto(process.argv[2] + "/" + lab + "/weighted_gradient");
  await page.waitForFunction(() => window.location.hash.endsWith("/weighted_gradient") &&
    typeof state.editor?.getValue === "function" && state.editor.getValue().includes("def solve(means, counts)"));
  await fits();
  // A completed step is copied only into a clean starter. An edited file survives reload.
  const prior = "dist_transformer_train";
  const source = "# my passing step\ndef solve(x, w, targets, m, v, step, lr, limit):\n    pass\n";
  await page.route("**/api/gyms/distributed-gpu/problems/" + prior, async route => {
    const response = await route.fetch();
    const data = await response.json();
    data.jobs = [{id:"my-step", action:"test", ok:true, lang:"python", has_code:true}];
    await route.fulfill({response, json:data});
  });
  await page.route("**/api/jobs/my-step/code", route => route.fulfill({json:{code:source}}));
  await page.goto(process.argv[2] + "/" + lab + "/dist_transformer_text");
  await page.waitForFunction(() => state.editor?.getValue?.().includes("# my passing step"));
  assert.match(await page.evaluate(() => state.editor.getValue()), /def train_step\(/);
  await page.evaluate(() => state.editor.setValue(state.editor.getValue() + "\n# keep this draft"));
  await page.reload();
  await page.waitForFunction(() => state.editor?.getValue?.().includes("# keep this draft"));
  const workspace = page.locator(".transformer-project");
  await workspace.evaluate(node => node.onJob({slug:"dist_transformer_text", action:"run", status:"done", ok:true, id:"trial-1",
    output:"Rank 0: Training loss: 2.49 1.93 1.58\nValidation loss: 2.8 2.7 2.9\nSample: the cat"}, state.editor.getValue()));
  await workspace.getByText("Sample · the cat").waitFor();
  await shot(workspace, "workspace");
  await workspace.getByText(/best at step 1/).waitFor();
  await workspace.evaluate(node => node.onJob({slug:"dist_transformer_text", action:"run", status:"done", ok:false,
    output:"AssertionError", id:"trial-2"}, state.editor.getValue()));
  assert.equal(await workspace.locator(".project-curve").innerText(), "");
  await workspace.getByText("Snapshot", {exact:true}).click();
  await page.evaluate(() => state.editor.setValue(state.editor.getValue() + "\\n# temporary edit"));
  await workspace.getByText("Versions & runs", {exact:true}).click();
  await workspace.getByText("Compare", {exact:true}).click();
  await workspace.locator(".project-history pre").filter({hasText:"temporary edit"}).waitFor();
  await workspace.getByText("Restore", {exact:true}).click();
  assert.doesNotMatch(await page.evaluate(() => state.editor.getValue()), /temporary edit/);
  const received = page.waitForEvent("download");
  await workspace.getByText("Download transformer.py").click();
  const file = await received;
  assert.equal(file.suggestedFilename(), "transformer.py");
  const script = require("node:fs").readFileSync(await file.path(), "utf8");
  assert.match(script, /# keep this draft/);
  assert.match(script, /def _run_project/);
  assert.doesNotMatch(script, /def teacher/);
  await workspace.locator('a[href$="/dist_transformer_resume"]').click();
  await workspace.getByText("Import draft", {exact:true}).click();
  await page.waitForFunction(() => state.editor?.getValue?.().includes("def text_step("));
  assert.match(await page.evaluate(() => state.editor.getValue()), /# keep this draft/);
  if (width === 1280) {
    await page.evaluate(() => localStorage.setItem("gymhub:view", "ide"));
    await page.reload();
    await page.locator("#ide-preview .transformer-project").waitFor();
    await fits();
  } else {
    // The new context has no localStorage. It can only recover the server save.
    await page.locator("#more-menu summary").click();
    await page.locator("#btn-save").click();
    await page.locator("#output").filter({hasText:"Saved to your workspace"}).waitFor({state:"attached"});
    const second = await browser.newPage({viewport:{width:390, height:880}});
    await second.goto(page.url());
    await second.waitForFunction(() => state.editor?.getValue?.().includes("# keep this draft"));
    await second.close();
  }
  if (width === 390) {
    await page.evaluate(() => {
      const gym = "distributed-gpu";
      writeDraft(gym, "dist_transformer_train", "python", {base:"",code:"# my newer draft\ndef solve(*args): pass"});
    });
    await page.goto(process.argv[2] + "/" + lab + "/dist_transformer_text");
    await workspace.getByText("Import from step 3").click();
    await workspace.getByText("Compare draft", {exact:true}).click();
    await workspace.locator(".project-diff").filter({hasText:"my newer draft"}).waitFor();
    await workspace.getByText("Import draft", {exact:true}).click();
    const updated = await page.evaluate(() => state.editor.getValue());
    assert.match(updated, /my newer draft/);
    assert.match(updated, /keep this draft/);
    assert.doesNotMatch(updated, /my passing step/);
  }
  assert.deepEqual(errors, []);
  await page.close();
}

// "Cloud 2 × T4" is for Run. Submit goes to the usual grader, and the choice is not remembered.
async function twoGpus(browser) {
  const page = await browser.newPage();
  const pair = {cloud:"T4:2"}, posts = [];
  await page.route("**/api/run-targets?*", route => route.fulfill({json:{choices:[
    {target:pair, name:"Cloud 2 × T4 (Modal)", hardware:"Run only · 90 s limit · up to $0.039", kind:"cloud"}]}}));
  await page.route("**/api/jobs", route => {
    posts.push(route.request().postDataJSON());
    return route.fulfill({status:409, json:{detail:"Fixture stopped before billing"}});
  });
  await page.goto(process.argv[2] + "/#/gym/distributed-gpu/dist_ring");
  await page.waitForFunction(() => state.editor?.getValue?.().includes("def solve"));
  await page.locator("#run-on").selectOption(JSON.stringify(pair));
  for (const action of ["run", "test"]) {
    const sent = page.waitForRequest(req => req.url().endsWith("/api/jobs") && req.method() === "POST");
    await page.locator("#btn-" + action).click();
    await sent;
  }
  assert.deepEqual(posts.map(job => [job.action, job.target]), [["run", pair], ["test", undefined]]);
  assert.equal(await page.evaluate(() => localStorage.getItem("gymhub:run-on:distributed-gpu")), null);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { for (const width of [1280, 390]) await check(browser, width); await twoGpus(browser); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
