"use strict";

// Only the public, precomputed deck is loaded in the background. Searches,
// predictions and review dates never go to a service.
const research = (() => {
  let pending;
  function load() {
    if (!pending) pending = Promise.all([
      import("./discovery.mjs"),
      fetch("/static/discovery.json", {credentials:"omit"}).then(r => {
        if (!r.ok) throw Error("Index unavailable");
        return r.json();
      }),
      fetch("/api/guest/paper-practice", {credentials:"omit", signal:AbortSignal.timeout(4000)})
        .then(r => r.ok ? r.json() : null).catch(() => null)
    ]).then(([engine, index, live]) => {
      if (!Array.isArray(index.papers) || !Array.isArray(index.courses)) throw Error("Missing index");
      for (const p of live?.papers || []) {
        const id = "papers/" + p.id;
        if (index.papers.some(d => d.id === id || d.arxiv === p.arxiv)) continue;
        index.papers.push({...p, id, format:"Paper", topics:[p.topic,...p.tags],
          primary:engine.terms([p.title,p.full,p.topic,...p.tags].join(" ")),
          extra:engine.terms(p.blurb || "")});
      }
      return {...engine, ...index, exercises:live?.exercises};
    }).catch(() => { pending = null; return null; });
    return pending;
  }

  function warm() {
    if (navigator.connection?.saveData) return;
    if (window.requestIdleCallback) requestIdleCallback(load, {timeout:2000});
    else setTimeout(load, 150);
  }

  const key = () => state.me?.user?.uid && !state.guest
    ? "gymhub:research:v1:" + state.me.user.uid : "gymhub:guest:v1:research";
  const memory = new Map();
  function read() {
    if (memory.has(key())) return memory.get(key());
    try {
      const data = JSON.parse(localStorage.getItem(key()));
      return Object.fromEntries(Object.entries(data).filter(([id,r]) => /^papers\/[a-z0-9-]+$/.test(id)
        && Number.isFinite(r?.at) && Number.isFinite(r.due) && typeof r.ok === "boolean"
        && Number.isInteger(r.stage) && r.stage >= 0 && r.stage <= 3));
    } catch { return {}; }
  }

  function save(history) {
    try { localStorage.setItem(key(), JSON.stringify(history)); memory.delete(key()); }
    catch { memory.set(key(), history); }
  }

  function record(engine, doc, ok, recall, pick) {
    const id = doc.id;
    const history = read();
    const entry = engine.update(history[id], ok, recall);
    entry.pick = history[id]?.pick ?? pick;
    entry.arxiv = doc.arxiv;
    history[id] = entry;
    save(history);
    return entry;
  }

  function search(engine, goal) {
    if (!engine) return [];
    return engine.rank(goal, [...engine.papers, ...engine.courses]).filter(x => x.score >= 40);
  }

  function metrics([title,...items]) {
    return `<figure class="research-metrics"><figcaption>${esc(title)}</figcaption><dl>${items.map(([label, value]) =>
      `<div><dt>${esc(label)}</dt><dd>${esc(value)}</dd></div>`).join("")}</dl></figure>`;
  }

  function mount(root, engine, deck, visitor, {explicit = false, exclude} = {}) {
    const shown = new Set(exclude ? [exclude] : []);
    const scope = key();
    const href = doc => (visitor ? "/guest#/" : "#/") + doc.id;
    function draw(focus) {
      const history = read();
      const pool = deck.filter(d => !shown.has(d.id));
      let {doc, reason} = engine.choose(deck, history, Date.now(), shown);
      // An explicit search may reopen an already answered paper for practice.
      if (explicit && !shown.size && pool[0]?.prediction && doc !== pool[0]) {
        doc = pool[0];
        reason = history[doc.id] ? "Practice again" : "Predict the result";
      }
      if (!doc) { root.replaceChildren(); return; }
      const recall = Boolean(history[doc.id]);
      const task = recall ? doc.transfer : doc.prediction;
      const options = recall ? task.choices?.map(([label])=>label) : task.options;
      const correct = recall ? task.choices?.findIndex(([,right])=>right) : task.correct;
      const more = pool.some(d => d !== doc && d.prediction && (!history[d.id] || history[d.id].due <= Date.now()));
      root.innerHTML = `<article class="research-round" aria-label="Research practice">
        <div class="research-top"><span>${esc(reason)}</span>
          <a href="${esc(href(doc))}">${esc(doc.title)} ↗</a></div>
        <h3 tabindex="-1">${esc(task.prompt)}</h3>
        <form>${options ? options.map((label,i)=>`<button type="button" data-option="${i}"><b>${String.fromCharCode(65+i)}</b>${esc(label)}</button>`).join("")
          : '<label>Your answer <input required inputmode="decimal" autocomplete="off" maxlength="40"></label><button class="primary">Check</button>'}</form>
        <div class="research-result" role="status"></div>
        <div class="research-foot"><small>${recall ? "Apply it from memory" : "One prediction · Ungraded"} · Saved in this browser</small>
          ${more ? '<button type="button" data-next>Another paper →</button>' : ""}</div>
      </article>`;
      if (focus) root.querySelector("h3").focus();
      const form = root.querySelector("form");
      const answer = choice => {
        if (form.dataset.answered || scope !== key()) return;
        const ok = options ? choice === correct : Math.abs(choice - task.answer) <= task.tolerance;
        form.dataset.answered = "1";
        for (const control of form.elements) control.disabled = true;
        if (options) {
          form.children[correct].classList.add("right");
          form.children[correct].querySelector("b").textContent = "✓";
          form.children[correct].setAttribute("aria-label", "Correct answer. " + options[correct]);
          if (!ok) {
            form.children[choice].classList.add("wrong");
            form.children[choice].querySelector("b").textContent = "×";
          }
        }
        const entry = record(engine, doc, ok, recall, choice);
        const due = new Date(entry.due).toLocaleDateString(undefined,{weekday:"short", month:"short",day:"numeric"});
        root.querySelector(".research-foot small").textContent = memory.has(key()) ? "Changes last until reload" : "Recall · " + due;
        const result = root.querySelector(".research-result");
        const lead = recall ? (ok ? "Correct." : "Check the reasoning.") : (ok ? "You predicted it." : "The authors found otherwise.");
        const pageLinks = doc.prediction.pages.map(n => `<a href="https://arxiv.org/pdf/${doc.arxiv}#page=${n}" target="_blank" rel="noopener noreferrer">p. ${n} ↗</a>`).join(" · ");
        result.innerHTML = `${!recall && doc.metrics ? metrics(doc.metrics) : ""}
          <p><strong>${lead}</strong> ${!options ? "The answer is " + esc(String(task.answer)) + ". " : ""}${esc(task.why)}</p>
          <div><a class="button primary" href="${esc(href(doc))}/${ok ? "results" : "method"}">${ok ? "Check the evidence" : "Walk through the method"} →</a>
          <span>Source · ${pageLinks}</span></div>`;
        result.tabIndex = -1;
        result.focus({preventScroll:true});
        if (result.getBoundingClientRect().bottom > innerHeight) result.scrollIntoView({block:"nearest"});
      };
      for (const button of form.querySelectorAll("[data-option]")) button.onclick = () => answer(Number(button.dataset.option));
      form.onsubmit = event => {
        event.preventDefault();
        const field = form.querySelector("input");
        if (!field) return;
        const raw = field.value.trim().replace(",", ".");
        if (!raw || !Number.isFinite(Number(raw))) {
          field.setCustomValidity("Enter a number.");
          field.reportValidity();
          field.oninput = () => field.setCustomValidity("");
        } else answer(Number(raw));
      };
      if (more) root.querySelector("[data-next]").onclick = () => { shown.add(doc.id); draw(true); };
    }
    draw(false);
  }

  async function related(root, paper, visitor) {
    const engine = await load();
    if (!engine || !root.isConnected) return;
    const doc = engine.papers.find(d => d.id === "papers/" + paper.id && d.arxiv === paper.arxiv);
    if (!doc) return;
    const deck = engine.papers.filter(d => d.topics.some(t => doc.topics.includes(t)));
    mount(root, engine, deck, visitor, {exclude:doc.id});
  }

function practice(root, exercises) {
    if (!exercises?.length) return;
    let index = 0;
    const done = new Set();
    function draw() {
      const {key,topic,check} = exercises[index];
      root.innerHTML = `<section class="panel paper-practice" aria-label="Quick practice">
        <div class="research-top"><strong>Quick practice · ${esc(topic)}</strong>
          <small>${index + 1} of ${exercises.length} · ${done.size} solved</small></div>
        <p id="practice-prompt" tabindex="-1">${esc(check.prompt)}</p>
        <form><input required inputmode="decimal" aria-label="Your answer" aria-describedby="practice-prompt" placeholder="Your answer">
          <button class="button primary">Check answer</button>
          <button class="button" type="button" data-hint>Hint</button>
          <button class="button" type="button" data-next>Next exercise →</button></form>
        <p role="status" hidden></p>
        <small class="muted">Hypothetical example · Ungraded · New set every six hours</small>
      </section>`;
      const form = root.querySelector("form"), input = form.querySelector("input");
      const status = root.querySelector("[role=status]");
      function feedback(message) { status.hidden = false; status.textContent = message; }
      form.querySelector("[data-hint]").onclick = () => feedback(check.hint);
      form.querySelector("[data-next]").onclick = () => {
        index = (index + 1) % exercises.length;
        draw();
        root.querySelector("#practice-prompt").focus();
      };
      function solved() {
        done.add(key);
        input.disabled = true;
        input.value = String(check.answer);
        form.querySelector(".primary").disabled = true;
        form.querySelector("[data-hint]").disabled = true;
        root.querySelector(".research-top small").textContent = (index + 1) + " of " + exercises.length + " · " + done.size + " solved";
        feedback((done.size === exercises.length ? "Set complete. " : "Correct. ") + check.why);
      }
      if (done.has(key)) solved();
      form.onsubmit = event => {
        event.preventDefault();
        const value = input.value.trim().replace(",", ".");
        if (!value || !Number.isFinite(Number(value))) feedback("Enter a number.");
        else if (Math.abs(Number(value) - check.answer) <= check.tolerance) solved();
        else feedback("Try again. " + check.hint);
      };
    }
    draw();
  }

  async function library(root, cards, visitor) {
    const engine = await load();
    if (!engine || !root.isConnected) return;
    const slot = root.parentElement.querySelector("[data-practice-set]");
    if (slot) practice(slot, engine.exercises);
    const live = new Map(cards.map(c => [c.id,c.arxiv]));
    const deck = engine.papers.filter(d => live.get(d.id.slice(7)) === d.arxiv);
    deck.sort((a,b) => Number(b.id === "papers/rsi-drift") - Number(a.id === "papers/rsi-drift"));
    mount(root, engine, deck, visitor);
  }

  async function due(root, visitor) {
    const history = read();
    if (!Object.values(history).some(r => r.due <= Date.now())) return;
    const engine = await load();
    if (!engine || !root.isConnected) return;
    mount(root, engine, engine.papers.filter(d => history[d.id]?.due <= Date.now()), visitor);
  }

  function prediction(paper) {
    const entry = read()["papers/" + paper.id];
    if (entry?.arxiv === paper.arxiv) return entry?.pick;
  }

  async function fromReader(paper, step, pick) {
    const scope = key();
    const engine = await load();
    const doc = engine?.papers.find(d => d.id === "papers/" + paper.id);
    if (scope === key() && doc?.prediction && doc.arxiv === paper.arxiv &&
        doc.prediction.prompt === step.prediction.prompt) {
      record(engine, doc, pick === step.prediction.correct, false, pick);
    }
  }
  function reset(id) {
    const history = read();
    delete history["papers/" + id];
    save(history);
  }
  return {load, warm, search, mount, library, related, due, prediction, fromReader, reset};
})();
