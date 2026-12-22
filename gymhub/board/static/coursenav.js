"use strict";
// Course navigation on an exercise page: Prev / Next along the gym's path and a Contents drawer
// that lists every track and exercise, so a course reads like a tutorial or a reference.
// Uses helpers from app.js (api, esc, view, state, exerciseState) and KIND_LABEL from question.js.
// The IDE view has its own exercise tree and does not use this.

const OUTLINE_SECONDS = 10; // how long a gym's outline (with its marks) is reused between exercise pages

// Shared tracks keep their own grading, drafts and progress. The last path
// segment tells the reader which outline to use for Contents and Prev/Next.
const distributedLab = "distributed-gpu";
const distributedParents = ["gpu-interview", "pytorch-numpy"];

function outlineHref(gymId, item) {
  return item.sharedLab ? courseHref(distributedLab, item.slug) + "/in/" + encodeURIComponent(gymId)
    : courseHref(gymId, item.slug);
}

async function loadCoursePath(gymId) {
  const data = await flashCourse.load(gymId);
  if (!data.path?.after?.some(g => g.id === distributedLab)) return data;
  const anchor = {"gpu-interview":"ring_allreduce", "pytorch-numpy":"ring_allreduce_sim",
    "llm-fundamentals":"distributed_lesson", cuda:"ring_allreduce"}[gymId];
  const after = data.problems.find(p => p.slug === anchor)?.track;
  if (!after) return data;
  if (gymId === "cuda") return {...data, labLinks:{track:after, links:[["Practice distributed GPU programming", ""]]}};

  // The primary course still works if the optional lab has just been removed.
  const lab = state.guest ? await publicLibrary.course(distributedLab) : await api("/api/gyms/" + distributedLab).catch(() => null);
  if (!lab) return data;
  // Keep the preview's activity count and access rules consistent with the standalone course.
  if (lab.gym.preview) return {...data, labLinks:{track:after, links:[["Preview distributed GPU programming", ""]]}};
  if (gymId === "llm-fundamentals") {
    const links = [["Sharded SGD","sharded_sgd"], ["Tensor parallelism","row_parallel"],
      ["Sharded softmax","vocab_softmax"], ["Expert routing","expert_exchange"]]
      .filter(([,slug]) => lab.problems.some(p => p.slug === slug));
    return {...data, labLinks:{track:after, links}};
  }
  return withDistributedTrack(data, lab, after);
}

// Count the shared work in the Learn cards, but only once in global activity and search.
function distributedCatalog(gyms) {
  const lab = gyms.find(g => g.id === distributedLab);
  if (!lab?.problem_list || lab.preview) return gyms;
  const detail = gym => ({gym, problems:gym.problem_list, progress:gym.progress});
  return gyms.map(gym => {
    if (!distributedParents.includes(gym.id) || !lab.prerequisites?.includes(gym.id)) return gym;
    const after = gym.problem_list?.find(p => ["ring_allreduce", "ring_allreduce_sim"].includes(p.slug))?.track;
    if (!after) return gym;
    const joined = withDistributedTrack(detail(gym), detail(lab), after);
    return {...joined.gym, problem_list:joined.problems, progress:joined.progress};
  });
}

function withDistributedTrack(data, lab, after) {
  const torch = data.gym.id === "pytorch-numpy";
  const name = torch ? "Distributed PyTorch lab" : "Advanced · Distributed GPU programming";
  const summary = torch ? "Put your training loop on separate processes. Can the workers recover the same update when each sees only part of the batch?"
    : "Test your communication estimates. Follow two workers from a diagram to a Python simulation and a running PyTorch process group.";
  const own = new Set(data.problems.map(p => p.slug));
  const shared = lab.problems.filter(p => !own.has(p.slug) && (!torch || p.slug.startsWith("dist_") ||
    ["rank_basics", "process_basics", "torchrun_lab"].includes(p.slug)))
    .map(p => ({...p, sharedLab:true, sharedChapter:p.track, track:name}));
  if (!shared.length) return data;
  const tracks = [...(data.gym.tracks || [])], problems = [...data.problems];
  tracks.splice(tracks.findIndex(t => t.name === after) + 1, 0, {name, summary});
  problems.splice(problems.map(p => p.track).lastIndexOf(after) + 1, 0, ...shared);
  const merged = (base, extra) => {
    const result = {...base};
    for (const {slug} of shared) if (extra?.[slug]) result[slug] = extra[slug];
    return result;
  };
  return {...data, gym:{...data.gym, tracks}, problems,
    progress:{...data.progress, exercises:merged(data.progress?.exercises, lab.progress?.exercises)},
    mastery:merged(data.mastery, lab.mastery), tests_changed:merged(data.tests_changed, lab.tests_changed),
    labLinks:{track:name, links:[["Open standalone lab", ""]]}};
}

function labLinksHtml(info, track) {
  if (info?.track !== track) return "";
  return info.links.map(([label, slug]) =>
    `<a class="small" href="#/gym/${distributedLab}${slug ? "/" + slug : ""}">${label} →</a>`).join(" · ");
}

// A shared track has one progress bar but retains the lab's chapter boundaries.
function courseRows(items, row, story) {
  return items.map((item, i) => {
    const chapter = item.sharedChapter;
    const intro = story?.chapters.get(chapter);
    const heading = chapter && chapter !== items[i - 1]?.sharedChapter
      ? `<h4 class="lab-chapter">${esc(chapter)}</h4>${intro ? `<p class="track-summary">${esc(intro)}</p>` : ""}` : "";
    return heading + row(item);
  }).join("");
}

// The gym's exercises in course order, with each one's status. Cached briefly per gym: moving to the
// next exercise right after the last should not wait on the network.
async function courseOutline(gymId, fresh = false) {
  gymId = flashCourse.canonical(gymId);
  state.outlines = state.outlines || {};
  const cached = state.outlines[gymId];
  if (cached && !fresh && Date.now() - cached.at < OUTLINE_SECONDS * 1000) return cached;
  const data = await loadCoursePath(gymId);
  return rememberOutline(gymId, data);
}

// renderGym already has the outline: keep it, so the first exercise opened from the list is instant.
function rememberOutline(gymId, data) {
  gymId = flashCourse.canonical(gymId);
  state.outlines = state.outlines || {};
  const problems = (data.problems || []).map((problem) => ({
    slug: problem.slug, title: problem.title, difficulty: problem.difficulty, track: problem.track || "", kind: problem.kind || "code",
    sharedLab: problem.sharedLab, sharedChapter: problem.sharedChapter,
    warmup: Boolean(problem.warmup), status: exerciseState(data.progress, data.tests_changed, problem),
  }));
  const gym = data.gym || {};
  return (state.outlines[gymId] = {at: Date.now(), gym, problems, story:courseStory(gym, problems)});
}

function forgetOutline(gymId) {
  gymId = flashCourse.canonical(gymId);
  if (state.outlines) delete state.outlines[gymId];
}

function courseHref(gymId, slug) {
  gymId = flashCourse.canonical(gymId);
  return `#/gym/${encodeURIComponent(gymId)}/${encodeURIComponent(slug)}`;
}

function courseSelection(gymId, slug, gym, problems) {
  if (!gym.levels) return flashCourse.path(gymId, slug, problems);
  const { level, activity } = readGymFilters(gymId);
  const filtered = problems.filter(item =>
    (!level || item.difficulty === level) && matchesActivity(item, activity));
  return filtered.some(item => item.slug === slug) ? filtered : problems;
}

// Continue in course order, wrapping once to pick up skipped problems. A mastery
// check can use a different problem from the one that was due. Skip both.
function nextProblem(gymId, slug, {gym, problems}, origin = slug) {
  const items = courseSelection(gymId, slug, gym, problems);
  const start = items.findIndex(p => p.slug === slug) + 1;
  const next = [...items.slice(start), ...items.slice(0, start)].find(p =>
    p.slug !== slug && p.slug !== origin && !p.warmup && (p.kind || "code") === "code" && !p.status.solved);
  return next
    ? {label: "Next problem", title: next.title, href: outlineHref(gymId, next), slug: next.slug}
    : {label: "Back to gym", href: `#/gym/${encodeURIComponent(gymId)}`};
}

async function nextAfterPass(gymId, slug, origin) {
  if (!origin) {
    const parent = state.selectionScope?.labParent || gymId;
    return nextProblem(parent, slug, await courseOutline(parent, true));
  }
  const {reviews, gyms} = await api("/api/home?view=home");
  const due = reviews?.due?.find(item => item.gym !== gymId || (item.slug !== origin && item.slug !== slug));
  if (due) return {label: "Next review", title: due.title, slug: due.slug, href: exerciseCoach.path(due.gym, due.slug)};
  const gym = gyms?.find(item => item.id === gymId);
  if (!gym) return {label: "Back to Home", href: "#/"};
  const problems = gym.problem_list.map(p => ({...p, status: exerciseState(gym.progress, null, p)}));
  return nextProblem(gymId, slug, {gym, problems}, origin);
}

function isGoLab(item) {
  return item.kind === "checklist" && item.title?.startsWith("Go lab · ");
}

function courseKind(item) {
  if (isGoLab(item)) return "Go lab";
  return item.kind === "code" ? "Code" : (typeof KIND_LABEL !== "undefined" && KIND_LABEL[item.kind]) || item.kind;
}

function tocHtml(gymId, outline, slug) {
  const tracks = [...new Set(outline.problems.map((item) => item.track))];
  const row = (item) => `<a class="toc-item${item.slug === slug ? " current" : ""}${item.kind === "lesson" ? " lesson" : ""}" href="${outlineHref(gymId, item)}"
      ${item.slug === slug ? 'aria-current="page"' : ""}>
      <span class="mark ${item.status.cls}" title="${esc(item.status.title)}">${item.status.mark}</span>
      <span class="toc-title">${esc(item.title)}</span><span class="toc-kind muted small">${esc(courseKind(item))}</span></a>`;
  return tracks
    .map((track) => {
      const items = outline.problems.filter((item) => item.track === track);
      const counted = items.filter((item) => item.kind !== "lesson" && !item.warmup);
      const done = counted.filter((item) => item.status.solved).length;
      const open = items.some((item) => item.slug === slug) || tracks.length === 1;
      const intro = outline.story?.chapters.get(track);
      return `<details class="toc-track" ${open ? "open" : ""}><summary><span class="toc-track-name">${esc(track || "Exercises")}</span>
          ${counted.length ? `<span class="muted small">${done} / ${counted.length}</span>` : ""}</summary>
          ${intro ? `<p class="track-summary">${esc(intro)}</p>` : ""}${courseRows(items, row, outline.story)}</details>`;
    })
    .join("");
}

function typingIn(target) {
  if (!target) return false;
  const tag = target.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target.isContentEditable || Boolean(target.closest?.(".monaco-editor"));
}

// Called by route() once an exercise page is drawn. A standalone lesson still needs a way back to its course.
async function mountCourseNav(gymId, slug) {
  const hash = location.hash;
  let outline;
  try {
    outline = await courseOutline(gymId);
  } catch {
    return; // the page itself works without it
  }
  if (location.hash !== hash || document.body.classList.contains("ide-mode")) return;
  // Keep the cached outline complete. A link outside the selected level
  // still opens with its neighbors and the full contents.
  outline = { ...outline, problems: courseSelection(gymId, slug, outline.gym, outline.problems) };
  const items = outline.problems;
  const index = items.findIndex((item) => item.slug === slug);
  if (index < 0 || (items.length < 2 && items[index].kind !== "lesson")) return;
  const prev = items[index - 1];
  const next = items[index + 1];
  const here = items[index];
  const link = (item, dir, showTitle = false) => {
    if (!item) return "";
    const direction = dir === "prev" ? "Previous" : "Next";
    const title = `${direction}: ${esc(item.title)}`;
    return `<a class="cn-link cn-${dir}" href="${outlineHref(gymId, item)}" rel="${dir}"
        aria-label="${title}" title="${title} (${dir === "prev" ? "[" : "]"})">
      ${dir === "prev" ? studioIcon("arrow") : ""}
      <span class="cn-label">${direction}${showTitle ? `<span class="cn-title">${esc(item.title)}</span>` : ""}</span>
      ${dir === "next" ? studioIcon("arrow") : ""}</a>`;
  };
  const label = outline.gym.levels ? levelLabel(outline.gym, here.difficulty) : "";
  const locationName = [label, here.sharedChapter || here.track || outline.gym.title].filter(Boolean).join(" · ");
  const top = `<nav class="course-nav cn-top studio-feature studio-banner" aria-label="Course navigation">
      <button type="button" class="button cn-toc-button" aria-controls="course-toc" aria-expanded="false" title="Contents (t)">
        ${studioIcon("book")} Contents</button>
      <span class="cn-where"><span class="cn-track">${esc(locationName)}</span>
        <span class="studio-progress"><progress value="${index + 1}" max="${items.length}" aria-label="Course position"></progress>
        ${index + 1} of ${items.length}</span></span>
      ${link(prev, "prev")}${link(next, "next")}</nav>`;

  // A question or lesson reads in one centred column: the bars go in it, above and under the content
  // (where a reader finishes a lesson). The code workspace fills the screen, so it gets only the top bar.
  const page = view.querySelector(".question-page");
  // Contents already carries the chapter objective, even on deep links.
  if (!next && outline.story) {
    (page || view.querySelector("#tab-statement"))?.insertAdjacentHTML("beforeend", storyReflection(outline.story));
  }
  (page || view).insertAdjacentHTML("afterbegin", top);
  if (page && here.kind === "lesson") {
    page.classList.add("lesson-page");
    page.insertAdjacentHTML("beforeend", `<nav class="course-nav cn-bottom" aria-label="Continue learning">
      <a class="cn-link cn-next" href="${next ? outlineHref(gymId, next) : "#/gym/" + encodeURIComponent(gymId)}">
        ${next ? "Next: " + esc(next.title) : "Back to course"} ${studioIcon("arrow")}</a></nav>`);
  } else if (page) {
    page.insertAdjacentHTML("beforeend", `<nav class="course-nav cn-bottom" aria-label="Course navigation">
      ${link(prev, "prev", true)}${link(next, "next", true)}</nav>`);
  }
  view.insertAdjacentHTML(
    "beforeend",
    `<div class="course-toc-backdrop hidden" data-toc-close></div>
     <aside class="course-toc hidden" id="course-toc" aria-label="Contents" tabindex="-1">
       <div class="toc-head"><a class="toc-gym" href="#/gym/${encodeURIComponent(gymId)}">${esc(outline.gym.title || gymId)}</a>
         <button type="button" class="small-button ghost" data-toc-close aria-label="Close contents">✕</button></div>
       <div class="toc-body">${tocHtml(gymId, outline, slug)}</div>
     </aside>`
  );
  const toc = view.querySelector("#course-toc");
  const backdrop = view.querySelector(".course-toc-backdrop");
  const button = view.querySelector(".cn-toc-button");
  const setOpen = (open) => {
    toc.classList.toggle("hidden", !open);
    backdrop.classList.toggle("hidden", !open);
    button.setAttribute("aria-expanded", String(open));
    if (open) {
      toc.querySelector(".toc-item.current")?.scrollIntoView({ block: "center" });
      toc.focus({ preventScroll: true });
    } else button.focus({preventScroll:true});
  };
  button.addEventListener("click", () => setOpen(toc.classList.contains("hidden")));
  view.querySelectorAll("[data-toc-close]").forEach((el) => el.addEventListener("click", () => setOpen(false)));
  toc.addEventListener("click", (event) => event.target.closest(".toc-item") && setOpen(false));

  // [ and ] step through the course, t opens the contents, Esc closes them. Not while typing.
  const onKey = (event) => {
    if (!document.body.contains(toc)) return document.removeEventListener("keydown", onKey);
    if (event.key === "Escape" && !toc.classList.contains("hidden")) return setOpen(false);
    if (event.ctrlKey || event.metaKey || event.altKey || typingIn(event.target)) return;
    if (event.key === "[" && prev) location.hash = outlineHref(gymId, prev);
    else if (event.key === "]" && next) location.hash = outlineHref(gymId, next);
    else if (event.key === "t") setOpen(toc.classList.contains("hidden"));
  };
  document.addEventListener("keydown", onKey);
}

// One learning path across two execution runtimes. The package IDs stay stable for
// drafts, submissions, runner routing, review history and per-device bests.
const flashCourse = (() => {
  const id = "flash-attention", gpu = "flash-kernels";
  const title = "FlashAttention";
  const stages = [
    ["Start", "What is FlashAttention?", "attention_basics", "memory_traffic", "memory_check"],
    ["FA1", "Keep a running answer", "version_map", "normalized_row", "shard_merge", "fa1"],
    ["FA2", "Give each program its own queries", "tile_bounds", "query_tile", "triton_update", "cuda_warp_rows", "fa2"],
    ["FA3", "Overlap independent work", "overlap_dependency", "overlap_tiles", "fa3"],
    ["FA4", "Choose when to rescale", "scale_boundary", "conditional_rescale", "fa4"],
    ["GPU", "Hopper & Blackwell on Modal", "fp16_tiles", "hopper", "blackwell"],
    ["Lab", "Build the complete kernel", "kernel_lab", "forward", "backward"],
    ["Inference", "Serve sharded attention", "kv_shard_cost", "shard_trace", "prefill_chunking", "shard_merge_triton"],
  ];
  const kernels = new Set(["fa1", "fa2", "fa3", "fa4", "fp16_tiles", "hopper", "blackwell", "forward", "backward", "shard_merge_triton"]);
  const canonical = gym => gym === gpu ? id : gym;
  const runtime = (gym, slug) => canonical(gym) === id && kernels.has(slug) ? gpu : gym;
  const href = slug => courseHref(id, slug);
  const key = "gymhub:flash-path";
  const sections = ["All", "No GPU", "GPU kernels"];
  const mode = p => kernels.has(p.slug) ? 2 : 1;
  function selection() {
    try {
      const index = Number(sessionStorage.getItem(key));
      if (sections[index]) return index;
    } catch {}
    return 0;
  }
  function path(gym, slug, problems) {
    if (canonical(gym) !== id) return problems;
    const selected = selection();
    const subset = problems.filter(p => mode(p) === selected);
    return subset.some(p => p.slug === slug) ? subset : problems;
  }
  const mergeProgress = (a, b) => ({...a, exercises:{...a?.exercises, ...b?.exercises}});

  function join(a, b) {
    const all = [...(a.problem_list || []), ...(b.problem_list || [])];
    const items = new Map(all.map(p => [p.slug, p]));
    const ordered = [], tracks = [];
    for (const [label, name, ...slugs] of stages) {
      const track = label + " · " + name;
      const exercises = slugs.filter(slug => items.has(slug));
      if (exercises.length) tracks.push({name:track, exercises});
      for (const slug of exercises) {
        ordered.push({...items.get(slug), track});
        items.delete(slug);
      }
    }
    // Keep future additions discoverable until they have a place in the path.
    for (const p of items.values()) ordered.push(p);
    return {...a, title, tracks, problem_list:ordered, problems:all.length || a.problems + b.problems,
      description:"Explore FA1–FA4, write Python, Triton and CUDA kernels, and compare their speed on a GPU.",
      langs:[...(a.langs || []), ...(b.langs || [])], tags:[...new Set([...(a.tags || []), ...(b.tags || [])])],
      solved:(a.solved || 0) + (b.solved || 0), progress:mergeProgress(a.progress, b.progress),
      next:(a.next || []).filter(key => key !== gpu)};
  }

  function catalog(gyms) {
    const a = gyms.find(g => g.id === id), b = gyms.find(g => g.id === gpu);
    if (!a || !b) return gyms;
    return gyms.filter(g => g !== b).map(g => g === a ? join(a, b) : g);
  }

  async function load(gym) {
    const get = key => state.guest ? publicLibrary.course(key) : api(`/api/gyms/${encodeURIComponent(key)}?view=course`);
    if (canonical(gym) !== id) return get(gym);
    // A local CPU-only board can have just the Python package. Respect each
    // package's access checks and never include an unavailable part.
    const other = gym === id ? gpu : id;
    const available = name => get(name).catch(error => {
      if (error.status !== 403 && error.status !== 404) throw error;
      return null;
    });
    const [own, companion] = await Promise.all([available(gym), available(other)]);
    if (!own) return companion || get(gym);
    if (!companion) return own;
    const [a, b] = gym === id ? [own, companion] : [companion, own];
    const part = d => ({...d.gym, problem_list:d.problems, progress:d.progress});
    const gymData = join(part(a), part(b));
    return {...a, gym:gymData, problems:gymData.problem_list, progress:gymData.progress,
      tests_changed:{...a.tests_changed, ...b.tests_changed}, mastery:{...a.mastery, ...b.mastery},
      medals:{...a.medals, ...b.medals}, packages:[a.gym,b.gym],
      path:{...a.path, after:(a.path?.after || []).filter(g => g.id !== gpu)}};
  }

  // Tiny exact example. Reveal two more keys at a time and recompute each
  // row's probabilities over the visible prefix. The readout follows Q5.
  function trace(host) {
    const keys = [1,-1,0,3,1,2,5,0], values = [2,6,-2,4,8,1,3,5];
    const queries = [-1,1,2,-2,0.5,1,-0.5,2];
    let tile = 2;
    const matrix = host.querySelector(".ft-matrix");
    const causal = host.querySelector("input");
    const next = host.querySelector(".ft-step");
    const output = host.querySelector("output");
    const caption = host.querySelector(".ft-caption");
    function draw() {
      let html = "";
      queries.forEach((q,i) => {
        const scores = keys.map(k => q * k);
        const end = Math.min(2 * tile, causal.checked ? i + 1 : 8);
        const peak = Math.max(...scores.slice(0,end));
        const w = scores.map((x,j) => j < end ? Math.exp(x - peak) : 0);
        const z = w.reduce((s,x) => s + x, 0);
        const o = w.reduce((s,x,j) => s + x * values[j], 0) / z;
        if (i === 5) output.textContent = `Q5 · max ${peak} · O = ${o.toFixed(3)}`;
        html += `<div class="ft-pixels${i === 5 ? " ft-query" : ""}">` + w.map((x,j) => {
          const masked = causal.checked && j > i;
          const hint = masked ? "masked" : j >= end ? "unread" : (100*x/z).toFixed(1)+"%";
          return `<i title="Q${i} · K${j} · ${hint}" class="${masked ? "ft-mask" : ""}" style="--p:${Math.sqrt(x/z)}"></i>`;
        }).join("") + "</div>";
      });
      matrix.innerHTML = html;
      host.querySelector(".ft-counter").textContent = `Tile ${tile} / 4`;
      caption.textContent = causal.checked && tile === 4 ? "Q5 cannot see keys 6 and 7. Its output stays fixed." :
        tile === 4 ? "Key 6 takes most of the weight. Mask future keys to see Q5 change." :
        "Each step reveals two keys. Brightness shows weight within a row.";
      next.textContent = tile === 4 ? "Replay ↺" : "Next tile →";
    }
    next.onclick = () => { tile = tile % 4 + 1; draw(); };
    causal.onchange = draw;
    draw();
  }

  const chapters = flashStudy.chapters;
  const studyKey = () => "gymhub:flash-study:" + state.me.user?.uid;
  const studyHref = slug => href("study") + "/" + encodeURIComponent(slug);

  // Only link to readings backed by a chapter this learner can open.
  function paperReadings(gyms) {
    const course = gyms.find(gym => gym.id === id);
    if (!course) return [];
    return Object.entries(flashStudy.papers).flatMap(([slug, [name, author]]) => {
      const chapter = course.problem_list?.find(problem => problem.slug === slug);
      if (!chapter) return [];
      return [{title: name, summary: chapter.title, paper: author, topic: "Paper reading",
        format: "Paper guide", href: studyHref(slug), minutes: chapter.minutes, solved: isSolved(course, slug)}];
    });
  }

  function modeBar(problems, current) {
    let last;
    try { last = sessionStorage.getItem(studyKey()); } catch {}
    const available = chapters.filter(([slug]) => problems.some(p => p.slug === slug));
    if (!available.length) return "";
    const chapter = current || available.find(([slug]) => slug === last)?.[0] || available[0][0];
    return `<div class="ft-modebar"><a href="#/gyms">← All courses</a>
      <nav aria-label="Course mode">
        <a href="${studyHref(chapter)}" ${current ? 'aria-current="page"' : ""}>Study</a>
        <a href="#/gym/${id}" ${current ? "" : 'aria-current="page"'}>Practice</a>
      </nav></div>`;
  }

  async function renderStudy(requested) {
    const scope = state.selectionScope;
    const {problems} = await courseOutline(id);
    if (state.selectionScope !== scope) return;
    const items = new Map(problems.map(p => [p.slug, p]));
    const list = chapters.filter(([slug]) => items.has(slug));
    if (!list.length) return location.replace("#/gym/" + id);
    const index = Math.max(0, list.findIndex(([slug]) => slug === requested));
    const [slug, , target = slug] = list[index];
    const gym = runtime(id, slug);
    const url = `/api/gyms/${gym}/problems/${slug}`;
    const {problem} = await api(url);
    if (state.selectionScope !== scope) return;
    Object.assign(scope, {gym, reading:problem, coding:false});  // the selection tutor reads this lesson (app.js)
    if (requested !== slug) history.replaceState(null, "", studyHref(slug));
    try { sessionStorage.setItem(studyKey(), slug); } catch {}
    setCrumbs([["Learn", "#/gyms"], [title, "#/gym/" + id], ["Study", null]]);
    const practice = problems.filter(p => p.kind !== "lesson");
    const done = practice.filter(p => p.status.solved).length;
    const read = items.get(slug).status.solved;
    const exercise = items.get(target);
    flashStudy.render(view, {
      list, index, heading:problem.title, content:md(problem.statement.replace(/^# [^\n]+\n+/, "")),
      bar:modeBar(problems, slug), status:`${done} / ${practice.length} exercises solved`,
      studyHref, end:`<a href="#/gym/${id}">All exercises →</a>`,
      actions:`${problem.kind === "lesson" ? `<button type="button" class="ft-read" ${read ? "disabled" : ""}>${read ? "Read ✓" : "Mark as read"}</button>` : ""}
        ${exercise ? `<a href="${href(target)}">Practice · ${esc(exercise.title)} →</a>` : ""}`,
    });
    const host = view.querySelector(".ft-study");
    const button = host.querySelector(".ft-study-actions > .ft-read");
    if (problem.kind === "lesson" && button) button.onclick = async () => {
      const status = host.querySelector(".ft-study-actions + [role=status]");
      status.textContent = "";
      button.disabled = true;
      try {
        const result = await api(url + "/answer", {method:"POST", body:JSON.stringify({response:true})});
        if (!result.ok) throw new Error("Could not save reading progress. Please try again.");
        forgetOutline(id);
        button.textContent = "Read ✓";
        interviewPrep.passed(gym, slug);
      } catch (error) {
        status.textContent = error.message;
        button.disabled = false;
      }
    };
  }

  function render(data, problems, story) {
    const practice = problems.filter(p => p.kind !== "lesson");
    const done = list => list.filter(p => p.status.solved).length;
    const count = done(practice);
    const tracks = [...new Set(problems.map(p => p.track))];
    let selected = selection();
    const sources = [...new Map(data.packages.flatMap(g => g.sources || []).map(s => [s.url,s])).values()];
    view.innerHTML = `<div class="studio ft-course">
      ${modeBar(problems)}
      <section class="gym-intro ft-hero studio-feature">
        <div class="ft-copy">
          <div class="ft-eyebrow">Python &nbsp; / &nbsp; Triton &nbsp; / &nbsp; CUDA</div>
          <h1>FlashAttention</h1>
          <p>${esc(story?.hook || data.gym.description)}</p>
          <p>Trace one row in Python through FA1–FA4. Then build a Triton or CUDA kernel and measure what you saved by keeping the score matrix off the GPU’s main memory.</p>
          <div class="ft-progress"><progress max="${practice.length}" value="${count}" aria-label="Exercises solved"></progress>
            <span>${count} / ${practice.length} exercises solved</span></div>
          <div class="ft-links"><span id="gym-next"></span><a href="${studyHref("attention_basics")}">How it works</a><a href="${href("fa4")}">Try FA4 ↗</a><a href="${href("fp16_tiles")}">H100 &amp; B200 lab ↗</a></div>
        </div>
        <section class="ft-trace" aria-label="Interactive attention matrix">
          <div class="ft-matrix" role="img" aria-label="Eight attention rows. Brighter cells have more weight. Query five is outlined."></div>
          <div class="ft-controls"><b class="ft-counter"></b>
            <span class="ft-caption"></span>
            <output aria-live="polite"></output>
            <label><input type="checkbox"> Causal mask</label>
            <button class="ft-step" type="button"></button></div>
        </section>
      </section>
      ${relatedActivities(id)}
      <div class="ft-toolbar">
        <div role="group" aria-label="Learning path">${sections.map((label,i) =>
          `<button data-mode="${i}">${label} <span>${problems.filter(p => !i || mode(p) === i).length}</span></button>`).join("")}</div>
        <label><input id="f-unsolved" type="checkbox"> Unsolved only</label>
      </div>
      <section id="ex-list" aria-label="FlashAttention activities"></section>
      <div class="ft-footer">${sourcesList(sources)}${gymPathLine(data.path)}
        <div class="ft-actions"></div><div id="manage-host"></div></div></div>`;
    const host = view.querySelector(".ft-course");
    trace(host);
    const unsolved = host.querySelector("#f-unsolved");
    function show() {
      const path = problems.filter(p => !selected || mode(p) === selected);
      const next = path.find(p => !p.status.solved);
      host.querySelector("#gym-next").innerHTML = next ?
        `<a class="ft-go" href="${href(next.slug)}">${done(path) ? "Continue" : "Start"} · ${esc(next.title)} →</a>` :
        `<a class="ft-go" href="${href(path[0].slug)}">Practice again →</a>`;
      host.querySelectorAll("[data-mode]").forEach(el => el.setAttribute("aria-pressed", String(Number(el.dataset.mode) === selected)));
      const list = host.querySelector("#ex-list");
      list.innerHTML = tracks.map((track,index) => {
        const group = path.filter(p => p.track === track);
        const items = group.filter(p => !unsolved.checked || !p.status.solved);
        if (!items.length) return "";
        const [label, name] = track.split(" · ");
        const intro = story?.chapters.get(track);
        const rows = items.map(p => {
          const type = kernels.has(p.slug) ? (p.langs?.length === 1 ? "Triton" : "Triton / CUDA") : p.kind === "code" ? "Python" : KIND_LABEL[p.kind] || p.kind;
          const medal = data.medals?.[p.slug]?.medal;
          return `<a class="ft-row${p === next ? " ft-next" : ""}" href="${href(p.slug)}">
            <span class="ft-dot ${p.status.cls}" title="${esc(p.status.title)}">${p.status.solved ? "✓" : p === next ? "▶" : ""}</span>
            <b>${esc(p.title)}${medal ? medalTag(medal) : ""}</b>
            <span class="ft-type${kernels.has(p.slug) ? " ft-gpu" : ""}">${esc(type)}</span>
            <span class="ft-min">${Number(p.minutes) || "–"} min</span><span aria-hidden="true">→</span></a>`;
        }).join("");
        return `<section class="ft-stage" data-index="${index}">
          <header><span>${esc(label)}</span><h2>${esc(name || label)}</h2><small>${done(group)} / ${group.length}</small></header>
          ${intro ? `<p class="track-summary">${esc(intro)}</p>` : ""}
          ${rows}</section>`;
      }).join("") || '<p class="panel">You have finished this selection. Clear the filter to practice again.</p>';
    }
    host.querySelectorAll("[data-mode]").forEach(el => el.onclick = () => {
      selected = Number(el.dataset.mode);
      try { sessionStorage.setItem(key, selected); } catch {}
      show();
    });
    unsolved.onchange = show;
    show();

    // Management and reporting still apply to the specific grading package.
    const actions = host.querySelector(".ft-actions");
    if (!state.guest) data.packages.forEach((gym,i) => {
      const manages = ["owner","editor"].includes(gym.role);
      const button = document.createElement("button");
      button.className = "small-button ghost";
      button.textContent = (manages ? "Manage " : "Report ") + (i ? "GPU exercises" : "foundations");
      button.onclick = () => {
        if (!manages) return reportGym(gym, button);
        const target = document.createElement("div");
        host.querySelector("#manage-host").replaceChildren(target);
        renderManage(gym, target).catch(error => { target.textContent = error.message; });
      };
      actions.append(button);
      if (gym.can_fork && state.me?.can_run && !manages) {
        const fork = document.createElement("button");
        fork.className = "small-button ghost";
        fork.textContent = i ? "Fork GPU exercises" : "Fork foundations";
        fork.onclick = () => forkGym(gym.id, gym.title);
        actions.append(fork);
      }
    });
  }
  return {id, title, canonical, runtime, catalog, paperReadings, load, render, renderStudy, path};
})();
