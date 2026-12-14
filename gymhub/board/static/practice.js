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

function practiceItems(gyms, rows) {
  const repositories = rows.map(task => ({
    ...task, summary: practicePitch(task.gym, task.slug) || task.summary, workspace: true, topic: practiceTopic(task), format: task.team || task.gym === "teams" ? "Team workspace" : "Repository",
    href: "#/task/" + encodeURIComponent(task.gym) + "/" + encodeURIComponent(task.slug),
  }));
  const drills = agentDrills.map(drill => ({
    ...drill, format: "Agent simulation", href: "#/tasks/drill/" + drill.id, best: drillBest(drill),
  }));
  const picks = [
    ["slo", "shed_load", "Reliability", "Traffic holds at 700 requests a second as capacity drops to 200. Decide when to reject work so the queue can recover."],
    ["llm-fundamentals", "paged_kv_allocator", "LLM serving"],
    ["ml-system-design", "point_in_time_join", "ML & data"],
    ["gpu-interview", "flash_attention_tiles", "GPU systems"],
    ["gpu-interview", "ring_allreduce", "Distributed systems"],
    ["ml-coding", "loss_overflow", "ML & data"],
    ["slo", "batch_scheduler", "LLM serving", "Choose which requests to batch at each step. Keep the GPU busy without making users wait too long."],
    ["algo", "gpu_busy_time", "GPU systems"],
    ["slo", "latency_report", "Reliability", "Measure the slowest requests and count how many replies arrived before the deadline."],
  ];
  const exercises = picks.flatMap(([id, slug, topic, summary]) => {
    const gym = gyms.find(item => item.id === id);
    const problem = gym?.problem_list?.find(item => item.slug === slug);
    if (!problem) return [];
    return [{...problem, summary: problem.summary || summary, topic, format: "Exercise", gym_title: gym.title, solved: isSolved(gym, slug),
      href: "#/gym/" + id + "/" + slug}];
  });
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
  for (let i = 0; i < Math.max(missions.length, benchmarks.length, drills.length, rounds.length, teams.length, single.length, exercises.length); i++) {
    for (const item of [missions[i], benchmarks[i], drills[i], rounds[i], teams[i], exercises[i], single[i]]) if (item) items.push(item);
  }
  return items;
}

function practiceFeature(hasRepos) {
  return `<section class="studio-feature studio-banner lab-feature">
    <div>
      <div class="lab-meta">${studioIcon("bot")} Interactive lab · JavaScript · 12 min</div>
      <h2>Pin the AR overlay to the road</h2>
      <p>The car changes lanes, but its marker stays behind. Test two agent patches and write a fix that keeps the marker within one pixel.</p>
      <div class="studio-actions">
        <a class="button" href="#/tasks/lab/windshield">Open the AR lab ${studioIcon("arrow")}</a>
        ${hasRepos ? '<button id="pair-repos">Explore agent workspaces</button>' : ""}
      </div>
    </div>
    <canvas width="900" height="450" aria-label="A dashboard camera tracks a car changing lanes at sunset"></canvas>
  </section>`;
}

function practiceLibrary(items) {
  const topics = Object.keys(practiceTopics).filter(topic => items.some(item => item.topic === topic));
  const formats = ["Team simulation", "Collaboration benchmark", "Agent benchmark", "Interactive lab", "Skill round", "Agent simulation", "Team workspace", "Repository", "Exercise"].filter(format => items.some(item => item.format === format));
  return `<section id="task-library" aria-label="Task library">
    <div class="catalog-search">
      <label>${studioIcon("search")}<input type="search" id="task-search" placeholder="Search tasks" aria-label="Search tasks"></label>
      <label>${studioIcon("filter")}
        <select aria-label="Task format" id="task-format"><option value="">All formats</option>
          ${items.some(item => item.workspace) ? '<option value="workspaces">All workspaces</option>' : ""}
          ${formats.map(format => `<option>${format}</option>`).join("")}</select>
        ${studioIcon("chevron")}</label>
    </div>
    <div class="task-topics" role="group" aria-label="Category">${["All", ...topics].map(topic =>
      `<button data-topic="${topic}" aria-pressed="${topic === "All"}">${topic}</button>`).join("")}</div>
    <div class="studio-head catalog-count"><h2>Task library</h2><span id="task-count" role="status"></span>
      <button id="reset-tasks" hidden>Clear filters</button></div>
    <div id="task-results"></div>
    <button id="show-tasks" hidden></button>
  </section>`;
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
    <p>${esc(summary || item.gym_title || item.gym)}</p>
    <div class="task-meta"><span>${item.format === "Agent simulation" ? studioIcon("bot") : ""}${item.format}</span>
      ${item.difficulty ? `<span class="task-level">${level ? `<i class="bars bars-${level}" aria-hidden="true"><i></i><i></i><i></i></i>` : ""}${esc(item.difficulty)}</span>` : ""}
      ${item.minutes ? `<span>${studioIcon("clock")}${Number(item.minutes)} min</span>` : ""}</div>
  </a>`;
}

function wirePracticeLibrary(items) {
  const root = document.getElementById("task-library");
  const search = root.querySelector("#task-search");
  const format = root.querySelector("#task-format");
  const results = root.querySelector("#task-results");
  const more = root.querySelector("#show-tasks");
  const resetFilters = root.querySelector("#reset-tasks");
  const filters = state.taskFilters || (state.taskFilters = {topic: "All", search: "", format: "", limit: 9});
  const topics = root.querySelector(".task-topics");
  const chips = [...topics.querySelectorAll("[data-topic]")];
  search.value = filters.search;
  format.value = filters.format;
  if (format.selectedIndex < 0) format.value = "";
  if (!chips.some(chip => chip.dataset.topic === filters.topic)) filters.topic = "All";
  function display(reset = true) {
    if (reset) filters.limit = 9;
    filters.search = search.value;
    filters.format = format.value;
    chips.forEach(chip => chip.setAttribute("aria-pressed", String(chip.dataset.topic === filters.topic)));
    if (topics.scrollWidth > topics.clientWidth) {
      const active = topics.querySelector('[aria-pressed="true"]');
      const left = active.getBoundingClientRect().left - topics.getBoundingClientRect().left;
      const space = topics.clientWidth - active.offsetWidth;
      if (left < 0 || left > space) topics.scrollLeft += left - space / 2;
    }
    const words = search.value.trim().toLowerCase().split(/\s+/);
    const matches = items.filter(item => {
      if (filters.topic !== "All" && item.topic !== filters.topic) return false;
      if (format.value === "workspaces" ? !item.workspace : format.value && item.format !== format.value) return false;
      const haystack = [item.title, item.topic, item.format, item.difficulty, item.summary, item.track, item.gym_title, item.slug].join(" ").toLowerCase();
      return words.every(word => haystack.includes(word));
    });
    root.querySelector("#task-count").textContent = `${matches.length} task${matches.length === 1 ? "" : "s"}`;
    resetFilters.hidden = !(filters.topic !== "All" || filters.search.trim() || filters.format);
    results.innerHTML = matches.length ? matches.slice(0, filters.limit).map(practiceCard).join("")
      : '<div class="task-empty panel">No matching tasks. Try another keyword or clear the filters.</div>';
    more.hidden = matches.length <= filters.limit;
    more.textContent = more.hidden ? "" : "Show more tasks (" + (matches.length - filters.limit) + ")";
  }
  resetFilters.onclick = () => {
    format.value = search.value = "";
    filters.topic = "All";
    display();
    search.focus();
  };
  chips.forEach(chip => chip.onclick = () => { filters.topic = chip.dataset.topic; display(); });
  search.oninput = format.onchange = () => display();
  more.onclick = () => {
    const firstNew = filters.limit;
    filters.limit += 9;
    display(false);
    results.children[firstNew]?.focus({preventScroll: true});
  };
  const jump = document.getElementById("pair-repos");
  if (jump) jump.onclick = () => {
    filters.topic = "All";
    search.value = "";
    format.value = "workspaces";
    display();
    format.focus({preventScroll: true});
    root.scrollIntoView();
  };
  display(false);
}

// Short introductions for the bundled repository tasks. Keep the published
// titles, versions and full instructions, including for unfamiliar catalogs.
const practicePitches = {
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
