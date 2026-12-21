"use strict";

// The board supplies only published hints. Keep the reveal count through task polling.
function practiceHints(hints) {
  const box = document.getElementById("practice-hints");
  if (!box) return;
  const output = box.querySelector(".markdown");
  const button = box.querySelector("button");
  function show() {
    const i = Number(box.dataset.count);
    const hint = hints[i];
    output.insertAdjacentHTML("beforeend", `<h4>Hint ${i + 1}</h4>` + md(typeof hint === "string" ? hint : hint.text));
    box.dataset.count = i + 1;
    button.disabled = i + 1 === hints.length;
    button.textContent = button.disabled ? "All hints shown" : `Show hint ${i + 2} of ${hints.length}`;
  }
  const seen = Number(box.dataset.count);
  box.dataset.count = 0;
  for (let i = 0; i < Math.min(seen, hints.length); i++) show();
  button.onclick = show;
}

// Diagnostic experiments based on the public contracts. A binary grade cannot identify a root cause.
const practiceDiagnostics = {
  retry_storm: "Replay a 503 on a POST with and without an idempotency key. Count sends and budget debits. An extra send can repeat a write.",
  fleet_latency_p99: "Combine one busy, fast host with a very quiet, slow host. Compare the fleet percentile with a small sorted list of all requests.",
  batch_scheduler: "Trace a request at a block boundary and one token beyond it. Count free blocks before admission, during decoding and after completion.",
  review_batching_pr: "Give three requests distinct IDs and different lengths. Check which response goes back to each caller after sorting.",
  kv_cache_planner: "Work through a tiny grouped-query model by hand. Check the head count used for the cache and the bytes reserved at a block boundary.",
  bisect_regression: "Benchmark twice with twice as many distinct records. Compare the growth in time and check whether the output preserves the first occurrence.",
  fix_rate_limiter: "Fill one window, then try a request just before expiry and exactly at expiry. Trace which timestamps still count.",
  honest_eval: "Use a tiny dataset with a repeated example and a training overlap. Write down which examples should count before checking the reported score.",
  log_report: "Use a tiny log with tied counts and a malformed line. Compare the exact output, including order and spacing, with the public format.",
  resume_training: "Interrupt a seeded run mid-epoch. Compare the first batch and loss after resuming with an uninterrupted run to locate the first divergence.",
  single_flight_cache: "Start two simultaneous misses for the same key. Count loader calls, then repeat with a failing loader and check that both callers finish.",
  sse_stream_parser: "Split an emoji between two byte chunks. Compare the decoded events with the same input delivered in one chunk, including whitespace.",
};

function practiceAdvice(task, session) {
  if (!session || session.task_version_id !== task.id || session.competition_id ||
      session.result?.status !== "failed" || !Number.isFinite(session.result.reward) || session.result.message) return "";
  if (task.team?.parts?.length && session.result.components) return ""; // envCheckSummary names the failing contract.
  const test = task.gym_id === "terminal" && Object.hasOwn(practiceDiagnostics, task.task_id) && practiceDiagnostics[task.task_id];
  return `<div class="check-summary"><strong>What to try next</strong>
    <p>The result doesn’t identify a specific failing input. ${esc(test || "Start from a public example. Change one input at a time until the output differs from the contract.")}</p>
    Save the smallest mismatch as a test and rerun it after your fix.</div>`;
}

function practiceAttempts(task, sessions) {
  return sessions.filter(s => s.session_id && s.state === "completed" && s.mode === "practice" && !s.competition_id &&
    s.task_version_id === task.id && ["passed", "failed"].includes(s.result?.status) &&
    ["trusted_worker", "self_reported"].includes(s.result.tier) && Number.isFinite(s.result.reward) &&
    s.result.reward >= 0 && s.result.reward <= 1 && !s.result.message);
}

function practiceRoster(s) {
  const r = s.entrant || {};
  const model = r.agents_detail?.map(a => a.model).filter(Boolean).join(", ");
  if (!r.view) return "Unlabeled";
  const name = r.agents ? (r.humans ? "With AI" : "AI only") : r.humans === 1 ? "You" : "Human team";
  return model ? name + " · " + model : name;
}

function practiceTable(a, b) {
  const cost = r => r.usage?.hosted_pending ? "Pending" : Number.isFinite(r.usage?.cost_usd) ? "$" + r.usage.cost_usd.toFixed(6) : "Unknown";
  const row = (label, value) => `<tr><th scope="row">${esc(label)}</th>${[a,b].map(s => `<td>${esc(value(s.result) ?? "Unreported")}</td>`).join("")}</tr>`;
  const keys = new Set([a,b].flatMap(s => Object.keys(s.result.components || {})));
  keys.delete("reward");
  return `<table class="table practice-table"><thead><tr><th>Metric</th><th>A · ${esc(practiceRoster(a))}</th><th>B · ${esc(practiceRoster(b))}</th></tr></thead>
    <tbody>${row("Correctness", r => r.status === "passed" ? "Passed" : "Failed")}
      ${row("Reward", r => r.reward)}
      ${Array.from(keys, key => row(key.replaceAll("_", " "), r => Object.hasOwn(r.components || {}, key) ? r.components[key] : null)).join("")}
      ${row("Elapsed", envElapsed)}${row("Est. cost", cost)}
      ${row("Grading time", r => Number.isFinite(r.verify_ms) ? r.verify_ms + " ms" : null)}
    </tbody></table>
    <p class="muted small">${a.result.tier === "trusted_worker" ? "Worker verified" : "Self-reported"} · Same task version. Elapsed time includes idle time. Grading time measures the verifier. Costs can include declared spend. Rosters show who could participate, not who wrote the code.</p>`;
}

async function practiceCode(button, output, a, b) {
  button.disabled = true;
  output.textContent = "Loading saved solutions…";
  try {
    const {files} = await api(`/api/env/sessions/${encodeURIComponent(a.session_id)}/compare/${encodeURIComponent(b.session_id)}`);
    if (!output.isConnected) return;
    output.innerHTML = files.map(file => {
      const lines = (file.diff || "").split("\n").map(line => {
        const color = line.startsWith("+") ? "add" : line.startsWith("-") ? "del" : "";
        return `<span class="${color}">${esc(line)}</span>`;
      }).join("\n");
      return `<p><code>${esc(file.path)}</code> · ${esc(file.note || file.status)}</p>
        ${file.diff ? `<pre tabindex="0" class="env-diff-text">${lines}</pre>` : ""}`;
    }).join("") || "No supported solution files in either submission.";
    button.textContent = "Hide code";
    button.onclick = () => {
      output.replaceChildren();
      button.textContent = "Compare code";
      button.onclick = () => practiceCode(button, output, a, b);
    };
  } catch {
    output.textContent = "Saved code is unavailable. You can still compare the recorded results.";
  } finally {
    button.disabled = false;
  }
}

function practiceCompare(attempts) {
  const box = document.getElementById("practice-compare");
  if (!box) return;
  const peers = a => attempts.filter(b => a !== b && a.result.tier === b.result.tier);
  const human = s => s.entrant?.view === "human";
  const agent = s => s.entrant?.agents && !s.entrant.humans;
  const assisted = s => s.entrant?.agents;
  let a = attempts.find(s => human(s) && peers(s).some(agent)) ||
          attempts.find(s => human(s) && peers(s).some(assisted)) || attempts.find(s => peers(s).length);
  const prompt = "<p>Play this task again in Practice with a different roster to compare your work with an AI attempt. Both runs need the same grading tier.</p>";
  if (!a) {
    box.innerHTML = prompt;
    return;
  }
  let b = peers(a).find(agent) || peers(a).find(assisted) || peers(a)[0];
  const options = (rows, selected) => rows.map(s => {
    const i = attempts.indexOf(s);
    return `<option value="${i}" ${selected === s ? "selected" : ""}>${esc(practiceRoster(s))} · ${esc(ago(s.created_at))} · #${attempts.length - i}</option>`;
  }).join("");
  box.innerHTML = `<h3>Compare attempts</h3><p class="small muted">Choose from recent scored practice runs. The newest has the highest number.</p><div class="practice-selectors">
    <label>Attempt A<select>${options(attempts.filter(s => peers(s).length), a)}</select></label>
    <label>Attempt B<select></select></label></div><div class="comparison-body"></div>`;
  const [first, second] = box.querySelectorAll("select");
  const body = box.querySelector(".comparison-body");
  function render() {
    second.innerHTML = options(peers(a), b);
    body.innerHTML = practiceTable(a, b) + (a.reviewable && b.reviewable
      ? `<button>Compare code</button> <span class="small muted">Private · solution files only</span><div aria-live="polite"></div>`
      : "<p>Code comparison requires two personal submissions with no other human participants.</p>") +
      (!assisted(a) && !assisted(b) ? prompt : "");
    const button = body.querySelector("button");
    if (button) button.onclick = () => practiceCode(button, body.querySelector("[aria-live]"), a, b);
  }
  first.onchange = () => {
    const previous = a;
    a = attempts[first.value];
    if (!peers(a).includes(b)) b = peers(a).includes(previous) ? previous : peers(a)[0];
    render();
  };
  second.onchange = () => { b = attempts[second.value]; render(); };
  render();
}

// Build the private profile from the same visible catalog and completion records as Practice.
async function renderSkills() {
  setCrumbs([["Learn", "#/gyms"], ["My skills", null]]);
  const here = location.hash;
  const [home, tasks] = state.guest ? [publicLibrary.data, []] : await Promise.all([api("/api/home?view=skills"), practiceTasks()]);
  if (location.hash !== here) return;
  const paths = practicePaths(home.gyms, tasks);
  state.practicePaths = paths;
  const courses = home.gyms.map(gym => ({
    title: gym.title,
    steps: practiceProblems(gym).map(p => ({
      title: p.title, solved: isSolved(gym, p.slug), href: `#/gym/${encodeURIComponent(gym.id)}/${encodeURIComponent(p.slug)}`,
    })),
  })).filter(course => course.steps.length);
  const repositories = ["terminal", "teams"].map(gym => ({
    title: gym === "teams" ? "Team tasks" : "Repository tasks",
    steps: tasks.filter(t => t.gym === gym).map(t => ({
      title: t.title, solved: t.passed === true, href: `#/task/${gym}/${encodeURIComponent(t.slug)}`,
    })),
  })).filter(course => course.steps.length);
  const groups = [...courses, ...repositories];
  const solved = steps => steps.filter(step => step.solved);
  const total = solved(groups.flatMap(g => g.steps)).length;
  const awards = total ? [{title: "Engineering practice", count: total}] : [];
  const skill = path => {
    const checks = path.steps.filter(s => s.kind !== "Lesson");
    const done = solved(checks);
    const next = path.steps.find(s => !s.solved);
    if (done.length) awards.push({title: path.skill, count: done.length});
    return `<article class="panel">
      <h3>${esc(path.skill)}</h3><p class="muted">${esc(path.goal)}</p>
      ${practiceMeter({...path, steps: checks})}
      ${done.map(step => `<p>✓ ${esc(step.title)}</p>`).join("")}
      ${next ? `<a href="${next.href}">Next · ${esc(next.title)} →</a>` : "<b>Path complete</b>"}
    </article>`;
  };
  const group = course => {
    const next = course.steps.find(s => !s.solved);
    return `<article><h3>${esc(course.title)}</h3>${practiceMeter(course)}
      ${next ? `<a href="${next.href}">Next · ${esc(next.title)} →</a>` : "All passed"}</article>`;
  };
  view.innerHTML = `<section class="panel">
    <h2>My engineering skills</h2>
    <p><strong>${total} ${total === 1 ? "pass" : "passes"}</strong> across courses and practice tasks</p>
    <p class="muted">Each exercise counts once. Reading and warm-ups are excluded. Repository and team passes require a verified result on the current version with you on the human roster.</p>
    </section>
    ${paths.length ? `<section class="skill-grid" aria-label="Guided skills">${paths.map(skill).join("")}</section>` : ""}
    <section class="panel"><h3>Achievement card</h3>
      ${total ? `<div class="achievement"><div>
        <label>Choose an achievement<select id="skill-award">${awards.map((a,i) => `<option value="${i}">${esc(a.title)}</option>`).join("")}</select></label>
        <p class="muted">The image contains only the skill and pass count. Download it here and share it wherever you choose.</p>
        <button class="primary" id="skill-download">Download PNG</button>
      </div><canvas width="1200" height="630" role="img"></canvas></div>`
        : 'Pass a practice task or a course exercise to unlock your first card. <a href="#/gyms">Open Learn →</a>'}
    </section>
    ${groups.length ? `<section class="panel"><h2>All practice</h2><div class="skill-grid">${groups.map(group).join("")}</div></section>` : ""}`;
  if (!total) return;
  const select = document.getElementById("skill-award");
  const canvas = view.querySelector(".achievement canvas");
  select.onchange = () => drawAchievement(canvas, awards[select.value]);
  select.onchange();
  document.getElementById("skill-download").onclick = () => {
    const link = document.createElement("a");
    link.download = "gymhub-achievement.png";
    link.href = canvas.toDataURL("image/png");
    link.click();
  };
}

// Only static skill names and aggregate counts leave the page in the PNG.
function drawAchievement(canvas, {title, count}) {
  const ctx = canvas.getContext("2d");
  const result = count + (count === 1 ? " exercise passed" : " exercises passed");
  canvas.setAttribute("aria-label", title + " · " + result);
  ctx.fillStyle = "#0c2023";
  ctx.fillRect(0, 0, 1200, 630);
  for (let i = 0; i < 7; i++) {
    ctx.fillStyle = i < 6 ? "#19504b" : "#77f7b0";
    ctx.fillRect(794 + i * 54, 510 - i * 66, 36, 120 + i * 66);
  }
  function label(text, y, font, color) {
    ctx.font = font;
    ctx.fillStyle = color;
    ctx.fillText(text, 76, y, 870);
  }
  label("GymHub", 110, "bold 54px sans-serif", "#77f7b0");
  label("P R A C T I C E    /    A C H I E V E M E N T", 201, "bold 22px sans-serif", "#bed6d1");
  label(title, 329, "bold 78px sans-serif", "#ffffff");
  label(result, 427, "bold 54px sans-serif", "#77f7b0");
  label("Personal practice record", 557, "32px sans-serif", "#bed6d1");
}
