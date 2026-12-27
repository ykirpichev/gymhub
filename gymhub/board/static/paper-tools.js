"use strict";

const paperTools = (() => {
  // Each example prints one number per named output. The FlashAttention
  // example uses the guide's three values and two tiles, on the same inputs.
  const attention = {
    title:"Standard vs. tiled attention",
    concept:"The first tile contains 2 and 6. The second contains 10. Change the weight of 10 and compare the two outputs.",
    inputs:[["weight","Weight of 10",[1,2,3,4,5,6,7,8],4]],
    rows:["Standard","Tiled","Absolute difference"],
    python:`from math import exp, log
scores = [0, 0, log(weight)]
values = [2, 6, 10]

# Standard: keep all three weights.
w = [exp(s) for s in scores]
full = sum(a*b for a, b in zip(w, values)) / sum(w)

# Tiled: keep only the running statistics.
peak = -float("inf")
total = mass = 0
for start in (0, 2):
    s = scores[start:start+2]
    v = values[start:start+2]
    new_peak = max(peak, max(s))
    scale = exp(peak - new_peak)
    block = [exp(a - new_peak) for a in s]
    total = total*scale + sum(a*b for a, b in zip(block, v))
    mass = mass*scale + sum(block)
    peak = new_peak
tiled = total / mass
print(full, tiled, abs(full - tiled))`
  };

  function bindCode(panel,lab,controls,signal) {
    const find=s=>panel.querySelector(s);
    panel.innerHTML=`<h3>${esc(lab.title)}</h3><p>${esc(lab.concept)}</p>
      <div class="ps-params"></div>
      <div class="ph-run"><button class="primary" type="button">Run Python</button>
        <small>Runs in your browser</small></div>
      <p role="status">The first run downloads Python and NumPy.</p>
      <div data-comparison></div>
      <pre tabindex="0"><code></code></pre>`;
    const status=find("[role=status]"), run=find("button"), output=find("[data-comparison]");
    const inputs=controls.map((control,i)=>{
      const select=control.cloneNode(true);
      select.removeAttribute("data-weight");
      select.removeAttribute("data-param");
      const label=document.createElement("label");
      label.append(lab.inputs[i][1],select);
      find(".ps-params").append(label);
      select.onchange=()=>{
        control.value=select.value;
        control.dispatchEvent(new Event("change",{bubbles:true}));
      };
      return select;
    });
    let last,worker,timer,turn=0,busy=false;
    const settings=()=>controls.map(control=>Number(control.value));
    function stop(message) {
      turn++;
      clearTimeout(timer);
      worker?.close();
      worker=null;
      busy=false;
      run.textContent="Run Python";
      status.textContent=message;
    }
    function refresh() {
      const values=settings();
      inputs.forEach((input,i)=>input.value=String(values[i]));
      const source=lab.inputs.map(([name],i)=>name+" = "+values[i]).join("\n")+"\n"+lab.python;
      if (find("code").textContent===source) return;
      if (busy) stop("Inputs changed.");
      const code=find("code");
      code.textContent=source;
      import("./python-highlight.js").then(({paintPython})=>{
        if (code.textContent===source) paintPython(code,source);
      }).catch(()=>{});
      output.replaceChildren();
      if (last) status.textContent="Run again to compare with your last result.";
    }
    function result(text) {
      const values=text.trim().split(/\s+/).map(Number);
      if (values.length!==lab.rows.length || !values.every(Number.isFinite)) {
        stop("Unexpected output. Check the example.");
        return;
      }
      const current={values,inputs:settings()};
      const fmt=n=>Math.abs(n)>0 && Math.abs(n)<1e-5 ? n.toExponential(2) : +n.toPrecision(7);
      const row=(label,a,b)=>`<tr><th scope="row">${esc(label)}</th>${last?`<td>${fmt(a)}</td>`:""}<td>${fmt(b)}</td></tr>`;
      output.innerHTML=`<table><thead><tr><th>Result</th>${last?"<th>Previous</th>":""}<th>This run</th></tr></thead><tbody>
        ${lab.inputs.map(([,label],i)=>row(label,last?.inputs[i],current.inputs[i])).join("")}
        ${lab.rows.map((label,i)=>row(label,last?.values[i],values[i])).join("")}</tbody></table>`;
      last=current;
      stop(lab===attention ? (values[2]<1e-10 ? "Outputs agree within rounding." : "Outputs differ.") : "Run complete.");
    }
    run.onclick=async()=>{
      if (busy) return stop("Stopped.");
      const mine=++turn;
      busy=true;
      run.textContent="Stop";
      status.textContent="Loading Python…";
      output.replaceChildren();
      timer=setTimeout(()=>stop("Python timed out. Try again."),120000);
      try {
        const {session}=await import("./scratchpad.js");
        if (mine!==turn) return;
        worker=session(panel,data=>{
          if (mine!==turn) return;
          if (data.stage) status.textContent=data.stage;
          else if (data.error || data.failed) stop(data.error || data.output || "Run failed.");
          else result(data.output);
        });
        await worker.start({source:find("code").textContent});
      } catch(error) {
        if (mine===turn) stop(error.message);
      }
    };
    signal.addEventListener("abort",()=>stop(""));
    return {refresh,leave:()=>{if(busy) stop("Stopped.");}};
  }

  function bind(root,paper,options) {
    const {modal,host,signal,close,openReference,discuss}=options;
    const lab=paper.flash ? attention : paper.guide.experiment;
    const controls=[...root.querySelectorAll(paper.flash ? "[data-weight]" : ".ps-lab [data-param]")];
    const hasCode=lab?.python && !lab.planning && controls.length===lab.inputs.length;
    const heading=modal.querySelector("h2");
    const tabs=document.createElement("div");
    tabs.className="ph-tabs";
    tabs.setAttribute("role","tablist");
    tabs.setAttribute("aria-label","Paper tools");
    heading.after(tabs);
    host.id="ph-chat";
    const panels={help:document.createElement("section")};
    if (hasCode) panels.code=document.createElement("section");
    const labels={help:"Reading companion",code:"Code"};
    const buttons={};
    for (const [id,panel] of Object.entries(panels)) {
      const button=buttons[id]=document.createElement("button");
      button.setAttribute("role","tab");
      button.id="ph-tab-"+id;
      panel.id="ph-"+id;
      button.setAttribute("aria-controls",panel.id);
      button.textContent=labels[id];
      tabs.append(button);
      modal.append(panel);
      button.onclick=()=>{
        if (id==="help" && selected==="code" && !chapters.active()) return discuss();
        if (id!==selected) openReference(id);
      };
    }
    tabs.onkeydown=e=>{
      if (!["ArrowLeft","ArrowRight","Home","End"].includes(e.key)) return;
      e.preventDefault();
      const list=Object.values(buttons);
      const offset=e.key==="ArrowLeft" ? -1 : 1;
      const i=e.key==="Home" ? 0 : e.key==="End" ? list.length-1 : (list.indexOf(e.target)+offset+list.length)%list.length;
      list[i].click();
      list[i].focus();
    };
    const chapters=paperChapters.bind(root,paper,panels.help,options);
    const code=hasCode && bindCode(panels.code,lab,controls,signal);
    let selected;
    const all=document.createElement("button");
    all.className="ph-all";
    all.textContent="View chapter summaries";
    all.onclick=()=>openReference("help");
    host.before(all);
    function show(tab) {
      selected=tab;
      tabs.hidden=!tab;
      heading.hidden=!!tab;
      modal.dataset.reference=tab && tab!=="chat" ? tab : "";
      all.hidden=tab!=="chat";
      chapters.show(tab);
      const back=modal.querySelector("[data-close-study]");
      back.textContent=chapters.active() ? "Guide" : "×";
      back.setAttribute("aria-label",chapters.active() ? (paper.singlePath ? "Open five-question guide" : "Open guide") : "Close");
      if (!chapters.inline()) host.hidden=!!tab && tab!=="chat";
      for (const [id,panel] of Object.entries(panels)) {
        const active=id===tab || (tab==="chat" && id==="help");
        panel.hidden=id!==tab;
        buttons[id].setAttribute("aria-selected",String(active));
        buttons[id].tabIndex=active?0:-1;
        buttons[id].setAttribute("aria-controls",tab==="chat" && id==="help" ? host.id : panel.id);
        panel.setAttribute("role","tabpanel");
        panel.setAttribute("aria-labelledby",buttons[id].id);
      }
      if (tab==="code") code.refresh();
      else if (code) code.leave();
    }
    show("");
    root.querySelector("[data-guide-help]").onclick=()=>modal.open && selected==="help" ? close() : openReference("help");
    for (const step of root.querySelectorAll(".paper-step")) step.addEventListener("toggle",()=>{
      if (!modal.open || !step.open) return;
      if (chapters.active()) return;
      if (selected==="chat") discuss();
    },{signal});
    function update() {
      if (!modal.open) return;
      if (selected==="code") code.refresh();
      if (selected==="chat") discuss();
    }
    root.addEventListener("change",e=>{if (controls.includes(e.target)) update();},{signal});
    root.querySelector(".ps-lab [data-reset]")?.addEventListener("click",update,{signal});
    return {show,open:()=>openReference("help"),askPassage:chapters.askPassage};
  }
  return {bind};
})();
