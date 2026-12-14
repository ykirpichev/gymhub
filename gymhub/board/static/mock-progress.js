"use strict";

// Timed results are immutable here. Later corrections belong to the study plan.
const mockProgress = (() => {
  function series(course, form, exams) {
    const tracks = new Map(course.problems.map(p=>[p.slug,p.track]));
    const topics = form.topics.map(t=>tracks.get(t.lesson));
    const seen = new Set();
    return [...exams].reverse().map(exam=>{
      const spec = form.papers[exam.paper];
      const ids = spec.questions.concat(spec.coding);
      const count = (slugs,mark)=>slugs.filter(s=>exam.results[s]===mark).length;
      const group = slugs=>({
        value:count(slugs,"pass"), max:slugs.length,
        pending:count(slugs,"pending"), blank:count(slugs,"blank"), missed:count(slugs,"miss"),
      });
      const repeat = seen.has(exam.paper);
      seen.add(exam.paper);
      return {
        paper:exam.paper.toUpperCase(), date:new Date(exam.at).toLocaleDateString(), repeat,
        scores:[
          {...group(spec.questions),value:Number(exam.points),max:spec.max},
          group(spec.coding),
          ...topics.map(t=>group(ids.filter(s=>tracks.get(s)===t))),
        ],
      };
    });
  }

  function ratio(s) {
    return s.max ? Math.round(100*s.value/s.max) : 0;
  }

  function score(s) {
    if (!s.max) return "No tasks";
    return s.value+" / "+s.max+(s.pending?" · "+s.pending+" pending":"");
  }

  function change(s,prev,metric) {
    if (!s.max || !prev?.max) return "No comparison";
    if (s.pending || prev.pending) return "Awaiting grades";
    const delta = metric<2 && s.max===prev.max ? s.value-prev.value : ratio(s)-ratio(prev);
    const unit = metric===0 && s.max===prev.max ? "point" :
      metric===1 && s.max===prev.max ? "pass" : "percentage point";
    return !delta ? "Unchanged" : (delta>0?"+":"−")+Math.abs(delta)+" "+unit+
      (Math.abs(delta)===1?"":unit==="pass"?"es":"s");
  }

  function mount(host, course, form, exams) {
    const attempts = series(course,form,exams);
    const labels = ["Question points","Coding tasks passed",...form.topics.map(t=>t.title)];
    let selected = attempts.length-1;
    host.innerHTML = `<h2>Mock progress</h2>
      <label>Show <select id="mock-metric">${labels.map((name,i)=>`<option value="${i}">${esc(name)}</option>`).join("")}</select></label>
      <p class="small">Oldest to newest. Select a bar to inspect that attempt. ↻ marks a repeated paper in this history.</p>
      <div class="mock-bars" role="group" aria-label="Graded attempts"></div>
      <div class="mock-detail" aria-live="polite"></div>
      <details><summary>How to read the chart</summary>
        <p>Question points include partial credit for blanks. Coding counts programs that passed all tests.
        Each topic shows correct tasks out of all tasks in that topic, including blanks. A striped bar means grading is incomplete.</p>
        <p>Topic changes use rounded percentages because papers can have different numbers of tasks.
        Difficulty varies, and a repeated paper may feel easier. Practice retries leave timed scores unchanged.</p>
      </details>`;
    const select = host.querySelector("select");
    const bars = host.querySelector(".mock-bars");
    const detail = host.querySelector(".mock-detail");
    function inspect() {
      const metric = Number(select.value);
      const current = attempts[selected], previous = attempts[selected-1];
      const s = current.scores[metric];
      for (const [i,button] of [...bars.children].entries()) {
        button.setAttribute("aria-pressed",String(i===selected));
      }
      const comparison = i=>change(current.scores[i],previous?.scores[i],i);
      detail.innerHTML = `<p><strong>${selected+1}. Paper ${current.paper}${current.repeat?" · Retake":""}</strong> · ${esc(current.date)}</p>
        <div class="mock-result"><strong>${esc(score(s))}</strong> ${esc(labels[metric])}</div>
        <p>${s.missed} missed · ${s.blank} blank</p>
        <p class="small">${previous ? esc(comparison(metric))+" compared with attempt "+selected+" (Paper "+previous.paper+")" :
          attempts.length===1?"Grade another mock to compare results.":"First saved attempt"}</p>
        <h3>Topic scores</h3>
        ${form.topics.map((topic,i)=>{
          const value = current.scores[i+2];
          return `<div class="mock-topic">
            <span>${esc(topic.title)}</span><strong>${esc(score(value))}</strong>
            <span class="mock-track" aria-hidden="true"><span style="width:${ratio(value)}%"></span></span>
            <span class="small">${previous?esc(comparison(i+2)):""}</span>
          </div>`;
        }).join("")}`;
    }
    function draw() {
      const metric = Number(select.value);
      bars.innerHTML = attempts.map((entry,i)=>{
        const s = entry.scores[metric];
        const label = `Attempt ${i+1}, Paper ${entry.paper}${entry.repeat?", retake":""}, ${entry.date}, ${labels[metric]}, ${score(s)}`;
        return `<button type="button" aria-label="${esc(label)}" title="${esc(label)}">
          <span class="mock-column"><span class="${s.pending?"incomplete":""}" style="height:${ratio(s)}%"></span></span>
          <span>${entry.paper}${entry.repeat?"↻":""}</span></button>`;
      }).join("");
      for (const [i,button] of [...bars.children].entries()) {
        button.onclick = ()=>{ selected=i; inspect(); };
      }
      const active = bars.children[selected];
      bars.scrollLeft = active.offsetLeft-bars.firstElementChild.offsetLeft-(bars.clientWidth-active.offsetWidth)/2;
      inspect();
    }
    select.onchange = draw;
    draw();
  }
  return {mount};
})();
