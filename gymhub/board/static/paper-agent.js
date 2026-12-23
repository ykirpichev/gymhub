"use strict";

// Read a paper with an agent (#/papers/read/<arXiv id>): the PDF on one side, the agent on the other.
// The board (gymhub/board/paper_agent.py) streams what the agent does and its answer. This page keeps the
// session (goal, plan, answers) in this browser, and sends the agent only what the current question needs.
const paperAgent = (() => {
  const GOALS = [
    ["learn", "Get the main idea", "The intuition and one worked example"],
    ["build", "Implement it", "The mechanism, equations and easy mistakes"],
    ["decide", "Decide whether to use it", "Conditions, costs and when it fails"],
    ["review", "Judge it critically", "Claims, evidence and what is untested"],
  ];
  const STARTERS = ["What is actually new here?", "Explain the most important figure.", "When would this not work?"];
  const VERDICTS = {got_it: "You’ve got it", partly: "Partly there", not_yet: "Not yet"};
  const EVIDENCE = {holds: "Holds up", shaky: "Shaky", not_shown: "Not shown"};
  const DAY = 864e5;
  const guestMode = () => document.body.classList.contains("guest-mode");
  const available = () => !guestMode() && !!state.me?.paper_agent;
  const href = arxiv => "#/papers/read/" + arxiv;
  const key = version => `gymhub-paper-agent:${state.me?.user?.uid || "me"}:${version}`;

  function read(version) {
    let doc;
    try { doc = JSON.parse(localStorage.getItem(key(version))); } catch {}
    return doc && doc.v === 1 ? doc : {v: 1, goal: "learn", background: "", plan: null, at: 0, page: "start", stops: [], threads: {}, pdf: {}};
  }

  // ---- requests: one JSON event a line ----
  async function request(body, on, signal) {
    const response = await api("/api/papers/agent", {method: "POST", body: JSON.stringify(body), signal}, true);
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    try {
      while (true) {
        const {done, value} = await reader.read();
        if (done) throw new Error("The connection dropped before the agent finished. Try again.");
        const lines = (buffer + value).split("\n");
        buffer = lines.pop();
        for (const line of lines) {
          if (!line) continue;
          const event = JSON.parse(line);
          if (event.error) throw new Error(event.error);
          if (event.done) return event;
          on(event);
        }
      }
    } finally { reader.cancel().catch(() => {}); }
  }

  // ---- pieces of the page ----
  // Sources arrive as [[1]] in the finished text. While it is being written they are still the raw quotes: show only the page.
  const partial = text => text.replace(/\[(?:arXiv:?\s*[\d.v]+,?\s*)?pp?\.\s*(\d+)[^\]]*\]/g, "(p. $1)").replace(/\[(?:arXiv|pp?\.)[^\]]*$/, "");

  function chip(source) {
    const page = `p. ${source.page}`;
    if (source.arxiv) return `<a class="pa-source${source.ok ? "" : " unsure"}" target="_blank" rel="noopener noreferrer"
      href="https://arxiv.org/pdf/${esc(source.arxiv)}#page=${Number(source.page)}" title="${esc(source.quote)}">arXiv ${esc(source.arxiv)} ${page} ↗</a>`;
    const unsure = source.quote && !source.ok;
    const label = unsure ? `Page ${source.page}. These exact words were not found in the paper, so check it: ${source.quote}`
      : source.quote ? `Show on page ${source.page}: ${source.quote}` : `Open page ${source.page}`;
    return `<button class="pa-source${unsure ? " unsure" : ""}" data-page="${Number(source.page)}" ${source.ok ? `data-quote="${esc(source.quote)}"` : ""}
      title="${esc(label)}" aria-label="${esc(label)}">${page}${unsure ? " ?" : ""}</button>`;
  }

  function write(host, text, sources) {
    renderSelectionAnswer(host, text, true);
    const walker = document.createTreeWalker(host, NodeFilter.SHOW_TEXT), nodes = [];
    while (walker.nextNode()) if (/\[\[\d+\]\]/.test(walker.currentNode.data) && !walker.currentNode.parentElement.closest("pre,code")) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const span = document.createElement("span");
      span.innerHTML = esc(node.data).replace(/\s?\[\[(\d+)\]\]/g, (_, n) => sources[n - 1] ? " " + chip(sources[n - 1]) : "");
      node.replaceWith(...span.childNodes);
    }
  }

  function stepRow(step) {
    const where = step.page ? ` <button class="pa-link" data-page="${Number(step.page)}">show</button>` : "";
    const work = step.result !== undefined ? ` <details class="pa-code"><summary>${step.result.length < 24 ? "= " + esc(step.result) : "show"}</summary><pre>${esc(step.code)}\n= ${esc(step.result)}</pre></details>` : "";
    return `<li data-kind="${esc(step.kind)}">${esc(step.label)}${where}${work}</li>`;
  }
  const how = steps => steps?.length ? `<details class="pa-how"><summary>How I found this · ${steps.length} ${steps.length === 1 ? "step" : "steps"}</summary><ol>${steps.map(stepRow).join("")}</ol></details>` : "";

  function calculations(list) {
    return list?.length ? `<details class="pa-how"><summary>Show the calculation</summary><ol>${list.map(c => stepRow({kind: "calculate", label: c.what, ...c})).join("")}</ol></details>` : "";
  }

  // An agent at work: its steps as they happen, then its text.
  function live(host) {
    host.innerHTML = `<div class="pa-live"><ol aria-live="polite"></ol><p class="pa-working"></p><div class="pa-text"></div></div>`;
    const list = host.querySelector("ol"), body = host.querySelector(".pa-text"), steps = [];
    const working = host.querySelector(".pa-working"), started = Date.now();
    let text = "", frame = 0;
    const tick = () => {
      const seconds = Math.round((Date.now() - started) / 1000);
      working.textContent = seconds < 5 ? "Working…" : `Working… ${seconds} s` + (seconds < 25 ? "" : ". Hard questions can take a minute or two.");
    };
    tick();
    const timer = setInterval(tick, 1000);
    const paint = () => { frame = 0; if (body.isConnected) renderSelectionAnswer(body, partial(text), false); };
    return {
      steps,
      on(event) {
        if (event.step) {
          steps.push(event.step);
          list.insertAdjacentHTML("beforeend", stepRow(event.step));
        } else if (event.reset) { text = ""; body.textContent = ""; }
        else if (event.text) { text += event.text; frame ||= requestAnimationFrame(paint); }
        working.hidden = !!text;
      },
      end() { cancelAnimationFrame(frame); clearInterval(timer); working.remove(); },
    };
  }

  async function render(parts) {
    const version = (parts[2] || "").match(/^\d{4}\.\d{4,5}(v\d{1,2})?$/)?.[0];
    const here = location.hash;
    if (!version) { location.replace("#/papers"); return; }
    document.title = "Read with an agent · Papers · GymHub";
    if (typeof setCrumbs === "function") setCrumbs([["Papers", "#/papers"], ["arXiv " + version, null]]);
    if (guestMode()) {
      view.innerHTML = `<section class="studio panel"><h2>Read this paper with an agent</h2><p>Sign in to ask questions about any arXiv paper and get answers with sources in the PDF.</p>
        <p><a class="button primary" href="/?signin=1${esc(here)}">Sign in</a> <a href="https://arxiv.org/abs/${version}" target="_blank" rel="noopener noreferrer">Open on arXiv ↗</a></p></section>`;
      return;
    }
    view.innerHTML = `<section class="studio panel"><p role="status">Opening the paper…</p></section>`;
    let info;
    try { info = await api("/api/papers/agent/" + version); }
    catch (error) {
      if (here !== location.hash) return;
      view.innerHTML = `<section class="studio panel"><h2>This paper did not open</h2><p role="alert">${esc(error.message)}</p>
        <p><button class="button" data-retry>Try again</button> <a href="#/papers">All papers</a></p></section>`;
      view.querySelector("[data-retry]").onclick = () => render(parts);
      return;
    }
    if (here !== location.hash) return;
    session(version, info);
  }

  function session(version, info) {
    const doc = read(version), ready = !!info.model;
    const page = new AbortController();
    state.disposers.push(() => { page.abort(); running?.abort(); });
    let running = null, selection = null, auditing = null, evidence = info.evidence, storageFailed = false;
    const save = () => {
      try { localStorage.setItem(key(version), JSON.stringify(doc)); storageFailed = false; }
      catch { storageFailed = true; }
      find("[data-storage]").hidden = !storageFailed;
    };
    document.title = info.title + " · Read with an agent · GymHub";
    if (typeof setCrumbs === "function") setCrumbs([["Papers", "#/papers"], [info.title, null]]);

    view.innerHTML = `<div class="studio pr-reader pa-reader">
      ${paperScroll.viewer()}
      <div class="pr-guide pa-guide">
        <header class="pa-head">
          <div><h1>${esc(info.title)}</h1><p class="muted small">${info.full && info.full !== info.title ? esc(info.full) + " · " : ""}${esc(info.authors || "")}${
            info.path ? ` · <a href="#/papers/${esc(info.path)}">Reading guide</a>` : ""}</p></div>
          <button class="button" data-open-paper>PDF</button>
        </header>
        <nav class="pa-nav" aria-label="Your reading plan"></nav>
        <p class="small" role="alert" data-storage hidden>This browser is not saving your session. Keep the tab open, or free some browser storage.</p>
        <div class="pa-page" tabindex="-1"></div>
        <section class="pa-thread" aria-label="Questions and answers"></section>
        <form class="pa-ask">
          <div class="pa-about" hidden></div>
          <div class="pa-row"><textarea rows="1" maxlength="2000" aria-label="Ask about this paper" placeholder="${ready ? "Ask about this paper or a selection" : "No model is set up on this board"}" ${ready ? "" : "disabled"}></textarea>
          <button class="button primary" ${ready ? "" : "disabled"}>Ask</button></div>
          <p class="small muted">${ready ? `${esc(info.model)} has the whole paper. Quotes are checked against the PDF; explanations can still be wrong.` : "You can still read the PDF here."}</p>
        </form>
      </div>
      <button class="pw-grip pw-pdf-grip" role="separator" aria-label="Resize PDF"></button>
    </div>`;
    doc.title = info.title;
    const root = view.querySelector(".pa-reader");
    const find = selector => root.querySelector(selector);
    const main = find(".pa-page"), thread = find(".pa-thread"), form = find(".pa-ask"), box = find("textarea"), guide = find(".pa-guide");
    window.scrollTo(0, 0);

    // ---- the PDF ----
    const viewer = paperScroll.bind(root, {title: info.title, guide: {version}});
    viewer.connect(() => [1, null], doc, save, debounce(save), page.signal, true, false, () => null);
    grip();
    root.addEventListener("click", event => {
      const target = event.target.closest("[data-page]");
      if (!target || !root.contains(target)) return;
      viewer.show(Number(target.dataset.page), target.dataset.quote || null);
    });
    document.addEventListener("selectionchange", debounce(() => {
      const picked = getSelection(), text = String(picked).replace(/\s+/g, " ").trim();
      const from = picked.anchorNode?.parentElement;
      if (text.length < 3 || !from || !root.contains(from) || from.closest("form,button")) return;
      const layer = from.closest(".ps-text");
      if (!layer && !from.closest(".pa-page,.pa-thread")) return;
      selection = {quote: text.slice(0, 4000), ...(layer?.dataset.page ? {page: Number(layer.dataset.page)} : {})};
      about();
    }, 250), {signal: page.signal});

    function debounce(run, ms = 300) {
      let timer;
      return () => { clearTimeout(timer); timer = setTimeout(() => { if (!page.signal.aborted) run(); }, ms); };
    }
    function grip() {
      const bar = find(".pw-pdf-grip"), stacked = matchMedia("(max-width: 799px)");
      const set = value => {
        doc.split = Math.min(68, Math.max(28, value || (stacked.matches ? 36 : 52)));
        root.style.setProperty("--pw-pdf", doc.split + "%");
        bar.setAttribute("aria-valuenow", Math.round(doc.split));
        bar.setAttribute("aria-valuemin", 28);
        bar.setAttribute("aria-valuemax", 68);
        bar.setAttribute("aria-orientation", stacked.matches ? "horizontal" : "vertical");
      };
      bar.onpointerdown = event => bar.setPointerCapture(event.pointerId);
      bar.onpointermove = event => {
        if (!bar.hasPointerCapture(event.pointerId)) return;
        const rect = root.getBoundingClientRect();
        set(100 * (stacked.matches ? (event.clientY - rect.top) / rect.height : (event.clientX - rect.left) / rect.width));
      };
      bar.onlostpointercapture = save;
      bar.onkeydown = event => {
        const move = {ArrowLeft: -3, ArrowUp: -3, ArrowRight: 3, ArrowDown: 3}[event.key];
        if (!move && event.key !== "Home") return;
        event.preventDefault();
        set(move ? doc.split + move : 0);
        save();
      };
      set(doc.split);
    }

    // ---- one request at a time ----
    const reader = () => ({arxiv: version, goal: doc.goal, background: doc.background, gaps: doc.stops.filter(s => s.gap).map(s => s.gap).slice(0, 8)});
    const stopOf = i => { const {title, page, quote, question} = doc.plan.stops[i]; return {title, page, quote, question}; };
    async function run(body, host, onEvent) {
      if (running) return null;
      const mine = running = new AbortController();
      const work = live(host);
      busy(true);
      if (host.matches("[data-work]")) host.scrollIntoView({block: "nearest"}); // on a phone it starts behind the question box
      try {
        const done = await request({...reader(), ...body}, event => (onEvent || work.on)(event, work), mine.signal);
        return {...done, steps: work.steps};
      } catch (error) {
        if (page.signal.aborted) return null;
        host.innerHTML = `<p class="pa-error" role="alert">${esc(mine.signal.aborted ? "Stopped." : error.message)}</p>`;
        return null;
      } finally {
        work.end();
        running = null;
        if (!page.signal.aborted) busy(false);
      }
    }
    function busy(on) {
      root.classList.toggle("pa-busy", on);
      const button = form.querySelector(".pa-row button");
      button.textContent = on ? "Stop" : "Ask";
      button.classList.toggle("primary", !on);
      for (const el of root.querySelectorAll("[data-needs-agent]")) el.disabled = on || !ready;
    }

    // ---- questions, kept with the part of the plan they were asked in ----
    const turns = () => doc.threads[doc.page] ||= [];
    function about() {
      const host = find(".pa-about");
      host.hidden = !selection;
      host.innerHTML = selection ? `<span>About${selection.page ? ` p. ${selection.page}` : ""}: “${esc(selection.quote.slice(0, 140))}${selection.quote.length > 140 ? "…" : ""}”</span>
        <button type="button" class="pa-link" data-explain data-needs-agent>Explain this</button><button type="button" class="pa-link" aria-label="Remove the selected text" data-clear>×</button>` : "";
      if (!selection) return;
      host.querySelector("[data-clear]").onclick = () => { selection = null; about(); };
      host.querySelector("[data-explain]").onclick = () => ask("Explain this passage in plain words. What does it mean and why does it matter here?");
      busy(!!running);
    }
    function answered(turn) {
      const el = document.createElement("article");
      el.className = "pa-turn";
      el.innerHTML = `<h3>${esc(turn.question)}</h3>${turn.about ? `<blockquote>${esc(turn.about)}</blockquote>` : ""}<div class="pa-answer"></div>${how(turn.steps)}`;
      write(el.querySelector(".pa-answer"), turn.text, turn.sources);
      return el;
    }
    function drawThread() {
      const list = turns();
      thread.replaceChildren(...list.map(answered));
      if (!list.length && ready && ["start", "overview"].includes(doc.page)) {
        thread.innerHTML = `<div class="pa-starters"><span class="muted small">Or just ask:</span>${STARTERS.map(q => `<button data-starter data-needs-agent>${esc(q)}</button>`).join("")}</div>`;
        for (const button of thread.querySelectorAll("button")) button.onclick = () => ask(button.textContent);
      }
    }
    async function ask(question) {
      if (running || !ready || !question.trim()) return;
      const where = doc.page, list = turns(), about_ = selection;
      thread.querySelector(".pa-starters")?.remove();
      const el = document.createElement("article");
      el.className = "pa-turn pa-new";
      el.innerHTML = `<h3>${esc(question)}</h3>${about_ ? `<blockquote>${esc(about_.quote.slice(0, 300))}</blockquote>` : ""}<div class="pa-answer"></div>`;
      room(el);
      thread.append(el);
      box.value = "";
      grow();
      selection = null;
      about();
      const i = Number(where);
      const answer = run({task: "ask", question, ...(about_ ? {selection: about_} : {}), ...(doc.plan?.stops[i] ? {stop: stopOf(i)} : {}),
        history: list.slice(-3).map(t => ({question: t.question, answer: t.text.replace(/\s?\[\[\d+\]\]/g, "").slice(0, 6000)}))}, el.querySelector(".pa-answer"));
      el.scrollIntoView({block: "start"});
      const done = await answer;
      if (!done) { if (!box.value) { box.value = question; grow(); } return; }
      const turn = {question, about: about_?.quote.slice(0, 300), text: done.text, sources: done.sources, steps: done.steps.filter(s => s.kind !== "read")};
      list.push(turn);
      if (list.length > 30) list.shift();
      save();
      if (doc.page !== where) return;
      if (!el.isConnected) return drawThread();
      const settled = answered(turn), stayed = Math.abs(el.getBoundingClientRect().top - guide.getBoundingClientRect().top) < 120;
      room(settled);
      el.replaceWith(settled);
      if (stayed) settled.scrollIntoView({block: "start"});
    }
    // The newest question has room under it to sit at the top, so a short answer does not move it when it arrives.
    function room(el) {
      for (const old of thread.children) old.style.minHeight = "";
      el.style.minHeight = Math.max(0, guide.clientHeight - find(".pa-nav").offsetHeight - form.offsetHeight) + "px";
    }
    function grow() { box.style.height = "auto"; box.style.height = Math.min(160, box.scrollHeight + 2) + "px"; }
    box.oninput = grow;
    box.onkeydown = event => { if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); form.requestSubmit(); } };
    form.onsubmit = event => { event.preventDefault(); if (running) running.abort(); else ask(box.value.trim()); };

    // ---- pages ----
    function nav() {
      const stops = doc.plan?.stops || [];
      const tab = (id, label, title, mark = "") => `<button data-go="${id}" ${doc.page === id ? 'aria-current="page"' : ""} title="${esc(title)}" aria-label="${esc(title)}" class="${mark}">${label}</button>`;
      find(".pa-nav").innerHTML = (doc.plan ? tab("overview", "Plan", "Your plan") + stops.map((s, i) => {
        const done = doc.stops[i]?.verdict === "got_it";
        return tab(String(i), done ? "✓" : i + 1, `${i + 1}. ${s.title}${done ? " (understood)" : ""}`, "pa-dot" + (done ? " done" : ""));
      }).join("") : tab("start", "Read", "Start reading")) + tab("evidence", "Evidence", "Check the paper’s evidence");
      for (const button of find(".pa-nav").querySelectorAll("button")) button.onclick = () => go(button.dataset.go, true);
    }
    function go(where, chosen) {
      doc.page = where; // work in progress goes on, and its result is kept
      save();
      nav();
      draw(chosen);
      drawThread();
      busy(!!running);
      if (chosen) { guide.scrollTop = 0; main.focus({preventScroll: true}); }
    }
    function draw(chosen) {
      if (doc.page === "evidence") return drawEvidence();
      if (!doc.plan) { doc.page = "start"; return drawStart(); }
      if (doc.plan.stops[doc.page]) return drawStop(Number(doc.page), chosen);
      doc.page = "overview";
      drawOverview();
    }

    function drawStart() {
      main.innerHTML = `<section class="pa-start"><h2>What do you want from this paper?</h2>
        <form><div class="pa-goals" role="radiogroup" aria-label="Your goal">${GOALS.map(([id, title, text]) => `<label><input type="radio" name="goal" value="${id}" ${doc.goal === id ? "checked" : ""}><b>${title}</b><small>${text}</small></label>`).join("")}</div>
        <label class="pa-known"><b>What do you already know?</b> <span class="muted small">Optional. The plan skips it.</span>
          <textarea rows="2" maxlength="1000" placeholder="For example: I use transformers, but I have never written GPU code">${esc(doc.background)}</textarea></label>
        <button class="button primary" data-needs-agent>Plan my reading</button> <span class="muted small">3 to 5 ideas, each tied to a passage. About a minute to prepare.</span></form>
        <div data-work></div></section>`;
      main.querySelector("form").onsubmit = async event => {
        event.preventDefault();
        doc.goal = main.querySelector("[name=goal]:checked").value;
        doc.background = main.querySelector("textarea").value.trim();
        save();
        const done = await run({task: "plan"}, main.querySelector("[data-work]"));
        if (!done) return;
        doc.plan = done.plan;
        doc.stops = done.plan.stops.map(() => ({}));
        doc.threads = {overview: doc.threads.start || [], ...(doc.threads.evidence ? {evidence: doc.threads.evidence} : {})};
        doc.at = Date.now();
        go("overview", true);
      };
      busy(!!running);
    }

    function drawOverview() {
      const {gist, know_first: first, stops} = doc.plan;
      const next = stops.findIndex((_, i) => doc.stops[i]?.verdict !== "got_it");
      const understood = doc.stops.filter(s => s.verdict === "got_it").length;
      const recall = Date.now() - doc.at > .8 * DAY ? doc.stops.findIndex(s => s.verdict === "got_it" && Date.now() - s.at > .8 * DAY) : -1;
      main.innerHTML = `<section><h2>${understood === stops.length ? "You can explain this paper" : understood ? `${understood} of ${stops.length} ideas understood` : "Your plan"}</h2>
        <p class="pa-gist">${esc(gist)}</p>
        ${understood ? "" : `<p class="muted small">${stops.length} ideas, about ${stops.reduce((sum, s) => sum + s.minutes, 0)} minutes. Start with the first, or pick any.</p>`}
        ${recall >= 0 ? `<div class="pa-card pa-recall"><b>Before you go on: can you still explain this?</b><p>${esc(stops[recall].title)}</p><button class="button" data-recall="${recall}">Try from memory</button></div>` : ""}
        ${first.length && !understood ? `<details class="pa-first"><summary>Good to know first: ${esc(first.map(t => t.term).join(", "))}</summary><dl>${first.map(t => `<dt>${esc(t.term)}</dt><dd>${esc(t.plain)}</dd>`).join("")}</dl></details>` : ""}
        <ol class="pa-stops">${stops.map((s, i) => { const seen = doc.stops[i] || {}; return `<li class="${seen.verdict === "got_it" ? "done" : ""}"><button data-stop="${i}"><b>${i + 1}. ${esc(s.title)}</b><small>${esc(s.why)}</small>
          ${seen.gap ? `<small class="pa-gap">Still open: ${esc(seen.gap)}</small>` : ""}</button><span class="muted small">${seen.verdict === "got_it" ? "Understood" : seen.verdict ? "Try again" : s.minutes + " min"}</span></li>`; }).join("")}</ol>
        <p>${next >= 0 ? `<button class="button primary" data-stop="${next}">${understood || doc.stops.some(s => s.lesson) ? "Continue" : "Start"}: ${esc(stops[next].title)}</button>`
          : `<button class="button primary" data-evidence>Now check the evidence</button>`}
          <button class="pa-link" data-replan>Change my goal</button></p></section>`;
      for (const button of main.querySelectorAll("[data-stop]")) button.onclick = () => go(button.dataset.stop, true);
      main.querySelector("[data-evidence]")?.addEventListener("click", () => go("evidence", true));
      main.querySelector("[data-recall]")?.addEventListener("click", event => {
        const i = Number(event.target.dataset.recall);
        doc.stops[i] = {...doc.stops[i], verdict: null, feedback: null, recall: true};
        go(String(i), true);
      });
      main.querySelector("[data-replan]").onclick = event => {
        // The old plan and its answers go away: ask on the button itself.
        if (event.target.dataset.sure) { doc.plan = null; doc.stops = []; doc.threads = doc.threads.evidence ? {evidence: doc.threads.evidence} : {}; go("start", true); return; }
        event.target.dataset.sure = "1";
        event.target.textContent = "Replace this plan and its answers?";
      };
    }

    function drawStop(i, chosen) {
      const stop = doc.plan.stops[i], seen = doc.stops[i] ||= {};
      main.innerHTML = `<section class="pa-stop"><p class="muted small">Idea ${i + 1} of ${doc.plan.stops.length} · ${chip({...stop, ok: true})}</p><h2>${esc(stop.title)}</h2>
        <div data-lesson></div><div data-check></div></section>`;
      if (chosen) viewer.align(stop.page, stop.quote);
      const host = main.querySelector("[data-lesson]");
      if (seen.recall) host.innerHTML = `<p class="muted">The explanation is hidden. Explain it from memory first.</p>`;
      else if (seen.lesson) lesson();
      else if (chosen && ready && !running) teach();
      else {
        host.innerHTML = `<button class="button primary" data-needs-agent>Explain this idea</button>`;
        host.firstChild.onclick = teach;
      }
      check(seen.lesson || seen.recall);

      function lesson() {
        write(host, seen.lesson.text, seen.lesson.sources);
        host.insertAdjacentHTML("beforeend", how(seen.lesson.steps));
      }
      async function teach() {
        const done = await run({task: "teach", stop: stopOf(i), earlier: doc.plan.stops.filter((_, n) => n < i && doc.stops[n]?.lesson).map(s => s.title).slice(-6)}, host);
        if (!done) {
          if (doc.page === String(i) && !page.signal.aborted) {
            host.insertAdjacentHTML("beforeend", `<button class="button" data-needs-agent>Try again</button>`);
            host.lastChild.onclick = teach;
          }
          return;
        }
        seen.lesson = {text: done.text, sources: done.sources, steps: done.steps.filter(s => s.kind !== "read")};
        doc.at = Date.now();
        save();
        if (doc.page !== String(i)) return;
        if (!host.isConnected) return draw(false);
        lesson();
        check(true);
      }
      function check(show) {
        const slot = main.querySelector("[data-check]"), f = seen.feedback, got = f?.verdict === "got_it";
        if (!show) { slot.innerHTML = ""; return; }
        const next = i + 1 < doc.plan.stops.length ? String(i + 1) : "overview";
        const question = f && !got && f.next ? f.next : stop.question;
        slot.innerHTML = `${f ? `<div class="pa-feedback ${f.verdict}" role="status"><b>${VERDICTS[f.verdict]}</b>
            ${f.right ? `<p>${esc(f.right)}</p>` : ""}${f.gap ? `<p><strong>What’s missing:</strong> ${esc(f.gap)} ${f.look ? chip({...f.look, ok: true}) : ""}</p>` : ""}
            ${got && f.next ? `<p class="muted">To take it further: ${esc(f.next)}</p>` : ""}</div>` : ""}
          ${got ? "" : `<form class="pa-card"><label><b>${f ? "Try this next" : "Explain it back"}</b><span data-question></span>
            <textarea rows="4" maxlength="4000" placeholder="A few sentences in your own words. Rough is fine." ${ready ? "" : "disabled"}>${esc(seen.draft || "")}</textarea></label>
            <button class="button primary" data-needs-agent>Check my explanation</button></form>`}
          <div data-work></div>
          <p><button class="button ${got ? "primary" : ""}" data-next>${next === "overview" ? "Back to the plan" : got ? "Next: " + esc(doc.plan.stops[i + 1].title) : "Skip to the next idea"}</button></p>`;
        slot.querySelector("[data-next]").onclick = () => go(next, true);
        const text = slot.querySelector("textarea");
        if (text) {
          renderSelectionAnswer(slot.querySelector("[data-question]"), question, true);
          text.oninput = () => { seen.draft = text.value; saveSoon(); };
          slot.querySelector("form").onsubmit = async event => {
            event.preventDefault();
            const answer = text.value.trim();
            if (answer.length < 3) { text.focus(); return; }
            const done = await run({task: "check", stop: stopOf(i), answer, question}, slot.querySelector("[data-work]"));
            if (!done) return;
            const {feedback} = done;
            Object.assign(seen, {feedback, verdict: feedback.verdict, at: Date.now(), draft: ""});
            if (feedback.verdict === "got_it") seen.gap = null; else seen.gap = feedback.idea || stop.title;
            const wasHidden = seen.recall;
            seen.recall = false;
            doc.at = Date.now();
            save();
            nav();
            if (doc.page !== String(i)) return;
            if (!slot.isConnected) return draw(false);
            if (wasHidden && seen.lesson) lesson();
            check(true);
            slot.scrollIntoView({block: "nearest"});
          };
        }
        busy(!!running);
      }
    }
    const saveSoon = debounce(save);

    function drawEvidence() {
      const team = [["Numbers", "recomputes the results"], ["Comparisons", "checks baselines and samples"], ["Skeptic", "argues the other side"], ["Editor", "settles disagreements"]];
      if (auditing) { main.replaceChildren(auditing); return; }
      if (!evidence) {
        main.innerHTML = `<section><h2>How far can you trust the results?</h2><p>Three agents read the paper separately. An editor then compares what they found. Every point links to its passage, and each quote is checked against the PDF.</p>
          <p><button class="button primary" data-check-evidence data-needs-agent>Check the evidence</button> <span class="muted small">One to three minutes. The result is shared with everyone who reads this paper.</span></p>
          <div class="pa-team" hidden>${team.map(([name, text]) => `<section data-agent="${name}"><b>${name}</b><small class="muted">${text}</small><ol></ol></section>`).join("")}</div><div data-work></div></section>`;
        const start = main.querySelector("[data-check-evidence]");
        start.onclick = () => audit(false);
        busy(!!running);
        return;
      }
      const when = new Date(evidence.at * 1000).toLocaleDateString(undefined, {year: "numeric", month: "short", day: "numeric"});
      main.innerHTML = `<section><h2>How far can you trust the results?</h2><p class="pa-gist">${esc(evidence.summary)}</p>
        <ul class="pa-claims">${evidence.rows.map(row => `<li class="${esc(row.verdict)}"><p><span class="pa-verdict">${EVIDENCE[row.verdict]}</span> <b>${esc(row.claim)}</b></p><p>${esc(row.why)} ${row.sources.map(chip).join(" ")}</p>
          ${calculations(row.calculations)}<button class="pa-link" data-discuss>Ask about this</button></li>`).join("")}</ul>
        ${evidence.settle_it ? `<p><b>What would settle it:</b> ${esc(evidence.settle_it)}</p>` : ""}
        <p class="muted small">Written by AI agents (${esc(evidence.model || "")}) on ${esc(when)}${evidence.incomplete ? "; one of them did not finish" : ""}. They read only the paper and did not rerun its experiments.
          ${state.me?.user?.is_admin ? `<button class="pa-link" data-again data-needs-agent>Check again</button>` : ""}</p><div data-work></div></section>`;
      main.querySelectorAll("[data-discuss]").forEach((button, n) => button.onclick = () => {
        const row = evidence.rows[n];
        selection = {quote: `${EVIDENCE[row.verdict]}: ${row.claim} ${row.why}`.slice(0, 4000)};
        about();
        box.focus();
      });
      main.querySelector("[data-again]")?.addEventListener("click", () => { const old = evidence; evidence = null; drawEvidence(); audit(true, old); });
      busy(!!running);
    }
    async function audit(again, old) {
      const start = main.querySelector("[data-check-evidence]"), team = main.querySelector(".pa-team");
      auditing = main.firstElementChild;
      start.closest("p").hidden = true;
      team.hidden = false;
      const done = await run({task: "audit", again}, main.querySelector("[data-work]"), event => {
        const list = event.step && team.querySelector(`[data-agent="${CSS.escape(event.step.agent)}"] ol`);
        if (list) list.insertAdjacentHTML("beforeend", stepRow(event.step));
      });
      auditing = null;
      if (done) evidence = done.audit; else if (old) evidence = old;
      if (page.signal.aborted || doc.page !== "evidence") return;
      if (done) drawEvidence();
      else start.closest("p").hidden = false;
    }

    nav();
    draw(false);
    drawThread();
    busy(false);
  }

  // Papers with a plan in this browser, for the library.
  function recent() {
    const mine = key(""), found = [];
    try {
      for (const name of Object.keys(localStorage)) if (name.startsWith(mine)) {
        const version = name.slice(mine.length), doc = read(version);
        if (doc.plan && doc.title) found.push({version, doc});
      }
    } catch {}
    if (!found.length) return "";
    return `<p class="small">Continue with the agent: ${found.sort((a, b) => b.doc.at - a.doc.at).slice(0, 4).map(({version, doc}) =>
      `<a href="${href(esc(version))}">${esc(doc.title)}</a> <span class="muted">${doc.stops.filter(s => s.verdict === "got_it").length} of ${doc.plan.stops.length}</span>`).join(" · ")}</p>`;
  }

  // The way in from a paper's own page.
  function link(paper) {
    if (guestMode() || !available() || !paper.arxiv) return "";
    return `<p class="pa-entry"><a class="button primary" href="${href(esc(paper.guide?.version || paper.arxiv))}">Read it with an agent</a>
      <span class="muted small">It plans around your goal, answers from the whole paper and checks the evidence.</span></p>`;
  }
  const idIn = text => text.match(/(?:^|[^\d.])(\d{4}\.\d{4,5}(?:v\d{1,2})?)(?![\d])/)?.[1];
  return {render, link, recent, href, idIn, available};
})();
