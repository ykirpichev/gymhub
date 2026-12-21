"use strict";

// Notebook data stays separate from progress, public catalog and tutor prompts.
const paperStudy = (() => {
  const enabled = paper => !!paper.guide;
  const guestPrefix = "gymhub:guest:v1:paper-study:";
  const accountPrefix = "gymhub:paper-study:v1:";
  const guest = () => document.body.classList.contains("guest-mode");
  const key = id => guest() ? guestPrefix + id :
    accountPrefix + JSON.stringify([state.me?.user?.uid,id]);
  const modes = ["skim","understand","master","quick"];
  const newId = () => crypto.getRandomValues(new Uint32Array(4)).join("-");
  const memory = new Map();
  function read(id) {
    const name = key(id);
    try {
      const doc = memory.get(name) || JSON.parse(localStorage.getItem(name));
      if (doc && modes.includes(doc.mode) && Array.isArray(doc.notes)) return doc;
    } catch {}
    return {mode:"master", notes:[]};
  }
  function save(id,doc) {
    const name = key(id);
    try { localStorage.setItem(name,JSON.stringify(doc)); memory.delete(name); return true; }
    catch { memory.set(name,doc); return false; }
  }
  function href(id,mode,step) {
    return "#/papers/" + id + "/" + mode + (step ? "/" + encodeURIComponent(step) : "");
  }
  function library() {
    // Include unlisted on-demand paths without exposing them in the public catalog.
    const names = new Set(memory.keys());
    try { for (const name of Object.keys(localStorage)) names.add(name); } catch {}
    const rows = [];
    const prefix = guest() ? guestPrefix : accountPrefix;
    for (const name of names) {
      if (!name.startsWith(prefix)) continue;
      const suffix = name.slice(prefix.length);
      let id;
      try { id = guest() ? suffix : JSON.parse(suffix)[1]; } catch { continue; }
      if (typeof id !== "string" || !/^[a-z0-9][a-z0-9-]*$/.test(id) || name !== key(id)) continue;
      const doc = read(id);
      if (doc.time) rows.push({...doc,id});
    }
    if (!rows.length) return "";
    rows.sort((a,b) => b.time-a.time);
    const link = d => `<a href="${href(d.id,d.mode,d.step)}">
      <span><b>${esc(d.title || (d.id==="flash-attention" ? "FlashAttention" : d.id==="loopserve" ? "LoopServe" : d.id))}</b>${d.saved ? " · Saved for later" : ""}
        <small>${esc(d.label)} · ${d.notes.length} notebook item${d.notes.length===1 ? "" : "s"}</small></span>
      <time>${new Date(d.time).toLocaleDateString(undefined,{month:"short",day:"numeric"})}</time>
    </a>`;
    return `<section class="panel ps-history"><h2>Continue reading</h2>
      ${rows.slice(0,3).map(link).join("")}
      ${rows.length>3 ? `<details><summary>Earlier papers (${rows.length-3})</summary>${rows.slice(3).map(link).join("")}</details>` : ""}
    </section>`;
  }
  function controls() {
    return `<div class="ps-tools">
      <button data-companion>Reading companion</button>
      <button data-notebook>Notebook</button>
      <button data-bookmark>Save for later</button>
      <small class="muted">Select guide or PDF text to highlight, add a note or ask a question.</small>
      <span role="status" class="small muted"></span>
    </div>
    <dialog class="ps-dialog" aria-labelledby="ps-title">
      <header><h2 id="ps-title"></h2><button aria-label="Close" data-close-study>×</button></header>
      <section></section>
    </dialog>`;
  }

  // A text layer over the rasterized PDF lets the same selection and range
  // code handle excerpts from either side of the workspace.
  async function pdfText(source, viewport) {
    if (!source.getTextContent) return;
    const {items} = await source.getTextContent();
    const layer = document.createElement("div");
    layer.className = "ps-text";
    const measure = document.createElement("canvas").getContext("2d");
    measure.font = "100px serif";
    for (const item of items) {
      if (!item.str || !item.height || !item.width) continue;
      const [x,y] = viewport.convertToViewportPoint(item.transform[4],item.transform[5]);
      const height = item.height * viewport.scale;
      const scale = 100 * item.width / item.height / measure.measureText(item.str).width;
      const span = document.createElement("span");
      span.textContent = item.str;
      span.style.cssText = `left:${100*x/viewport.width}%;top:${100*(y-.85*height)/viewport.height}%;font-size:${100*height/viewport.width}cqw;transform:scaleX(${scale})`;
      layer.append(span);
      if (item.hasEOL) layer.append(document.createTextNode("\n"));
    }
    return layer;
  }

  // Offsets are local to a stable passage, never the entire page. If the
  // renderer changes, use an unambiguous quote or leave the original in Notes.
  function restore(host,note) {
    if (!host || !note.raw) return;
    const text = host.textContent;
    let offset = note.offset;
    if (!text.startsWith(note.raw,offset)) {
      offset = text.indexOf(note.raw);
      if (offset < 0 || offset !== text.lastIndexOf(note.raw)) return;
    }
    const walker = document.createTreeWalker(host,NodeFilter.SHOW_TEXT);
    const range = new Range();
    let cursor = 0, started = false;
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (!started && cursor + node.length > offset) {
        range.setStart(node,offset-cursor);
        started = true;
      }
      if (started && cursor + node.length >= offset + note.raw.length) {
        range.setEnd(node,offset+note.raw.length-cursor);
        return range;
      }
      cursor += node.length;
    }
  }

  const actions = ["Explain simply","Numerical example","Derive step by step","Prerequisites","Challenge the claim","Show code"];
  function explain(paper, worked) {
    const g = paper.guide, lab = g.experiment;
    if (lab) {
      const problem = paper.steps.find(s=>s.id==="problem");
      const steps = lab.steps.split("|").map((line,i)=>(i+1)+". "+line).join("\n");
      return [
        [lab.page,g.idea],
        [lab.page,worked.example],
        [lab.page,steps + "\n\n" + worked.outputs],
        lab.planning && problem ? [problem.read?.[0]?.[1] || lab.page,problem.aid] : [lab.page,lab.concept],
        [g.page,g.limit + "\n\n" + g.takeaway],
        [lab.page,worked.code]
      ];
    }
    return paper.id === "flash-attention" ? [
      [5,paper.guide.idea],
      [5,"Suppose two blocks have the same maximum score. The first has mass 2 and output 4, the second mass 1 and output 10. Their combined output is (2 × 4 + 1 × 10) / 3 = 6. A simple average gives 7 because it ignores mass."],
      [5,"1. Choose the larger block maximum M.\n2. Rewrite exp(s − M) as exp(s − m) × exp(m − M).\n3. Multiply each block’s mass and weighted sum by exp(m − M).\n4. Divide the combined weighted sum by the combined mass."],
      [4,"A query scores each key. Softmax turns the scores into weights that sum to one. The output is a weighted sum of values. HBM is large GPU memory. SRAM is smaller, faster memory where the kernel works on each tile."],
      [6,paper.guide.limit + " Compare end-to-end training at the same batch size and precision before extrapolating from Figure 2."],
      [5,"# Merge two scalar block summaries\nfrom math import exp\n\ndef merge(a, b):\n    M = max(a[0], b[0])\n    w = [mass * exp(m - M) for m, mass, out in (a, b)]\n    return (w[0]*a[2] + w[1]*b[2]) / sum(w)\n\nprint(merge((0, 2, 4), (0, 1, 10)))  # 6.0"]
    ] : [
      [4,paper.guide.idea],
      [4,"Give A two passes and B five. With two slots, A finishes after wave 2. Waiting for B wastes three slot-steps. If C needs three passes, it can take A’s slot in waves 3–5 once A’s exit and cache updates are committed."],
      [7,"1. Collect the results of the previous wave.\n2. Commit exits and advance continuing tokens.\n3. Update cache mappings according to the model policy.\n4. Pack the next wave from the ready steps. A slot can now serve a different request."],
      [4,"A looped model can reuse the same weights several times for one token. A wave runs one pass for each occupied slot. The key/value cache holds state for later attention, so the server must know which token and pass produced each entry."],
      [11,paper.guide.limit + " Compare the same exit policy on both schedulers and record the cost of checking exits on different workloads."],
      [7,"# Toy scheduler with two slots, no cache or host costs\nfrom collections import deque\n\nqueue = deque([2, 5, 3, 1])\nslots = []\nwaves = 0\nwhile queue or slots:\n    while queue and len(slots) < 2:\n        slots.append(queue.popleft())\n    slots = [n - 1 for n in slots if n > 1]\n    waves += 1\nprint(waves)  # 6"]
    ];
  }

  function companion(host, paper, step, selection, go, signal, worked, topic) {
    const g = paper.guide;
    const gym = state.me?.plan_agent ? undefined : paper.course;
    const available = !guest() && studyPlans.canAsk(gym);
    const sources = (step?.claims || []).map(([claim,n,quote]) =>
      `Authors, p. ${n}: ${claim}${quote ? " — " + quote : ""}`);
    const pages = new Set([...(step?.read || []).map(r=>r[1]),...(step?.claims || []).map(c=>c[1])]);
    if (selection?.page) pages.add(selection.page);
    if (!step) pages.add(g.page);
    if (worked) pages.add(g.experiment.page);
    const context = [paper.full + " · arXiv " + g.version,
      selection?.quote && "Selected text" + (selection.page ? " on p. " + selection.page : "") + ": " + selection.quote,
      worked && "GymHub illustration only, related to p. "+g.experiment.page+": "+g.experiment.concept+"\n"+worked.example,
      step ? "GymHub guide, "+step.title+": "+step.aid : "GymHub overview: "+g.idea,
      ...sources, !step && "Reported result, p. "+g.page+": "+g.result,
      !step && "GymHub interpretation: "+g.limit].filter(Boolean).join("\n\n").slice(0,16000);
    host.innerHTML = `<p class="paper-tag">${esc(paper.title)} · ${esc(step?.title || "Overview")}</p>
      ${selection ? `<blockquote>${esc(selection.quote)}</blockquote>` : ""}
      <div class="ps-actions">${actions.map((label,i)=>`<button data-topic="${i}">${label}</button>`).join("")}</div>
      <div class="ps-example"></div>
      ${available ? `<h3>Ask AI about this passage</h3><details><summary>Review context sent to the tutor</summary><pre>${esc(context)}</pre></details>
        <div class="ps-log" role="log"></div>
        <form><textarea rows="3" maxlength="2000" required aria-label="Question for the paper tutor"></textarea>
        <small>Sending shares the context above, your question and up to four previous exchanges with your chosen model. Normal AI usage limits apply.</small>
        <button class="primary">Send question</button><span role="status"></span></form>`
        : '<p class="muted small">These examples work offline. Custom AI questions require an account with tutor access for this paper.</p>'}`;
    const input = host.querySelector("textarea"), answers = explain(paper,worked);
    if (step && g.short[step.id]) {
      answers[0] = [step.read?.[0]?.[1] || g.page, g.short[step.id][1]];
    }
    function cite(target,n) {
      const button = document.createElement("button");
      button.textContent = "View p. " + n;
      button.onclick = () => go(n);
      target.append(button);
    }
    const topics = [...host.querySelectorAll("[data-topic]")];
    topics.forEach((button,i) => button.onclick = () => {
      topics.forEach(el => el.setAttribute("aria-pressed",String(el===button)));
      const [n,answer] = answers[i];
      const example = host.querySelector(".ps-example");
      example.innerHTML = `<small>GymHub · ${i===5 ? "Illustrative Python" : "Reading guide"}</small>
        <pre${i===5 ? " data-code" : ""}>${esc(answer)}</pre>`;
      cite(example,n);
      if (input && (!input.value || input.dataset.preset === input.value)) {
        input.value = input.dataset.preset = actions[i] + " for " + (selection ? "the selected passage." : "this section.");
      }
    });
    topics[topic].click();
    if (!available) return;
    const history = [];
    const form = host.querySelector("form"), send = form.querySelector("button"), status = form.querySelector("span");
    form.onsubmit = async event => {
      event.preventDefault();
      const question = input.value.trim();
      if (!question || send.disabled) return;
      const log = host.querySelector(".ps-log");
      const row = document.createElement("article");
      row.innerHTML = `<b>${esc(question)}</b><p class="paper-tag">AI response</p><div></div>`;
      const reply = row.querySelector("div");
      log.append(row);
      send.disabled = input.readOnly = true;
      status.textContent = "Thinking…";
      try {
        const answer = await studyPlans.tutorReply({selection:true, paper:paper.id, gym, context, question, history:history.slice(-4)},
          partial => renderSelectionAnswer(reply,partial,false),signal,
          seconds => status.textContent = "Retrying in "+seconds+"s");
        if (signal.aborted) return;
        renderSelectionAnswer(reply,answer,true);
        for (const n of pages) cite(row,n);
        history.push({question,answer:answer.slice(0,4000)});
        status.textContent = input.value = "";
        row.scrollIntoView({block:"nearest"});
      } catch(error) {
        row.remove();
        status.textContent = error.message;
      } finally { send.disabled = input.readOnly = false; }
    };
  }

  let detach;
  function bind(root,paper,viewer,parts) {
    detach?.();
    const life = new AbortController();
    const {signal} = life;
    const mode = paper.legacy ? "quick" : paper.mode;
    const id = paper.id;
    const doc = read(id);
    const find = selector => root.querySelector(selector);
    const tools = find(".ps-tools");
    const status = tools.querySelector("[role=status]");
    const modal = find(".ps-dialog");
    const host = modal.querySelector("section");
    const notebook = find("[data-notebook]"), bookmark = find("[data-bookmark]");
    const guide = find(".pr-guide");
    const pdf = find(".pr-pdf");
    const bar = document.createElement("div");
    bar.className = "ps-select";
    bar.hidden = true;
    bar.innerHTML = '<button>Highlight</button><button>Add note</button><button>Ask</button>';
    root.append(bar);
    let draft, request;
    function cleanup() {
      life.abort();
      request?.abort();
      CSS.highlights?.delete("paper-notes");
      if (detach === cleanup) detach = null;
    }
    detach = cleanup;
    state.disposers.push(cleanup);
    guide.dataset.paperSelection = "";
    const current = () => paper.steps.find(s=>s.id===find(".paper-step[open]")?.dataset.id);
    function persist(message="") {
      status.textContent = save(id,doc) ? message : "Storage unavailable. Changes last until reload.";
      notebook.textContent = "Notebook (" + doc.notes.length + ")";
      bookmark.textContent = doc.saved ? "✓ Saved for later" : "Save for later";
      bookmark.setAttribute("aria-pressed",String(!!doc.saved));
    }
    function visit(step = current()) {
      if (guest()) {
        const url = "/?signin=1" + href(id, mode, step?.id);
        for (const link of document.querySelectorAll("#user .button, [data-paper-signin]")) link.href = url;
      }
      Object.assign(doc,{title:paper.title,time:Date.now(),mode,step:step?.id,label:step?.title || (mode==="skim" ? "Overview" : "Full guide")});
      persist();
    }
    visit();
    for (const section of root.querySelectorAll(".paper-step")) {
      section.addEventListener("toggle",()=>{
        if (!root.isConnected || !section.open) return;
        visit(paper.steps.find(s => s.id === section.dataset.id));
        bar.hidden = true;
        if (current()?.recall) modal.close();
      },{signal});
    }
    bookmark.onclick = () => { doc.saved = !doc.saved; persist(); };
    function open(title) {
      request?.abort();
      request = new AbortController();
      bar.hidden = true;
      modal.querySelector("h2").textContent = title;
      if (!modal.open) modal.showModal();
      modal.scrollTop = 0;
    }
    modal.querySelector("[data-close-study]").onclick = () => modal.close();
    modal.onclose = () => { request?.abort(); host.replaceChildren(); };
    const go = n => { modal.close(); viewer.show(n); };
    const lab = find(".ps-lab"), experiment = paper.guide.experiment;
    function ask(pick,topic=0) {
      const step = pick?.page || pick?.area === "overview" ? undefined : current();
      if (step?.recall) { status.textContent = "Finish recall or open a reading step to ask for help."; return; }
      open("Reading companion");
      const worked = experiment && paperLabs.workedExample(experiment,
        [...lab.querySelectorAll("select")].map(el=>Number(el.value)));
      companion(host,paper,step,pick,go,request.signal,worked,topic);
    }
    find("[data-companion]").onclick = () => ask();
    if (lab) paperLabs.bind(lab,experiment);
    if (experiment) find("[data-explain-lab]").onclick = () => ask(undefined,1);

    // Only public reading material can be selected. Never include the
    // answers, notebook, chat, controls or other private text in a selection.
    const units = new Map();
    function index(container,area) {
      if (!container) return;
      container.querySelectorAll(".paper-aid,.paper-claims li,.pr-derive p,.pr-chart,.pr-exercise p,.pr-summary > p").forEach((el,i) => {
        const token = area + "-" + i;
        el.dataset.psUnit = token;
        units.set(token,el);
      });
    }
    index(find(".pr-summary"),"overview");
    for (const section of root.querySelectorAll(".paper-step")) {
      if (!paper.steps.find(s=>s.id===section.dataset.id)?.recall) index(section,section.dataset.id);
    }
    // The lab introduction is stable. Chart values change with the controls.
    const intro = lab?.querySelector(".ps-experiment > p");
    if (intro) {
      intro.dataset.psUnit = "lab-intro";
      units.set("lab-intro",intro);
    }
    function target(note) {
      if (note.page) return find(`.ps-text[data-page="${Number(note.page)}"]`);
      if (note.mode === mode) return units.get(note.unit);
    }
    function paint() {
      if (!CSS.highlights) return;
      const ranges = doc.notes.map(note=>restore(target(note),note)).filter(Boolean);
      CSS.highlights.set("paper-notes",new Highlight(...ranges));
    }
    function selection() {
      if (bar.contains(document.activeElement)) return;
      bar.hidden = true;
      const sel = window.getSelection();
      if (modal.open || !sel?.rangeCount || sel.isCollapsed) return;
      const range = sel.getRangeAt(0);
      const el = range.startContainer.parentElement?.closest("[data-ps-unit],.ps-text");
      if (!el || !root.contains(el) || !el.contains(range.endContainer)) return;
      const raw = range.toString(), quote = sel.toString().trim();
      if (!quote || raw.length > 4000 || quote.length > 4000) return;
      const before = range.cloneRange();
      before.selectNodeContents(el);
      before.setEnd(range.startContainer,range.startOffset);
      const page = Number(el.dataset.page) || undefined;
      const area = page ? "pdf" : el.closest(".paper-step")?.dataset.id || "overview";
      draft = {quote,raw,offset:before.toString().length,mode,area,page,unit:el.dataset.psUnit,
        label:page ? "PDF · p. "+page : area==="overview" ? "Overview" : current()?.title};
      const rect = range.getBoundingClientRect();
      if (!rect.height || rect.bottom < 0 || rect.top > innerHeight) return;
      (page ? pdf : root).append(bar);
      bar.hidden = false;
      bar.style.left = Math.max(6, Math.min(innerWidth-bar.offsetWidth-6,rect.left)) + "px";
      bar.style.top = Math.min(innerHeight-bar.offsetHeight-6,Math.max(6,rect.top > 62 ? rect.top-bar.offsetHeight-6 : rect.bottom+6)) + "px";
    }
    document.addEventListener("selectionchange",selection,{signal});
    document.addEventListener("scroll",selection,{capture:true,signal});
    bar.onmousedown = event => event.preventDefault();
    function commit(note) {
      const i = doc.notes.findIndex(item => item.id === note.id);
      if (i<0) doc.notes.unshift(note);
      else doc.notes[i] = note;
      persist("Saved to notebook");
      paint();
    }
    function edit(note) {
      open("Personal note");
      host.innerHTML = `<p class="paper-tag">${esc(note.label)}</p>
        ${note.quote ? `<blockquote>${esc(note.quote)}</blockquote>` : ""}
        <form><textarea aria-label="Personal note" placeholder="What do you want to remember?" rows="6" maxlength="5000"></textarea>
        <small>Only saved in this browser. Never sent to the tutor.</small>
        <button class="primary">Save note</button></form>`;
      const input = host.querySelector("textarea");
      input.value = note.text || "";
      input.required = !note.quote;
      input.focus();
      host.querySelector("form").onsubmit = e => {
        e.preventDefault();
        if (!input.value.trim() && !note.quote) return;
        commit({...note,text:input.value.trim()});
        modal.close();
      };
    }
    function reveal(note) {
      if (!note) return;
      modal.close();
      if (!note.page && mode !== note.mode) {
        location.hash = href(id,note.mode,note.area) + "/" + encodeURIComponent(note.id);
        return;
      }
      if (note.page && (!pdf.open || !target(note))) {
        viewer.show(note.page,null,note.id);
        return;
      }
      const el = target(note);
      if (note.area === "overview") find(".pr-summary").open = true;
      else if (!note.page) {
        const section = [...root.querySelectorAll(".paper-step")].find(s=>s.dataset.id===note.area);
        if (section) section.open = true;
      }
      for (let node=el;node && node!==root;node=node.parentElement)
        if (node.matches("details")) node.open = true;
      const range = restore(el,note);
      if (range) {
        const rect = range.getBoundingClientRect();
        if (note.page) {
          const pane = find(".pr-pages"), frame=pane.getBoundingClientRect();
          pane.scrollBy(rect.left-frame.left-pane.clientWidth/3,rect.top-frame.top-pane.clientHeight/3);
        } else window.scrollBy(0,rect.top-innerHeight/3);
      } else {
        (el || find(".paper-step[open]") || tools).scrollIntoView({block:"center"});
        if (note.raw) status.textContent = "This passage changed. The original text is in your notebook.";
      }
    }
    function list() {
      open("Notebook");
      host.innerHTML = `<p class="muted">Select a passage in this guide or its PDF to highlight it or attach a note. Saved in this browser.</p>
        <button data-new-note>+ New note</button>`;
      host.querySelector("button").onclick = () => edit({id:newId(),mode,area:current()?.id || "overview",label:current()?.title || "Overview"});
      for (const note of doc.notes) {
        const row = document.createElement("article");
        row.innerHTML = `<small>${esc(note.label)}</small>
          ${note.quote ? `<blockquote>${esc(note.quote)}</blockquote>` : ""}
          <p>${esc(note.text || "")}</p>
          <button>Go to passage</button><button>${note.text ? "Edit" : "Add note"}</button><button>Delete</button>`;
        const [jump,modify,remove] = row.querySelectorAll("button");
        jump.onclick = () => reveal(note);
        modify.onclick = () => edit(note);
        remove.onclick = () => {
          if (!confirm("Delete this notebook item?")) return;
          doc.notes = doc.notes.filter(n=>n.id !== note.id);
          persist("Deleted");
          paint();
          list();
        };
        host.append(row);
      }
    }
    notebook.onclick = list;
    bar.onclick = event => {
      const action = [...bar.children].indexOf(event.target);
      if (!draft || action < 0) return;
      const note = {...draft,id:newId()};
      bar.hidden = true;
      window.getSelection()?.removeAllRanges();
      if (action===0) commit(note);
      if (action===1) edit(note);
      if (action===2) ask(note);
      draft = null;
    };
    paint();
    root.addEventListener("paperpage",event=>{
      paint();
      if (event.detail) reveal(doc.notes.find(n=>n.id===event.detail));
    },{signal});
    if (parts[4]) requestAnimationFrame(()=>reveal(doc.notes.find(n=>n.id===parts[4])));
  }
  return {enabled, controls, library, bind, pdfText};
})();
