"use strict";

const paperChapters = (() => {
  // Some LaTeX PDFs have named section destinations but no bookmark tree.
  // Read just the pages with headings and match the printed section numbers.
  async function namedOutline(doc) {
    const destinations=await doc.getDestinations?.();
    const pages=new Map(), headings=new Map();
    async function lines(page) {
      if (pages.has(page)) return pages.get(page);
      const source=await doc.getPage(page), view=source.getViewport({scale:1});
      const rows=[];
      for (const t of (await source.getTextContent()).items) {
        if (!t.str?.trim()) continue;
        const [x,y]=view.convertToViewportPoint(t.transform[4],t.transform[5]);
        const last=rows.at(-1);
        if (last && Math.abs(y-last.y)<1.3 && Math.abs(last.end-x)<45) {
          last.text+=" "+t.str;
          last.end=x+t.width;
        } else rows.push({x,y,end:x+t.width,text:t.str,font:t.fontName,height:t.height,top:y/view.height});
      }
      pages.set(page,rows);
      return rows;
    }
    for (const [name,d] of Object.entries(destinations||{})) {
      const match=/^(?:(?:sub)*section\.|appendix\.)(?:appendix\.)?([A-Z]|\d+)((?:\.\d+)*)$/.exec(name);
      if (!match || d?.[1]?.name!=="XYZ") continue;
      const key=match[1]+match[2];
      const page=1+(Number.isInteger(d[0]) ? d[0] : await doc.getPageIndex(d[0]));
      const view=(await doc.getPage(page)).getViewport({scale:1});
      const [left,y]=view.convertToViewportPoint(d[2],d[3]);
      // A destination at the very bottom can point just before a page break.
      const last=y>view.height*.8 ? Math.min(page+1,doc.numPages) : page;
      for (let n=page;n<=last;n++) {
        const rows=await lines(n);
        const i=rows.findIndex(row=>Math.abs(row.x-left)<45 &&
          (n!==page || (row.y>=y-3 && row.y<y+55)) &&
          row.text.trim().split(/\s+/)[0].replace(/\.$/,"")===key);
        if (i<0) continue;
        const row=rows[i], next=rows[i+1];
        let title=row.text;
        if (next && row.font===next.font && row.height===next.height &&
            next.y>row.y && next.y-row.y<row.height*1.6 && Math.abs(next.x-row.x)<45 &&
            !/^(?:[A-Z]|\d+)(?:\.\d+)*\.?\s/.test(next.text)) title+=" "+next.text;
        title=title.replace(/\s+/g," ").trim();
        if (title.length>key.length+1) headings.set(key,{title,page:n,left:row.x,top:row.top,children:[]});
        break;
      }
    }
    const roots=[];
    for (const [key,node] of [...headings].sort(([a],[b])=>a.localeCompare(b,"en",{numeric:true}))) {
      const parent=key.includes(".") && headings.get(key.slice(0,key.lastIndexOf(".")));
      if (parent) parent.children.push(node);
      else if (!key.includes(".")) roots.push(node);
    }
    return roots.length>=2 ? roots : [];
  }

  // Resolve actual PDF destinations. Two headings can share a page.
  async function outline(doc) {
    const tree=await doc.getOutline?.();
    async function read(node) {
      const d=typeof node.dest==="string" ? await doc.getDestination(node.dest) : node.dest;
      if (!d) return;
      const page=1+(Number.isInteger(d[0]) ? d[0] : await doc.getPageIndex(d[0]));
      const view=(await doc.getPage(page)).getViewport({scale:1});
      const y=d[1]?.name==="XYZ" ? d[3] : d[2];
      const top=Number.isFinite(y) ? view.convertToViewportPoint(0,y)[1]/view.height : 0;
      const children=(await Promise.all((node.items||[]).map(read))).filter(Boolean);
      const left=d[1]?.name==="XYZ" && Number.isFinite(d[2]) ? d[2] : undefined;
      return {page,top,left,title:node.title,children};
    }
    const chapters=(await Promise.all((tree||[]).map(read))).filter(Boolean);
    if (chapters.length) return chapters;
    const named=await namedOutline(doc).catch(()=>[]);
    return named.length ? named : Array.from({length:doc.numPages},(_,i)=>({
      title:"Page "+(i+1),page:i+1,top:0,children:[],fallback:true
    }));
  }

  // Bound the context to the selected section. Sample across long sections
  // to keep the request inside the tutor's context limit.
  async function extract(doc,item,end) {
    const pages=[],blocks=[];
    const last=Math.min(doc.numPages,end?.page || doc.numPages);
    const count=last-item.page+1;
    const n=Math.min(10,count);
    for (let i=0;i<n;i++) {
      const page=item.page+Math.round(i*(count-1)/Math.max(1,n-1));
      const source=await doc.getPage(page);
      const view=source.getViewport({scale:1});
      const {items}=await source.getTextContent();
      // Two-column papers can start the next heading higher on the same
      // page. Locate both bookmarks in PDF text order before slicing.
      function boundary(node) {
        if (!Number.isFinite(node.left)) return -1;
        const normalize=s=>s.normalize("NFKD").toLowerCase().replace(/[^\p{L}\p{N}]/gu,"");
        const title=normalize(node.title);
        let nearby=-1;
        for (const [i,t] of items.entries()) {
          if (!t.str?.trim()) continue;
          const [x,y]=view.convertToViewportPoint(t.transform[4],t.transform[5]);
          const dy=y-node.top*view.height;
          if (Math.abs(x-node.left)>55 || dy< -3 || dy>40) continue;
          if (nearby<0 && Math.abs(x-node.left)<20) nearby=i;
          if (title && normalize(items.slice(i,i+10).map(t=>t.str).join("")).replace(/^\d+/,"")
              .startsWith(title.replace(/^\d+/,""))) return i;
        }
        return nearby;
      }
      const first=page===item.page ? boundary(item) : 0;
      const after=page===end?.page ? boundary(end) : items.length;
      // Some PDFs point two bookmarks to the same destination.
      const selected=first>=0 && after>=first ? items.slice(first,after===first ? undefined : after) : items.filter(t=>{
        if (!t.str) return false;
        const y=view.convertToViewportPoint(t.transform[4],t.transform[5])[1]/view.height;
        return (page!==item.page || y>=item.top-.008) && (page!==end?.page || y<end.top-.008);
      });
      const text=selected.map(t=>t.str).join(" ").replace(/\s+/g," ").trim();
      if (text) {
        pages.push(page);
        blocks.push("p. "+page+" — "+text.slice(0,Math.floor(11500/n)));
      }
    }
    return {pages,excerpt:blocks.join("\n")};
  }

  // These short follow-ups work offline. Use the same live numbers as Code.
  function followUps(paper,root) {
    if (paper.flash) {
      const row=flashReader.example(Number(root.querySelector("[data-weight]").value));
      const e=flashReader.examples(row);
      return [e.pairs,e.traffic,e.scale,
        ["Is training 5.7× faster too?",8,"The 5.7× ratio measures one attention operation. If attention took half a training step, speeding it up that much would leave 0.5 + 0.5 ÷ 5.7 ≈ 0.59 of the original time. That would make the whole step about 1.7× faster."],
        ["Why write a special kernel?",10,"Separate GPU operations often write intermediate results to main memory. A fused kernel can pass them directly to the next calculation on chip. The tradeoff is having to adapt the kernel to each variant and GPU."],
        e.timing,e.rebuild,e.merge,
        ["What if the mask skips almost everything?",25,"Even an extremely sparse mask leaves an output for each query. Writing those outputs to main memory puts a floor on memory traffic."],
        ["Which benchmark should I compare?",28,"Match the GPU, sequence length, head dimension, masking and dropout settings. Then compare the same operation in both implementations. A forward pass and a full training step measure different work."]];
    }
    if (paper.id==="loopserve") {
      const values=[...root.querySelectorAll(".ps-lab [data-param]")].map(el=>Number(el.value));
      const worked=paperLabs.workedExample(paper.guide.experiment,values);
      return [
        ["What happens with my inputs?",7,worked.example],
        ["Why track two positions?",3,"The same token can visit the shared block several times. Its position identifies the token. The pass number identifies which version of its cached state is needed."],
        ["Where does a slot go idle?",4,"If one request needs two passes and its neighbor needs four, a scheduler waiting for both leaves the first slot unused for two passes."],
        ["Is it safe to reuse a slot?",9,"The slot is a place to do work. The cache is a record of earlier work. A new request can take the slot while the earlier request keeps its own cache mapping."],
        ["What varies by model?",10,"For example, a model can reuse an earlier cache entry for a skipped pass or overwrite state. The runtime needs the model’s rule to read the right entry."],
        ["What does matched latency mean?",11,"Hold the response-time target fixed. Increase the request rate for each system and compare the rates each one can sustain at that target."],
        ["What changed in the scheduler?",13,"The decision point moves inside a token. The scheduler can assign the next pass as soon as capacity becomes available."],
        ["Where would this help least?",14,"Consider a batch where every token needs exactly four passes. All slots finish together, so earlier reassignment alone cannot save a wave."]];
    }
    return [];
  }

  function bind(root,paper,panel,{modal,host,go,viewer,signal,space,persist,wide,discuss,close,available,openReference}) {
    const pdf=root.querySelector(".pr-pdf");
    const nav=document.createElement("nav");
    nav.className="ph-outline";
    nav.setAttribute("aria-label","Paper outline");
    const grip=document.createElement("button");
    grip.className="ph-outline-grip";
    grip.setAttribute("role","separator");
    grip.setAttribute("aria-label","Resize outline");
    grip.setAttribute("aria-orientation","vertical");
    pdf.append(nav,grip);
    function sizeOutline(preferred=space.outlineWidth) {
      const width=pdf.clientWidth;
      if (!width) return;
      // Keep at least 280px for the page plus its two 8px margins.
      const min=140, max=Math.max(min,Math.min(Math.floor(width/2),width-296));
      const initial=Math.min(282,Math.max(180,Math.round(width/4)));
      const size=Math.min(max,Math.max(min,Number(preferred)||initial));
      nav.style.setProperty("--outline-width",size+"px");
      grip.setAttribute("aria-valuemin",min);
      grip.setAttribute("aria-valuemax",max);
      grip.setAttribute("aria-valuenow",size);
      grip.setAttribute("aria-valuetext",size+" pixels");
      return size;
    }
    const bounds=new ResizeObserver(()=>sizeOutline());
    bounds.observe(pdf);
    signal.addEventListener("abort",()=>bounds.disconnect());
    paperWorkspace.dragHandle(grip,{
      start() {
        const start=nav.offsetWidth;
        return dx=>{space.outlineWidth=sizeOutline(Math.round(start+dx));};
      },
      reset() {
        delete space.outlineWidth;
        sizeOutline();
      },
      save:persist
    });
    const toggle=document.createElement("button");
    toggle.innerHTML=studioIcon("list")+" Outline";
    toggle.className="ph-toggle";
    nav.hidden=space.outlineHidden ?? matchMedia("(max-width:1199px)").matches;
    toggle.setAttribute("aria-expanded",String(!nav.hidden));
    toggle.onclick=()=>{
      nav.hidden=!nav.hidden;
      toggle.setAttribute("aria-expanded",String(!nav.hidden));
      space.outlineHidden=nav.hidden;
      persist();
    };
    pdf.querySelector(".pr-tools").prepend(toggle);
    const version=paper.guide.version;
    let tree,items,active,tab,loading,request=0,opened,params;
    // Keep the dialog mounted so the current tab, draft and scroll position survive.
    const companion=document.createElement("button");
    companion.className="ph-companion";
    companion.setAttribute("aria-controls",modal.id);
    companion.innerHTML=studioIcon("panelRight")+"<span></span>";
    pdf.querySelector(".pr-actions").append(companion);
    let collapsedAt;
    function collapse(hidden) {
      modal.hidden=hidden;
      companion.setAttribute("aria-expanded",String(!hidden));
      const label=hidden ? "Show companion" : "Hide companion";
      companion.querySelector("span").textContent=label;
      companion.title=label;
      companion.setAttribute("aria-label",label);
    }
    companion.onclick=()=>{
      if (!modal.hidden) collapsedAt=active;
      collapse(!modal.hidden);
      space.companionHidden=modal.hidden;
      persist();
      if (!modal.hidden && active && active!==collapsedAt && tab==="help") highlight(active);
    };
    // Only toolbar toggles update the preference. Explicit questions can
    // still show the companion, and a phone always needs its chapter picker.
    function open() {
      openReference("help");
      if (wide.matches && space.companionHidden) collapse(true);
    }
    // On phones, choosing a chapter temporarily closes the companion to show the PDF.
    let mobileChapter=false,pendingPassage;
    const sources=new Map();
    function evidence(item) {
      if (!sources.has(item)) {
        const reading=viewer.document().then(doc=>extract(doc,item,endOf(item)));
        sources.set(item,reading);
        reading.catch(()=>sources.delete(item));
      }
      return sources.get(item);
    }
    const enabled=()=>root.classList.contains("ph-reading");
    const labels=new Map([
      ["gpt-6.3-astra/gpt-6.2-sol","Astra summaries · Checked by Sol"],
      ["gpt-6-luna/gpt-6-luna","Luna summaries · Second pass by Luna"]
    ]);
    let attribution;
    async function sharedTree() {
      const hash=verifiedPaperSummaries[version];
      if (hash || paper.chapterData) {
        try {
          let data=paper.chapterData;
          if (hash) {
            const res=await fetch("/static/paper-summary-"+version+".json?v="+hash,{credentials:"omit",signal});
            data=res.ok && await res.json();
          }
          const label=labels.get(data.writer+"/"+data.reviewer);
          if (data.version===version && label && data.tree?.length) {
            attribution=label;
            if (!hash) {
              let verified=0, total=0;
              function count(nodes) {
                for (const node of nodes) {
                  total++;
                  if (node.summary) verified++;
                  count(node.children);
                }
              }
              count(data.tree);
              if (verified<total) attribution=verified ? label+" · "+verified+"/"+total+" verified" : "Paper outline";
            }
            // Keep earlier summaries only at the same revision, heading and page.
            // Never attribute those to the batch reviewer.
            function retain(nodes,prior) {
              for (const item of nodes) {
                const old=prior.find(n=>n.title===item.title && n.page===item.page);
                if (!old) continue;
                if (!item.summary && old.summary) {
                  item.summary=old.summary;
                  item.bundled=true;
                }
                retain(item.children,old.children);
              }
            }
            if (paperSummaries[version]) retain(data.tree,paperSummaries[version]);
            return data.tree;
          }
        } catch (error) {
          if (signal.aborted) throw error;
        }
      }
      return paperSummaries[version] || outline(await viewer.document());
    }
    function endOf(item) {
      return tree.includes(item) ? tree[tree.indexOf(item)+1] : items[items.indexOf(item)+1];
    }
    function highlight(item,scroll=true) {
      active=item;
      const index=items.indexOf(item);
      if (space.chapter?.index!==index) {
        space.chapter={index,title:item.title};
        persist();
      }
      for (const container of [nav,panel]) {
        container.querySelector("[aria-current]")?.removeAttribute("aria-current");
        const link=container.querySelector('[data-chapter="'+index+'"]');
        link.setAttribute("aria-current","location");
        const group=link.closest("details");
        for (let parent=group;parent;parent=parent.parentElement.closest("details")) parent.open=true;
        if (container===nav) {
          if (link.offsetTop<nav.scrollTop || link.offsetTop+link.offsetHeight>nav.scrollTop+nav.clientHeight)
            nav.scrollTop=link.offsetTop-20;
        } else if (scroll && tab==="help" && !modal.hidden) {
          const header=modal.querySelector("header");
          modal.scrollTop=index===0 ? 0 : modal.scrollTop+link.getBoundingClientRect().top-header.getBoundingClientRect().bottom-24;
        }
      }
      panel.querySelector("select").value=index;
    }
    function choose(item) {
      if (!wide.matches) {
        mobileChapter=true;
        highlight(item);
        close();
        return viewer.chapter(item);
      }
      if (tab!=="help" && !modal.hidden) openReference("help");
      highlight(item);
      viewer.chapter(item);
    }
    function render() {
      items=[];
      function flatten(node) {items.push(node);node.children.forEach(flatten);}
      tree.forEach(flatten);
      const suggestions=followUps(paper,root);
      const link=(item,side)=>`<button data-chapter="${items.indexOf(item)}">${esc(item.title)}${side?"":"<small>p. "+item.page+"</small>"}</button>`;
      function draw(item,side) {
        let body=link(item,side);
        if (!side && item.summary) {
          body+='<p class="ph-summary">'+esc(item.summary)+'</p>';
          if (item.bundled) body+='<small class="muted">Earlier GymHub summary</small>';
        }
        if (!side) {
          const i=items.indexOf(item), tip=suggestions[tree.indexOf(item)];
          body+=`<div class="ph-actions">
            ${tip?`<button data-tip="${i}" aria-expanded="false" aria-controls="ph-tip-${i}">${studioIcon("chevron")}${esc(tip[0])}</button>`:""}
            ${available || !tip ? `<button data-ask="${i}" aria-expanded="false" aria-controls="ph-chat">${studioIcon("chat")}<span>Ask</span><span class="ph-quote">Ask about selection</span></button>`:""}
          </div>
          ${tip?`<div class="ph-tip" id="ph-tip-${i}" hidden></div>`:""}
          <div class="ph-thread"></div>`;
        }
        if (item.children.length) body+='<details><summary>'+(side?'<span class="sr-only">Sections of '+esc(item.title)+'</span>':item.children.some(child=>child.summary)?"Section summaries":"Sections")+'</summary>'+
          item.children.map(child=>draw(child,side)).join("")+'</details>';
        return '<div class="ph-entry">'+body+'</div>';
      }
      nav.innerHTML=tree.map(item=>draw(item,true)).join("");
      panel.innerHTML=`<div class="ph-intro"><p class="paper-tag">${attribution || (paperSummaries[version]?"AI summaries":"Paper outline")} · ${tree.length} ${tree[0].fallback?"pages":"chapters"}</p>
        <h3>${esc(paper.title)}</h3>
        <select aria-label="Choose chapter">${items.map((item,i)=>`<option value="${i}">${esc(item.title)}</option>`).join("")}</select></div>`+
        tree.map(item=>draw(item,false)).join("") + '<div data-chapter-finish></div>';
      paperPaths.chapterFinish(panel.querySelector("[data-chapter-finish]"), paper);
      panel.querySelector("select").onchange=e=>highlight(items[e.target.value]);
      counts();
      for (const box of [panel,nav]) {
        box.onclick=e=>{
          const button=e.target.closest("button");
          if (!button || host.contains(button)) return;
          if (button.hasAttribute("data-ask")) {
            const item=items[button.dataset.ask];
            const quote=selection?.button===button ? selection.text : "";
            if (quote) window.getSelection().removeAllRanges();
            return ask(item,quote);
          }
          if (button.hasAttribute("data-tip")) {
            const item=items[button.dataset.tip];
            const box=panel.querySelector("#ph-tip-"+button.dataset.tip);
            button.setAttribute("aria-expanded",String(box.hidden));
            box.hidden=!box.hidden;
            if (!box.hidden) {
              showTip(item,box);
              box.scrollIntoView({block:"nearest"});
            }
            return;
          }
          if (button.hasAttribute("data-source-page")) return go(+button.dataset.sourcePage);
          if (button.hasAttribute("data-chapter")) choose(items[button.dataset.chapter]);
        };
      }
    }
    // Only a deliberate click copies a summary selection into the editable
    // question. Ignore the PDF, notebook, previous replies and other chapters.
    let selection;
    if (available) {
      document.addEventListener("selectionchange",()=>{
        if (selection) {
          selection.button.classList.remove("ph-selected");
          selection=null;
        }
        if (tab!=="help") return;
        const sel=window.getSelection();
        if (!sel?.rangeCount || sel.isCollapsed) return;
        const range=sel.getRangeAt(0);
        const paragraph=range.startContainer.parentElement?.closest(".ph-summary");
        if (!paragraph || !panel.contains(paragraph) || !paragraph.contains(range.endContainer) ||
            paragraph.querySelector("button")) return;
        const text=sel.toString().trim();
        if (!text || text.length>500) return;
        const button=paragraph.closest(".ph-entry").querySelector(":scope > .ph-actions [data-ask]");
        selection={button,text};
        button.classList.add("ph-selected");
      },{signal});
      panel.addEventListener("mousedown",e=>{
        if (selection?.button.contains(e.target)) e.preventDefault();
      },{signal});
    }
    async function load() {
      loading=true;
      panel.textContent="Reading the paper outline…";
      try {
        tree=await sharedTree();
        if (signal.aborted) return;
        render();
        if (enabled()) {
          if (pendingPassage) {
            const passage=pendingPassage;
            pendingPassage=null;
            return askPassage(passage);
          }
          const entry=items[space.chapter?.index] || tree[0];
          highlight(entry);
          requestAnimationFrame(()=>{if(tab==="help") highlight(active);});
          if (wide.matches) await viewer.chapter(entry);
        }
      } catch {
        if (!pdf.open) collapse(false);
        panel.innerHTML='<p>Could not load the outline.</p><button>Retry</button>';
        panel.querySelector("button").onclick=load;
      } finally { loading=false; }
    }
    function showTip(item,box) {
      const [,page,text]=followUps(paper,root)[tree.indexOf(item)];
      box.innerHTML=`<p>${esc(text)}</p><button data-source-page="${page}">View p. ${page}</button>`;
      if (paper.flash && item===tree[2]) {
        const weight=root.querySelector("[data-weight]");
        const k=Number(weight.value);
        const share=(100/(k+2)).toFixed(1)+"%";
        const fraction=k===1?"1":"1/"+k;
        const row=(label,a,b)=>`<div><small>${label}</small><span style="flex:1">${a}</span><span style="flex:1">${a}</span><span style="flex:${k}">${b}</span></div>`;
        box.insertAdjacentHTML("afterbegin",`<div class="ph-ratio" aria-label="Relative weights before and after rescaling">
          ${row("Weights",1,k)}${row("Scaled",fraction,1)}
          <div><small>First token’s share · ${share} in both rows</small><button data-try>Try in Code →</button></div>
        </div>`);
        box.querySelector("[data-try]").onclick=()=>openReference("code");
      }
    }
    const settings=()=>JSON.stringify([...root.querySelectorAll(paper.flash?"[data-weight]":".ps-lab [data-param]")].map(el=>Number(el.value)));
    function counts() {
      const current=settings();
      const matches=new Map();
      for (const t of space.threads) {
        if (!t.parent && t.pick?.chapter && !t.pick.raw && JSON.stringify(t.params)===current)
          matches.set(t.pick.page+" "+t.pick.label,t.channels[0]);
      }
      for (const button of panel.querySelectorAll("[data-ask]")) {
        const item=items[button.dataset.ask];
        const c=matches.get(item.page+" "+item.title),n=c?.turns.length;
        button.querySelector("span").textContent=opened===item?"Close" : c?.draft?"Draft":n?n+" "+(n===1?"reply":"replies"):"Ask";
      }
    }
    function detach() {
      request++;
      if (!opened) return;
      const button=panel.querySelector('[data-ask="'+items.indexOf(opened)+'"]');
      button.setAttribute("aria-expanded","false");
      button.removeAttribute("aria-busy");
      opened=null;
      space.discuss=false;
      modal.querySelector(".ph-all").after(host);
      host.hidden=true;
      host.replaceChildren();
      counts();
    }
    function show(next) {
      collapse(false);
      tab=next;
      if (!tab || tab==="chat") {
        pendingPassage=null;
        detach();
        root.classList.remove("ph-reading");
      }
      if (tab!=="help") return;
      mobileChapter=false;
      const opening=!enabled();
      root.classList.add("ph-reading");
      if (!items && !loading) load();
      else if (items) {
        if (opened && params!==settings()) detach();
        if (opened) space.discuss=true;
        counts();
        for (const button of panel.querySelectorAll('[data-tip][aria-expanded="true"]'))
          showTip(items[button.dataset.tip],panel.querySelector("#ph-tip-"+button.dataset.tip));
        if (!active) active=tree[0];
        if (opening && wide.matches) viewer.chapter(active);
        requestAnimationFrame(()=>{if(tab==="help") highlight(active);});
      }
    }
    function insertQuote(quote) {
      const input=host.querySelector("textarea");
      if (!input) return;
      const prefix="“"+quote+"” ";
      if (prefix.length+input.value.length<=input.maxLength && !input.value.startsWith(prefix)) {
        input.value=prefix+input.value;
        input.dispatchEvent(new Event("input"));
      }
      input.focus();
      input.setSelectionRange(input.value.length,input.value.length);
    }
    function chapterAt(page,top) {
      return items.findLast(item=>item.page<page || (item.page===page && item.top<=top+.005)) || tree[0];
    }
    function askPassage(passage) {
      if (!enabled() && !mobileChapter) return false;
      if (modal.hidden) collapse(false);
      if (tab!=="help") openReference("help");
      if (!items) pendingPassage=passage;
      else ask(chapterAt(passage.page,passage.pageTop),"",passage);
      return true;
    }
    async function ask(item,quote="",passage) {
      const toggle=opened===item && !passage;
      if (toggle && quote && host.closest(".ph-thread")) return insertQuote(quote);
      detach();
      if (toggle && !quote) return;
      const index=items.indexOf(item),button=panel.querySelector('[data-ask="'+index+'"]');
      const slot=button.closest(".ph-entry").querySelector(":scope > .ph-thread");
      const tip=panel.querySelector("#ph-tip-"+index);
      const token=++request;
      opened=item;
      params=settings();
      highlight(item,false);
      button.setAttribute("aria-expanded","true");
      counts();
      let chapter={pages:[]};
      if (available) {
        button.setAttribute("aria-busy","true");
        button.querySelector("span").textContent="Loading…";
        try { chapter={...await evidence(item)}; }
        catch { /* A cached summary still works when the PDF is offline. */ }
      }
      if (signal.aborted || token!==request || !modal.open) return;
      if (tip && !tip.hidden) chapter.example=tip.querySelector("p").textContent;
      const pick=passage ?
        {...passage,label:item.title,chapter:{...chapter,startPage:item.page,summary:item.summary}} :
        {page:item.page,label:item.title,quote:item.summary||item.title,chapter};
      button.removeAttribute("aria-busy");
      slot.append(host);
      host.hidden=false;
      discuss(pick);
      counts();
      if (tab==="help") {
        if (quote) insertQuote(quote);
        else host.querySelector("textarea")?.focus({preventScroll:true});
        (host.querySelector("form") || host).scrollIntoView({block:"nearest"});
      }
    }
    root.addEventListener("paperposition",({detail:{page,top}})=>{
      if (!items || tab!=="help" || !wide.matches) return;
      const item=chapterAt(page,top);
      if (item!==active) highlight(item);
    },{signal});
    return {show,open,askPassage,inline:()=>!!opened,active:enabled};
  }
  return {bind,outline,extract};
})();

// The offline publisher uses the same bookmark positions and section boundaries.
if (typeof module!=="undefined") module.exports=paperChapters;
