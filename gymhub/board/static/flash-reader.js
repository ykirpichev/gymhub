"use strict";

// Keep published section IDs for bookmarks, notes and links from exercises.
const flashReader = (() => {
  const steps = [
    {
      id:"problem", title:"Why is attention expensive?", minutes:2,
      read:[["Figure 2 · left panel",6],["Standard attention",4]],
      aid:"Imagine a passage with 1,024 tokens. To work out what each token means in context, attention compares it with every token in the passage, including itself.\n\nThat’s 1,024 × 1,024 = 1,048,576 comparisons per attention head. Each comparison produces a score. Higher scores give the corresponding tokens more influence on the answer.\n\nThe standard implementation saves a whole table of scores in GPU memory, then reads it back. FlashAttention uses a small block of scores and throws it away.\n\nHow can it throw the scores away and still get the same answer?",
      claims:[["Figure 2 compares standard and FlashAttention on GPT-2 medium on an A100. Runtime falls from 41.7 ms to 7.3 ms.",6]]
    },
    {
      id:"new",title:"Why does moving data take so much time?",minutes:3,
      read:[["Figure 1 · GPU memory",2],["Tiling",4]],
      aid:"The GPU can do arithmetic faster than it can fetch a large table from main memory (HBM). A small block, called a tile, fits in much faster on-chip memory (SRAM).\n\nFollow three tokens. Each square is one comparison. For the first token, the three scores are all zero, so each value contributes a third. Watch which tables travel to main memory and back.",
      claims:[["The A100 in Figure 1 has about 19 TB/s of on-chip bandwidth and 1.5 TB/s of HBM bandwidth.",2]],
      check:{kind:"choice",prompt:"After a tile has updated the output, what can the GPU discard?",
        choices:[["The running output.",false],["The individual scores and probabilities for that tile.",true],["The inputs for the next tile.",false]],
        hint:"The next tile still needs the earlier result. Which numbers have already done their job?",
        why:"The GPU keeps the running output, largest score and weight sum for each row. That’s enough to process the next tile."}
    },
    {
      id:"equation",title:"How can we combine blocks without storing every score?",minutes:5,lab:true,
      read:[["Softmax decomposition",5],["Algorithm 1 · lines 9–13",5]],
      aid:"Follow just the first row. Each token contributes a value. We’ll use a single number for each value so we can do the arithmetic by hand.\n\nStart with equal scores. The three values should count equally, so their average is (2 + 6 + 10) ÷ 3 = 6. But the GPU sees them in two blocks.",
      claims:[["Algorithm 1 rescales each block to a shared maximum before combining the sums.",5]],
      check:{kind:"number",recall:true,prompt:"Try a different row. Block A has maximum 3, rescaled weight sum 2 and output 5. Block B has maximum 5, rescaled weight sum 1 and output 1. What is the merged output, to two decimals?",
        answer:1.85,tolerance:0.005,hint:"Use 5 as the shared maximum. Multiply A’s weight sum by exp(3 − 5) before taking the weighted average.",
        why:"A’s adjusted weight is 2 × exp(−2) ≈ 0.271. B’s is 1. The output is (0.271 × 5 + 1) ÷ 1.271 ≈ 1.85."}
    },
    {
      id:"backward",title:"How can training work after the scores are gone?",minutes:2,
      read:[["Recomputation",5],["Algorithm 4 · lines 10–13",21]],
      aid:"During training, the model first produces an answer. It then works backward to calculate gradients, which tell it how changing each parameter would affect the error.\n\nThat backward pass needs the attention probabilities again. FlashAttention discarded them, but it kept the original inputs and three things per row — the output, the largest score and the rescaled weight sum.",
      claims:[["The backward pass reloads inputs and reconstructs probabilities a block at a time.",21]]
    },
    {
      id:"recall",title:"What did the authors actually demonstrate?",minutes:3,
      read:[["Figure 2 · attention timing",6],["Table 2 · GPT-2 training",8],["Theorem 1",5]],
      aid:"FlashAttention computes the same dense attention result, up to rounding. The authors proved that it needs only linear extra memory. It still compares every pair of tokens, so doubling the sequence length still quadruples the number of scores.",
      claims:[["Figure 2 measures the attention operation on one A100.",6],["Table 2 compares GPT-2 training times on eight A100s.",8]]
    }
  ];

  const fmt = n=>String(Number(n.toFixed(4)));
  const result = n=>(Number(fmt(n))===n?" = ":" ≈ ")+fmt(n);
  function example(weight) {
    const k=Number.isInteger(weight) && weight>=1 && weight<=8 ? weight : 4;
    const m=Math.log(k), sum=2/k+1, output=(8+10*k)/(2+k);
    const score=k===1?"0":"ln "+k, unit=1/k;
    return {k,m,output,score,
      calculation:"(2 × 4 + "+k+" × 10) ÷ "+(2+k)+result(output),
      probability:"(1 ÷ "+k+") ÷ (1 + 2 ÷ "+k+")"+result(1/(k+2)),
      sumText:"ℓ = "+(Number(fmt(unit))===unit ? fmt(unit)+" + "+fmt(unit) : "1/"+k+" + 1/"+k)+" + 1"+result(sum)};
  }

  function comparison() {
    return `<figure class="fa-demo" aria-label="Compare GPU memory use">
      <div class="fa-demo-head"><strong data-phase></strong><small data-count></small></div>
      <div class="fa-memory-columns"></div>
      <figcaption aria-live="polite"></figcaption>
      <div class="fa-controls"><button data-prev>← Back</button><button data-advance></button></div>
    </figure>`;
  }

  // Each cell is one token pair. Show a snapshot of the intermediate tables
  // at each stage, independent of the timing benchmark in Figure 2.
  function bindComparison(box) {
    const find=s=>box.querySelector(s);
    const phases=[
      ["Compute scores","Standard attention saves all nine scores. FlashAttention starts with just the first two columns.","Use first tile →"],
      ["Use the first scores","Standard attention reads the scores back to calculate each token’s share. FlashAttention keeps a running average, maximum and weight sum for each row, then discards the six scores.","Load last tile →"],
      ["Finish the row","Standard attention writes the shares to main memory. FlashAttention combines the last column with each row’s running result.","Compare outputs →"],
      ["Same output","Standard attention reads the shares back to finish. FlashAttention never wrote either full table to main memory. Both produce the same three outputs.","Replay ↻"]
    ];
    const matrices=[
      [["scores","9 scores"],["first","No table"]],
      [["shares","Read 9 scores"],["none","3 row summaries"]],
      [["none","9 shares"],["last","3 row summaries"]],
      [["none","3 outputs"],["none","3 outputs"]]
    ];
    function grid(kind) {
      return `<div class="fa-matrix" aria-hidden="true">${Array.from({length:9},(_,i)=>{
        const filled=kind==="first"?i%3<2:kind==="last"?i%3===2:kind!=="none";
        const value=filled && i<3 ? (kind==="shares"?"⅓":"0") : "";
        return `<i class="${filled?kind:""}">${value}</i>`;
      }).join("")}</div>`;
    }
    function lane([chip,memory],i,step) {
      const label={first:"6 scores",last:"3 scores",scores:"9 scores",shares:"9 shares",
        none:step===3?"Done":step===1?"Scores discarded":"Shares saved"};
      const transfer=i ? ["Keep on chip","↓ Save","↑ Reload","↓ Save"] : ["↓ Write","↑ Read","↓ Write","↑ Read, then ↓ save"];
      const saved=i===0 && step<3 ? (step<2?"scores":"shares") : "none";
      const summary=i===1 && step>0 && step<3;
      const output=step===3;
      return `<div class="fa-memory-column"><b>${i?"FlashAttention":"Standard"}</b>
        <small>On chip</small>${grid(chip)}<span>${label[chip]}</span>
        <div class="fa-transfer">${transfer[step]}</div>
        <small>Main memory</small>
        ${summary || output ? `<div class="fa-strips ${output?"output":""}" aria-hidden="true"><i></i><i></i><i></i></div>`:grid(saved)}
        <span>${memory}</span></div>`;
    }
    let step=0;
    function render(advance=false) {
      const [title,note,action]=phases[step];
      find("[data-phase]").textContent=title;
      find("[data-count]").textContent=(step+1)+" / "+phases.length;
      find(".fa-memory-columns").innerHTML=matrices[step].map((pair,i)=>lane(pair,i,step)).join("");
      find("figcaption").textContent=note;
      find("[data-prev]").disabled=step===0;
      find("[data-advance]").textContent=action;
      // Keep the two grids in view when a reader reaches the controls by tab.
      if (advance && box.offsetHeight+64<=box.closest(".pr-guide").clientHeight)
        box.scrollIntoView({block:"nearest"});
    }
    find("[data-prev]").onclick=()=>{step--;render(true);};
    find("[data-advance]").onclick=()=>{step=(step+1)%phases.length;render(true);};
    render();
  }

  function lab() {
    return `<div class="fa-merge">
      <div class="fa-pair"><div><small>First block · two values</small><strong>(2 + 6) ÷ 2 = 4</strong></div>
        <div><small>Last block · one value</small><strong>10</strong></div></div>
      <p>Averaging 4 and 10 gives <b>7</b>. That gives 10 half the influence, even though it’s only one of three values.</p>
      <p>Keep the first block’s total weight as well as its average. It counts twice, so (2 × 4 + 10) ÷ 3 gives <b>6</b>. We never needed to look up 2 and 6 again.</p>
      <h3>What if one token matters more?</h3>
      <p>Attention uses softmax to turn scores into shares. First, raise e to the power of each score to get its weight, written exp(score). Then divide each weight by the sum of all the weights.</p>
      <label>Weight of 10 <select data-weight>${Array.from({length:8},(_,i)=>`<option>${i+1}</option>`).join("")}</select></label>
      <p data-scores></p>
      <p>To keep the numbers small, divide every weight by the largest weight. The proportions stay the same.</p>
      <table class="fa-table" aria-label="How weights become shares">
        <thead><tr><th scope="col">Value</th><th scope="col">2</th><th scope="col">6</th><th scope="col">10</th><th scope="col">Sum</th></tr></thead>
        <tbody></tbody>
      </table>
      <p>The paper calls this rescaled sum ℓ. Dividing the first rescaled weight by ℓ gives the first token’s original share.</p>
      <p data-scale></p>
      <p>Combine the first block’s average of 4 with the final value of 10. Both scales give the same output.</p>
      <output data-merge aria-live="polite"></output>
      <details class="pr-derive"><summary>How does this match Algorithm 1?</summary>
        <p>In O = softmax(QKᵀ)V, a query from Q is compared with each key in K. This gives one row of scores. The numbers 2, 6 and 10 stand in for the values in V.</p>
        <p>Each block keeps its largest score m, rescaled weight sum ℓ and output O. Line 11 chooses the larger of the two blocks’ maxima.</p>
        <p>Subtracting the maximum from every score before taking exp divides all weights by the largest weight. This avoids computing huge exponentials.</p>
        <div class="fa-equation" data-derive></div>
        <p>Line 12 combines the block outputs using these adjusted weights. The GPU can now discard the individual scores.</p>
        <a data-source="5" data-decomposition href="https://arxiv.org/pdf/2205.14135v2#page=5">See the derivation on p. 5</a>
      </details></div>`;
  }

  function body(paper,step) {
    switch (step.id) {
      case "problem": return paperReader.figure(paper);
      case "new": return comparison();
      case "equation": return lab();
      case "backward": return `<div class="fa-calc"><b>Recover the first token’s share</b>
        <p data-rebuild></p><div class="fa-equation" data-recover></div>
        <a href="#step-equation" data-adjust>Change the weights</a></div>
        <p>Once the GPU uses this probability for the gradient, it can discard it again. In Figure 2, this extra arithmetic took less time than fetching the full table from main memory.</p>`;
      case "recall": return `<div class="fa-evidence">
        <p><b>Attention alone.</b> In Figure 2, attention on one A100 took 7.3 ms instead of 41.7 ms for GPT-2 medium. That’s about 5.7× faster, even though it did more arithmetic.</p>
        <p><b>Training the whole model.</b> Table 2 compares GPT-2 medium on eight A100s. Training took 6.9 days with FlashAttention, 11.5 with Megatron-LM and 21 with Hugging Face. The speedup depends on the baseline and how much time other layers take.</p>
        <p>Updating softmax one block at a time was already known. The paper shows how to use it to avoid saving full tables in GPU memory, even during training.</p></div>`;
    }
  }

  function update(root,weight) {
    const x=example(weight), find=s=>root.querySelector(s), {k,score}=x;
    find("[data-weight]").value=k;
    find("[data-scores]").textContent=k===1 ? "All scores are 0. Each gets weight 1, so each value contributes one third." :
      "The first two scores are 0. Each gets weight 1. The last score is ln "+k+" (about "+fmt(x.m)+"). Its weight is exp(ln "+k+") = "+k+".";
    const fraction=(n,d)=>Number(fmt(n/d))===n/d ? fmt(n/d) : n+"/"+d;
    const rows=[["Weight",1,1,k,k+2],["÷ "+k,fraction(1,k),fraction(1,k),1,fraction(k+2,k)],
      ["Share","1/"+(k+2),"1/"+(k+2),k+"/"+(k+2),1]];
    find(".fa-table tbody").innerHTML=rows.map(([title,...values])=>`<tr><th scope="row">${title}</th>${values.map(v=>`<td>${v}</td>`).join("")}</tr>`).join("");
    find("[data-scale]").textContent="First share = "+fraction(1,k)+" ÷ ("+fraction(k+2,k)+") = 1/"+(k+2);
    const a=fraction(2,k);
    find("[data-merge]").textContent=x.calculation+(k===1?"":"\n("+a+" × 4 + 1 × 10) ÷ ("+a+" + 1)"+result(x.output));
    find("[data-derive]").textContent="First block weight = 2 × exp(0 − "+score+") = "+a+
      "\nLast block weight = 1 × exp("+score+" − "+score+") = 1\n"+
      "O = ("+a+" × 4 + 1 × 10) ÷ ("+a+" + 1)"+result(x.output);
    find("[data-rebuild]").textContent="The GPU compares the first query and key again to get the first score, 0. It subtracts the saved maximum ("+score+"), takes the exponential and divides by the saved sum, "+fraction(k+2,k)+".";
    find("[data-recover]").textContent="Rescaled weight = exp(0 − "+score+") = "+fraction(1,k)+
      "\nShare = ("+fraction(1,k)+") ÷ ("+fraction(k+2,k)+") = 1/"+(k+2);
    return x;
  }

  const terms = {
    attention:["Attention",4,"Each token gets a weighted average of the values from the tokens it can see. A higher score gives a value more influence."],
    token:["Token",4,"A unit of input, often a word or part of a word. Each row of the score table belongs to one token."],
    head:["Attention head",4,"One set of attention calculations. Different heads can learn different relationships among the same tokens."],
    score:["Score",4,"A query represents what a token is looking for. A key represents what another token offers. Multiplying matching components and adding gives a score. For [1, 2] and [3, 1], it’s 1 × 3 + 2 × 1 = 5."],
    HBM:["GPU main memory",2,"High-bandwidth memory holds large arrays. Saving scores here means writing them out and fetching them again before use."],
    SRAM:["On-chip memory",2,"Small, fast storage on the GPU. A tile fits here even when the full table cannot."],
    tile:["Tile",4,"A block small enough to process on chip. In this example, the first tile covers two columns of scores."],
    softmax:["Softmax",5,x=>"Turn each score into a positive weight with exp, then divide by the total. For weights 1, 1 and "+x.k+", the last token’s share is "+x.k+"/"+(2+x.k)+"."],
    weight:["Weight",5,x=>"How strongly a value counts before dividing by the total. A weight of "+x.k+" gives 10 a share of "+x.k+"/"+(x.k+2)+"."],
    mass:["ℓ · rescaled weight sum",5,x=>"Divide the weights 1, 1 and "+x.k+" by "+x.k+" and add them. "+x.sumText+"."],
    m:["m · maximum score",5,x=>"The largest score seen so far. Subtracting "+x.score+" before exponentiating divides every weight by "+x.k+" and keeps their proportions intact."],
    O:["O · output",5,x=>"The weighted average of the values seen so far. For this row, "+x.calculation+"."],
    exp:["Exponential",5,x=>"exp(s) means e raised to the power s. exp(0) = 1 and exp("+x.score+") = "+x.k+"."],
    gradient:["Gradient",21,"A gradient tells the model how a small change to a parameter would change its error. The backward pass computes these gradients."]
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
    bindComparison(find(".fa-demo"));
    let x=update(root,space.flashWeight);
    find("[data-weight]").onchange=e=>{
      x=update(root,+e.target.value);
      space.flashWeight=x.k;
      hide();
      persist();
    };
    root.addEventListener("paperreset",()=>{delete space.flashWeight;persist();});
    find("[data-adjust]").onclick=e=>{
      e.preventDefault();
      jump("equation");
      const control=find("[data-weight]");
      control.focus({preventScroll:true});
      control.scrollIntoView({block:"center"});
    };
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
      const [label,page,definition]=terms[term] || (unknownPage ?
        ["Selected passage",note.page,"No local definition for this passage. Select a single term or ask about this excerpt in Discuss."] :
        [step.title,step.read[0][1],cues[section]]);
      const meaning=typeof definition==="function"?definition(x):definition;
      panel.innerHTML=`<button class="fa-close" aria-label="Close explanation">×</button>
        <b>${esc(label)}</b><p>${esc(meaning)}</p>
        ${unknownPage?"":`<button data-original>See p. ${page}</button>`}
        ${!term && available?'<button data-followup>Ask about this passage</button>':""}`;
      const close=()=>{hide();trigger?.focus({preventScroll:true});};
      panel.querySelector(".fa-close").onclick=close;
      panel.onkeydown=e=>{if(e.key==="Escape") close();};
      panel.querySelector("[data-original]")?.addEventListener("click",()=>{hide();viewer.show(page);});
      panel.querySelector("[data-followup]")?.addEventListener("click",()=>{
        hide();
        ask({...note,source:unknownPage?undefined:page,local:unknownPage?undefined:meaning,topic:0,
          prompt:"Explain this passage in the context of the paper."},0);
      });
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
    const seen=new Set();
    for (const el of root.querySelectorAll(".paper-aid > p,.fa-merge > p:not([data-scale],[data-scores]),.pr-derive p")) {
      const matches=[...el.textContent.matchAll(/\b(?:[Aa]ttention|tokens?|head|HBM|SRAM|tile|[Ss]oftmax|scores?|weights?|gradients?|exp|m|O)\b|ℓ/g)];
      const node=el.firstChild;
      if (!node || node.nodeType!==Node.TEXT_NODE || el.childNodes.length>1) continue;
      // Annotate only the first occurrence in the guide.
      const selected=[];
      for (const match of matches) {
        const key=identify(match[0]);
        if (!key || seen.has(key) || space.ratings?.[key]?.known) continue;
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
  return {steps,example,body,lab,bind,cues};
})();
