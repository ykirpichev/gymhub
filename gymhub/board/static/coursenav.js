"use strict";
// Course navigation on an exercise page: Prev / Next along the gym's path and a Contents drawer
// that lists every track and exercise, so a course reads like a tutorial or a reference.
// Uses helpers from app.js (api, esc, view, state, exerciseState) and KIND_LABEL from question.js.
// The IDE view has its own exercise tree and does not use this.

const OUTLINE_SECONDS = 10; // how long a gym's outline (with its marks) is reused between exercise pages

// The gym's exercises in course order, with each one's status. Cached briefly per gym: moving to the
// next exercise right after the last should not wait on the network.
async function courseOutline(gymId, fresh = false) {
  state.outlines = state.outlines || {};
  const cached = state.outlines[gymId];
  if (cached && !fresh && Date.now() - cached.at < OUTLINE_SECONDS * 1000) return cached;
  const data = await api(`/api/gyms/${encodeURIComponent(gymId)}`);
  return rememberOutline(gymId, data);
}

// renderGym already has the outline: keep it, so the first exercise opened from the list is instant.
function rememberOutline(gymId, data) {
  state.outlines = state.outlines || {};
  const problems = (data.problems || []).map((problem) => ({
    slug: problem.slug, title: problem.title, difficulty: problem.difficulty, track: problem.track || "", kind: problem.kind || "code",
    warmup: Boolean(problem.warmup), status: exerciseState(data.progress, data.tests_changed, problem),
  }));
  const summaries = Object.fromEntries((data.gym?.tracks || []).map((track) => [track.name, track.summary]));
  return (state.outlines[gymId] = { at: Date.now(), gym: data.gym || {}, problems, summaries });
}

function forgetOutline(gymId) {
  if (state.outlines) delete state.outlines[gymId];
}

function courseHref(gymId, slug) {
  return `#/gym/${encodeURIComponent(gymId)}/${encodeURIComponent(slug)}`;
}

function courseKind(item) {
  return item.kind === "code" ? "Code" : (typeof KIND_LABEL !== "undefined" && KIND_LABEL[item.kind]) || item.kind;
}

function tocHtml(gymId, outline, slug) {
  const tracks = [...new Set(outline.problems.map((item) => item.track))];
  const row = (item) => `<a class="toc-item${item.slug === slug ? " current" : ""}${item.kind === "lesson" ? " lesson" : ""}" href="${courseHref(gymId, item.slug)}"
      ${item.slug === slug ? 'aria-current="page"' : ""}>
      <span class="mark ${item.status.cls}" title="${esc(item.status.title)}">${item.status.mark}</span>
      <span class="toc-title">${esc(item.title)}</span><span class="toc-kind muted small">${esc(courseKind(item))}</span></a>`;
  return tracks
    .map((track) => {
      const items = outline.problems.filter((item) => item.track === track);
      const counted = items.filter((item) => item.kind !== "lesson" && !item.warmup);
      const done = counted.filter((item) => item.status.solved).length;
      const open = items.some((item) => item.slug === slug) || tracks.length === 1;
      return `<details class="toc-track" ${open ? "open" : ""}><summary><span class="toc-track-name">${esc(track || "Exercises")}</span>
          ${counted.length ? `<span class="muted small">${done} / ${counted.length}</span>` : ""}</summary>${items.map(row).join("")}</details>`;
    })
    .join("");
}

function typingIn(target) {
  if (!target) return false;
  const tag = target.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target.isContentEditable || Boolean(target.closest?.(".monaco-editor"));
}

// Called by route() once an exercise page is drawn. Draws nothing for a gym with a single exercise.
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
  if (outline.gym.levels) {
    const { level, activity } = readGymFilters(gymId);
    const filtered = outline.problems.filter(item =>
      (!level || item.difficulty === level) && matchesActivity(item, activity));
    if (filtered.some(item => item.slug === slug)) outline = { ...outline, problems: filtered };
  }
  const items = outline.problems;
  const index = items.findIndex((item) => item.slug === slug);
  if (index < 0 || items.length < 2) return;
  const prev = items[index - 1];
  const next = items[index + 1];
  const here = items[index];
  const link = (item, dir) =>
    item
      ? `<a class="cn-link cn-${dir}" href="${courseHref(gymId, item.slug)}" rel="${dir}" aria-label="${dir === "prev" ? "Previous" : "Next"}: ${esc(item.title)}" title="${dir === "prev" ? "Previous" : "Next"}: ${esc(item.title)} ( ${dir === "prev" ? "[" : "]"} )">
          ${dir === "prev" ? `<span aria-hidden="true">←</span>` : ""}<span class="cn-label"><span class="muted small">${dir === "prev" ? "Previous" : "Next"}</span><span class="cn-title">${esc(item.title)}</span></span>${dir === "next" ? `<span aria-hidden="true">→</span>` : ""}</a>`
      : `<span class="cn-link cn-${dir} cn-none"></span>`;
  const label = outline.gym.levels ? levelLabel(outline.gym, here.difficulty) : "";
  const position = `<span class="cn-where muted small">${label ? esc(label) + " · " : ""}${here.track ? `${esc(here.track)} · ` : ""}${index + 1} of ${items.length}</span>`;
  const bar = (where) => `<nav class="course-nav cn-${where}" aria-label="Course navigation">
      ${where === "top" ? `<button type="button" class="small-button cn-toc-button" aria-controls="course-toc" aria-expanded="false" title="Contents (t)"><span aria-hidden="true">☰</span> Contents</button>` : ""}
      ${link(prev, "prev")}${where === "top" ? position : ""}${link(next, "next")}</nav>`;

  // A question or lesson reads in one centred column: the bars go in it, above and under the content
  // (where a reader finishes a lesson). The code workspace fills the screen, so it gets only the top bar.
  const page = view.querySelector(".question-page");
  (page || view).insertAdjacentHTML("afterbegin", bar("top"));
  if (page) page.insertAdjacentHTML("beforeend", bar("bottom"));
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
    }
  };
  button.addEventListener("click", () => setOpen(toc.classList.contains("hidden")));
  view.querySelectorAll("[data-toc-close]").forEach((el) => el.addEventListener("click", () => setOpen(false)));
  toc.addEventListener("click", (event) => event.target.closest(".toc-item") && setOpen(false));

  // [ and ] step through the course, t opens the contents, Esc closes them. Not while typing.
  const onKey = (event) => {
    if (!document.body.contains(toc)) return document.removeEventListener("keydown", onKey);
    if (event.key === "Escape" && !toc.classList.contains("hidden")) return setOpen(false);
    if (event.ctrlKey || event.metaKey || event.altKey || typingIn(event.target)) return;
    if (event.key === "[" && prev) location.hash = courseHref(gymId, prev.slug);
    else if (event.key === "]" && next) location.hash = courseHref(gymId, next.slug);
    else if (event.key === "t") setOpen(toc.classList.contains("hidden"));
  };
  document.addEventListener("keydown", onKey);
}
