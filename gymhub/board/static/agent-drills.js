"use strict";
// Each turn is a scripted handoff. The evidence, proposed change and consequences
// are local to the exercise. These never start a session or count as a graded run.
const agentDrills = [
  {
    id: "double-charge", title: "Stop a double charge", topic: "Reliability", difficulty: "easy", minutes: 3,
    summary: "The bank accepted a payment. The shop says unpaid. Review a retry patch before a shopper gets charged twice.",
    repo: "teams/checkout_ledger",
    steps: [
      {
        agent: "The checkout timed out. I can send another charge now. What should I check first?",
        file: "gateway.log", evidence: "14:02:00  order 184  POST /charge\n14:02:01  upstream accepted\n14:02:03  client timeout\n14:02:04  order 184  unpaid",
        choices: ["Retry immediately with a new payment ID.", "Look up the original payment at the gateway."], answer: 1,
        miss: "Two charges settle for order 184. A timeout only tells us that the reply was lost.",
        result: "The gateway confirms a successful charge. We can reconcile order 184 without charging again.",
      }, {
        agent: "The gateway deduplicates requests with the same key. I added a key to each retry. Ready to merge?",
        file: "payments.py", evidence: " for attempt in range(3):\n+    key = uuid4()\n     try:\n+        return charge(order, key)\n     except Timeout:\n         continue",
        choices: ["Save one key per payment intent and reuse it across retries.", "Approve the patch. Every request now has a unique key."], answer: 0,
        miss: "Each call still looks like a new purchase to the gateway. Even a process restart must preserve the key.",
        result: "The same payment intent now carries its stored key on every retry. A separate purchase gets its own key.",
      }, {
        agent: "The happy path passes. Which failure should I inject before we ship?",
        file: "test_payments.py", evidence: "PASS  successful charge\nPASS  card declined\n  ?   lost response after commit",
        choices: ["Reject the first request before the gateway receives it.", "Drop the response after settlement, restart and retry."], answer: 1,
        miss: "The first call never charged anyone, so even a broken implementation passes that test.",
        result: "Two calls, one settlement and one paid order. This test catches the original bug even after a restart.",
      },
    ],
  }, {
    id: "cache", title: "The chatbot knows my name", topic: "LLM serving", difficulty: "medium", minutes: 4,
    summary: "Two strangers type “Hi”. Both get “Hello, Sam!” Trace the mix-up and keep the speed boost from caching.",
    repo: "teams/prefix_cache_serving",
    steps: [
      {
        agent: "I can lower the temperature to zero. Could sampling be mixing up these replies?",
        file: "inference.trace", evidence: "A  history=7ad  prompt=Hi  MISS\n   → Hello, Sam!\nB  history=44c  prompt=Hi  HIT\n   → Hello, Sam!",
        choices: ["Bypass the reply cache and replay both histories.", "Fix the sampling seed and leave the cache on."], answer: 0,
        miss: "A cache hit skips sampling entirely. The second request still gets Sam’s greeting.",
        result: "Without the cache, account B gets the right name. The next step is to inspect the key.",
      }, {
        agent: "I’ll scope each key to an account. Does that cover two conversations within one account?",
        file: "replies.py", evidence: "- key = hash(last_message)\n+ key = hash((account, last_message))",
        choices: ["Approve. The account identifies the conversation.", "Include the full context, model version and generation settings too."], answer: 1,
        miss: "One account can start two chats with “Hi”. Different histories still collide.",
        result: "The key now distinguishes all inputs that affect this deterministic reply and isolates accounts.",
      }, {
        agent: "Our cross-account test passes. I could also disable every cache read to guarantee isolation.",
        file: "replay.out", evidence: "A  chat 1  MISS\nB  chat 2  MISS\nA  chat 1  MISS  ← identical replay",
        choices: ["Require a hit for the identical replay and misses for changed context.", "Accept the all-miss run as a working cache."], answer: 0,
        miss: "All misses protect isolation but silently discard the latency benefit of caching.",
        result: "The replay hits only for the same account and inputs. Both privacy and cache reuse have a regression test.",
      },
    ],
  }, {
    id: "leak", title: "Too good to ship", topic: "ML & data", difficulty: "easy", minutes: 3,
    summary: "Your agent reports 99.8% accuracy. Find out whether the model can spot faults in a machine it has never seen.",
    repo: "terminal/honest_eval",
    steps: [
      {
        agent: "Our classifier recognizes machines by their sensor traces. I shuffled the rows. Can we claim this accuracy on new machines?",
        file: "split.csv", evidence: "train  machine 41  09:00:01\ntest   machine 41  09:00:02\ntrain  machine 18  09:00:01\ntest   machine 18  09:00:02",
        choices: ["Increase the test fraction from 10% to 20%.", "Split by machine ID and measure again."], answer: 1,
        miss: "Neighboring samples from the same machine still appear on both sides. A bigger test set won’t fix that.",
        result: "Accuracy falls to 81% on unseen machines. That’s the deployment condition we need to measure.",
      }, {
        agent: "I moved the split. I also normalized every row first so both sets use the same scale.",
        file: "features.py", evidence: "scale.fit(all_rows)\ntrain, test = split_by_machine(all_rows)\nreturn scale.transform(train), scale.transform(test)",
        choices: ["Fit the scaler on train only, then transform both sets.", "Approve because the scaler doesn’t use labels."], answer: 0,
        miss: "The test distribution still influences the training features through the global mean and variance.",
        result: "The training pipeline now learns statistics only from training machines.",
      }, {
        agent: "We’ve tried ten settings against the test set. I can publish the best score.",
        file: "sweep.txt", evidence: "trials = 10\nselection = max(test_accuracy)\nuntouched machines = 120",
        choices: ["Report the best of ten test scores.", "Freeze the selected model and score once on the untouched machines."], answer: 1,
        miss: "Choosing the maximum also selects for lucky test noise. This set has become validation data.",
        result: "The frozen model scores 79% on fresh machines. The report now describes a reproducible estimate for new devices.",
      },
    ],
  }, {
    id: "gpu", title: "Rescue the midnight training run", topic: "GPU systems", difficulty: "hard", minutes: 5,
    summary: "Eight GPUs went into a checkpoint. Four came back. Help the agent resume with the same batches and weights.",
    repo: "teams/elastic_resume",
    steps: [
      {
        agent: "We went from eight workers to four. Can I restore each surviving worker’s local data cursor?",
        file: "checkpoint.json", evidence: "completed_steps     100\nold_world_size        8\nexamples_per_worker  16\nnew_world_size        4\nshuffle_seed         37",
        choices: ["Use global offset 12,800 in the seeded order and repartition.", "Restore the first four old shards and discard the others."], answer: 0,
        miss: "Those shards cover only half the remaining examples. Workers need a fresh assignment of all unseen data.",
        result: "100 × 8 × 16 examples have already contributed. The four new workers share the remaining ordered stream.",
      }, {
        agent: "Memory still limits each worker to 16 examples. I’ll update the optimizer after every batch as before.",
        file: "training.plan", evidence: "target examples / update   128\nworkers                      4\nexamples / microbatch / GPU 16",
        choices: ["Double the learning rate and update every batch.", "Accumulate two microbatches and average over 128 examples."], answer: 1,
        miss: "Each update now consumes just 64 examples. Changing the learning rate cannot restore the original batch.",
        result: "Four workers × 16 examples × two microbatches restores the optimizer’s update cadence.",
      }, {
        agent: "The loss looks smooth. What should I compare with the uninterrupted reference?",
        file: "resume.log", evidence: "step 101  loss 2.14\nstep 102  loss 2.12\nstep 103  loss 2.11",
        choices: ["Compare example IDs per update, optimizer state and weights within tolerance.", "Check that the final loss decreased."], answer: 0,
        miss: "Loss can decrease even when an example is skipped or an optimizer buffer has been reset.",
        result: "The next updates match the reference batches and numerical tolerances. It’s safe to continue the run.",
      },
    ],
  }, {
    id: "quorum", title: "The write that vanished", topic: "Distributed systems", difficulty: "hard", minutes: 5,
    summary: "The server said “saved”. After an election, the record vanished. Replay the votes and catch the broken promise.",
    repo: "teams/replicated_log",
    steps: [
      {
        agent: "This five-node Raft cluster lost a confirmed write. Should I just make elections slower?",
        file: "term-9.log", evidence: "A leader    appended #84 (term 9)\nB follower  persisted #84\nC D E       last index 83\nA → client  OK\nA           offline",
        choices: ["Wait longer before electing the next leader.", "Require durable replication on three nodes before confirming this write."], answer: 1,
        miss: "C, D and E can still elect a leader without the write. Extra waiting gives no durability guarantee.",
        result: "For this current-term entry, three durable copies form a majority. Election rules must also preserve the entry.",
      }, {
        agent: "Now A, B and C have the entry. D asks C for a vote in a new term. I’ll vote for the first candidate.",
        file: "request_vote", evidence: "D  last term 9  index 83\nC  last term 9  index 84\nrequest term 10",
        choices: ["Reject D because its log is behind C’s.", "Grant D the vote because the request term is newer."], answer: 0,
        miss: "The election term can advance even if the candidate has a stale log. D could win with D, E and C.",
        result: "C updates its term but refuses the vote. With equal last log terms, the higher index wins the freshness check.",
      }, {
        agent: "I added a test that reads the value from A before the outage. What else should we exercise?",
        file: "failover.test", evidence: "write #84 → OK\nread A    → found\nstop A\nelect new leader",
        choices: ["Restart A and check only its local disk.", "Read from the elected leader while A is still down."], answer: 1,
        miss: "A’s local disk could have the only copy. That test never checks what survives the election.",
        result: "The new leader serves the acknowledged write without A. The test now exercises the failure the client saw.",
      },
    ],
  }, {
    id: "stream", title: "The emoji that broke the stream", topic: "Code review", difficulty: "medium", minutes: 4,
    summary: "A wave emoji disappears from a live transcript. Trace a split byte sequence and catch a patch that hides the error.",
    repo: "terminal/sse_stream_parser",
    steps: [
      {
        agent: "The full response decodes correctly. What should I change in the test to reproduce the bug?",
        file: "socket.trace", evidence: "read 1   48 69 20 f0 9f\nread 2   8c 8a 0a\nexpected Hi 🌊",
        choices: ["Feed the two byte chunks separately.", "Decode the full message and split the resulting text."], answer: 0,
        miss: "Decoding first hides the boundary inside the four-byte character.",
        result: "The first read ends halfway through the wave. Decoding each read independently now reproduces the error.",
      }, {
        agent: "No exceptions now. Can we merge this one-line change?",
        file: "stream.py", evidence: "- emit(chunk.decode('utf-8'))\n+ emit(chunk.decode('utf-8', errors='ignore'))",
        choices: ["Approve if the stream no longer crashes.", "Use one incremental decoder per stream and flush it at the end."], answer: 1,
        miss: "The new code silently drops both halves of the wave. The transcript is still wrong.",
        result: "The decoder keeps incomplete bytes for the next read. A final flush also detects a truncated message.",
      }, {
        agent: "The wave works. How can I keep the regression test independent of the network?",
        file: "decoder.test", evidence: "payload = 'Hi 🌊\\n'.encode()\nexpected = 'Hi 🌊\\n'",
        choices: ["Try every split point and assert exact reconstructed text.", "Repeat the same socket read 100 times."], answer: 0,
        miss: "The operating system might deliver the whole message every time. Repetition doesn’t guarantee coverage.",
        result: "Every two-chunk boundary produces the exact transcript. The test is deterministic and catches silent data loss.",
      },
    ],
  },
];


// The same three-turn player also supports solo prediction, debugging and transfer.
const skillRounds = [
  {
    id:"torch-grad", title:"PyTorch gradients across batches", topic:"ML & data", minutes:4, difficulty:"medium",
    summary:"Trace a backward pass, repair a training loop and handle a short final batch.",
    skill:"accumulation",
    steps:[
      {file:"train.py", evidence:"w = torch.tensor(2., requires_grad=True)\n(w * 3).backward()\n(w ** 2).backward()\nprint(w.grad.item())",
       question:"What gradient gets printed?", choices:["4.0","7.0"], answer:1,
       miss:"4 is the second contribution alone. The earlier backward call also wrote into w.grad.",
       result:"The two derivatives add up to 3 + 2 × 2 = 7."},
      {file:"train.py", evidence:"for x, y in batches:\n    loss = mse(model(x), y)\n    loss.backward()\n    optimizer.step()",
       question:"Each update should use just one batch. Where do you clear old gradients?", choices:["Before each backward pass.","After backward, before step."], answer:0,
       miss:"That erases the gradients needed by the upcoming update.",
       result:"Zeroing gradients before backward keeps each batch independent."},
      {file:"accumulate.py", evidence:"batch sizes = [8, 2]\nlosses = [mean_loss_a, mean_loss_b]\n# One update across all ten examples",
       question:"Which reduction gives each example equal weight?", choices:["(a + b) / 2","0.8 * a + 0.2 * b"], answer:1,
       miss:"Equal batch weights make each example in the smaller batch four times as influential.",
       result:"Weighting each mean by its batch fraction gives every example weight 1/10."}
    ]
  },
  {
    id:"ml-threshold", title:"ML alerts under a tight budget", topic:"ML & data", minutes:4, difficulty:"medium",
    summary:"Choose a threshold for a fraud detector with limited review capacity.",
    steps:[
      {file:"validation.csv",evidence:"threshold   true alerts   false alerts\n0.50               40             60\n0.90               30             10\nactual fraud cases = 50",
       question:"At 0.90, what fraction of the alerts are real?",choices:["75%","60%"],answer:0,
       miss:"30 out of 50 is recall. Precision uses all raised alerts as the denominator.",
       result:"Precision is 30 / (30 + 10) = 75%."},
      {file:"choose.py",evidence:"thresholds = [0.5, 0.9]\nbest = max(thresholds, key=test_recall)\nreport(test_recall(best))",
       question:"How do you keep the final estimate independent of threshold selection?",choices:["Choose on test precision instead.","Choose on validation data and evaluate once on test."],answer:1,
       miss:"Using another test metric still lets the test set influence selection.",
       result:"Use validation to pick the policy and reserve test data for the final estimate."},
      {file:"review.csv",evidence:"capacity: 50 alerts per day\nthreshold   true alerts   false alerts\n0.80               34             16\n0.90               30             10",
       question:"Which policy catches more fraud within capacity on this day?",choices:["0.80","0.90"],answer:0,
       miss:"0.90 has better precision but leaves ten review slots unused.",
       result:"0.80 fills exactly 50 slots and catches four additional cases."}
    ]
  },
  {
    id:"algo-bound",title:"Algorithms · Search a sorted log",topic:"Algorithms",minutes:4,difficulty:"easy",
    summary:"Find the first timestamp at or after a cutoff, including duplicates and empty results.",
    steps:[
      {file:"events.py",evidence:"times = [2, 4, 4, 8]\nquery = 4\n# first index with times[i] >= query",
       question:"Which zero-based index should the search return?",choices:["2","1"],answer:1,
       miss:"Index 2 matches, but an earlier timestamp at the same value also qualifies.",
       result:"Index 1 is the left edge of the equal range."},
      {file:"search.py",evidence:"lo, hi = 0, len(times)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if times[mid] < query:\n        lo = mid\n    else:\n        hi = mid",
       question:"When one element remains and it is too small, the loop stalls. Which change fixes it?",choices:["Set lo = mid + 1.","Set hi = mid - 1 in the else branch."],answer:0,
       miss:"Changing the else branch leaves the stalled branch untouched and may skip a valid match.",
       result:"The midpoint is too small, so discard it. The half-open interval now shrinks on every pass."},
      {file:"boundary.py",evidence:"times = [2, 4, 4, 8]\nquery = 9\n# return lo after the fixed loop",
       question:"What is the insertion index?",choices:["3","4"],answer:1,
       miss:"Index 3 still contains a timestamp smaller than the cutoff.",
       result:"The insertion index is len(times). Check this boundary before dereferencing it."}
    ]
  },
  {
    id:"gpu-layout",title:"GPU programming · Trace a CUDA warp",topic:"GPU systems",minutes:5,difficulty:"medium",
    summary:"Map lanes to addresses, correct a strided load and handle a partial tile.",
    steps:[
      {file:"load.cu",evidence:"// contiguous row-major float32 matrix\nint col = 0;\nint row = threadIdx.x;\nfloat v = a[row * 128 + col];",
       question:"How many bytes separate the loads of adjacent lanes?",choices:["512 bytes","128 bytes"],answer:0,
       miss:"128 is the number of float32 elements between these addresses.",
       result:"Each lane advances by 128 elements × 4 bytes, or 512 bytes."},
      {file:"tile.cu",evidence:"// blockDim = (32, 8)\n// one row-major tile, 8 rows by 32 columns",
       question:"How should the first warp read consecutive elements of the first row?",choices:["row = threadIdx.x, col = threadIdx.y","row = threadIdx.y, col = threadIdx.x"],answer:1,
       miss:"Varying the row moves by a whole row stride and can leave the eight-row tile.",
       result:"The x index changes fastest, so mapping x to the column gives consecutive addresses."},
      {file:"edge.cu",evidence:"// final tile contains 13 valid columns\n// each lane must write a shared-memory slot\n__shared__ float tile[32];\n// fill, synchronize, then sum the tile",
       question:"How should lanes 13 through 31 participate?",choices:["Write zero, then join the barrier.","Skip the write and leave the slots unchanged."],answer:0,
       miss:"The reduction would include uninitialized values.",
       result:"Zero is the additive identity. Guard the global read, initialize every slot, then synchronize."}
    ]
  }
];


function drillBest(drill, score) {
  const uid = state.me?.user?.uid;
  if (!uid && !state.guest) return null;
  const key = state.guest ? "gymhub:guest:v1:drill:" + drill.id : "gymhub:agent-drill:" + uid + ":" + drill.id;
  try {
    const saved = localStorage.getItem(key);
    const best = saved == null ? null : Number(saved);
    if (score == null) return best;
    localStorage.setItem(key, String(Math.max(score, best || 0)));
    return Math.max(score, best || 0);
  } catch { return null; }
}

function renderDrill(id) {
  const solo = skillRounds.some(item => item.id === id);
  const library = solo ? skillRounds : agentDrills;
  const drill = library.find(item => item.id === id);
  if (!drill) return location.replace("#/tasks");
  const next = library[(library.indexOf(drill) + 1) % library.length];
  setCrumbs([["Practice", "#/tasks"], [drill.title, null]]);
  const {steps} = drill;
  let turn = 0, score = 0;
  view.innerHTML = `<div class="studio agent-drill">
    <header><a href="#/tasks">← All tasks</a>
      <div class="pair-label">${solo ? studioIcon("target")+" Skill round" : studioIcon("bot")+" Human + agent · Simulation"} · ${drill.minutes} min</div>
      <h1>${esc(drill.title)}</h1><p>${esc(drill.summary)}</p></header>
    <section id="drill-turn"></section>
    <p class="muted small">${solo ? "Try each question from memory. " : "Scripted simulation · No model calls or workspace charges. "}Scores stay in this browser.</p>
  </div>`;
  const stage = document.getElementById("drill-turn");
  function show() {
    const step = steps[turn];
    if (!step) {
      const best = drillBest(drill, score);
      stage.innerHTML = `<div class="panel drill-result">
        <div class="pair-label">${solo ? "Round" : "Simulation"} complete</div>
        <h2 tabindex="-1">${score} of ${steps.length} right on the first try</h2>
        ${best == null ? "" : `<p class="muted">Personal best · ${best}/${steps.length}</p>`}
        <ol>${steps.map(s => `<li>${esc(s.result)}</li>`).join("")}</ol>
        <div class="drill-actions"><button>Play again</button>
        <a href="#/tasks/drill/${next.id}">Next · ${esc(next.title)} →</a></div>
        <div id="drill-repo"></div></div>`;
      stage.querySelector("button").onclick = () => { turn = score = 0; show(); };
      const slot = stage.querySelector("#drill-repo");
      if (!solo && state.me?.env_tasks) {
        const task = state.me.practiceRepos?.find(t => t.gym + "/" + t.slug === drill.repo);
        slot.innerHTML = task ? `<a href="#/task/${drill.repo}">Try the repository with your agent · ${esc(task.title)} →</a>`
          : '<a href="#/tasks">Explore practice tasks →</a>';
      }
    } else {
      const phases = solo ? ["Predict", "Debug", "Apply"] : ["Investigate", "Review the patch", "Verify the fix"];
      stage.innerHTML = `<div class="turn-head"><h2 tabindex="-1">${phases[turn]}</h2>
        <span>Decision ${turn + 1} of ${steps.length}</span></div>
        <div class="turn-progress">${steps.map((_, i) => `<i class="${i <= turn ? "filled" : ""}"></i>`).join("")}</div>
        <div class="drill-grid">
          <div class="drill-code"><div>${studioIcon("code")}${esc(step.file)}</div><pre>${step.evidence.split("\n").map(line =>
            `<span class="${line.startsWith("+") ? "add" : line.startsWith("-") ? "del" : ""}">${esc(line)}</span>`).join("\n")}</pre></div>
          <div class="panel"><div class="pair-label">${solo ? studioIcon("target")+" "+esc(drill.topic) : studioIcon("bot")+" Simulated agent"}</div>
            <p>${esc(step.question || step.agent)}</p><h3>Your call</h3>
            ${step.choices.map((choice, i) => `<button class="drill-choice" data-choice="${i}"><b>${"AB"[i]}</b>${esc(choice)}</button>`).join("")}
            <div id="drill-feedback" role="status"></div>
            <button class="primary" hidden>${turn === steps.length - 1 ? "See results" : "Continue"} →</button>
          </div>
        </div>`;
      let missed = false;
      const choices = stage.querySelectorAll("[data-choice]");
      const advance = stage.querySelector("button.primary");
      const feedback = stage.querySelector("#drill-feedback");
      choices.forEach((button, i) => button.onclick = () => {
        const correct = i === step.answer;
        button.classList.add(correct ? "correct" : "miss");
        button.disabled = true;
        feedback.textContent = correct ? step.result : step.miss + " Try the other approach.";
        if (solo && !missed) {
          mistakeBook.practice({id:"round/"+id+"/"+turn, route:"#/tasks/drill/"+id, kind:"Practice",
            title:drill.title, topic:drill.skill, prompt:step.evidence+"\n"+step.question, attempt:step.choices[i],
            note:step.miss, checkedOnly:true}, correct, feedback);
        }
        if (!correct) {
          missed = true;
          choices[step.answer].focus();
          return;
        }
        if (!missed) score++;
        choices.forEach(el => el.disabled = true);
        advance.hidden = false;
        advance.focus();
      });
      advance.onclick = () => { turn++; show(); };
    }
    stage.querySelector("h2").focus({preventScroll: true});
    window.scrollTo(0, 0);
  }
  show();
}
