"use strict";

const roundLabs = (() => {
  const svg = (label, shapes) => `<svg role="img" aria-label="${esc(label)}" viewBox="0 0 340 158" width="100%" style="max-width:500px">
    <g stroke="currentColor" fill="none">${shapes}</g></svg>`;
  const text = (x,y,label) => `<text x="${x}" y="${y}" text-anchor="middle" stroke="none" fill="currentColor" font-size="12">${esc(label)}</text>`;
  function descent(w, rate) {
    const grad = 2*(w-2), next = w - rate*grad;
    return {grad, next, loss:(next-2)**2};
  }
  function neuron(x, w) {
    const z = w*x-2;
    return {z, y:3*Math.max(0,z), slope:z>0 ? 3*w : 0};
  }
  function conv(stride,pad,step) {
    const width = Math.floor((4 + 2*pad - 2) / stride) + 1;
    const col = step%width*stride-pad, row = Math.floor(step/width)*stride-pad;
    const patch = [0,1,2,3].map(i=>{
      const x=col+i%2, y=row+Math.floor(i/2);
      return x<0 || y<0 || x>=4 || y>=4 ? 0 : y*4+x+1;
    });
    return {width,col,row,patch,sum:patch.reduce((a,b)=>a+b,0)};
  }
  const firstRound = [
    {title:"Loss and learning rate", link:"loss_slope", fields:[["Starting weight",[-1,0,2,3,4,5],5],["Learning rate",[0,0.25,0.5,0.75,1,1.25],0.25]],
     intro:"Loss is (w − 2)². Its slope is 2(w − 2). Subtract the learning rate times the slope from w. Predict the new loss.",
     run([w,r]) {
      const {grad,next,loss} = descent(w,r);
      const x = a => 170+(a-2)*30, y = a => 134-5*(a-2)**2;
      const path = Array.from({length:101},(_,i)=>[x(i/10-3),y(i/10-3)].join(",")).join(" ");
      return {value:loss, chart:svg("Loss curve, starting weight "+w+" and new weight "+next,
        `<polyline points="${path}"/><path stroke-dasharray="4 3" d="M${x(w)},${y(w)} L${x(next)},${y(next)}"/>
        <circle cx="${x(w)}" cy="${y(w)}" r="7"/><circle cx="${x(next)}" cy="${y(next)}" r="4" fill="var(--accent)"/>
        ${text(170,152,"Minimum at w = 2")}${text(170,19,"○ Start   • New weight")}`),
        why:`Slope ${grad}. The new weight is ${w} − ${r} × (${grad}) = ${next}. Loss goes from ${(w-2)**2} to ${loss}. Try a rate above 1 to see overshooting.`};
    }},
    {title:"A ReLU gate",link:"backward_paths",fields:[["Input x",[-2,-1,0,1,2,3],2],["Weight w",[-2,-1,0,1,2,3],2]],
     intro:"Predict the output of 3 × max(0, wx − 2). Which inputs shut the gate?",
     run([x,w]) {
      const {z,y,slope}=neuron(x,w);
      let shapes = '<path d="M44 80H301" stroke-dasharray="4 3"/>';
      [x,z,Math.max(0,z),y].forEach((v,i)=>{
        const pos=44+i*84;
        shapes+=`<circle cx="${pos}" cy="80" r="28" fill="var(--panel)"/>${text(pos,84,v)}${text(pos,38,["Input","wx − 2","ReLU","Output"][i])}`;
      });
      return {value:y,chart:svg(`Input ${x}, weighted input ${z}, output ${y}`,shapes+text(170,141,z>0?"Gate open":"Gate closed")),
        why:`The weighted input is ${z}. ReLU passes ${Math.max(0,z)}, giving ${y}. The slope with respect to x is ${slope}. ${z===0?"At the corner we use PyTorch’s zero gradient convention.":""}`};
    }},
    {title:"Slide a CNN filter",link:"cnn_lesson",fields:[["Stride",[1,2],1],["Zero padding",[0,1],0]],
     intro:"A 2 × 2 filter of ones sums the highlighted square. The 4 × 4 image holds 1 to 16 in row order. Predict the sum, then move one window to the right. At the edge the scan continues on the next row.",
     run([stride,pad],step) {
      const {width,col,row,patch,sum}=conv(stride,pad,step);
      let shapes = "";
      for(let y=-pad;y<4+pad;y++)for(let x=-pad;x<4+pad;x++){
        const val = x<0||y<0||x>=4||y>=4 ? 0 : 4*y+x+1;
        const a=40+x*24,b=33+y*24;
        shapes+=`<rect x="${a}" y="${b}" width="24" height="24" stroke-opacity=".25"/>${text(a+12,b+16,val)}`;
      }
      shapes+=`<rect x="${40+col*24}" y="${33+row*24}" width="48" height="48" stroke="var(--accent)" stroke-width="3"/>
        ${text(248,62,"Window "+(step+1)+" of "+width**2)}${text(248,90,"Output "+width+" × "+width)}`;
      return {value:sum,chart:svg("Selected patch "+patch.join(", ")+". Output width "+width,shapes),
        why:`${patch.join(" + ")} = ${sum}. Only complete windows fit. Padding adds zeros and stride sets the distance between starts.`, windows:width**2};
    }}
  ];
  const secondRound = [
    {
      title:"Attention mask", link:"attention", practice:"masked_mean",
      fields:[["Second logit",["0","ln 2","ln 3"],"ln 2"],["Future key",["Visible","Masked"],"Visible"]],
      intro:"Values are 2 and 8. The first logit is zero. Exponentiate both logits and divide by their sum, ignoring masked keys. Predict the weighted output.",
      run([logit, mask]) {
        const mass = mask === "Masked" ? 0 : {"0":1,"ln 2":2,"ln 3":3}[logit];
        const second = mass / (1 + mass);
        const value = (2 + 8 * mass) / (1 + mass);
        const rows = [1-second, second].map((weight,i) => {
          const y = 22 + 60*i;
          return text(45,y+18,i?"Value 8":"Value 2") +
            `<rect x="86" y="${y}" width="184" height="26" rx="4" stroke-opacity=".45"/>
             <rect x="86" y="${y}" width="${184*weight}" height="26" rx="4" fill="var(--accent)" stroke="none"/>` +
            text(303,y+18,(100*weight).toFixed(1)+"%");
        }).join("");
        return {value, chart:svg(`Second key gets ${(100*second).toFixed(1)} percent of the weight`,rows+text(170,141,"Attention weights after masking")),
          why:`The allowed masses are 1 and ${mass}. Divide (2 + 8 × ${mass}) by ${1+mass} to get ${value}. A masked key gets zero weight regardless of its score.`};
      }
    },
    {
      title:"Box overlap", link:"boxes", practice:"box_overlap", preview:true,
      fields:[["Horizontal shift",[0,1,2,3,4,5,6,7],2],["Vertical shift",[0,2,4],0]],
      intro:"Both rectangles are 6 units wide and 4 high. Slide the dashed prediction away from the solid truth. Predict intersection over union as a percentage rounded to the nearest whole number.",
      run([dx,dy]) {
        const width = Math.max(0,6-dx), height = 4-dy;
        const overlap = width*height, union = 48-overlap;
        const value = Math.round(100*overlap/union);
        const shapes = `<rect x="60" y="8" width="96" height="64" stroke-width="2"/>
          <rect x="${60+16*dx}" y="${8+16*dy}" width="96" height="64" stroke-width="2" stroke-dasharray="6 3"/>
          <rect x="${60+16*dx}" y="${8+16*dy}" width="${16*width}" height="${16*height}" fill="var(--accent)" fill-opacity=".5" stroke="none"/>`;
        return {value, chart:svg(`Prediction shifted right ${dx} and down ${dy} units`,shapes+text(170,152,"Solid = truth     Dashed = prediction")),
          why:`The intersection is ${width} × ${height} = ${overlap}. The union is 48 − ${overlap} = ${union}. The rounded IoU is ${value}%. Touching edges add no area.`};
      }
    },
    {
      title:"Denoise a signal", link:"noise", practice:"recover_clean",
      fields:[["Signal strength",[0.6,0.8,1],0.8],["Noise estimate",[-1,0,1,2,3],1]],
      intro:"The clean signal is 5 and the actual noise is 2. The noise coefficient is the square root of one minus squared signal strength. Predict the recovered signal to two decimal places.",
      run([a,estimate]) {
        const b = Math.sqrt(1-a*a);
        const noisy = 5*a + 2*b;
        const value = Number(((noisy-b*estimate)/a).toFixed(2));
        const bars = [5,noisy,value].map((v,i) => {
          const x=49+i*98, y=128-11*v;
          return `<rect x="${x}" y="${y}" width="46" height="${128-y}" rx="4" stroke="none" fill="var(--accent)" fill-opacity="${[0.55,0.75,1][i]}"/>` +
            text(x+23,y-7,v.toFixed(2))+text(x+23,148,["Clean","Noisy","Recovered"][i]);
        }).join("");
        return {value, chart:svg(`Clean 5, observed ${noisy.toFixed(2)}, recovered ${value}`,bars),
          why:`The noisy value is ${noisy.toFixed(2)}. Subtract ${b.toFixed(1)} × (${estimate}), then divide by ${a} to get ${value}. Try the true noise and then decrease signal strength with a wrong estimate.`};
      }
    }
  ];

  function render(gym, i=0) {
    const labs = gym === "usaaio-round-2" ? secondRound : firstRound;
    const sliding = labs === firstRound && i === 2;
    const base="#/gym/"+encodeURIComponent(gym), lab=labs[i];
    setCrumbs([["Learn","#/gyms"],["Course",base],["Experiments",null]]);
    view.innerHTML=`<div class="question-page diagnostic"><a href="${base}">← Course</a>
      <div class="diagnostic-actions">${labs.map((l,j)=>`<button data-lab="${j}" aria-pressed="${j===i}" class="${j===i?"primary":""}">${l.title}</button>`).join("")}</div>
      <section class="panel"><h1>${lab.title}</h1><p>${lab.intro}</p>
      <div class="diagnostic-actions">${lab.fields.map(([label,values,start])=>`<label>${label} <select>${values.map(v=>`<option ${v===start?"selected":""}>${v}</option>`).join("")}</select></label>`).join("")}</div>
      <div id="chart"></div><form><label>Prediction <input class="q-input" type="number" step="any" required></label>
      <div class="diagnostic-actions"><button class="primary">Check prediction</button><button type="button" id="example">Show example</button>
      ${sliding?'<button type="button" id="move">Next window</button>':""}<button type="button" id="reset">Reset</button></div></form>
      <p role="status"></p><label>What changed and why?<textarea class="q-input" rows="2" placeholder="Explain it in your own words. This note stays on the page."></textarea></label>
      <p><a href="${base}/${lab.link}">Review the lesson →</a>
        ${lab.practice ? ` · <a href="${base}/${lab.practice}">Try the coding task →</a>` : ""}</p></section></div>`;
    const $=s=>view.querySelector(s);
    let step=0;
    const compute=()=>lab.run([...view.querySelectorAll(".diagnostic select")].map((el,j)=>lab.fields[j][1][el.selectedIndex]),step);
    function update() {
      $("input").value="";
      $("[role=status]").textContent="";
      $("#chart").innerHTML=sliding || lab.preview ?compute().chart:"";
    }
    function show(example) {
      const result=compute();
      $("#chart").innerHTML=result.chart;
      $("[role=status]").textContent=(example?"Worked example. ":Number($("input").value)===result.value?"Correct. ":"Check the calculation. ")+result.why;
    }
    $("form").onsubmit=e=>{e.preventDefault();show(false);};
    $("#example").onclick=()=>show(true);
    $("#reset").onclick=()=>render(gym,i);
    if (sliding) $("#move").onclick=()=>{step=(step+1)%compute().windows;update();};
    for(const el of view.querySelectorAll(".diagnostic select")) el.onchange=()=>{step=0;update();};
    for(const el of view.querySelectorAll("[data-lab]")) el.onclick=()=>render(gym,Number(el.dataset.lab));
    update();
  }
  return {render,descent,neuron,conv};
})();
