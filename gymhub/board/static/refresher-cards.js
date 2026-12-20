// Shadow DOM keeps form submissions, editor shortcuts and course styles out of the reference.
const styles = new URL("./refresher-cards.css", import.meta.url);
const languages = {python:"Python", cpp:"C++", rust:"Rust"};
const normalize = s => s.toLowerCase().replace(/[-–‑_]/g, " ").trim();

export function mount(panel, library, {gym, slug, topic, suggested, fixedLanguage}, language) {
  const cards = new Map();
  for (const group of library.sections) {
    for (const [id, card] of Object.entries(group.cards)) cards.set(id, {...card, group:group.title, lesson:card.lesson || group.lesson});
  }
  // Single-exercise cards use the catalog slug. Shared cards have explicit assignments.
  if (!topic && cards.has(slug)) topic = slug;
  const host = document.createElement("section");
  host.setAttribute("embedded", "");
  const root = host.attachShadow({mode:"open"});
  root.innerHTML = `<link rel="stylesheet" href="${styles}">
    <header>
      <div><strong>${esc(library.title)}</strong><button type="button" aria-label="Close quick refresher">Close ×</button></div>
      <input type="search" aria-label="Search all topics" placeholder="${esc(library.placeholder)}" autocomplete="off" spellcheck="false">
      <nav aria-label="Reference topics">
        <button type="button" data-action="home">This exercise</button>
        <button type="button" data-action="browse">All topics</button>
        ${library.tensors ? '<button type="button" data-action="tensors">NumPy &amp; PyTorch</button>' : ""}
      </nav>
    </header>
    <main></main>`;
  const input = root.querySelector("input");
  const main = root.querySelector("main");
  const home = root.querySelector("[data-action=home]");
  const browse = root.querySelector("[data-action=browse]");
  home.hidden = !topic;
  root.querySelector("header button").onclick = () => panel.close();
  root.addEventListener("keydown", event => event.stopPropagation());
  const tensors = root.querySelector("[data-action=tensors]");
  if (tensors) {
    let sheet;
    tensors.onclick = async () => {
      try {
        await import("./tensor-refresher.js");
      } catch {
        tensors.textContent = "Retry NumPy & PyTorch";
        return;
      }
      if (!host.isConnected || !panel.open) return;
      if (!sheet) {
        sheet = document.createElement("tensor-refresher");
        sheet.setAttribute("embedded", "");
        sheet.courseTitle = library.title;
        sheet.backToCourse = () => {
          panel.replaceChildren(host);
          panel.scrollTop = 0;
          tensors.focus({preventScroll:true});
        };
      }
      panel.replaceChildren(sheet);
      panel.scrollTop = 0;
      if (!smallScreen()) sheet.shadowRoot.querySelector("input").focus({preventScroll:true});
    };
  }

  function setLanguage(lang) {
    language = fixedLanguage || (Object.hasOwn(languages, lang) ? lang : "python");
    const select = main.querySelector("select");
    if (!select) return;
    select.value = language;
    main.querySelector(".syntax code").textContent = library.tools[select.dataset.tool][language];
  }
  function reset(mode) {
    panel.scrollTop = 0;
    home.setAttribute("aria-pressed", mode === "home");
    browse.setAttribute("aria-pressed", mode === "browse");
    if (mode !== "search") input.value = "";
  }
  function show(id, focus = true) {
    const card = cards.get(id);
    reset(id === topic ? "home" : "topic");
    const {group, lesson, title, rule, trace, pitfall, cost, steps, tool} = card;
    // A related topic could reveal the choice the learner is meant to make.
    const related = id === topic && suggested ? [] : card.related || [];
    main.innerHTML = `<article>
      <small>${esc(group)}</small>
      <h2 tabindex="-1">${esc(title)}</h2>
      <p>${esc(rule)}</p>
      <pre><code>${esc(trace)}</code></pre>
      ${cost ? `<p class="cost">${esc(cost)}</p>` : ""}
      <p class="watch"><b>Watch for</b> ${esc(pitfall)}</p>
      ${card.review ? `<details><summary>Review the method</summary><pre><code>${esc(card.review)}</code></pre></details>` : ""}
      ${card.python ? `<div class="syntax"><b>Python${card.python.includes("np.") ? " · NumPy" : ""}</b><pre><code>${esc(card.python)}</code></pre></div>` : ""}
      ${id === topic && suggested ? `<button type="button" class="suggest" data-card="${esc(suggested)}">${esc(library.reveal)} →</button>` : ""}
      ${steps ? `<details><summary>Pseudocode</summary><pre><code>${esc(steps)}</code></pre></details>` : ""}
      ${tool ? `<div class="syntax"><label>${esc(library.tools[tool].title)}
        <select aria-label="Reference language" data-tool="${esc(tool)}" ${fixedLanguage ? "disabled" : ""}>
          ${Object.entries(languages).map(([value,label]) => `<option value="${value}">${label}</option>`).join("")}
        </select></label><pre><code></code></pre></div>` : ""}
      ${related.length ? `<nav aria-label="Compare topics">${related.map(other =>
        `<button type="button" data-card="${esc(other)}">${esc(cards.get(other).title)} →</button>`).join("")}</nav>` : ""}
      ${lesson ? `<a target="_blank" rel="noopener" href="${esc(quickRefresher.href(courseHref(gym, lesson)))}">Open ${esc(group)} lesson ↗</a>` : ""}
    </article>`;
    setLanguage(language);
    if (tool) main.querySelector("select").onchange = e => setLanguage(e.target.value);
    if (focus) main.querySelector("h2").focus({preventScroll:true});
  }
  function list() {
    const query = normalize(input.value);
    reset(query ? "search" : "browse");
    const row = ([id,card]) => `<button type="button" class="result" data-card="${esc(id)}">${esc(card.title)}<span aria-hidden="true">→</span></button>`;
    if (query) {
      const words = query.split(/\s+/);
      const results = [...cards].filter(([,card]) => {
        const haystack = normalize([card.title, card.aliases, card.rule, card.tool, card.group, card.python, card.trace].join(" "));
        return words.every(word => haystack.includes(word));
      });
      const score = ([,card]) => normalize(card.title).startsWith(query) ? 2 : Number(normalize(card.title).includes(query));
      results.sort((a,b) => score(b) - score(a));
      main.innerHTML = results.length ? results.map(row).join("") :
        '<p role="status">No matches. Try fewer words or browse all topics.</p>';
    } else {
      main.innerHTML = library.sections.map(group => {
        const entries = Object.keys(group.cards).map(id => row([id, cards.get(id)])).join("");
        if (library.sections.length === 1) return `<section><h3>${esc(group.title)}</h3>${entries}</section>`;
        return `<details class="chapter" ${cards.get(topic)?.group === group.title ? "open" : ""}>
          <summary>${esc(group.title)}</summary>${entries}</details>`;
      }).join("");
    }
  }
  const start = focus => topic ? show(topic, focus) : list();
  home.onclick = () => start(true);
  browse.onclick = () => { input.value = ""; list(); };
  input.oninput = () => normalize(input.value) ? list() : start(false);
  input.onkeydown = event => {
    if (event.key === "Enter" && !event.isComposing) main.querySelector(".result")?.click();
  };
  main.onclick = event => {
    const button = event.target.closest("[data-card]");
    if (button) show(button.dataset.card);
  };
  start(false);
  panel.replaceChildren(host);
  return setLanguage;
}
