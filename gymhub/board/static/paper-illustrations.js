"use strict";

// Both views of an example consume the lab's computed rows. The diagrams use
// fixed scales for counts and proportions, and label rescaled comparisons.
const paperIllustrations = (() => {
  const format = n=>Number(n.toFixed(4)).toString().replace("-","−");
  function bar(label,amount,max,value=format(amount)) {
    return `<div class="pi-row"><span>${esc(label)}</span><b>${esc(String(value))}</b>
      <div aria-hidden="true"><i style="width:${100*amount/max}%"></i></div></div>`;
  }
  function tiles(count,paint) {
    return `<div aria-hidden="true" class="pi-tiles">${Array.from({length:count},(_,i)=>
      `<span class="pi-${paint(i)}">${i+1}</span>`).join("")}</div>`;
  }
  function partition(total,parts) {
    return `<div class="pi-parts" aria-hidden="true">${parts.map(([label,n],i)=>
      `<i class="pi-p${i}" style="width:${100*n/total}%"></i>`).join("")}</div>
      <div class="pi-labels">${parts.map(([label,n],i)=>
        `<span><i class="pi-p${i}"></i>${esc(label)} <b>${format(n)}</b></span>`).join("")}</div>`;
  }
  const svg = shapes=>`<svg viewBox="0 0 300 126" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">${shapes}</svg>`;
  const dot = (x,y)=>`<circle cx="${x}" cy="${y}" r="5" stroke="var(--panel)" fill="var(--good)"/>`;
  const label = (x,y,text)=>`<text x="${x}" y="${y}" stroke="none">${esc(text)}</text>`;
  function diagram(type,inputs,values) {
    const [a,b,c] = inputs;
    const [x,y,z] = values.map(pair=>pair[1]);
    switch (type) {
      case "globe": {
        const h=63-52*Math.sin(a*Math.PI/180);
        return svg(`<circle cx="66" cy="63" r="52"/><ellipse cx="66" cy="63" rx="24" ry="52" opacity=".4"/>
          <path d="M14 63h104"/><path d="M${66-52*y} ${h}h${104*y}" stroke="var(--good)" stroke-width="5"/>
          ${label(201,39,"Latitude "+a+"°")}${label(201,61,"Weight "+format(y))}${label(201,95,"Equator weight 1")}`)+
          bar("Plain error",x,8)+bar("Area-weighted error",z,8);
      }
      case "votes": return partition(1,[["Favored layer",x],["Other layers together",1-x]])+
        bar("One other layer",y,1);
      case "energy": return bar("Distance cost",x,106)+bar("Other costs",y,106)+bar("Energy left",z,106);
      case "camera": {
        return svg(`<path d="M16 63H284" stroke-dasharray="4 4"/><path d="M16 63L${16+30*b} 33V93Z" opacity=".55"/>
          <path d="M${16+30*b} 33v60" stroke="var(--good)" stroke-width="5"/>${dot(16,63)}
          ${label(150,113,"Depth "+b+" m")}`)+bar("Image width (px)",y,1800);
      }
      case "mix": return partition(z,[[values[0][0],x],[values[1][0],y]]);
      case "cue": return "Planned movement"+tiles(8,i=>i+1===x?"on":"off")+"After cue gate"+
        tiles(8,i=>i+1===y?"on":i+1>=x && i+1<y?"wait":"off");
      case "shrink": return bar(values[0][0],x,x)+bar(values[1][0],y,x);
      case "overlap": return partition(4*a+b+a || 1,[["Disk read",4*a],["Host hits",b],["Last copy",a]])+
        bar("Serial (ms)",x,x||1)+bar("Overlapped (ms)",y,x||1);
      case "turns": {
        const width=Math.max(x,y);
        const turns=(n,v)=>`<div class="pi-turns" aria-hidden="true" style="width:${100*v/width}%">${"<i></i>".repeat(n)}</div>`;
        return "Original · 4 × "+x/4+" = "+x+" tokens"+turns(4,x)+"Revised · "+a+" × "+b+" = "+y+" tokens"+turns(a,y);
      }
      case "clock": return partition(60,[["Elapsed",y],["Left",z]])+
        (a>b?"Stopped before completion.":"Command fits the time limit.");
      case "references": return "Retained views in green · limit 4"+tiles(Math.max(x,4),i=>i<y?"on":i<x?"wait":"off");
      case "occlusion": {
        const left=(1-x)/2;
        return svg(`<rect x="10" y="10" width="280" height="84"/><rect x="${10+280*left}" y="23" width="${280*x}" height="58" stroke-dasharray="3 3"/>
          <rect x="${10+280*y}" y="23" width="${280*z}" height="58" stroke="none" fill="var(--good)"/>
          <rect x="10" y="10" width="${280*b}" height="84" fill="currentColor" opacity=".2" stroke="none"/>
          ${label(150,115,"Wall on left · visible width "+format(z))}`);
      }
      case "gaps": return partition(100,[["Earned",b],["Interface gap",x],["Learning gap",y]]);
      case "masks": return "Objects at one pixel"+tiles(a,i=>i<b?"on":"wait")+
        (a>b?(a-b)+" objects lack a mask channel.":"Every object can have a channel.");
      case "batches": return "Failures per batch after fixing the converter"+
        tiles(a,()=>b===10?"on":"wait")+a+" batches × "+(10-b)+" remaining failures";
      case "layers": return "Layer state on GPU (green) and off GPU"+tiles(a,i=>i<b?"on":"off");
      case "cap": return bar("Before cap",x,100)+bar("Milestone limit",y,100)+bar("Awarded",z,100);
      case "commands": return "Reusable (green) and needing adaptation (amber)"+tiles(a,i=>i<b?"on":"wait");
      case "tickets": return "Stable branch"+tiles(10,i=>i<a?"on":"off")+"Changed branch"+tiles(10,i=>i<b?"on":"off");
      case "memory": return c===undefined ? partition(x,[[values[1][0],y],[values[2][0],z]]) : partition(z,[[values[0][0],x],[values[1][0],y]]);
      case "alerts": return partition(1,[["First only",x],["Second only",y],["Both",a*b],["Neither",(1-a)*(1-b)]]);
      case "hinge": return svg(`<circle cx="150" cy="98" r="${a*21}" stroke-dasharray="3 3" opacity=".35"/>
        <path d="M54 98H246M150 98V8" opacity=".4"/><path d="M150 98h${a*21}" stroke-width="3"/>
        <path d="M150 98l${21*y} ${-21*z}" stroke="var(--good)" stroke-width="4"/>${dot(150,98)}${dot(150+21*y,98-21*z)}
        ${label(150,119,"("+format(y)+", "+format(z)+") at "+b+"°")}`);
      case "lines": return "Predicted lines · target is line 3"+tiles(8,i=>i>=a-1 && i<a+b-1?i===2?"on":"wait":"off");
      case "box": return partition(1,[["Peak",a],["Also inside",b],["Outside",z]]);
      case "return": return bar("Departure · need 0.5",b,1)+bar("Similarity",x,1)+bar("Credit",z,1);
      case "signals":
      case "contest": return paperReader.comparison({values,unit:""});
    }
  }

  // Formulas are authored alongside their explanation, separately from the
  // executable lab. Show the substituted values next to the computed result.
  function arithmetic(story,experiment,inputs,values) {
    const names = Object.fromEntries(experiment.inputs.map(([key],i)=>[key,inputs[i]]));
    const [x,y] = values.map(row=>row[1]);
    Object.assign(names,{points:x,cap:y,hit:x,retained:y,gate: names.gate ?? y});
    const substitute = line=>line.replace(/[a-z]+/g,key=>{
      if (!Object.hasOwn(names,key)) return key;
      return names[key]<0 ? "("+format(names[key])+")" : format(names[key]);
    });
    return `<div class="pi-work pl-math"><b>Follow the calculation</b>
      ${values.map(([label,n],i)=>`<div><span>${esc(label)}</span><b>${format(n)}</b>
        <code>${esc(substitute(story.math[i]))}</code></div>`).join("")}
      <small>Values rounded to four decimal places where needed.</small></div>`;
  }

  function opening(experiment) {
    return `<strong>${esc(experiment.title)}</strong><p>${esc(experiment.concept)}</p>
      <div class="pl-options">${experiment.inputs.map(([,name,options,initial],i)=>
        `<label>${esc(name)} <select data-control="${i}">${options.map(v=>
          `<option ${v===initial?"selected":""}>${v}</option>`).join("")}</select></label>`).join("")}</div>
      <div class="pi-picture"></div>`;
  }
  function render(box,story,inputs,values) {
    const [label,n]=values.at(-1);
    box.querySelector(".pi-picture").innerHTML=diagram(story.picture,inputs,values);
    box.querySelector("output").textContent=label+" = "+format(n);
  }
  return {opening,arithmetic,render};
})();
