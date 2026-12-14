"use strict";

// Keep code, answers and chat out of these account-local records.
const roundReview = (() => {
  const supports = gym => !state.guest && state.me?.user?.uid && state.me.assessment_gyms?.includes(gym);
  const key = gym => "gymhub:round:v1:" + state.me.user.uid + ":" + gym;
  function read(gym) {
    if (!supports(gym)) return [];
    try {
      const rows = JSON.parse(localStorage.getItem(key(gym)));
      if (Array.isArray(rows)) return rows.filter(r => r && typeof r.slug === "string" &&
        typeof r.id === "string" && typeof r.ok === "boolean" && Number.isFinite(r.at)).slice(-500);
    } catch {}
    return [];
  }
  function record(gym, item, ok, id, source, host) {
    if (!supports(gym) || !item?.slug || typeof ok !== "boolean" || !id) return;
    const rows = read(gym);
    if (rows.some(r => r.id === id)) return;
    const {slug} = item;
    const route = "#/gym/" + gym + "/" + slug;
    const previous = mistakeBook.entries().find(x => x.id === "answer/" + route);
    const delayed = !!previous?.due && previous.due <= Date.now();
    const assisted = source !== "mock" && state.selectionScope?.assisted === true;
    rows.push({id, slug, ok, at:Date.now(), source, delayed, assisted});
    try { localStorage.setItem(key(gym), JSON.stringify(rows.slice(-500))); }
    catch {
      if (host) host.insertAdjacentHTML("beforeend", "<p>Browser storage is unavailable. Review dates could not be saved.</p>");
      return;
    }
    if (ok && assisted) return;
    const title = item.title || slug.replaceAll("_"," ");
    mistakeBook.practice({id:"answer/"+route, route, slug, catalogKey:gym+"/"+slug, checkedOnly:true,
      title, kind:"Practice", prompt:item.statement?.slice(0,1100) || "Retry "+title+" from the starter.",
      attempt:source === "mock" ? "Timed mock" : "Practice",
      note:"Try again without hints. Explain the first step and test one edge case."}, ok, host);
  }
  function mock(gym, run, form) {
    for (const p of form.questions.concat(form.coding)) {
      const mark = p.kind === "code" ? run.outcomes[p.slug] : run.score?.marks?.[p.slug];
      record(gym, p, mark, "mock/" + run.started + "/" + p.slug, "mock");
    }
  }
  function code(job) {
    if (job.action === "test" && job.status === "done") {
      const item = state.selectionScope?.reading;
      record(job.gym, item?.slug === job.slug ? item : {slug:job.slug}, job.ok, job.id, "coding");
    }
  }
  function help() {
    if (state.selectionScope) state.selectionScope.assisted = true;
  }
  document.addEventListener("click", event => {
    if (event.target.closest("#q-more-hint, #btn-hint, #ide-hint-next, [data-preview=editorial], [data-reveal], [data-tab=editorial], .ed-open, #btn-tutor-hint")) help();
  }, true);
  document.addEventListener("submit", event => {
    if (event.target.closest(".study-chat, .excerpt-panel")) help();
  }, true);
  return {read, record, mock, code, supports, help, key};
})();
