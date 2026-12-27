"use strict";

// Every branch owns a selection, a lab snapshot and distinct conversations.
// The only network action here is an explicit submit through the existing tutor.
const paperThreads = (() => {
  const roles = [
    ["Tutor","Answer the question directly in the paper’s terminology. Start with the selected passage. Give the shortest explanation that resolves the question. Cite only supplied pages and state when the evidence is missing. Avoid analogies, new labels and quizzes unless requested.",0],
    ["Mathematician","Derive the key steps, defining symbols and assumptions.",2],
    ["Reviewer","Challenge the evidence. Identify confounds and suggest a control.",4],
    ["Engineer","Explain implementation tradeoffs with a small illustrative code example.",5],
    ["Researcher","Identify the contribution and compare to prior work supported by the context.",3],
    ["Examiner","Ask one diagnostic question about the passage and wait for my attempt before giving the answer.",1]
  ];
  const actions = ["Explain simply","Numerical example","Derive step by step","Prerequisites","Challenge the claim","Show code"];
  function bind({host,paper,space,save,open,close,go,reveal,signal,material,available,gym}) {
    const threads = space.threads ??= [];
    let tools=false;
    const find = s=>host.querySelector(s);
    const lookup = id=>threads.find(t=>t.id===id);
    const active = ()=>lookup(space.active);
    const busy = new Set();
    const channel = (t,i)=>t.channels[i] ??= {turns:[],topic:roles[i][2]};
    const key = t=>t.seed || (t.pick?.raw?t.pick.quote:t.pick?.label) || paper.steps.find(s=>s.id===t.step)?.title || "Overview";
    function create(step,pick,params,topic,parent,seed,pinned=false) {
      const t = {id:crypto.getRandomValues(new Uint32Array(3)).join("-"),step:step?.id,pick,params,pinned,
        parent:parent?.id,seed,role:parent?.role ?? 0,channels:{}};
      if (topic!=null) channel(t,t.role).topic = topic;
      if (!parent && pick?.prompt) channel(t,t.role).draft=pick.prompt;
      threads.push(t);
      show(t);
    }
    function show(t) {
      space.active = t.id;
      space.discuss = true;
      open(tools,t);
      render(t);
      save();
    }
    function start(step,pick,params,topic,resume,pin,fromNotebook=false) {
      tools=fromNotebook;
      const last = active();
      if (resume && last && (tools || !paper.singlePath ||
          (!last.pick?.chapter && last.step===step?.id && JSON.stringify(last.params)===JSON.stringify(params)))) return show(last);
      const match = threads.find(t=>!t.parent && t.step===step?.id &&
        t.pick?.prompt===pick?.prompt && t.pick?.page===pick?.page && t.pick?.unit===pick?.unit &&
        (pick?.chapter ? t.pick?.chapter && t.pick.label===pick.label && t.pick.raw===pick.raw :
          !t.pick?.chapter && t.pick?.quote===pick?.quote) &&
        JSON.stringify(t.params)===JSON.stringify(params));
      if (!match) return create(step,pick,params,topic,null,null,pin);
      if (pick?.chapter) match.pick=pick;
      if (pin) match.pinned=true;
      if (topic!=null) {
        const c = channel(match,match.role);
        c.topic = topic;
        if (!c.draft) c.draft = pick?.prompt || actions[topic]+" for the selected passage.";
        c.scroll = 0;
      }
      show(match);
    }
    function render(t) {
      draw(t);
      if (host.parentElement.matches("dialog")) host.parentElement.scrollTop = channel(t,t.role).scroll || 0;
    }
    function draw(t) {
      const {answers,context,pages,title,examples:worked} = material(t);
      const simple=paper.singlePath && !tools;
      const role=simple?0:t.role;
      const c = channel(t,role);
      const parent = lookup(t.parent);
      const branchName = item=>(item.pinned ? "★ " : "")+(item.parent?"↳ ":"")+key(item).slice(0,68);
      const options = (index,skip)=>roles.map(([name],i)=>i===skip?"":
        `<option value="${i}" ${index===i?"selected":""}>${name}${t.channels[i]?.turns.length?" ("+t.channels[i].turns.length+")":""}</option>`).join("");
      const compare = !simple && t.compare!=null;
      host.innerHTML = `<div class="pt-row">
        <select data-threads aria-label="Saved discussions">${[...threads].reverse().sort((a,b)=>Number(!!b.pinned)-Number(!!a.pinned)).map(item=>
        `<option value="${esc(item.id)}" ${item===t?"selected":""}>${esc(branchName(item))}</option>`).join("")}</select>
        <button data-pin-thread aria-pressed="${!!t.pinned}">${t.pinned?"Unpin":"Pin"}</button>
        <button data-delete-thread>Delete</button></div>
        <div class="pt-row">${parent?'<button data-parent>← Parent</button>':""}<button data-fork>Branch</button>
        ${t.pick?.raw ? '<button data-locate>Go to passage</button>':""}
        <small data-storage>Saved in this browser</small></div>
        <p class="paper-tag">${esc(title)}</p>
        ${t.pick?.figure?`<div class="pw-reference">${paperReader.figure(paper)}</div>`:
          t.pick?.section?'<div class="pw-reference"></div>':
          t.pick ? `<blockquote class="pt-quote">${esc(t.pick.quote)}</blockquote>`:""}
        ${t.seed ? `<details><summary>Branched from an AI reply</summary><blockquote>${esc(t.seed)}</blockquote></details>`:""}
        <div class="pt-row"><select data-role aria-label="Assistant">${options(t.role)}</select>
        <button data-compare aria-pressed="${compare}">${compare?"End comparison":"Compare"}</button></div>
        ${compare?`<div class="pt-row"><small>Compare with</small><select data-second aria-label="Second assistant">${options(t.compare,t.role)}</select></div>`:""}
        <div class="ps-actions">${(t.pick?.chapter ? [] : actions).map((label,i)=>`<button data-topic="${i}">${label}</button>`).join("")}</div>
        <div class="ps-example"></div>
        ${available?`<details class="pt-context"><summary>Review context sent to the tutor</summary><pre>${esc(context)}</pre></details>`:""}
        <div class="ps-log" role="log"></div>
        ${available?`
        <form><textarea rows="3" maxlength="1800" required aria-label="Question for the paper tutor"></textarea>
        <small>${simple?"Send shares the context above, your question and up to four prior exchanges with your chosen model.":(compare?"Two requests, sent in order. Each":"One request. It")+" shares this passage context, the question, the assistant’s role and up to four of its own prior exchanges with your chosen model."} Normal AI limits apply.</small>
        <button class="primary">${compare?"Send to both":"Send question"}</button><span role="status"></span></form>`:
        t.pick?.chapter ? '<p class="muted small">Sign in with tutor access to ask a question about this chapter.</p>' :
        '<p class="muted small">These examples work offline. Custom AI questions require an account with tutor access for this paper.</p>'}`;
      if (t.pick?.section) renderSelectionAnswer(find(".pw-reference"),t.pick.quote,true);
      for (const link of host.querySelectorAll(".pw-reference [data-source]")) {
        link.onclick = e=>{e.preventDefault(); go(+link.dataset.source);};
      }
      const input = find("textarea"), log = find(".ps-log");
      const selected = compare ? [role,t.compare] : [role];
      const question = i=>t.seed?"Explain the reasoning in this reply and check it against the source.":
        compare?"How should I interpret this passage?":t.role===5?"Quiz me on this passage.":
        t.role===4?"How does this contribution relate to earlier approaches?":actions[i]+" for "+(t.pick?"the selected passage.":"this section.");
      function cite(target,n) {
        if (!n) return;
        const button = document.createElement("button");
        button.textContent = "View p. "+n;
        button.onclick = ()=>go(n);
        target.append(button);
      }
      function examples() {
        const box = find(".ps-example");
        box.replaceChildren();
        for (const role of selected) {
          const i = channel(t,role).topic;
          const [n,text] = answers[i];
          const item = document.createElement("div");
          item.innerHTML = `<small>GymHub · ${esc(roles[role][0])} · ${i===5?"Illustrative Python":"Reading guide"}</small><pre${i===5?" data-code":""}>${esc(text)}</pre>`;
          cite(item,n);
          box.append(item);
        }
        host.querySelectorAll("[data-topic]").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.topic===c.topic)));
      }
      for (const b of host.querySelectorAll("[data-topic]")) b.onclick=()=>{
        c.topic = +b.dataset.topic;
        if (input && (!c.draft || c.draft===input.dataset.preset)) {
          input.value = actions[c.topic]+" for "+(t.pick?"the selected passage.":"this section.");
          c.draft = input.value;
          input.dataset.preset = input.value;
        }
        examples();
        save();
      };
      // A selected sentence is the question's context. Show prepared examples
      // only when the reader chooses a topic or has no access to live answers.
      if (!t.pick?.chapter && (!available || (!paper.singlePath && !t.pick?.raw))) examples();
      function refresh() { render(t); save(); }
      find("[data-threads]").onchange=e=>show(lookup(e.target.value));
      find("[data-role]").onchange=e=>{ t.role=+e.target.value; if(t.role===t.compare) delete t.compare; refresh(); };
      find("[data-compare]").onclick=()=>{ if(compare) delete t.compare; else t.compare=t.role===2?0:2; refresh(); };
      if(compare) find("[data-second]").onchange=e=>{t.compare=+e.target.value;refresh();};
      find("[data-pin-thread]").onclick=()=>{t.pinned=!t.pinned;refresh();};
      find("[data-delete-thread]").onclick=()=>{
        if (!confirm("Delete this discussion and its assistant replies from this browser?")) return;
        threads.splice(threads.indexOf(t),1);
        for (const child of threads) if(child.parent===t.id) delete child.parent;
        if (threads.length) show(parent || threads.at(-1));
        else {delete space.active;close();}
        save();
      };
      if(parent) find("[data-parent]").onclick=()=>show(parent);
      if(t.pick?.raw) find("[data-locate]").onclick=()=>reveal(t.pick);
      const fork = seed=>create(paper.steps.find(s=>s.id===t.step),t.pick,t.params,null,t,seed);
      find("[data-fork]").onclick=()=>fork(c.turns.at(-1)?.answer.slice(0,2000) || t.seed);
      if (simple) {
        // Keep multi-assistant tools and saved thread management in the notebook.
        for (const el of host.querySelectorAll(":scope > .pt-row")) el.remove();
        if (available || t.pick?.chapter) find(".ps-actions").remove();
        if (t.pick?.chapter) {
          find(".ps-example").remove();
          find(".paper-tag").remove();
          if (!t.pick.raw) find(".pt-quote").remove();
        }
        if (input) input.value=c.draft ?? "";
        if (!c.turns.length) {
          if (worked.length && !t.pick) {
            const choices = document.createElement("div");
            choices.className = "pt-starters";
            find(".paper-tag").after(choices);
            for (const [label,n,text] of worked) {
              const detail=document.createElement("details");
              detail.innerHTML=`<summary>${esc(label)}</summary><p>${esc(text)}</p>`;
              cite(detail,n);
              choices.append(detail);
            }
            if (!available) find(".ps-example").replaceChildren();
          }
          if (available && !t.pick?.chapter) {
            const subject=t.pick ? "the selected passage" : "this section";
            const prompts=[
              ["Explain simply","Explain "+subject+" in plain language. What problem does this step solve?"],
              ["Work an example","Walk through "+subject+" with small numbers. Show each step and explain the result."],
              ["Check the evidence","Which claim in "+subject+" is supported by the paper? Cite the relevant page and explain one limitation."]
            ];
            const starters=document.createElement("div");
            starters.className="ps-actions";
            input.before(starters);
            const update=()=>{
              starters.hidden=!!input.value.trim() && input.value!==t.pick?.prompt && !prompts.some(([,q])=>q===input.value);
            };
            update();
            input.addEventListener("input",update);
            for (const [label,prompt] of prompts) {
              const b=document.createElement("button");
              b.type="button";
              b.textContent=label;
              b.onclick=()=>{
                c.draft=input.value=prompt;
                input.focus();
                save();
              };
              starters.append(b);
            }
          }
        }
      }
      function row(role,turn,group=log) {
        const article = document.createElement("article");
        article.innerHTML = `<b>${esc(turn.question)}</b><p class="paper-tag">${roles[role][0]} · AI response</p><div></div>`;
        const reply = article.querySelector("div");
        group.append(article);
        if (turn.answer) {
          renderSelectionAnswer(reply,turn.answer,true);
          // Link only references actually used in the reply and supplied
          // with this discussion. Other pages are not evidence for the answer.
          const references=turn.answer.matchAll(/\b(?:p\.|page)\s*(\d+)\b/gi);
          const cited=new Set([...references].map(m=>Number(m[1])));
          for (const n of cited) if (pages.has(n)) cite(article,n);
          if (simple) return reply;
          const branch = document.createElement("button");
          branch.textContent = "Explore this reply";
          branch.onclick = ()=>{
            const sel = window.getSelection();
            const excerpt = sel?.rangeCount && reply.contains(sel.anchorNode) && reply.contains(sel.focusNode) && sel.toString().trim();
            fork((excerpt || turn.answer).slice(0,2000));
          };
          article.append(branch);
        }
        return reply;
      }
      // Merge by submission so the two responses to a comparison stay adjacent.
      const groups = new Map();
      selected.flatMap(role=>channel(t,role).turns.map(turn=>({role,turn})))
        .sort((a,b)=>a.turn.time-b.turn.time).forEach(({role,turn})=>{
          if (!compare || !turn.pair) return row(role,turn);
          if (!groups.has(turn.pair)) {
            const group = document.createElement("div");
            group.className = "pt-pair";
            groups.set(turn.pair,group);
            log.append(group);
          }
          row(role,turn,groups.get(turn.pair));
        });
      if (!available) return;
      if (simple && t.pick?.chapter) {
        input.placeholder=c.turns.length ? "Ask a follow-up…" : "What would you like to understand?";
        input.rows=2;
        const context=find(".pt-context");
        context.querySelector("summary").textContent="What gets shared";
        const notice=find("form small");
        notice.textContent="Sending shares the text below, your question and up to four previous exchanges with your chosen model. Normal AI limits apply.";
        context.querySelector("summary").after(notice);
        find("form").append(context);
      } else if (simple) input.placeholder="What would you like to understand?";
      else input.value = c.draft ?? (c.turns.length?"":question(c.topic));
      input.oninput = ()=>{ c.draft=input.value; save(); };
      const send = find("form button.primary"), status = find("form [role=status]");
      send.disabled = busy.has(t);
      status.textContent = busy.has(t)?"Thinking…":c.error || "";
      find("form").onsubmit = async e=>{
        e.preventDefault();
        const prompt = input.value.trim();
        if (!prompt || busy.has(t)) return;
        busy.add(t);
        send.disabled = true;
        c.error = "";
        c.draft = prompt;
        save();
        const pair = compare ? Date.now() : null;
        for (const role of selected) {
          if (signal.aborted || !threads.includes(t)) break;
          const [name,instruction] = roles[role], own = channel(t,role);
          const turn = {question:prompt,time:Date.now(),pair};
          const reply = row(role,turn);
          status.textContent = name+" is thinking…";
          try {
            const answer = await studyPlans.tutorReply({selection:true,paper:paper.id,gym,context,
              question:name+". "+instruction+"\n"+prompt,
              history:own.turns.slice(-4).map(({question,answer})=>({question,answer:answer.slice(0,4000)}))},
              partial=>renderSelectionAnswer(reply,partial,false),signal,
              seconds=>status.textContent="Retrying in "+seconds+"s");
            if (signal.aborted || !threads.includes(t)) break;
            own.turns.push({...turn,answer});
            save();
          } catch(error) {
            if (!signal.aborted) c.error += name+" · "+error.message+" ";
          }
        }
        busy.delete(t);
        if (signal.aborted || !threads.includes(t)) return;
        if (!c.error && c.draft===prompt) c.draft="";
        save();
        if (active()===t && (space.discuss || host.closest(".ph-thread"))) {
          render(t);
          if (!host.closest("[hidden]")) [...host.querySelectorAll(".ps-log article")].at(-1)?.scrollIntoView({block:"nearest"});
        }
      };
    }
    return {start,active};
  }
  return {bind};
})();
