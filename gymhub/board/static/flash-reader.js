"use strict";

// One path for every entry point. Keep the published step IDs so a reader can
// return from an old bookmark, a note, or the CPU exercise.
const flashReader = (() => {
  const steps = [
    {
      id:"problem", title:"Why is attention expensive?", minutes:2,
      read:[["Figure 2 · left panel",6],["Introduction",1]],
      aid:"Attention lets each token decide how much information to take from every token in a sequence. It computes a score for each pair, then turns those scores into weights. Each token gets a weighted average of the values.\n\nWith 1,024 tokens, one attention head computes 1,048,576 scores. Standard attention writes the scores and weights to the GPU’s main memory (HBM) and reads them back.\n\nFlashAttention uses each small block of scores immediately. It gets the same answer without storing either full table. In Figure 2, this cuts attention time from 41.7 to 7.3 milliseconds.",
      claims:[["Figure 2 compares standard and FlashAttention on GPT-2 medium on an A100. Runtime falls from 41.7 ms to 7.3 ms.",6]],
      check:{kind:"choice",prompt:"What doubles when a sequence grows from 512 to 1,024 tokens?",
        choices:[["The length of each row of scores.",true],["The total number of scores.",false],["The number of attention heads.",false]],
        hint:"Count the rows and the columns separately. Both grow with the sequence length.",
        why:"Each row doubles in length. There are also twice as many rows, so the total number of scores quadruples."}
    },
    {
      id:"new",title:"Why does moving data take so much time?",minutes:3,
      read:[["Figure 1 · GPU memory",2],["Tiling",4]],
      aid:"A GPU can do arithmetic faster than it can fetch large tables from its main memory (HBM). Its small on-chip memory (SRAM) is much faster.\n\nFlashAttention loads a block of inputs, called a tile, into SRAM. It computes scores, uses them to update the output and discards them. Only the inputs, running output and a few numbers per row need to move between the two memories.",
      claims:[["The A100 in Figure 1 has about 19 TB/s of on-chip bandwidth and 1.5 TB/s of HBM bandwidth.",2]],
      check:{kind:"choice",prompt:"Which data can a tile discard as soon as it updates the output?",
        choices:[["The scores and weights for that tile.",true],["The running output.",false],["The inputs needed to calculate the next tile.",false]],
        hint:"The next tile needs the earlier result, even after the individual scores are gone.",
        why:"The running output and two row statistics carry the information needed to continue."}
    },
    {
      id:"equation",title:"How can we combine blocks without storing every score?",minutes:5,lab:true,
      read:[["Softmax decomposition",5],["Algorithm 1 · lines 9–13",5]],
      aid:"Take one row with three values. If their scores are equal, the output is just their average.",
      claims:[["Algorithm 1 rescales each block to a shared maximum before combining the sums.",5]],
      check:{kind:"number",prompt:"Using these weights, what is the merged output?",tolerance:0.01}
    },
    {
      id:"backward",title:"How can training work after the scores are gone?",minutes:2,
      read:[["Recomputation",5],["Algorithm 4",21]],
      aid:"Training needs the weights again to calculate gradients. FlashAttention saves the output, the largest score m and the sum of rescaled weights ℓ for each row. It can then recompute any score from the original inputs and recover its probability.",
      claims:[["The backward pass reloads inputs and reconstructs probabilities a block at a time.",5]],
      check:{kind:"choice",prompt:"What does FlashAttention save for each row in addition to the original inputs?",
        choices:[["The output, maximum score and rescaled weight sum.",true],["Every probability in the row.",false],["Only the final output.",false]],
        hint:"A score alone does not tell you its share of the row. What was the denominator?",
        why:"The maximum and weight sum let us reconstruct probabilities. Training also uses the saved output."}
    },
    {
      id:"recall",title:"What did the authors actually demonstrate?",minutes:3,
      read:[["Figure 2 · attention timing",6],["Table 2 · full training",8],["Theorem 1",5]],
      aid:"On one A100, the attention operation ran about 5.7× faster for the GPT-2 configuration in Figure 2. The full model also spends time in other layers. Table 2 reports up to 3× faster GPT-2 training against a different baseline.\n\nDense attention still computes a score for every pair of tokens. Doubling the sequence length still means four times the work for those scores. FlashAttention reduces memory traffic while preserving the result up to rounding.",
      claims:[["Figure 2 measures the attention operation on one A100.",6],["Table 2 compares GPT-2 training times.",8]],
      check:{kind:"number",recall:true,prompt:"Try a new row. Block A has maximum 3, weight sum 2 and output 5. Block B has maximum 5, weight sum 1 and output 1. What is the merged output, to two decimals?",
        answer:1.85,tolerance:0.005,hint:"Use 5 as the shared maximum. Multiply A’s weight sum by exp(3 − 5) before taking the weighted average.",
        why:"A’s adjusted weight is 2 × exp(−2) ≈ 0.271. B’s is 1. The output is (0.271 × 5 + 1) ÷ 1.271 ≈ 1.85."}
    }
  ];

  const fmt = n=>String(Number(n.toFixed(4)));
  const result = n=>(Number(fmt(n))===n?" = ":" ≈ ")+fmt(n);
  function example(weight) {
    const k=Number.isInteger(weight) && weight>=1 && weight<=8 ? weight : 1;
    const m=Math.log(k), sum=2/k+1, output=(8+10*k)/(2+k);
    return {k,m,sum,output,score:k===1?"0":"ln "+k,
      calculation:"(2 × 4 + "+k+" × 10) ÷ "+(2+k)+result(output),
      probability:"(1 ÷ "+k+") ÷ (1 + 2 ÷ "+k+")"+result(1/(k+2))};
  }

  function lab() {
    return `<div class="paper-lab fa-merge" data-lab>
      <div class="fa-pair"><div><small>First block · two values</small><strong>(2 + 6) ÷ 2 = 4</strong></div>
        <div><small>Second block · one value</small><strong>10</strong></div></div>
      <p>Averaging the two outputs gives (4 + 10) ÷ 2 = <b>7</b>. That counts the value 10 twice as much as either 2 or 6. Count all three equally and the answer is (2 + 6 + 10) ÷ 3 = <b>6</b>.</p>
      <p>Attention can give 10 more weight. Change its weight below. The first two values each keep a weight of 1.</p>
      <label>Weight of 10 <select data-weight>${Array.from({length:8},(_,i)=>`<option>${i+1}</option>`).join("")}</select></label>
      <div class="fa-weight-key"><span>Value</span><span>Share of total weight</span></div>
      <div class="fa-weights"></div>
      <output data-merge aria-live="polite"></output>
      <p data-note></p>
      <details class="pr-derive"><summary>How does this match Algorithm 1?</summary>
        <p>The paper writes attention as O = softmax(QKᵀ)V. Each query in Q is compared with every key in K to give one row of scores. The corresponding values in V are the numbers we averaged above.</p>
        <p>Softmax starts by giving each score s a weight exp(s), then divides by the sum. A score of 0 gives weight 1 before division. To keep the numbers small, subtract the largest score from every score before taking the exponential. This scales all weights by the same factor, so the average stays the same.</p>
        <p>Each block stores its maximum m, total rescaled weight ℓ and output O. To combine blocks, choose the larger maximum M. Convert each block’s weight to that scale, then average the outputs.</p>
        <div class="fa-equation">wᵢ = ℓᵢ × exp(mᵢ − M)<br>O = (w₁ × O₁ + w₂ × O₂) ÷ (w₁ + w₂)</div>
        <p data-scale></p>
        <a data-source="5" data-decomposition href="https://arxiv.org/pdf/2205.14135v2#page=5">See the derivation on p. 5</a>
      </details></div>`;
  }

  function body(paper,step) {
    switch (step.id) {
      case "problem": return paperReader.figure(paper);
      case "new": return `<div class="fa-flow">
        <div><b>Standard</b><span>Compute scores → save → reload → compute weights → save → reload → update output</span></div>
        <div><b>FlashAttention</b><span>Compute one tile → update output → discard tile</span></div>
        </div>${paperLabs.html(paper,step.id)}`;
      case "equation": return lab();
      case "backward": return `<div class="fa-calc"><b>Reconstruct the first probability</b><p data-rebuild></p>
        <a href="#step-equation" data-adjust>Change the weights</a></div>
        <p>Recomputing these numbers costs extra arithmetic. It saves a much larger read from GPU memory.</p>`;
      case "recall": return `<p>The trick of updating softmax one block at a time was already known. The authors showed how to use it to avoid saving the full tables in GPU memory, even during training.</p>`;
    }
  }

  function update(root,weight) {
    const x=example(weight), find=s=>root.querySelector(s);
    find("[data-weight]").value=x.k;
    find(".fa-weights").innerHTML=[2,6,10].map((v,i)=>{
      const w=i===2?x.k:1;
      return `<div><span>${v}</span><i aria-hidden="true" style="width:${100*w/(2+x.k)}%"></i><b>${w}/${2+x.k}</b></div>`;
    }).join("");
    find("[data-merge]").textContent=x.calculation;
    find("[data-note]").textContent=x.k===2 ? "Both blocks now have weight 2. Averaging their outputs works in this case." :
      "We only needed the first block’s average and total weight to finish the row. We never had to look up 2 and 6 again.";
    find("[data-scale]").textContent=(x.k===1 ? "All scores are zero, so M = 0. The two blocks still weigh 2 and 1." :
      "The scores are 0, 0 and "+x.score+". We use "+x.score+" because exp("+x.score+") = "+x.k+". With M = "+x.score+", the blocks weigh 2 ÷ "+x.k+" and 1.")+
      " Their sum is ℓ"+result(x.sum)+". The output is still "+fmt(x.output)+".";
    find("[data-rebuild]").textContent="Our weights were 1, 1 and "+x.k+". "+
      (x.k===1 ? "The scores were all zero, so the saved sum is ℓ = 3. Each probability is 1/3." :
        "Rescaling divides all three weights by "+x.k+". The saved sum is ℓ"+result(x.sum)+". Divide the first rescaled weight by this sum to recover its probability, 1/"+(2+x.k)+".");
    const form=find("#step-equation .paper-check");
    form.querySelector(".paper-check-q").textContent="Block A has output 4 and weight 2. Block B has output 10 and weight "+x.k+". What is the combined output? Round to two decimals if needed.";
    form.querySelector(".paper-number").value="";
    form.querySelector(".paper-feedback").hidden=true;
    return x;
  }
  function check(root) {
    const x=example(+root.querySelector("[data-weight]").value);
    const guess=Number(root.querySelector("#step-equation .paper-number").value.replace(",", "."));
    const tip=guess===7 ? "A plain average only works when both blocks carry the same weight. " :
      guess===6 ? "Six counts all three values equally. " : "";
    return {answer:Number(x.output.toFixed(2)),tolerance:0.005,why:x.calculation+".",
      hint:tip+"Use the block weights 2 and "+x.k+". Multiply each output by its weight, then divide by "+(2+x.k)+"."};
  }
  // Local help is scoped to the selection. Use a section-specific reading cue
  // when there is no matching definition, never a generated answer.
  const terms = {
    attention:["Attention",4,"Each token asks which other tokens matter to it. The scores determine how strongly their values contribute to the result."],
    token:["Token",4,"A unit of input, often a word or part of a word. Each token contributes one row of scores."],
    head:["Attention head",4,"One set of attention calculations. Different heads can learn different relationships among the same tokens."],
    HBM:["GPU main memory",2,"High-bandwidth memory holds the large input and output arrays. Each trip to it costs time, even when the arithmetic itself is quick."],
    SRAM:["On-chip memory",2,"Small, fast storage on the GPU. Holding one tile here lets the GPU use and discard scores immediately."],
    tile:["Tile",5,"A block small enough to process on chip. After processing it, keep the output, maximum and weight sum for each row."],
    softmax:["Softmax",5,"Exponentiate each score and divide by the sum. The resulting weights add up to one."],
    score:["Score",4,"A query and a key produce a similarity score. Higher scores give the corresponding values more weight."],
    weight:["Weight",5,"A value’s share of the output depends on its weight relative to the total."],
    mass:["ℓ · weight sum",5,"Add the weights after subtracting the row maximum from each score. This tells you how much the block should count when you combine it with another."],
    m:["m · maximum",5,"The largest score in the block so far. Subtracting it before exponentiating keeps the numbers small."],
    M:["M · shared maximum",5,"The larger of the two block maxima. Both blocks need this same scale before their weights can be added."],
    O:["O · output",5,"The weighted average of the values seen so far. Real attention uses vectors. Here each value is a single number."],
    exp:["Exponential",5,"exp(s) means e raised to the power s. A score of 0 gives weight 1, and a score of ln 4 gives weight 4."],
    gradient:["Gradient",5,"A gradient tells training how a change to a model parameter would change the loss. Computing it requires the attention probabilities again."],
    GFLOPs:["GFLOPs",6,"Billions of arithmetic operations. Figure 2 counts operations, not operations per second."]
  };
  const cues={
    problem:"Compare the memory and runtime rows of Figure 2. Time falls even though the number of arithmetic operations rises.",
    new:"Follow a score from creation to use. Keeping it on chip avoids writing it to HBM and fetching it again.",
    equation:"The average of the first two numbers represents two contributions. Count both before adding the third.",
    backward:"Rebuild only the probabilities needed for the current block, use them to calculate gradients, then discard them.",
    recall:"Check what was timed. Figure 2 measures attention alone. Table 2 measures training the whole model."
  };
  function identify(quote) {
    const q=quote.trim();
    if (/^(ℓ|ℓᵢ|l|mass)$/i.test(q)) return "mass";
    if (Object.hasOwn(terms,q)) return q;
    return Object.keys(terms).find(t=>t.length>1 && new RegExp("^"+t+"s?$","i").test(q));
  }
  function bind(root,{space,persist,jump,ask,viewer,available}) {
    const find=s=>root.querySelector(s);
    let x=update(root,space.flashWeight);
    find("[data-weight]").onchange=e=>{
      x=update(root,+e.target.value);
      space.flashWeight=x.k;
      hide();
      persist();
    };
    root.addEventListener("paperreset",()=>{delete space.flashWeight;persist();});
    find("[data-adjust]").onclick=e=>{ e.preventDefault(); jump("equation"); };
    const panel=document.createElement("aside");
    panel.className="fa-help";
    panel.tabIndex=-1;
    let trigger;
    function hide() {
      trigger?.setAttribute("aria-expanded","false");
      panel.remove();
    }
    function explain(el,note,key) {
      const same=trigger===el && panel.isConnected;
      hide();
      if (same && key) return;
      trigger=key ? el : null;
      trigger?.setAttribute("aria-expanded","true");
      const id=el.closest(".paper-step")?.dataset.id || find(".paper-step[open]")?.dataset.id || "problem";
      const term=key || identify(note.quote);
      const sourceSection=({1:"problem",2:"new",4:"new",5:"equation",6:"problem",8:"recall",21:"backward"})[note?.page];
      const section=sourceSection || id;
      const step=steps.find(s=>s.id===section);
      const unknownPage=note?.page && !sourceSection && !term;
      const [label,page,meaning]=terms[term] || (unknownPage ?
        ["Selected passage",note.page,"No local definition for this passage. Select a single term or ask about this excerpt in Discuss."] :
        [step.title,step.read[0][1],cues[section]]);
      const math=["weight","mass","m","M","O","exp","softmax","score"].includes(term) || (!term && !unknownPage && ["equation","backward"].includes(section));
      const calc=section==="backward" ? "First probability = "+x.probability :
        "Weights 1, 1 and "+x.k+". The rescaled sum ℓ is "+fmt(x.sum)+". Output = "+x.calculation+".";
      panel.innerHTML=`<button class="fa-close" aria-label="Close explanation">×</button>
        <b>${esc(label)}</b><p>${esc(meaning)}</p>
        ${math?`<details><summary>Show calculation</summary><p>${esc(calc)}</p></details>`:""}
        <div class="fa-actions"><button data-original ${unknownPage?"hidden":""}>${page===5?"Algorithm 1 · ":page===6?"Figure 2 · ":"See "}p. ${page}</button>
        <button data-followup>${available?"Ask a follow-up":"Discuss"}</button>
        ${term?`<button data-known>${space.ratings?.[term]?.known?"✓ I know this":"I know this"}</button>`:""}</div>`;
      const close=()=>{hide();trigger?.focus({preventScroll:true});};
      panel.querySelector(".fa-close").onclick=close;
      panel.onkeydown=e=>{if(e.key==="Escape") close();};
      panel.querySelector("[data-original]").onclick=()=>{hide();viewer.show(page);};
      panel.querySelector("[data-followup]").onclick=()=>{
        const pick=note || {area:id,label,mode:"understand",quote:el.textContent};
        hide();
        ask({...pick,source:unknownPage?undefined:page,local:unknownPage?undefined:meaning,topic:0,prompt:"Explain "+(term?label:"this passage")+" in this part of the paper. Use the selected text and the cited evidence."},0);
      };
      if (term) panel.querySelector("[data-known]").onclick=()=>{
        const ratings=space.ratings??={};
        ratings[term]={known:!ratings[term]?.known,time:Date.now()};
        persist();
        close();
      };
      if (note?.page) {
        const rect=window.getSelection().getRangeAt(0).getBoundingClientRect();
        find(".pr-pdf").append(panel);
        panel.classList.add("fa-floating");
        panel.style.left=Math.max(8,Math.min(rect.left,innerWidth-panel.offsetWidth-8))+"px";
        panel.style.top=Math.max(8,Math.min(rect.bottom+6,innerHeight-panel.offsetHeight-8))+"px";
      } else {
        panel.classList.remove("fa-floating");
        panel.style.cssText="";
        (el.closest(".paper-aid > p,.pr-chart,.pr-derive p,.fa-calc,.ps-experiment > p,.fa-merge > p") || el).after(panel);
        panel.scrollIntoView({block:"nearest"});
      }
      panel.focus({preventScroll:true});
    }
    find(".pr-pdf").addEventListener("close",()=>{if(panel.classList.contains("fa-floating")) hide();});
    // Only split plain text we own. Keep its characters and offsets intact.
    const annotated=new WeakMap();
    for (const el of root.querySelectorAll(".paper-aid > p,.fa-merge > p,.pr-derive p:not([data-scale])")) {
      const matches=[...el.textContent.matchAll(/\b(?:[Aa]ttention|tokens?|head|HBM|SRAM|tile|[Ss]oftmax|scores?|weights?|gradients?|exp|m|M|O)\b|ℓ/g)];
      const section=el.closest(".paper-step");
      const seen=annotated.get(section) || new Set();
      annotated.set(section,seen);
      const node=el.firstChild;
      if (!node || node.nodeType!==Node.TEXT_NODE || el.childNodes.length>1) continue;
      // Limit vocabulary links, but keep each math symbol explainable.
      const selected=[];
      for (const match of matches) {
        const key=identify(match[0]);
        if (!key || seen.has(key) || (selected.length>=2 && match[0].length>1)) continue;
        seen.add(key);
        selected.push(match);
      }
      for (const match of selected.reverse()) {
        const word=node.splitText(match.index);
        word.splitText(match[0].length);
        const button=document.createElement("button");
        button.className="pl-inline";
        button.textContent=word.data;
        button.setAttribute("aria-label","Explain "+word.data);
        button.setAttribute("aria-expanded","false");
        button.onclick=()=>{if(window.getSelection()?.isCollapsed) explain(button,null,identify(match[0]));};
        word.replaceWith(button);
      }
    }
    for (const el of root.querySelectorAll(".paper-step")) el.addEventListener("toggle",()=>{if(!el.open) hide();});
    return {explain,weight:()=>x.k};
  }
  return {steps,example,body,check,lab,bind,cues};
})();
