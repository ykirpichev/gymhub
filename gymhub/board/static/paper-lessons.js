"use strict";

// Reviewed teaching examples. Match both the path and PDF version so an imported
// paper with a similar name cannot inherit a different paper's lesson.
const paperLessons = (() => {
  const lessons = {
    "flash-attention": {
      version:"2205.14135v2",
      question:"Can you average a list that won’t fit on your desk?",
      scene:"You have room for two values at a time. The first two, 2 and 6, average to 4. A third value, 10, arrives. Would you average 4 and 10?",
      snag:"That gives 7. But 4 represents two values, so the answer with equal weights is (2 × 4 + 10) ÷ 3 = 6. Attention does a weighted average like this for every token. Saving every score and weight means moving two huge tables between the GPU’s working area and main memory.",
      insight:"Keep the average and how much weight it represents. The GPU can finish a small block, called a tile, in fast memory and discard its scores. A running maximum keeps the weights on the same scale.",
      bridge:"What if the last value counts four times as much? The first tile still represents two votes. Now (2 × 4 + 4 × 10) ÷ 6 = 8. Try the four-vote setting below.",
      terms:{problem:["attention","tile","HBM"],equation:["softmax","mass","attention"],backward:["softmax","HBM"],new:["tile","HBM"]},
      analogy:"A teacher merging class averages needs the number of pupils in each class. For attention those counts are weights, which can be fractional and must share a scale.",
      remove:"Drop the mass and the two tiles get one vote each. You get 7 even for equal scores, although averaging all three values gives 6.",
      goal:"Trace one row", method:"equation",
      rubric:[
        ["problem","A full table of scores and probabilities has to travel to GPU memory and back in the standard implementation."],
        ["equation","Merge tiles using their masses at a shared maximum. Equal scores give 6, while four votes for 10 give 8."],
        ["backward","Training can rebuild probabilities from saved statistics, trading more arithmetic for less traffic."],
        ["new","Exact dense attention still scores every pair. A faster attention kernel alone cannot guarantee the same speedup for a whole model."]
      ]
    },
    biseek:{
      version:"2612.20721v1",
      question:"Which person should the camera follow?",
      scene:"Watch a package change hands. First find the giver. Now find the receiver. Same recording, different person. At what point should the question change how the model interprets the video?",
      snag:"A model can watch the clip, read the question and write an answer. But with causal attention, information only flows forward, so the earlier video positions never see the question. It is hard to read a box directly from them.",
      insight:"Let each video position read the question as well as the rest of the recorded clip. It can now represent the person you asked for while keeping its original time and location.",
      bridge:"Split the handoff into two time units. Each gets a raw score, called a logit, for starting and ending the event. Start scores are [2, 5] and end scores are [4, 0]. The strongest start comes after the strongest end. Find the best legal pair instead.",
      terms:{problem:["attention","causal","patch"],method:["logit","patch","attention"],results:["IoU","patch"],new:["causal","attention","patch"]},
      analogy:"Imagine annotating a film before and after learning which actor to track. The second pass can change the annotations at every timestamp. The model updates representations instead of writing captions.",
      remove:"Remove the ordering rule. With the original scores, the best start is 2 and the best end is 1. That 9-point interval runs backwards.",
      goal:"Find the handoff", method:"method",
      before:"To draw a box around the giver during the handoff, should the model look at nearby moments too? They might clarify an obscured hand, or distract it. Video IoU measures how well the predicted boxes overlap the target through time.",
      rubric:[
        ["problem","In a video-first causal model, earlier video positions cannot read a later instruction. Generated answers can still use the instruction."],
        ["method","BiSeek lets each position read the whole input. It chooses a valid time interval and reads nearby patches to draw boxes."],
        ["results","The neighboring-unit comparison measured box overlap. A gain there does not establish more accurate event times."],
        ["new","The full clip and instruction must be available together. A live feed cannot supply future frames."]
      ]
    },
    loopserve:{
      version:"2612.20507v1",
      question:"Why leave a seat empty when someone is waiting?",
      scene:"Two GPU slots are busy. Token A needs two passes through the model, B needs four. C is waiting for two passes. When can C start?",
      snag:"Wait for both tokens and C starts in round 5. A’s slot sits empty for two rounds. Reuse it too soon and a future token could read the wrong saved information.",
      insight:"After each pass, record who finished and where their information lives. Once A is safely finished, C can use its slot in round 3 while B keeps going.",
      bridge:"A finishes after pass 2. The server records the exit before handing the slot to C. If a later token asks for A’s pass 4 under the alias policy, it finds the saved pass 2 entry. C gets its own entries.",
      terms:{problem:["token","wave","KV cache"],method:["KV cache","alias","attention"],results:["capacity","wave"],new:["alias","KV cache"]},
      analogy:"A cashier calls the next customer as soon as a sale is recorded. The GPU can also reuse a free slot, but the next token may need the previous token’s record.",
      remove:"Without step-level refill, C waits for B and the example takes six waves. Without committing A’s exit, later tokens could read incorrect state.",
      goal:"Follow the free slot", method:"method",
      before:"Suppose most tokens finish late. Each chance to stop early costs six extra layers on Inkling. Will the few passes saved cover those checks? Compare how many requests each system can handle at the same delay limit.",
      rubric:[
        ["problem","Waiting for the slow token strands a slot, even with more work queued."],
        ["method","Commit the exact exit and update the cache before reuse. In the example C starts in wave 3. Only some models alias skipped entries."],
        ["results","When exits come late, paying for many checks can outweigh the saved passes."],
        ["new","The measured comparison changes the scheduler and exit policy together. It cannot isolate either effect."]
      ]
    }
  };
  // Keep one source of truth for the measured result, its limits and the
  // numerical example. The loader supplies a pinned guide only for known PDFs.
  for (const [id,story] of Object.entries(paperStories)) {
    const [primary,secondary,metric]=story.terms;
    lessons[id]={...story,method:"method",
      terms:{problem:[primary,secondary],method:[primary,secondary,metric],
        results:[metric,"baseline"].filter((t,i,a)=>a.indexOf(t)===i),new:[secondary,metric]}};
  }
  const get = paper => {
    const lesson = Object.hasOwn(lessons,paper.id) && lessons[paper.id];
    const g = paper.guide;
    if (!lesson || lesson.version!==g?.version) return null;
    if (!lesson.picture) return lesson;
    if (!g.experiment || g.experiment.planning ||
        !["problem","method","results","new"].every(id=>paper.steps.some(s=>s.id===id))) return null;
    return {...lesson,goal:"How it works",
      rubric:[["problem",lesson.snag],["method",lesson.insight],["results",g.result],["new",g.limit]]};
  };

  // Terms are shared across guides. The three lines teach the same concept at
  // increasing depth, so a reader can change level without leaving the example.
  const glossary = {
    gate:["A switch that decides when a signal or action can pass.","A binary gate either blocks or passes a value. A soft gate can pass part of it.","For a signal x, a gate g gives g × x. At g = 0 the signal disappears. At g = 1 it passes unchanged."],
    latitude:["How far above or below the equator a point lies.","Equal rectangles in a flat panorama cover less surface near a pole.","A patch centered at latitude φ has relative area about cos φ. At 60° this is 0.5."],
    "error rate":["The share of cases a system gets wrong.","For a spoof detector, equal error rate is where false acceptance and false rejection rates coincide.","If both rates are 4%, EER = 4%. Lower is better."],
    budget:["How much you have left to spend.","A run can have limits on energy, elapsed time or tokens. Each action consumes part of the allowance.","Remaining = starting amount − costs + credits, subject to the task limits."],
    agent:["A system that observes a situation, chooses an action and checks what happened.","An agent’s policy maps its available observations and history to a choice of action.","At step t, action aₜ is drawn from π(a | history through t)."],
    "success rate":["How often the goal was reached.","Count completed trials under a fixed success rule. Check which trials enter the denominator.","S successes in N trials give 100 × S/N percent. Going from 30% to 35% adds 5 percentage points."],
    depth:["How far away something is along the camera’s viewing axis.","With a calibrated camera, depth turns a pixel location into a point in the camera’s coordinate frame.","At depth z, offset u pixels and focal length f pixels, horizontal position is x = uz/f."],
    projection:["Where a point in space lands on a flat picture.","A camera divides sideways displacement by depth, then scales the result by its focal length.","Projected width = focal length × physical width ÷ depth for a front-facing surface."],
    noise:["Random variation mixed into a clean signal.","A denoising model learns to recover structure from examples corrupted at different strengths.","One linear mix is τ × clean + (1 − τ) × noise. At τ = 1 the noise has no weight."],
    trajectory:["The path followed over time.","A sequence of positions or states ordered by time, sometimes paired with actions.","A path with positions p₀, …, pₙ has n displacements, each pᵢ − pᵢ₋₁."],
    "context window":["The material a model can see in one request.","Instructions, history and current inputs compete for a limited number of tokens.","If the limit is L and the history takes H tokens, L − H remain for other content."],
    advantage:["How much better or worse an outcome was than expected.","Subtract a baseline estimate from a return to get a signed training signal.","Advantage = return − baseline. A return of 7 against 5 gives +2."],
    baseline:["The alternative used as a point of comparison.","A baseline can be an earlier system or a reference score. Check that both sides get comparable inputs and resources.","Absolute change = new score − baseline. For a cost, a negative change can be an improvement."],
    loss:["A penalty for an incorrect prediction.","Training adjusts parameters to reduce an objective that can combine multiple penalties.","A weighted sum L = L₁ + λL₂ gives the second term a contribution of λL₂."],
    "relative gain":["How large an improvement is compared with the starting value.","Divide the change by the positive baseline. Reverse the sign for a lower-is-better cost.","From 20% to 25% is a gain of 5 percentage points, or (25 − 20) ÷ 20 = 25% relative."],
    mask:["A rule for which positions can participate.","A mask can restrict attention, choose locations to edit or select which tokens contribute to a loss.","For a binary update mask m, new = old + m × correction. At m = 0 the position stays unchanged."],
    cache:["A place to keep work you expect to reuse.","A cache hit supplies an existing result. A miss requires loading or computing it. Reuse requires the cached result to remain valid.","With H hits in N lookups, hit rate = H/N. The other N − H lookups miss."],
    latency:["How long you wait for one result.","Measure elapsed time from a defined start to completion. Work that overlaps can reduce the wait.","Two independent stages of duration a and b take a + b in series and at least max(a,b) in parallel."],
    throughput:["How much work finishes in a given time.","Count completed units at a stated workload and hardware configuration.","Throughput = completed units ÷ elapsed time. 600 tokens in 3 seconds gives 200 tokens/s."],
    timeout:["The longest a command may keep running.","A timeout can stop a stalled job, but can also cut off a job that would have succeeded.","With no startup cost, elapsed time = min(required time, timeout)."],
    weight:["How much influence one contribution gets.","A coefficient scales a term before it is combined with the others.","In (1 − w) × A + w × B, w = 0 selects A and w = 1 selects B."],
    "held-out data":["Examples set aside to test a method.","Exclude these examples from fitting and model selection to test whether a result generalizes.","For n held-out examples, mean test loss = sum of the n losses ÷ n."],
    reference:["An example or measurement to compare against.","Keep the reference fixed when judging how a new observation differs.","The signed change from reference r to observation x is x − r."],
    state:["The information describing the situation now.","A system can carry information across steps and update it when an action changes the situation.","For an update rule F, next state = F(current state, action)."],
    benchmark:["A shared set of tasks and scoring rules.","A benchmark defines inputs, allowed resources and the criteria for comparing systems.","When tasks are equally weighted, the mean score is the sum of task scores divided by their count."],
    normalization:["Putting measurements on a common scale.","Centering and scaling against the same reference preserves differences between groups.","Standardized value = (x − reference mean) ÷ (reference standard deviation + ε)."],
    return:["The total reward earned along a path.","A return combines rewards across decisions, sometimes discounting later rewards.","With no discount, return = r₁ + r₂ + … + rₙ."],
    teacher:["A model whose predictions help train another model.","The student can learn from the teacher’s scores or corrections. A teacher can still make mistakes.","One comparison uses ln(p_teacher ÷ p_student). Equal probabilities give zero."],
    pipeline:["A series of steps that turns raw inputs into usable examples.","A change to one processing step can affect every future batch that passes through it.","Preventing k repeated failures in each of b batches avoids k × b failures."],
    prefetch:["Bring the next item over before you need it.","Transfer upcoming data while the device is still computing on the current item.","If a copy takes C and useful overlapping work lasts W, the uncovered wait is max(0, C − W)."],
    interface:["The commands available to a controller.","An interface limits which actions can be expressed and determines how many choices the learner faces.","If available actions are a subset of all actions, the best attainable return cannot exceed the unrestricted optimum."],
    demonstration:["A worked example available during a later attempt.","An agent can condition its next decision on an example without changing its model weights.","If a demonstration takes D tokens and the rest takes R, total input is D + R."],
    probability:["A number from zero to one describing how likely an event is.","Complementary outcomes have probabilities that add to one. Independent events can be multiplied.","With independent chances a and b, exactly one happens with probability a(1 − b) + (1 − a)b."],
    hinge:["A joint that lets a part turn around a fixed axis.","All points on a rigid hinged part keep their distance to its axis during rotation.","A point initially at (r,0) rotates to (r cos θ, r sin θ)."],
    rotation:["A turn around a center or axis.","A pure rotation preserves distances and angles within the moving object.","A 90° counterclockwise turn around the origin sends (x,y) to (−y,x)."],
    precision:["How much of what you selected was relevant.","Count the relevant items within the predicted set and divide by the number selected.","Selecting two lines when only one is relevant gives precision 1/2 = 0.5."],
    "mean absolute error":["How far off predictions are on average.","Take absolute differences so positive errors cannot cancel negative ones.","MAE = Σ |prediction − target| ÷ count. Errors +2 and −4 give 3."],

    attention:["A question gives more weight to the pieces that matter for its answer.","A query scores keys. Their normalized weights mix the corresponding values.","For scores s and values v, output = Σ exp(sᵢ)vᵢ ÷ Σ exp(sᵢ)."],
    tile:["A chunk small enough to work on at once.","A block of rows fits in fast on-chip storage. Revisit the query rows as new key blocks arrive.","With N keys and space for B per tile, there are ⌈N/B⌉ key tiles."],
    HBM:["The GPU’s big store of data. Fetching from it takes time.","High-bandwidth memory holds large arrays. Smaller on-chip SRAM can serve repeated accesses faster.","For N tokens, writing and reading two N × N arrays moves 4N² elements."],
    softmax:["Turn scores into shares of one vote. Larger scores get a larger share.","Exponentiate each score, then divide by the total. Subtract the same maximum first to avoid overflow.","pᵢ = exp(sᵢ − m) / ℓ, where m = max(s) and ℓ = Σ exp(sⱼ − m)."],
    mass:["How many votes the average represents, measured on a particular scale.","Add the unnormalized weights in one block. Rescale them before comparing blocks.","At maximum m the mass is ℓ = Σ exp(sᵢ − m). At maximum M it becomes ℓ exp(m − M)."],
    causal:["Each position can look back, never ahead.","A causal attention mask blocks later positions. Bidirectional attention permits both directions.","For query i, mask key j when j > i by setting its score to −∞. Its softmax weight becomes 0."],
    patch:["A small rectangle of one image, like the part containing a hand.","Patch features retain spatial addresses. A query can use features from nearby moments to place a box.","An H × W frame with nonoverlapping P × P patches has HW/P² patches if both dimensions divide evenly."],
    logit:["A raw score. Higher means more support.","Logits rank candidates before softmax turns them into probabilities.","For logits a and b, the probability ratio is exp(a − b). An equal shift to both leaves the ranking unchanged."],
    IoU:["How much two shapes overlap compared with everything they cover.","Intersection over union compares the predicted and target regions. Video overlap also accounts for time.","For one frame, IoU = area(A ∩ B) / area(A ∪ B). Overlap 3 out of a combined 5 gives 0.6."],
    token:["One piece of text the model processes, sometimes just part of a word.","A tokenizer divides input into units such as word fragments. Repeating a passage across requests uses its tokens again.","With n calls of k tokens each, the total is n × k. A looped model can also spend several passes on one token."],
    wave:["One round of work across all the slots.","Each occupied slot executes one loop pass. Tokens can be at different depths in the same wave.","Two slots over W waves provide 2W slot-passes. Idle slots = 2W − Σ dᵢ."],
    "KV cache":["A record of earlier tokens that the model needs later.","Keys and values for attention are stored by token and, for some looped models, pass. The slot can be reused once the mapping is safe.","With per-pass storage, (token i, pass j) identifies an entry Kᵢⱼ, Vᵢⱼ."],
    alias:["Two labels can point to the same saved item.","When a model permits it, requests for a skipped pass refer to the exit pass without copying the data.","For A exiting at pass 2, lookup(A, j) = entry(A, min(j, 2)) under this policy."],
    capacity:["How many requests arrive each second before the service gets too slow.","Compare request rates where each curve reaches the same latency threshold.","Relative capacity = adaptive request rate / baseline request rate at that threshold. A ratio below 1 means less capacity."]
  };

  function scene(id) {
    if (id==="biseek") return `
      <div class="pl-options"><label>Find the <select data-person><option>giver</option><option>receiver</option></select></label>
        <label>Attention <select data-mask><option value="both">BiSeek</option><option value="past">Video-first causal</option></select></label></div>
      <svg viewBox="0 0 320 110" aria-hidden="true">
        ${[0,1].map(i=>`<g transform="translate(${i*164} 0)">
          <rect x="1" y="2" width="154" height="105" rx="10" fill="var(--panel)"/>
          ${[0,1].map(j=>`<g data-actor="${j}" transform="translate(${j?116:40} 42)">
            <rect x="-25" y="-30" width="50" height="70" rx="8" fill="none" stroke-width="2"/>
            <circle r="9" cy="-12" fill="currentColor"/>
            <path d="M0 0v18m-10 15 10-15 10 15M0 2l${j?-1:1}8 6" stroke="currentColor" fill="none" stroke-width="5" stroke-linecap="round"/>
          </g>`).join("")}
          <rect x="${i?84:53}" y="40" width="19" height="17" rx="2" fill="#df9133"/>
          <text x="78" y="99">Unit ${i+1}</text></g>`).join("")}
      </svg><div class="pl-flow" data-flow></div>`;
    if (id==="loopserve") return `<label>After A exits <select data-refill><option value="yes">Refill its slot</option><option value="no">Wait for B</option></select></label>
      <div class="pl-grid" data-schedule></div>`;
    return `<label>How should we store the scores? <select data-tile><option value="no">Save the full row</option><option value="yes">Use tiles</option></select></label>
      <div class="pl-flow"><b>Fast memory</b><span data-cross></span><b>GPU main memory</b></div>
      <div class="pl-grid" data-traffic></div>`;
  }

  function updateScene(box) {
    const find = s=>box.querySelector(s);
    const say = text=>find("output").textContent=text;
    if (find("[data-mask]")) {
      const both = find("[data-mask]").value==="both", who = find("[data-person]").value;
      const actor = who==="giver" ? "0" : "1";
      box.querySelectorAll("[data-actor]").forEach(el=>el.classList.toggle("pl-target",both && el.dataset.actor===actor));
      find("[data-flow]").textContent = both ? "Video positions ↔ Find the "+who : "Video positions → Find the "+who;
      say(both ? "Both units can use the instruction. The "+who+" is on the "+(actor==="0"?"left":"right")+". The outlines illustrate the requested target." :
        "The question can read the clip, but the clip’s earlier positions cannot read “"+who+"”. Switch people and those positions stay the same.");
    } else if (find("[data-refill]")) {
      const refill = find("[data-refill]").value==="yes";
      const cells = refill ? "AACC--BBBB--" : "AA··CCBBBB--";
      find("[data-schedule]").innerHTML = [..."123456"].map(n=>"<small>"+n+"</small>").join("")+
        [...cells].map(c=>`<b class="pl-cell-${c==="·"?"idle":c}">${c==="-"?"":c}</b>`).join("");
      say(refill ? "Each row is a slot. C starts in wave 3. All three finish in 4 waves if handoffs are free." :
        "Dots mark idle slots. C waits until wave 5 and finishes in wave 6. Try refilling after A exits.");
    } else {
      const tiled = find("[data-tile]").value==="yes";
      find("[data-cross]").textContent = tiled ? "×" : "⇄";
      find("[data-traffic]").innerHTML = ["Scores","Weights"].map(label=>`<span>${label}</span>`+
        [..."123"].map(n=>`<b class="${tiled?"":"pl-cell-idle"}">${tiled?"·":"⇄"}</b>`).join("")).join("");
      say(tiled ? "No score or probability crosses to main memory. Inputs and partial outputs still move." :
        "Each arrow pair is a write and a read. Three scores and three probabilities make 12 transfers for this row. Try tiles.");
    }
  }

  function opening(paper) {
    const lesson = get(paper);
    if (!lesson) return "";
    return `<section class="pl-story">
      <h2>${lesson.question}</h2><p>${lesson.scene}</p>
      <p><b>Where it breaks.</b> ${lesson.snag}</p>
      <figure class="pl-scene"><figcaption class="paper-tag">Try it · illustrative example</figcaption>
        ${lesson.picture ? paperIllustrations.opening(paper.guide.experiment) : scene(paper.id)}<output aria-live="polite"></output></figure>
      <p><b>The insight.</b> ${lesson.insight}</p>
      ${paper.id==="flash-attention" ? `<details class="pl-guess"><summary>Predict the result · Can extra arithmetic save time?</summary>
        <p>Yes, when moving data takes longer than rebuilding the weights. Check the three rows of Figure 2 below. Which cost went up?</p></details>` : ""}
    </section>`;
  }

  const actions = [
    ["I’m lost",3,"Find the first prerequisite I may be missing. Ask one short diagnostic question, then teach the missing idea and reconnect it to this passage."],
    ["Use an analogy",0,"Give an everyday analogy and say exactly where it stops working."],
    ["Tiny example",1,"Walk through this idea using the guide’s tiny example with numbers."],
    ["What am I missing?",3,"List the prerequisites in order, explaining the first unfamiliar term in one sentence."],
    ["Why this design?",0,"Why would the authors choose this design? Separate the authors’ rationale from your inference."],
    ["Read the figure",4,"Walk through the reported comparison one label, unit and number at a time. What can I conclude?"],
    ["Remove a component",4,"Choose a key component, remove it and trace what might break. Distinguish predictions from measured results."]
  ];
  function help(paper,area) {
    const lesson = get(paper);
    if (!lesson) return "";
    const terms = lesson.terms[area];
    if (!terms) return "";
    return `<aside class="pl-help" data-area="${area}">
      <div class="pl-options"><button data-lost>I’m lost</button>
        ${terms.map(term=>`<button data-term="${term}" aria-expanded="false">${term}</button>`).join("")}
      </div>
      <div class="pl-definition" hidden></div>
      <details><summary>Ask about this passage</summary>
        <div class="pl-options">${actions.map(([label],i)=>`<button data-coach="${i}">${label}</button>`).join("")}</div>
      </details>
    </aside>`;
  }

  function intro(paper,step) {
    const lesson = get(paper);
    if (!lesson || step.recall) return "";
    const id = step.id;
    if (id==="problem") return opening(paper)+help(paper,id);
    if (id==="results" && step.prediction) return `<p class="pl-before">${lesson.before}</p>`;
    if (id===lesson.method) return `<div class="pl-story"><h3>${lesson.goal}</h3><p>${lesson.bridge}</p></div>`+help(paper,id);
    return "";
  }
  function finish(paper) {
    const lesson = get(paper);
    if (!lesson) return "";
    return `<section class="panel pl-review" tabindex="-1">
      <span class="paper-tag">Explain it back · 2 minutes</span>
      <h2>How would you teach this to a colleague?</h2>
      <label>Describe the problem, walk through the example and give one reason the approach might fall short.
        <textarea rows="5" maxlength="1200" placeholder="The problem is …"></textarea></label>
      <small>Draft stays in this browser. Only sending a question shares it with the tutor.</small>
      <div class="pl-options"><button data-review>Check my explanation</button>
        <button data-feedback hidden>Prepare tutor feedback</button></div>
      <div data-rubric hidden><p>Compare each point with your answer. Mark the ones you explained correctly.</p>
        ${lesson.rubric.map(([step,line],i)=>`<div><label><input type="checkbox" value="${i}"> ${esc(line)}</label>
          <button data-revisit="${step}">Review ${["problem","method","evidence","limits"][i]} ↗</button></div>`).join("")}
        <output aria-live="polite"></output>
      </div>
    </section>`;
  }

  function bind(root,paper,{read,space,persist,ask,available,jump}) {
    const lesson = get(paper);
    if (!lesson) return;
    const scene = root.querySelector(".pl-scene");
    if (scene && !lesson.picture) {
      scene.onchange = ()=>updateScene(scene);
      updateScene(scene);
    }
    // Read only this owner's ratings, newest decision first. Keep content and
    // draft text in the existing per-version workspace, never in the glossary.
    const ratings = space.ratings ??= {};
    const familiar = Object.create(null);
    const relevant = new Set(Object.values(lesson.terms).flat());
    for (const [id,other] of Object.entries(lessons)) {
      if (!Object.values(other.terms).some(terms=>terms.some(term=>relevant.has(term)))) continue;
      const saved = read(id).workspace;
      if (saved?.version!==other.version) continue;
      for (const [term,rating] of Object.entries(saved.ratings || {})) {
        if (!familiar[term] || rating.time>familiar[term].time) familiar[term]=rating;
      }
    }
    function refresh() {
      for (const button of root.querySelectorAll("[data-term]")) {
        const term = button.dataset.term;
        const state = familiar[term]?.known;
        button.textContent = term + (state===true?" ✓":state===false?" · review":"");
      }
    }
    refresh();
    for (const box of root.querySelectorAll(".pl-help")) {
      const area = box.dataset.area;
      const step = paper.steps.find(s=>s.id===area);
      const terms = lesson.terms[area];
      const panel = box.querySelector(".pl-definition");
      let origin;
      function show(term,level=0,lost=false) {
        box.querySelectorAll("[data-term]").forEach(el=>el.setAttribute("aria-expanded",String(el.dataset.term===term)));
        panel.hidden = false;
        panel.innerHTML = `<strong>${lost?"Start here · ":""}${term}</strong>
          <div class="pl-options">${["Intuition","Technical","Math"].map((name,i)=>
            `<button data-level="${i}" aria-pressed="${i===level}">${name}</button>`).join("")}</div>
          <p>${glossary[term][level]}</p>
          ${lost?`<p><b>Back to the paper.</b> ${esc(lesson.rubric.find(([id])=>id===area)?.[1] || lesson.insight)}</p>`:""}
          <div class="pl-options"><button data-rate="yes">I know this</button><button data-rate="no">Review later</button>
          ${available?'<button data-coach="0">Ask the tutor</button>':""}<button data-return>Back to reading</button></div>`;
        for (const button of panel.querySelectorAll("[data-level]")) button.onclick=()=>{
          show(term,+button.dataset.level,lost);
          panel.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
        };
        for (const button of panel.querySelectorAll("[data-rate]")) button.onclick=()=>{
          familiar[term]=ratings[term]={time:Date.now(),known:button.dataset.rate==="yes"};
          persist();
          refresh();
          hide();
        };
        function hide() {
          panel.hidden=true;
          box.querySelectorAll("[data-term]").forEach(el=>el.setAttribute("aria-expanded","false"));
          const button = origin || box.querySelector(lost?"[data-lost]":'[data-term="'+term+'"]');
          button.focus();
          origin=null;
        }
        panel.querySelector("[data-return]").onclick=hide;
        panel.scrollIntoView({block:"nearest"});
      }
      box.querySelector("[data-lost]").onclick=()=>{
        origin=null;
        show(terms.find(t=>familiar[t]?.known===false) || terms.find(t=>!familiar[t]?.known) || terms[0],0,true);
      };
      // Annotate only our own story prose. Preserve the text itself so existing
      // highlights can be restored regardless of the selected glossary level.
      const story = box.previousElementSibling;
      if (story?.matches(".pl-story")) {
        for (const term of terms) {
          const pattern = new RegExp("\\b"+term+"s?\\b","i");
          const words = [...story.querySelectorAll(":scope > p")].flatMap(p=>[...p.childNodes]);
          const node = words.find(n=>n.nodeType===Node.TEXT_NODE && pattern.test(n.data));
          if (!node) continue;
          const match = node.data.match(pattern);
          const text = node.splitText(match.index);
          text.splitText(match[0].length);
          const button = document.createElement("button");
          button.className="pl-inline";
          button.textContent=text.data;
          button.setAttribute("aria-label","Explain "+term);
          button.onclick=()=>{
            if (!window.getSelection()?.isCollapsed) return;
            origin=button;
            show(term);
            panel.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
          };
          text.replaceWith(button);
        }
      }
      for (const button of box.querySelectorAll("[data-term]")) button.onclick=()=>{
        if (button.getAttribute("aria-expanded")==="true") panel.querySelector("[data-return]").click();
        else { origin=null; show(button.dataset.term); }
      };
      box.addEventListener("click",event=>{
        const action = event.target.closest("[data-coach]");
        if (!action) return;
        const [label,topic,prompt] = actions[+action.dataset.coach];
        const term = panel.hidden ? "" : box.querySelector('[data-term][aria-expanded="true"]').dataset.term;
        const index = +action.dataset.coach;
        const figure = index===5;
        const basics = terms.map(t=>t+" — "+glossary[t][0]).join("\n");
        const example = lesson.picture && index===2 ? paperLabs.workedExample(paper.guide.experiment,
          [...scene.querySelectorAll("select")].map(el=>Number(el.value))).example : lesson.bridge;
        const local = [basics,lesson.analogy,example,basics,lesson.snag+" "+lesson.insight,
          paper.guide.result+" "+paper.guide.limit,lesson.remove][index];
        const quote = figure ? paper.guide.title+" · "+paper.guide.result :
          [term && term+" — "+glossary[term][0],area==="problem" && lesson.insight,step.aid].filter(Boolean).join("\n");
        ask({area:figure?paper.guide.figureStep:area,mode:paper.mode,label,quote,prompt,figure,local,topic},topic);
      });
    }
    const review = root.querySelector(".pl-review");
    if (!review) return;
    const answer = review.querySelector("textarea");
    const rubric = review.querySelector("[data-rubric]");
    const feedback = review.querySelector("[data-feedback]");
    answer.value = space.explanation || "";
    const checks = [...rubric.querySelectorAll("input")];
    const update = ()=>{
      feedback.hidden=!available || !answer.value.trim();
      const left = checks.filter(el=>!el.checked).length;
      rubric.querySelector("output").textContent = left ? left+(left===1?" point":" points")+" left to check. Revisit the linked steps and revise your explanation." :
        "You covered all four points. Try explaining the method with different inputs.";
    };
    answer.oninput=()=>{
      space.explanation=answer.value;
      space.checked=[];
      checks.forEach(el=>el.checked=false);
      update();
      persist();
    };
    checks.forEach((el,i)=>{
      el.checked=!!space.checked?.[i];
      el.onchange=()=>{space.checked=checks.map(c=>c.checked); update(); persist();};
    });
    update();
    review.querySelector("[data-review]").onclick=()=>{
      rubric.hidden=false;
      rubric.scrollIntoView({block:"nearest"});
    };
    for (const button of rubric.querySelectorAll("[data-revisit]")) button.onclick=()=>jump(button.dataset.revisit);
    feedback.onclick=()=>{
      const prompt="Review my explanation against this guide. Identify any correct ideas, flag omissions and misconceptions, and suggest a correction and the step to revisit for each. End with a transfer question.\n\n"+answer.value.trim();
      ask({area:"overview",mode:paper.mode,label:"Explain it back",review:true,prompt,
        quote:lesson.rubric.map(([id,line])=>id+" — "+line).join("\n")},0);
    };
  }
  return {get,opening,help,intro,finish,bind};
})();
