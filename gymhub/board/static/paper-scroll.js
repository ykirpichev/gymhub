"use strict";

const paperScroll = (() => {
  function viewer() {
    return `<dialog class="pr-pdf" aria-label="Original paper">
      <div class="pr-tools">
        <strong>${studioIcon("file")} Original paper</strong>
        <div class="pr-location">
          <button data-pdf-back aria-label="Previous PDF location" title="Previous PDF location">${studioIcon("arrow")}</button>
          <button data-pdf-forward aria-label="Next PDF location" title="Next PDF location">${studioIcon("arrow")}</button>
          <form data-page-form><input type="number" min="1" required aria-label="PDF page number"><span data-counter></span></form>
        </div>
        <div class="pr-actions">
          <button data-zoom aria-label="Toggle zoom">${studioIcon("search")}<span>Zoom</span></button>
          <button data-pin aria-pressed="false" title="Keep this page when changing guide sections">${studioIcon("pin")}<span>Pin</span></button>
          <a data-external target="_blank" rel="noopener noreferrer" aria-label="Open on arXiv" title="Open on arXiv">${studioIcon("external")}</a>
          <button data-close aria-label="Hide PDF" title="Hide PDF">${studioIcon("close")}</button>
        </div>
      </div>
      <div class="pr-tour" role="group" aria-label="Passages in this step" hidden>
        <button aria-label="Previous passage">${studioIcon("chevron")}</button>
        <button data-tour-label></button>
        <button aria-label="Next passage">${studioIcon("chevron")}</button>
      </div>
      <div class="pr-pages" tabindex="0" aria-label="Continuous PDF">
        <p role="status"></p><div class="pr-roll"></div>
      </div>
    </dialog>`;
  }

  // Reuse one worker across checks and release it on route changes.
  const build = "https://cdn.jsdelivr.net/npm/pdfjs-dist@5.4.624/build/";
  let task, active;
  function dispose() {
    if (!task) return;
    // PDF.js can reject inside its worker if torn down during document
    // initialization. Let it finish loading, with a bound for stalled fetches.
    const previous = task;
    task = null;
    const timeout = setTimeout(release,5000);
    function release() {
      clearTimeout(timeout);
      if (!previous.destroyed) previous.destroy().catch(()=>{});
    }
    previous.promise.then(release,release);
  }
  async function documentFor(guide) {
    const pdf = await import(build + "pdf.min.mjs");
    if (guide.version !== active?.version) return;
    pdf.GlobalWorkerOptions.workerSrc = build + "pdf.worker.min.mjs";
    task ??= pdf.getDocument({url:"https://arxiv.org/pdf/" + guide.version, isEvalSupported:false});
    return task.promise;
  }

  // Match only the exact normalized excerpt on this page. PDF.js may
  // split a word across text items or use ligatures. Never guess a region
  // when the source changed or the PDF has no text layer.
  async function locate(source, viewport, excerpt) {
    const normalize = s => s.normalize("NFKD").toLowerCase().replace(/[^a-z0-9]/g,"");
    const phrase = normalize(excerpt);
    if (!phrase || !source.getTextContent) return null;
    const {items} = await source.getTextContent();
    const spans = [];
    let text = "";
    for (const item of items) {
      if (!item.str) continue;
      const start = text.length;
      text += normalize(item.str);
      if (start !== text.length) spans.push({item,start,end:text.length});
    }
    const first = text.indexOf(phrase);
    if (first < 0) return null;
    let left = viewport.width, top = viewport.height, right = 0, bottom = 0;
    for (const {item,start,end} of spans) {
      if (end <= first || start >= first + phrase.length) continue;
      const [x,y] = viewport.convertToViewportPoint(item.transform[4],item.transform[5]);
      left = Math.min(left,x);
      right = Math.max(right,x + item.width * viewport.scale);
      top = Math.min(top,y - item.height * viewport.scale);
      bottom = Math.max(bottom,y + item.height * viewport.scale * .25);
    }
    const bounds=[left/viewport.width,top/viewport.height,right/viewport.width,bottom/viewport.height];
    // A short heading can be much narrower than the paragraph below it.
    // Keep the highlight exact, but frame the surrounding text column.
    const lines=new Map();
    for (const {item} of spans) {
      const [x,y]=viewport.convertToViewportPoint(item.transform[4],item.transform[5]);
      if (y<top-60 || y>bottom+190) continue;
      const row=Math.round(y/3);
      const line=lines.get(row) || [];
      line.push([x/viewport.width,(x+item.width*viewport.scale)/viewport.width]);
      lines.set(row,line);
    }
    const across=[...lines.values()].filter(line=>line.some(([l,r])=>l<.51 && r>.49));
    const column=lines.size>=4 && across.length<lines.size/4;
    const frame=column && bounds[2]<=.5 ? [.05,.5] :
      column && bounds[0]>=.5 ? [.5,.95] : [.07,.93];
    return {bounds,frame:[Math.min(frame[0],bounds[0]),Math.max(frame[1],bounds[2])]};
  }

  // Remove only empty print margins. Keep the complete page coordinate
  // system for text selection, authored anchors and saved positions.
  function trimMargins(slot,canvas) {
    if (slot.style.clipPath) return;
    const {width,height} = canvas;
    const depth = Math.floor(height*.1);
    if (!depth) return;
    const context = canvas.getContext("2d");
    function blankRows(bottom) {
      const pixels = context.getImageData(0,bottom ? height-depth : 0,width,depth).data;
      for (let row=0;row<depth;row++) {
        const start = (bottom ? depth-row-1 : row)*width*4;
        for (let i=start;i<start+width*4;i+=4) {
          if (pixels[i+3] && Math.min(pixels[i],pixels[i+1],pixels[i+2])<250) return row;
        }
      }
      return depth;
    }
    const top = slot.previousElementSibling ? Math.max(0,blankRows(false)-height*.012) : 0;
    const bottom = slot.nextElementSibling ? Math.max(0,blankRows(true)-height*.012) : 0;
    slot.dataset.trim = top/height;
    slot.style.clipPath = `inset(${100*top/height}% 0 ${100*bottom/height}%)`;
    // Vertical margin percentages resolve against the containing width.
    slot.style.marginBlock = `${-100*top/width}% ${-100*bottom/width}%`;
  }

  function bind(root, paper) {
    const g = paper.guide;
    if (active?.version !== g.version) {
      active = g;
      state.disposers.push(() => { active = null; dispose(); });
    }
    const dialog = root.querySelector(".pr-pdf");
    const find = selector => dialog.querySelector(selector);
    const pages = find(".pr-pages"), roll = find(".pr-roll"), status = find("[role=status]");
    const field = find("[data-page-form] input");
    const open = root.querySelector("[data-open-paper]");
    const sheets = [], mounted = new Map();
    let doc, position, target, save, initial, generation = 0, ready = false;
    const sheet = n => sheets[n-1];
    // Keep the complete figure and caption together at reading width. Only
    // magnify a column automatically when the pane is too narrow for a page.
    let frame;
    function setZoom() {
      const {zoom} = position;
      let scale = zoom ? 1.9 : 1;
      if (zoom==null && frame && pages.clientWidth<480) {
        const fraction = frame[1]-frame[0];
        if (paper.singlePath) scale = Math.max(1,Math.min(2.5,1/(fraction+32/612)));
        else if (fraction<.48) scale = 1.9;
      }
      roll.style.width = scale*100+"%";
      const button = find("[data-zoom]");
      button.querySelector("span").textContent = scale>1 ? "Fit" : "Zoom";
      button.title = scale>1 ? "Fit page width" : "Zoom in";
    }
    const live = () => dialog.open && root.isConnected;
    function toolbar() {
      const {page,back,forward,locked} = position;
      if (document.activeElement !== field) field.value = page;
      find("[data-external]").href = "https://arxiv.org/pdf/"+g.version+"#page="+page;
      find("[data-pdf-back]").disabled = !back.length;
      find("[data-pdf-forward]").disabled = !forward.length;
      find("[data-pin]").setAttribute("aria-pressed",String(!!locked));
      find("[data-pin] span").textContent = locked ? "Pinned" : "Pin";
    }
    // Every slot occupies its final width from the outset. Remember a point
    // inside the page so changing the split or zoom keeps the same passage.
    // Adjacent full-size boxes overlap by the clipped whitespace. Switch
    // the current page only at the visible start of the next one.
    const start = el => el.offsetTop + Math.round((Number(el.dataset.trim)||0)*el.offsetHeight);
    function pageAt(y) {
      let lo = 0, hi = sheets.length;
      while (hi-lo>1) {
        const mid = (lo+hi)>>1;
        if (start(sheets[mid])<=y) lo=mid;
        else hi=mid;
      }
      return lo+1;
    }
    const inset = () => Math.min(64,Math.round(pages.clientHeight*.15));
    let restoredWidth;
    function capture() {
      // A scroll from the previous split can arrive before ResizeObserver
      // restores the same passage at the new width. Ignore those old pixels.
      if (!ready || !live() || roll.offsetWidth!==restoredWidth) return;
      const n = pageAt(pages.scrollTop+inset());
      if (position.page!==n) {
        position.page=n;
        position.box=null;
        frame=null;
        find("mark")?.remove();
        toolbar();
      }
      position.top = (pages.scrollTop+inset()-sheet(n).offsetTop)/sheet(n).offsetHeight;
      if (root.classList.contains("ph-reading")) {
        root.dispatchEvent(new CustomEvent("paperposition",{detail:{page:n,top:position.top}}));
      }
      position.center = (pages.scrollLeft+pages.clientWidth/2)/restoredWidth;
      return true;
    }
    function restore() {
      const el = sheet(position.page);
      restoredWidth=roll.offsetWidth;
      pages.scrollTo({left:position.center*restoredWidth-pages.clientWidth/2,
        top:Math.max(start(el)+1,el.offsetTop+position.top*el.offsetHeight)-inset(),behavior:"instant"});
    }
    function unmount(n) {
      mounted.get(n).render?.cancel?.();
      mounted.delete(n);
      sheet(n).querySelectorAll("canvas,.ps-text,button").forEach(el=>el.remove());
    }
    async function mount(n) {
      if (mounted.has(n)) return;
      const el = sheet(n), entry = {};
      mounted.set(n,entry);
      const stale = () => !live() || mounted.get(n)!==entry;
      try {
        const source = await doc.getPage(n);
        if (stale()) return;
        const base = source.getViewport({scale:1});
        if (Math.abs(el.offsetHeight-el.offsetWidth*base.height/base.width)>1) {
          if (ready) capture();
          el.style.aspectRatio = base.width+" / "+base.height;
          if (ready) restore();
        }
        const viewport = source.getViewport({scale:Math.min(3,1800/base.width)});
        const canvas = document.createElement("canvas");
        canvas.width = viewport.width;
        canvas.height = viewport.height;
        canvas.setAttribute("aria-label",paper.title+", page "+n);
        entry.render = source.render({canvasContext:canvas.getContext("2d"),viewport});
        await entry.render.promise;
        if (stale()) return;
        entry.render = null;
        el.prepend(canvas);
        // FlashAttention uses fixed letter-size pages. Keep their geometry
        // stable while jumping across unrendered pages at different zooms.
        if (!paper.singlePath && !el.style.clipPath) {
          if (ready) capture();
          trimMargins(el,canvas);
          if (ready) restore();
        }
        const layer = await paperStudy.pdfText(source,viewport).catch(()=>null);
        if (stale() || !layer) return;
        layer.dataset.page=n;
        el.append(layer);
        root.dispatchEvent(new CustomEvent("paperpage",{detail:entry.noteId}));
        delete entry.noteId;
      } catch {
        if (stale()) return;
        const retry = document.createElement("button");
        retry.textContent = "Retry page "+n;
        retry.onclick = ()=>{ unmount(n); mount(n); };
        el.append(retry);
      }
    }
    // Only rasterize the viewport and its immediate neighbors, even on a
    // direct jump into a long appendix. Keep the empty slots for scrolling.
    function refresh() {
      if (!capture()) return;
      const first = Math.max(1,pageAt(pages.scrollTop)-1);
      const last = Math.min(sheets.length,pageAt(pages.scrollTop+pages.clientHeight)+1);
      for (const n of mounted.keys()) if (n<first || n>last) unmount(n);
      mount(position.page);
      for (let n=first;n<=last;n++) mount(n);
    }
    function locationInPaper() {
      const {page,box,zoom,top,center} = position;
      return {page,box,zoom,top,center};
    }
    function suspend() {
      generation++;
      ready=false;
      dialog.close();
      root.classList.remove("pr-split");
      for (const n of mounted.keys()) unmount(n);
    }
    async function show(n,box,noteId,offsets) {
      if (!Number.isSafeInteger(n) || n<1 || (doc && n>doc.numPages)) return;
      if ((!offsets || offsets.chapter) && ready && (position.page!==n || JSON.stringify(position.box)!==JSON.stringify(box))) {
        position.back = [...position.back.slice(-19),locationInPaper()];
        position.forward = [];
      }
      const token = ++generation;
      const stale = () => token!==generation || !live();
      ready=false;
      Object.assign(position,{page:n,box,hidden:false,top:undefined,center:.5});
      root.classList.add("pr-split");
      dialog.open=true;
      toolbar();
      frame = null;
      find("mark")?.remove();
      if (!doc) status.textContent = "Loading paper…";
      try {
        const pdf = doc || await documentFor(g);
        if (!pdf || stale()) return;
        if (n>pdf.numPages) throw Error("Invalid page");
        const source = await pdf.getPage(n);
        if (stale()) return;
        const viewport = source.getViewport({scale:1});
        if (!doc) {
          doc=pdf;
          field.max=doc.numPages;
          find("[data-counter]").textContent=" / "+doc.numPages;
          for (let i=0;i<doc.numPages;i++) {
            const slot = document.createElement("div");
            slot.className="pr-sheet";
            slot.style.aspectRatio=viewport.width+" / "+viewport.height;
            sheets.push(slot);
          }
          roll.append(...sheets);
        }
        status.textContent="";
        const el = sheet(n);
        el.style.aspectRatio=viewport.width+" / "+viewport.height;
        const excerpt=typeof box==="string" && await locate(source,viewport,box).catch(()=>null);
        const bounds=Array.isArray(box) ? box.map((v,i)=>v/(i%2 ? 792 : 612)) : excerpt?.bounds;
        if (stale()) return;
        let mark;
        if (bounds) {
          const [x,y,right,bottom] = bounds;
          mark = document.createElement("mark");
          mark.style.cssText = `left:${x*100}%;top:${y*100}%;width:${(right-x)*100}%;height:${(bottom-y)*100}%`;
          frame = paper.singlePath && excerpt ? excerpt.frame : [x,right];
          position.center=(frame[0]+frame[1])/2;
        }
        setZoom();
        if (Number.isFinite(offsets?.top)) {
          position.top=offsets.top;
          position.center=offsets.center;
        } else {
          // Migrate the old single-page pixel offsets when present.
          position.top = offsets ? ((offsets.y || 0)+inset())/el.offsetHeight
            : Math.max(inset()/el.offsetHeight,bounds?.[1] || 0);
          if (offsets) position.center=((offsets.x || 0)+pages.clientWidth/2)/roll.offsetWidth;
        }
        // A section change can resize the split and reset the scroll offset.
        // Let layout settle before reading scrollTop back into the bookmark.
        if (paper.singlePath) {
          await mount(n);
          if (stale()) return;
          await new Promise(requestAnimationFrame);
          if (stale()) return;
        }
        restore();
        if (mark) el.append(mark);
        ready=true;
        refresh();
        if (noteId) {
          if (el.querySelector(".ps-text")) root.dispatchEvent(new CustomEvent("paperpage",{detail:noteId}));
          else if (mounted.has(n)) mounted.get(n).noteId=noteId;
        }
        save();
      } catch {
        if (stale()) return;
        if (!doc) dispose();
        status.innerHTML='Paper unavailable. <button>Retry</button> or open the original on arXiv.';
        status.querySelector("button").onclick=()=>show(n,box,noteId,offsets);
      }
    }
    function align(n,box) {
      if (!position.hidden && !position.locked) show(n,box);
    }
    function follow(section) {
      if (section!==initial && !position.hidden) {
        if (!position.locked) show(...target(section));
        else if (!dialog.open) resume();
      }
      initial=null;
    }
    function resume() {
      show(position.page,position.box,undefined,{...locationInPaper(),x:position.x,y:position.y});
    }
    function travel(from,to) {
      if (!from.length) return;
      to.push(locationInPaper());
      const dest=from.pop();
      position.zoom=dest.zoom;
      show(dest.page,dest.box,undefined,dest);
    }
    find("[data-pdf-back]").onclick=()=>travel(position.back,position.forward);
    find("[data-pdf-forward]").onclick=()=>travel(position.forward,position.back);
    find("[data-page-form]").onsubmit=e=>{
      e.preventDefault();
      const n=field.valueAsNumber;
      field.blur();
      show(n,null);
    };
    field.onblur=()=>{field.value=position.page;};
    find("[data-pin]").onclick=()=>{
      position.locked=!position.locked;
      toolbar();
      save();
    };
    find("[data-zoom]").onclick=()=>{
      position.zoom=roll.style.width==="100%";
      const mark=find("mark");
      if (position.zoom && mark) position.center=(mark.offsetLeft+mark.offsetWidth/2)/roll.offsetWidth;
      toolbar();
      setZoom();
      if (ready) { restore(); refresh(); }
      save();
    };
    find("[data-close]").onclick=()=>{
      position.hidden=true;
      suspend();
      save();
      open.focus({preventScroll:true});
    };
    open.onclick=()=>{
      if (dialog.open) find("[data-close]").click();
      else if (position.locked && position.page) resume();
      else show(...target(root.querySelector(".paper-step[open]")));
    };
    function connect(resolve,space,persist,later,signal,restorePosition,isRecall,nodeTarget) {
      target=section=>resolve(section,nodeTarget);
      save=persist;

      position=space.pdf ??= {};
      position.back ??= [];
      position.forward ??= [];
      initial=root.querySelector(".paper-step[open]");
      pages.addEventListener("scroll",()=>{
        if (!ready) return;
        refresh();
        later();
      },{signal});
      const observer=new ResizeObserver(()=>{
        if (!ready || !live()) return;
        if (position.zoom==null && frame) {
          const wasFit=roll.style.width==="100%";
          setZoom();
          if (wasFit) position.center=(frame[0]+frame[1])/2;
        }
        restore();
        refresh();
      });
      observer.observe(pages);
      signal.addEventListener("abort",()=>{
        observer.disconnect();
        generation++;
        for (const n of mounted.keys()) unmount(n);
      });
      // A whole page is illegible above the guide on a phone. Wait for a citation or the PDF button.
      if (!position.page && matchMedia("(max-width: 600px)").matches) position.hidden=true;
      if (isRecall || position.hidden) return;
      if (position.page && (position.locked || (restorePosition && (position.open || Number.isFinite(position.top))))) resume();
      else show(...target(initial));
    }
    return {connect,show,align,follow,suspend,capture,
      document:()=>documentFor(g),
      chapter:({page,top})=>show(page,null,null,{top,center:.5,chapter:true})};
  }
  return {viewer,bind};
})();
