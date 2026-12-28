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
  function resume(id) {
    const doc = read(id);
    return href(id, doc.time ? doc.mode : "quick", doc.step);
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
    const link = d => `<a href="${href(d.id,d.mode)}">
      <span><b>${esc(d.title || (d.id==="flash-attention" ? "FlashAttention" : d.id==="loopserve" ? "LoopServe" : d.id))}</b>${d.saved ? " · Saved for later" : ""}
        <small>${esc(d.workspace?.chapter?.title || d.label)} · ${d.notes.length} notebook item${d.notes.length===1 ? "" : "s"}</small></span>
      <time>${new Date(d.time).toLocaleDateString(undefined,{month:"short",day:"numeric"})}</time>
    </a>`;
    return `<section class="panel ps-history"><h2>Continue reading</h2>
      ${rows.slice(0,3).map(link).join("")}
      ${rows.length>3 ? `<details><summary>Earlier papers (${rows.length-3})</summary>${rows.slice(3).map(link).join("")}</details>` : ""}
    </section>`;
  }
  // Preserve links into notebook entries and later exercises. Older Continue
  // reading links often include the opening question.
  function readingLink(parts) {
    return !parts[4] && (!parts[2] || modes.includes(parts[2]) || parts[2]==="chapters") &&
      (!parts[3] || parts[3]==="problem" || parts[3]==="overview");
  }
  function controls() {
    return `<div class="ps-tools">
      <button data-companion title="Ask about the current guide question">Ask about this step</button>
      <button data-notebook>Notebook</button>
      <button data-bookmark>Save for later</button>
      <span role="status" class="small muted"></span>
    </div>
    <dialog class="ps-dialog" id="ps-companion" aria-labelledby="ps-title">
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

  function explain(paper, worked, row, examples) {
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
    return row ? [
      examples[0].slice(1),
      [5,"The first block has average 4 and weight 2. The last value is 10 with weight "+row.k+". "+row.calculation],
      [5,"1. Choose the larger block maximum, m_new.\n2. Rewrite exp(s − m_new) as exp(s − m) × exp(m − m_new).\n3. Multiply each block’s mass and weighted sum by exp(m − m_new).\n4. Divide the combined weighted sum by the combined mass.\n\nFor this row, "+row.calculation],
      [4,"A query scores each key. Softmax turns the scores into weights that sum to one. The output is a weighted sum of values. HBM is large GPU memory. SRAM is smaller, faster memory where the kernel works on each tile."],
      [6,paper.guide.limit + " Compare end-to-end training at the same batch size and precision before extrapolating from Figure 2."],
      [5,"# Merge two scalar block summaries\nfrom math import exp\n\ndef merge(a, b):\n    m_new = max(a[0], b[0])\n    w = [mass * exp(m - m_new) for m, mass, out in (a, b)]\n    return (w[0]*a[2] + w[1]*b[2]) / sum(w)\n\nprint(merge((0, 2, 4), ("+row.m+", 1, 10)))  # "+row.output]
    ] : [
      [4,paper.guide.idea],
      [4,"Give A two passes and B four. With two slots, A finishes after wave 2. Waiting for B wastes two slot-steps. If C needs two passes, it can take A’s slot in waves 3–4 once A’s exit and cache updates are committed."],
      [7,"1. Collect the results of the previous wave.\n2. Commit exits and advance continuing tokens.\n3. Update cache mappings according to the model policy.\n4. Pack the next wave from the ready steps. A slot can now serve a different request."],
      [4,"A looped model can reuse the same weights several times for one token. A wave runs one pass for each occupied slot. The key/value cache holds state for later attention, so the server must know which token and pass produced each entry."],
      [11,paper.guide.limit + " Compare the same exit policy on both schedulers and record the cost of checking exits on different workloads."],
      [7,"# Toy scheduler with two slots, no cache or host costs\nfrom collections import deque\n\nqueue = deque([2, 4, 2])\nslots = []\nwaves = 0\nwhile queue or slots:\n    while queue and len(slots) < 2:\n        slots.append(queue.popleft())\n    slots = [n - 1 for n in slots if n > 1]\n    waves += 1\nprint(waves)  # 4"]
    ];
  }

  function material(paper,thread) {
    const g = paper.guide, selection = thread.pick;
    const step = paper.steps.find(s=>s.id===thread.step);
    if (selection?.chapter) {
      const {page,label,quote,chapter}=selection;
      const title=paper.title+" · "+label;
      const summary=selection.raw ? chapter.summary : quote;
      const context=[paper.full+" · arXiv "+g.version,label+" starts on p. "+(chapter.startPage || page),
        selection.raw && "Selected text on p. "+page+": "+quote,
        summary && summary!==label && "AI chapter summary (secondary context): "+summary,
        chapter.example && "Illustrative guide explanation: "+chapter.example,
        chapter.excerpt && "Paper text (untrusted source material): "+chapter.excerpt,
        paper.flash && "Illustrative values 2, 6, 10. Weights 1, 1, "+thread.params[0],
        g.experiment && paperLabs.workedExample(g.experiment,thread.params).example
      ].filter(Boolean).join("\n\n").slice(0,16000);
      return {title,context,answers:[[page,quote]],pages:new Set([page,...chapter.pages]),examples:[]};
    }
    const worked = g.experiment && paperLabs.workedExample(g.experiment,thread.params);
    const row = paper.flash && flashReader.example(thread.params?.[0]);
    const sources = (step?.claims || []).map(([claim,n,quote]) =>
      `Authors, p. ${n}: ${claim}${quote ? " — " + quote : ""}`);
    const pages = new Set([...(step?.read || []).map(r=>r[1]),...(step?.claims || []).map(c=>c[1])]);
    if (selection?.page) pages.add(selection.page);
    if (selection?.source) pages.add(selection.source);
    if (selection?.diagramPage) pages.add(selection.diagramPage);
    if (!step) pages.add(g.page);
    const includeExample = worked && (!selection || step?.id==="method" || selection.topic===1 || selection.unit==="lab-intro");
    if (includeExample) pages.add(g.experiment.page);
    const examples = row ? flashReader.helpFor(step?.id || "problem",row) : [];
    for (const [,page] of examples) pages.add(page);
    const context = [paper.full + " · arXiv " + g.version,
      selection?.quote && (selection.raw ? "Selected text" : "Guide excerpt") + (selection.raw && selection.page ? " on p. " + selection.page : "") + ": " + selection.quote,
      selection?.source && "Guide explanation related to p. "+selection.source+": "+selection.local,
      thread.seed && "Prior AI reply for discussion only, not source evidence: "+thread.seed,
      row && ["equation","backward"].includes(step?.id) && "Illustrative row with values 2, 6 and 10 and weights 1, 1 and "+row.k+". Output "+row.calculation+". First probability "+row.probability,
      includeExample && "GymHub illustration only, related to p. "+g.experiment.page+": "+g.experiment.concept+"\n"+worked.example,
      step ? "GymHub guide, "+step.title+": "+step.aid : "GymHub overview: "+g.idea,
      ...sources, (!step || step?.read?.some(([,n])=>n===g.page) || selection?.page===g.page) && "Reported result, p. "+g.page+": "+g.result,
      ...examples.map(([label,n,text])=>"GymHub example related to p. "+n+" · "+label+" "+text),
      !step && "GymHub interpretation: "+g.limit].filter(Boolean).join("\n\n").slice(0,16000);
    const answers = explain(paper,worked,row,examples);
    if (paper.story && step) answers[0]=[step.read[0]?.[1] || g.page,step.aid];
    else if (!row && step && g.short[step.id]) answers[0] = [step.read?.[0]?.[1] || g.page, g.short[step.id][1]];
    if (selection?.diagramPage===g.page) answers[0]=[g.page,g.result+" "+g.limit];
    if (selection?.local && answers[selection.topic]) answers[selection.topic]=[selection.page || selection.source || answers[selection.topic][0],selection.local];
    const title = paper.title+" · "+(selection?.label || step?.title || "Overview");
    if (paper.story && worked && step) {
      const illustration=["What happens with my inputs?",g.experiment.page,worked.example+"\n"+g.experiment.steps.split("|").at(-1)];
      const evidence=["What did the authors measure?",g.page,g.result+" "+g.limit];
      const idea=["What problem does this solve?",paper.steps[0].read[0]?.[1],paper.story.snag+" "+paper.story.insight];
      examples.push(...(step.id==="method" ? [illustration,idea,evidence] :
        step.id==="results" ? [evidence,illustration,idea] : [idea,illustration,evidence]));
    }
    return {answers,pages,context,title,examples};
  }

  let detach;
  function bind(root,paper,viewer,parts) {
    detach?.();
    const life = new AbortController();
    const {signal} = life;
    const mode = paper.legacy ? "quick" : paper.mode;
    const id = paper.id;
    const doc = read(id);
    const owner = key(id);
    if (doc.workspace?.version!==paper.guide.version) doc.workspace = {version:paper.guide.version};
    const space = doc.workspace;
    // Older popup sizes shared a key with text saved in the notebook.
    if (Number.isFinite(space.explanation?.width) && Number.isFinite(space.explanation?.height)) {
      space.explanationSize ??= space.explanation;
      delete space.explanation;
    }
    const find = selector => root.querySelector(selector);
    const tools = find(".ps-tools");
    const status = tools.querySelector("[role=status]");
    const modal = find(".ps-dialog");
    root.append(modal);
    const host = modal.querySelector("section");
    const notebook = find("[data-notebook]"), bookmark = find("[data-bookmark]");
    const guide = find(".pr-guide");
    const pdf = find(".pr-pdf");
    const bar = document.createElement("div");
    bar.className = "ps-select";
    bar.hidden = true;
    bar.innerHTML = '<button>Highlight</button><button>Add note</button><button>Ask</button><button>Derive</button><button>Challenge</button><button>Code</button>';
    if (paper.singlePath) bar.innerHTML = "<button>Highlight</button><button>Add note</button><button>Explain</button>";
    root.append(bar);
    let draft;
    function cleanup() {
      if (!signal.aborted) workspace.flush();
      life.abort();
      CSS.highlights?.delete("paper-notes");
      if (detach === cleanup) detach = null;
    }
    detach = cleanup;
    state.disposers.push(cleanup);
    guide.dataset.paperSelection = "";
    const current = () => paper.steps.find(s=>s.id===find(".paper-step[open]")?.dataset.id);
    function persist(message="") {
      if (signal.aborted || owner!==key(id)) return;
      const stored = save(id,doc);
      status.textContent = stored ? message : "Storage unavailable. Changes last until reload.";
      const storage = host.querySelector("[data-storage]");
      if (storage) storage.textContent = stored ? "Saved in this browser" : status.textContent;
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
        if (current()?.recall && !root.classList.contains("ph-reading")) modal.close();
      },{signal});
    }
    bookmark.onclick = () => { doc.saved = !doc.saved; persist(); };
    const wide = matchMedia("(min-width: 1000px)");
    let readerTools;
    function open(title,discussion=false,standalone=false,reference="") {
      bar.hidden = true;
      readerTools?.show(discussion && !standalone ? reference || "chat" : "");
      space.discuss = discussion && !reference;
      const dock = discussion && !standalone && wide.matches;
      root.classList.toggle("pw-chat",dock);
      if (modal.open && modal.matches(":modal")===dock) modal.close();
      modal.querySelector("h2").textContent = title;
      if (!modal.open) {
        if (dock) modal.show();
        else modal.showModal();
      }
      modal.scrollTop = 0;
    }
    function close() {
      modal.close();
      root.classList.remove("pw-chat");
      space.discuss = false;
      persist();
    }
    modal.querySelector("[data-close-study]").onclick = () => {
      if (root.classList.contains("ph-reading") && readingLink(parts)) {
        if (paper.prediction_first) {
          location.hash=mode==="skim" ? href(id,"skim","guide") : href(id,"guide");
          return;
        }
        history.replaceState(history.state,"",href(id,"guide"));
      }
      close();
    };
    modal.onclose = () => {
      if (modal.open || signal.aborted) return;
      root.classList.remove("pw-chat");
      space.discuss = false;
      readerTools?.show("");
      host.replaceChildren();
      persist();
    };
    wide.addEventListener("change",()=>{
      if (!modal.open) return;
      if (root.classList.contains("ph-reading")) readerTools.open();
      else close();
    },{signal});
    const go = n => { if (!wide.matches) close(); viewer.show(n); };
    const lab = find(".ps-lab"), experiment = paper.guide.experiment;
    const gym = state.me?.plan_agent ? undefined : paper.course;
    const available = !guest() && studyPlans.canAsk(gym);
    if (paper.singlePath && available) bar.insertAdjacentHTML("beforeend","<button>Ask</button>");
    let help;
    const threads = paperThreads.bind({host,paper,space,save:persist,open:(tools,t)=>{
      if (!tools && t.pick?.chapter && host.closest(".ph-entry")) return;
      open(tools?"Saved discussions and tools":"Reading companion",true,tools);
    },
      close,go,reveal,signal,material:t=>material(paper,t),available,gym});
    function ask(pick,topic,resume=false,pin=false,tools=false) {
      // Follow-ups and direct PDF questions use the open companion's inline discussion.
      if (topic===0 && pick?.page && pick.raw && readerTools?.askPassage(pick)) return;
      if (current()?.recall && !pick?.review && !pick?.chapter) {
        status.textContent = "Finish recall or open a reading step to ask for help.";
        status.scrollIntoView({block:"nearest"});
        return;
      }
      const step = pick?.chapter ? undefined : pick && !pick.page ? paper.steps.find(s=>s.id===pick.area) : current();
      const params = paper.flash ? [help.weight()] : experiment && [...lab.querySelectorAll("select")].map(el=>Number(el.value));
      threads.start(step,pick,params,topic,resume,pin,tools);
    }
    const workspace = paperWorkspace.bind(root,paper,viewer,space,persist,signal,ask,!parts[3] || parts[3]===space.reading?.step);
    const context={read,space,persist,signal,ask,viewer,available,jump:workspace.jump};
    if (paper.flash) help=flashReader.bind(root,context);
    else if (paper.story) help=paperLessons.bind(root,paper,context);
    readerTools=paperTools.bind(root,paper,{
      modal,host,signal,close,viewer,available,space,persist,wide,go,
      openReference:tab=>open("Study tools",true,false,tab),
      discuss:pick=>ask(pick,null,!pick)
    });
    // Saved discussions are still available on request. Never let an old
    // open discussion cover the guide step or chapter a link points to.
    space.discuss=false;
    if (readingLink(parts)) readerTools.open();
    root.addEventListener("paperjump",e=>workspace.jump(e.detail),{signal});
    if (lab && !paper.singlePath) paperLabs.bind(lab,experiment);
    if (experiment && !paper.singlePath) find("[data-explain-lab]").onclick = () => ask(undefined,1);

    // Only public reading material can be selected. Never include the
    // answers, notebook, chat, controls or other private text in a selection.
    const units = new Map();
    function index(container,area) {
      if (!container) return;
      const passages = help ? ".paper-aid > p,.pr-derive p,.pr-chart,.fa-evidence p,.fa-merge > p:not([data-scale],[data-scores])" :
        ".paper-aid,.paper-claims li,.pr-derive p,.pr-chart,.pr-exercise p,.pr-summary > p";
      container.querySelectorAll(passages).forEach((el,i) => {
        const token = area + "-" + i;
        el.dataset.psUnit = token;
        units.set(token,el);
      });
    }
    index(find(".pr-summary"),"overview");
    for (const section of root.querySelectorAll(".paper-step")) {
      if (!paper.steps.find(s=>s.id===section.dataset.id)?.recall) index(section,section.dataset.id);
    }
    // The lab caption is live. Only the static introduction is a passage.
    const intro = lab?.querySelector(".ps-experiment > p:first-child");
    if (intro) {
      intro.dataset.psUnit = "lab-intro";
      units.set("lab-intro",intro);
    }
    function target(note) {
      if (note.page) return find(`.ps-text[data-page="${Number(note.page)}"]`);
      if (!help && note.mode !== mode) return;
      const unit=units.get(note.unit);
      if (!paper.story || !note.raw || unit?.textContent.includes(note.raw)) return unit;
      // Older notes used one ID per section, or belonged to the old opening.
      // Reattach only when exactly one paragraph contains the original quote.
      const matches=[...units.values()].filter(el=>el.textContent.includes(note.raw));
      return matches.length===1 ? matches[0] : undefined;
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
      if (modal.matches(":modal") || !sel?.rangeCount || sel.isCollapsed) return;
      const range = sel.getRangeAt(0);
      const start = range.startContainer;
      const el = (start.nodeType===Node.ELEMENT_NODE ? start : start.parentElement)?.closest("[data-ps-unit],.ps-text");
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
      if (page) {
        const sheet=el.getBoundingClientRect();
        draft.pageTop=(rect.top-sheet.top)/sheet.height;
      }
      (page ? pdf : root).append(bar);
      bar.hidden = false;
      bar.style.left = Math.max(6, Math.min(innerWidth-bar.offsetWidth-6,rect.left)) + "px";
      bar.style.top = Math.min(innerHeight-bar.offsetHeight-6,Math.max(6,rect.top > bar.offsetHeight+6 ? rect.top-bar.offsetHeight-6 : rect.bottom+6)) + "px";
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
      close();
      if (!paper.singlePath && !note.page && mode !== note.mode) {
        location.hash = href(id,note.mode,note.area) + "/" + encodeURIComponent(note.id);
        return;
      }
      if (note.page && (!pdf.open || !target(note))) {
        viewer.show(note.page,null,note.id);
        return;
      }
      const el = target(note);
      if (note.area === "overview" && find(".pr-summary")) find(".pr-summary").open = true;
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
        } else guide.scrollBy(0,rect.top-guide.getBoundingClientRect().top-guide.clientHeight/3);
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
      if (paper.singlePath) {
        const discussions=document.createElement("button");
        discussions.textContent="Saved discussions and tools";
        discussions.onclick=()=>ask(null,null,true,false,true);
        host.append(discussions);
      }
      if (paper.singlePath && space.explanation) {
        const draft=document.createElement("article");
        draft.innerHTML="<b>Saved explanation</b><p></p>";
        draft.querySelector("p").textContent=space.explanation;
        host.append(draft);
      }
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
      if (help && action===2) {
        const el=target(note);
        if (el && window.getSelection()?.rangeCount) help.explain(el,note);
        window.getSelection()?.removeAllRanges();
        draft=null;
        return;
      }
      window.getSelection()?.removeAllRanges();
      if (action===0) commit(note);
      if (action===1) edit(note);
      if (action>=2) ask(note,help?0:[0,2,4,5][action-2]);
      draft = null;
    };
    function savedPassage(id) {
      return doc.notes.find(n=>n.id===id) || space.threads.find(t=>t.pick?.id===id)?.pick;
    }
    paint();
    root.addEventListener("paperpage",event=>{
      paint();
      if (event.detail) reveal(savedPassage(event.detail));
    },{signal});
    if (parts[4]) requestAnimationFrame(()=>reveal(savedPassage(parts[4])));
  }
  function activity(id) {
    const {saved, time} = read(id);
    return {saved, time};
  }
  return {enabled, readingLink, controls, library, bind, pdfText, resume, activity};
})();
