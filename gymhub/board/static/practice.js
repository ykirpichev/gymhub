"use strict";

// Topics describe the work. Format describes how to play it. Only use links
// to exercises and repository versions actually published to this account.
const practiceTopics = {
  "Paper reading": ["book", "purple"],
  "Agent reasoning": ["bot", "blue"],
  "Team leadership": ["network", "purple"],
  "Computer vision": ["target", "blue"],
  "Reinforcement learning": ["nodes", "green"],
  "Reliability": ["pulse", "orange"],
  "LLM serving": ["nodes", "purple"],
  "ML & data": ["layers", "blue"],
  "Algorithms": ["code", "green"],
  "GPU systems": ["chip", "green"],
  "Distributed systems": ["network", "blue"],
  "Code review": ["code", "purple"],
  "Tooling": ["terminal", "orange"],
};

function practiceTopic(task) {
  const topics = {
    Reliability: ["retry_storm", "gateway_retry_storm", "single_flight_cache", "fix_rate_limiter", "fleet_latency_p99", "inference_slo"],
    "LLM serving": ["batch_scheduler", "prefix_cache_serving", "kv_cache_planner", "sse_stream_parser"],
    "ML & data": ["honest_eval", "resume_training"],
    "GPU systems": ["elastic_resume", "gpu_cluster_failover"],
    "Distributed systems": ["replicated_log", "checkout_ledger"],
    "Code review": ["review_batching_pr", "bisect_regression"],
  };
  return Object.keys(topics).find(topic => topics[topic].includes(task.slug)) || "Tooling";
}

function practiceItems(rows = []) {
  const repositories = rows.map(task => ({
    ...task, summary: practicePitch(task.gym, task.slug) || task.summary, workspace: true, topic: practiceTopic(task), format: task.team || task.gym === "teams" ? "Team workspace" : "Repository",
    href: "#/task/" + encodeURIComponent(task.gym) + "/" + encodeURIComponent(task.slug),
  }));
  const drills = agentDrills.map(drill => ({
    ...drill, format: "Agent simulation", href: "#/tasks/drill/" + drill.id, best: drillBest(drill),
  }));
  const items = visualLabs.items();
  const rounds = skillRounds.map(round => ({...round, format:"Skill round", href:"#/tasks/drill/"+round.id, best:drillBest(round)}));
  items.unshift({title:"NumPy lab", topic:"ML & data", format:"Interactive lab", href:"#/plans/numpy",
    summary:"Visualize broadcasting, fix a silent bug, race a Python loop or build a neural classifier."});
  items.unshift({title:"Last 100 Seats", topic:"Team leadership", format:"Collaboration benchmark",
    href:"#/tasks/boxoffice", summary:"Run two ticket drops in 15 decisions. Challenge three agents’ advice, test the checkout and compete in the weekly cup."});
  const benchmarks = Object.entries(agentTasks.tasks).map(([id, task]) => ({
    ...task, topic: task.paper ? "Paper reading" : "Agent reasoning", format: "Agent benchmark",
    solved: typeof agentBench !== "undefined" && agentBench.progress(id) >= 2,
    href: "#/tasks/benchmarks/" + id,
  }));
  const missions = typeof engineeringGym === "undefined" ? [] : engineeringGym.items();
  const teams = repositories.filter(item => item.format === "Team workspace");
  const single = repositories.filter(item => item.format === "Repository");
  // Give each format a place in the first rows, even on a large board.
  for (let i = 0; i < Math.max(missions.length, benchmarks.length, drills.length, rounds.length, teams.length, single.length); i++) {
    for (const item of [missions[i], benchmarks[i], drills[i], rounds[i], teams[i], single[i]]) if (item) items.push(item);
  }
  return items;
}

// Guests have their own browser-only library and no signed-in catalog.
function activityCrumb() {
  return state.guest ? ["Simulations", "#/tasks"] : ["Learn", "#/gyms"];
}

function activityBack() {
  const [label, href] = activityCrumb();
  return `<a href="${href}">← ${label}</a>`;
}

// Link directly to short exercises from their corresponding course outlines.
function relatedActivities(gymId) {
  const links = {
    "flash-attention": [["Debug an attention kernel", "#/tasks/benchmarks/flash"]],
    "flash-kernels": [["Debug an attention kernel", "#/tasks/benchmarks/flash"]],
    "pytorch-numpy": [["Trace gradients across batches", "#/tasks/drill/torch-grad"], ["Open the NumPy lab", "#/plans/numpy"]],
    "ml-fundamentals": [["Spot a data leak", "#/tasks/drill/leak"]],
    "ml-coding": [["Set an alert threshold", "#/tasks/drill/ml-threshold"]],
    "gpu-interview": [["Trace a CUDA warp", "#/tasks/drill/gpu-layout"], ["Rescue a training run", "#/tasks/drill/gpu"]],
    "llm-fundamentals": [["Debug a cache mix-up", "#/tasks/drill/cache"], ["Check attention scaling", "#/tasks/benchmarks/scale"]],
    algo: [["Search a sorted log", "#/tasks/drill/algo-bound"]],
    slo: [["Stop the retry storm", "/static/try.html"], ["Stop a double charge", "#/tasks/drill/double-charge"]],
  }[gymId];
  if (!Array.isArray(links)) return "";
  return `<nav class="practice-links course-practice" aria-label="Related practice"><b>Related practice</b>
    ${links.map(([title, href]) => `<a href="${href}">${title} →</a>`).join("")}</nav>`;
}

function practiceCard(item) {
  const [icon, tone] = practiceTopics[item.topic];
  const progress = item.best != null ? `Best ${item.best}/${item.steps.length}` : item.solved ? "Solved" : "";
  const level = ["easy", "medium", "hard"].indexOf(item.difficulty) + 1;
  const summary = (item.summary || "").replace(/^Team task(?: for people and agents)?\. /, "");
  return `<a class="task-card" href="${item.href}" aria-label="${esc(item.title)}"
    aria-description="${esc([item.topic, item.format, item.difficulty, progress, summary].filter(Boolean).join(" · "))}">
    <div class="task-type"><span class="studio-mark ${tone}">${studioIcon(icon)}</span>${item.topic}
      <span class="spacer"></span>${progress ? `<strong>✓ ${progress}</strong>` : ""}${studioIcon("arrow")}</div>
    <h3>${esc(item.title)}</h3>
    <p>${item.paper ? `<b>${esc(item.paper)}</b> · ` : ""}${esc(summary || item.gym_title || item.gym)}</p>
    <div class="task-meta"><span>${item.format === "Agent simulation" ? studioIcon("bot") : ""}${item.format}</span>
      ${item.difficulty ? `<span class="task-level">${level ? `<i class="bars bars-${level}" aria-hidden="true"><i></i><i></i><i></i></i>` : ""}${esc(item.difficulty)}</span>` : ""}
      ${item.minutes ? `<span>${studioIcon("clock")}${Number(item.minutes)} min</span>` : ""}</div>
  </a>`;
}

// Short introductions for the bundled repository tasks. Keep the published
// titles, versions and full instructions, including for unfamiliar catalogs.
const practicePitches = {
  "terminal-bench/tb_sqlite_db_truncate": "A database file ends midstream. Find out which records survived and recover what you can from the remaining bytes.",
  "terminal-bench/tb_polyglot_c_py": "Two people need the same Fibonacci program. One runs Python and the other compiles C. Can you send them the same file?",
  "terminal-bench/tb_distribution_search": "Two measures of model confidence tell different stories. Find a single probability distribution that hits both targets.",
  "terminal-bench/tb_cancel_async_tasks": "Someone interrupts a batch of jobs halfway through. Limit how many can run together and make sure each one gets to clean up.",
  "terminal-bench/tb_constraints_scheduling": "Three calendars show an open hour. Check the meeting buffers and individual constraints before you call it a match.",
  "terminal-bench/tb_extract_elf": "You have a compiled file and a blank memory map. Reconstruct the values you can verify and check each address against the file.",
  "terminal-bench/tb_multi_source_data_merger": "Three exports tell different stories about the same users. Reconcile the records and explain which source won each disagreement.",
  "teams/checkout_ledger": "An order is paid twice and the books are off by cents. Split the checkout fixes and reconcile every payment.",
  "teams/elastic_resume": "A training job loses machines mid-save. Recover the last good checkpoint and reproduce the exact final weights.",
  "teams/gateway_retry_storm": "One flaky server caused a 40-minute outage. Replay the incident and keep retries from flooding healthy servers.",
  "teams/gpu_cluster_failover": "Two schedulers think they’re in charge. Keep stale commands from killing running jobs and get every team back on GPUs.",
  "teams/inference_slo": "Long prompts keep waiting while the dashboard looks fine. Find four bottlenecks and bring the slowest requests under control.",
  "teams/prefix_cache_serving": "A faster text engine now changes answers and drops words. Fix the cache and streaming pipeline until every token matches.",
  "teams/replicated_log": "A five-node store loses confirmed writes when the leader crashes. Repair recovery, voting and retries so each write sticks once.",
  "terminal/batch_scheduler": "Short chats keep cutting the line. Get long prompts moving again without overflowing GPU memory.",
  "terminal/bisect_regression": "One of 20 commits made a data job 25× slower. Use Git to track it down and restore linear performance.",
  "terminal/fix_rate_limiter": "One extra request slips through the rate limit. Reproduce it at the edge of the time window and fix the count.",
  "terminal/fleet_latency_p99": "The dashboard averages away painful delays. Combine the servers’ histograms to find the real fleet-wide p99.",
  "terminal/honest_eval": "The leaderboard ignores failures and picks the best retry. Rebuild the score from the written rules and catch leaked questions.",
  "terminal/kv_cache_planner": "How many chats will fit on one GPU? Fix the memory estimate before the next batch runs out of space.",
  "terminal/log_report": "A server log is full of junk lines. Write a shell report that counts requests, flags errors and names the three busiest clients.",
  "terminal/resume_training": "A restarted model drifts off course. Restore the missing training state and match the uninterrupted run bit for bit.",
  "terminal/retry_storm": "The gateway restarts and clients keep billing orders twice. Make retries respect deadlines, server hints and payment identity.",
  "terminal/review_batching_pr": "All tests pass on a new batching patch. Find the three ways it breaks the contract and fix them before merge.",
  "terminal/single_flight_cache": "32 threads load the same adapter and exhaust memory. Share one load per adapter while unrelated loads run together.",
  "terminal/sse_stream_parser": "A chatbot drops emoji and mangles code indentation. Restore every character, wherever the network splits the stream.",
};
function practicePitch(gym, slug) { return practicePitches[gym + "/" + slug]; }
