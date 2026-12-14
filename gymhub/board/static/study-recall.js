import {generate,check,progress} from "./study-practice.js";
import {hintFor} from "./study-workbench.js";

// Generate a different example of a due skill. A replayed seed must never
// pass as a new first check. Try a higher level if a small family is exhausted.
function prepare(review, gyms) {
  const {rows} = progress(gyms,studySkills,mistakeBook);
  const seen = new Set(studySkills.read().map(x=>x.id));
  const items = [];
  for (const topic of review.topics) {
    const base = studySkills.fingerprint(review.date+"/"+topic);
    for (let i=0; i<96; i++) {
      const level = Math.min(3,rows[topic].level + Math.floor(i/32));
      const seed = (base + Math.imul(i,2654435761)) >>> 0;
      const drill = generate(topic,level,seed);
      if (seen.has(studySkills.fingerprint("drill/"+drill.code))) continue;
      items.push({topic,level,seed});
      break;
    }
  }
  return items;
}

export function mountRecall(host, plan, review, gyms, save, selected) {
  const panel = document.createElement("section");
  panel.className = "daily-recall";
  panel.setAttribute("aria-label","Daily recall");
  host.querySelector(".prep-head").after(panel);
  const day = plan.sessions[review.day];
  const url = plan.root+"/day/"+(review.day+1);
  const active = review.active;
  const round = active || {date:review.date,day:review.day,items:[],defer:review.defer?.index};
  const target = day.steps.find(x=>!x.done && !x.missing && x.index !== round.defer);
  const heading = topic => studySkills.topics[topic][0];
  const link = target ? `<a href="${esc(target.href)}">Continue session →</a>` : "";
  const find = selector => panel.querySelector(selector);
  let failed = false;
  const saveRound = () => {
    failed = !save(plan.id,round);
    warn();
  };
  function warn() {
    if (failed && !find(".recall-warning")) {
      panel.insertAdjacentHTML("beforeend",'<p class="recall-warning" role="status">Couldn’t save this round. You can keep practicing here.</p>');
    }
  }
  function skip() {
    round.closed = true;
    panel.innerHTML = '<p role="status">Skipped for today. The skill stays due on your <a href="#/plans/map">knowledge map</a>.</p>';
    saveRound();
  }
  function present() {
    const i = round.items.findIndex(x=>typeof x.ok !== "boolean");
    if (i === -1) {
      panel.innerHTML = `<p role="status">Review complete. ${link}</p>`;
      round.closed = true;
      saveRound();
      return;
    }
    const item = round.items[i];
    const {topic,level,seed} = item;
    const drill = generate(topic,level,seed);
    const scalar = typeof drill.answer === "number";
    const route = plan.root+"/review/"+topic+"/"+level+"/"+seed;
    panel.innerHTML = `<div class="studio-head"><span class="eyebrow">Recall ${i+1} of ${round.items.length} · ${heading(topic)}</span>
      <button data-skip>Skip for today</button></div>
      <p>${esc(drill.question)}</p>
      ${topic === "batching" ? "" : `<div class="plan-text"><pre>${esc(drill.code)}</pre></div>`}
      <form><label for="recall-guess">Your prediction</label>
        <div class="recall-actions"><input id="recall-guess" required autocomplete="off" maxlength="100" placeholder="${scalar ? "Enter a number" : "e.g. (2, 3)"}">
          <button class="primary">Check</button><button type="button" data-help>Hint</button></div>
        <p class="recall-hint" hidden></p>
      </form>
      <div class="plan-feedback" role="status"></div>`;
    find("[data-skip]").onclick = skip;
    const clock=studySkills.activeClock();
    const field = find("input");
    const result = find(".plan-feedback");
    const hint = find("[data-help]");
    function help() {
      item.hint = true;
      hint.hidden = true;
      const text = find(".recall-hint");
      text.textContent = hintFor(topic,drill);
      text.hidden = false;
      saveRound();
    }
    hint.onclick = help;
    if (item.hint) help();
    find("form").onsubmit = event=>{
      event.preventDefault();
      if (typeof item.ok === "boolean") return;
      const ok = check(field.value,drill.answer,topic === "broadcast");
      if (ok == null) {
        result.textContent = scalar ? "Enter a number." : "Enter comma-separated integers"+(topic === "broadcast" ? " or type incompatible" : "")+".";
        return;
      }
      item.ok = ok;
      const last = i === round.items.length-1;
      round.closed = last;
      const answer = scalar || typeof drill.answer === "string" ? drill.answer : "("+drill.answer.join(", ")+")";
      result.classList.add(ok ? "correct" : "incorrect");
      result.innerHTML = `<b>${ok ? "Correct" : "Try this again"}${item.hint ? " · Hint used" : ""}</b>
        <p>Your prediction · <code>${esc(field.value.trim())}</code></p>
        <p>${ok ? esc(drill.why) : esc(hintFor(topic,drill,field.value.trim().toLowerCase()))}</p>
        ${ok ? "" : `<details><summary>Show solution</summary><p>${esc(String(answer))} · ${esc(drill.why)}</p></details>`}`;
      mistakeBook.practice({id:"practice/"+route,route,skillId:"drill/"+drill.code,topic,title:heading(topic),kind:"Practice",
        family:"tensor",provenance:"template",seed,time:clock.read(),hint:!!item.hint,prompt:drill.question+"\n"+drill.code,attempt:field.value,note:answer+" · "+drill.why},ok,result);
      find("form").hidden = true;
      find("[data-skip]").hidden = true;
      const due = studySkills.recall(studySkills.read().filter(x=>x.topic === topic));
      if (ok && due > Date.now()) result.insertAdjacentHTML("beforeend",`<p>Next recall · ${new Date(due).toLocaleDateString(undefined,{weekday:"short",month:"short",day:"numeric"})}</p>`);
      const deferred = day.steps.find(x=>x.index === round.defer && !x.done);
      if (last && deferred) {
        result.insertAdjacentHTML("beforeend",`<p>Keep “${esc(deferred.title)}” for later. It’s still on your list.</p>`);
      }
      const right = round.items.filter(x=>x.ok).length;
      result.insertAdjacentHTML("beforeend",`<div class="recall-actions">${last ? `<strong>${right} of ${i+1} correct</strong> ${link}` : '<button data-next>Next prediction →</button>'}
        <a href="${esc(route)}">Practice with visuals</a></div>`);
      if (!last) find("[data-next]").onclick = present;
      saveRound();
      result.scrollIntoView({block:"nearest"});
    };
    warn();
    field.focus({preventScroll:true});
    panel.scrollIntoView({block:"nearest"});
  }
  if (active && review.day !== selected) {
    panel.innerHTML = `<a href="${esc(url)}">Resume today’s review on day ${review.day+1} →</a>`;
    return;
  }
  if (active) return present();
  if (!review.topics.length) {
    panel.innerHTML = '<p>Short on time? <a href="#/plans/map">Review a due skill later →</a></p>';
    return;
  }
  const minutes = review.topics.length*2;
  const deferred = review.defer;
  panel.innerHTML = `<div class="studio-head"><span class="eyebrow">Daily recall · ${minutes} min</span><button data-skip>Skip for today</button></div>
    <h3>${review.topics.map(heading).join(" + ")}</h3>
    <p>${deferred ? `Leave “${esc(deferred.title)}” (${deferred.minutes} min) for later to fit this review. It stays in your plan.`
      : `Try ${review.topics.length === 1 ? "one prediction" : "two predictions"} from memory within your ${review.budget}-minute budget.`}</p>
    <button data-start>${deferred ? "Review first" : "Start review"} →</button>`;
  find("[data-skip]").onclick = skip;
  find("[data-start]").onclick = () => {
    round.items = prepare(review,gyms);
    if (!round.items.length) {
      panel.innerHTML = '<a href="#/plans/map">No fresh examples available. Open the knowledge map →</a>';
      return;
    }
    saveRound();
    present();
  };
}
