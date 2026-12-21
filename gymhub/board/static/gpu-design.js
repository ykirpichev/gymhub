// The map uses the same learner-specific catalog and progress as the Learn page.
const stages = [
  ["GPU architecture", "Build a SIMT core", "Replicate the arithmetic lane, add a scheduler and use masks to handle branches. Check that inactive lanes never write a result."],
  ["AI accelerators", "Build a matrix engine", "Feed a tile through a systolic array. Choose an accumulator width and compare cycles, data movement and numerical error against scalar execution."],
  ["Physical design", "Lay out the compute block", "Map RTL to standard cells, place and route the design, then use extracted timing, area and power estimates to justify a clock target."],
  ["Hardware and software co-design", "Run a kernel on your own GPU", "Specify an instruction set and write an assembler. Run vector addition and tiled matrix multiplication in simulation, compare against Python and report the bottleneck."],
];

const layers = [
  ["Compute", "#53efc7", "Each green tile is a group of arithmetic lanes. In course 2 you’ll build the multiplier inside one lane."],
  ["Memory", "#ae9bff", "The violet banks hold operands close to the lanes. A fast multiplier can still sit idle if its inputs arrive late."],
  ["Control", "#ffbc6e", "The amber blocks decide which instructions can issue. In course 3 you’ll decide when an instruction must wait and when it can use a forwarded result."],
];

// Conceptual die, not a vendor floorplan. Draw the repeated structures from one tile.
function die() {
  const repeat = (n, draw) => Array.from({length:n}, (_,i) => draw(i)).join("");
  function region(k, body) {
    return `<g data-region="${k}" fill="${layers[k][1]}">${body}</g>`;
  }
  const tile = `<rect width="102" height="70" rx="4" fill="#162f47" stroke="#4d6983"/>
    ${region(0,repeat(16,i=>`<rect x="${6+i%8*11.5}" y="${6+Math.floor(i/8)*17}" width="9" height="14" rx="1.5"/>`))}
    ${region(1,repeat(4,i=>`<rect x="${6+i*23}" y="42" width="20" height="8" rx="1"/>`))}
    ${region(2,'<rect x="6" y="55" width="89" height="9" rx="2"/>')}`;
  return `<svg viewBox="0 0 470 335" role="img" aria-label="Conceptual GPU die with twelve repeated compute tiles around a central communication bus">
    <defs><g id="gd-tile">${tile}</g></defs>
    <g transform="translate(235 163) scale(.86 .53) rotate(-38) translate(-186 -180)">
      <rect x="-12" y="8" width="396" height="380" rx="16" fill="#0b1324" stroke="#4a637f" stroke-width="3"/>
      <rect x="-12" y="-10" width="396" height="380" rx="16" fill="#132940" stroke="#66839a" stroke-width="2"/>
      ${repeat(4,i=>`<g transform="rotate(${i*90} 186 180)">${repeat(27,j=>`<path d="M${30+j*12} -6v-22" stroke="#cba97e" stroke-width="5"/>`)}</g>`)}
      ${repeat(12,i=>`<use href="#gd-tile" x="${24+i%3*111}" y="${16+Math.floor(i/3)*79+(i>=6?20:0)}"/>`)}
      ${region(1,repeat(20,i=>`<rect x="${24+i*16.3}" y="172" width="14" height="15" rx="2"/>`))}
      ${region(2,repeat(2,i=>`<rect x="${7+i*350}" y="16" width="9" height="327" rx="3"/>`))}
    </g></svg>`;
}

export async function render() {
  if (!state.guest && location.hash !== "#/gyms/gpu-design") return;
  const available = [
    ["chip-design","Foundations","wafer-probe","A probe above a patterned silicon wafer",
      "Build a counter in Verilog. Trace a faulty switch, size a driver and repair a timing violation across operating conditions."],
    ["digital-design","Datapaths","gpu-die","Tiled logic and memory regions on a GPU die",
      "Build a floating-point multiplier, investigate cancellation and design an elastic pipeline that absorbs stalls without losing data."],
    ["computer-architecture","Processors","rv32-core","A CPU die with gold bond wires",
      "Build a five-stage RISC-V CPU in SystemVerilog. Trace dependencies, squash wrong-path stores and make a loop run three cycles faster."],
    ["memory-systems","Memory","cache-array","A highlighted row of on-chip memory",
      "Find out why a CPU waits for data. Follow three readings through memory, then build a cache that keeps the RISC-V processor working when memory slows down."],
  ];
  const ids = available.map(row => row[0]);
  const gyms = await Promise.all(ids.map(async id => {
    try {
      const {gym, problems, progress} = state.guest ? await publicLibrary.course(id) : await api("/api/gyms/" + id + "?view=progress");
      return {...gym, problem_list:problems, progress};
    } catch (error) {
      if ([403,404].includes(error.status)) return null;
      throw error;
    }
  }));
  if (!state.guest && location.hash !== "#/gyms/gpu-design") return;
  setCrumbs([["Learn", "#/gyms"], ["GPU design", null]]);
  const cards = ids.map((id,i) => {
    const g = gyms[i];
    const [,category,art,alt,description] = available[i];
    if (!g) return "";
    const items = pathProblems(g), practice = practiceProblems(g);
    const solved = practice.filter(p=>isSolved(g,p.slug)).length;
    const next = items.find(p=>!isSolved(g,p.slug));
    const link = "#/gym/"+id;
    const challenges = practice.filter(p=>p.difficulty==="hard");
    const remaining = challenges.filter(p=>!isSolved(g,p.slug));
    return `<article class="gd-card">
      <img class="gd-cover" src="/static/${art}.webp" alt="Illustration of ${alt}">
      <div class="gd-kicker">0${i+1} &nbsp; / &nbsp; ${category}</div>
      <h3><a href="${link}">${esc(g.title)}</a></h3>
      <p>${description}</p>
      <div class="gd-meta">${items.length-practice.length} lessons · ${practice.length} exercises · ${gymTime(items)}</div>
      <div class="gd-meta"><progress aria-label="${esc(g.title)}" value="${solved}" max="${practice.length}"></progress> ${solved} / ${practice.length} solved</div>
      <div class="gd-actions"><a class="button" href="${link}${next ? "/"+next.slug : ""}">${!next ? "Review" : next === items[0] ? "Start" : "Continue"} course →</a>
        <a href="${link}">View syllabus</a></div>
      ${challenges.length ? `<details class="gd-challenges"><summary>Advanced exercises · ${challenges.length-remaining.length} / ${challenges.length} solved</summary>
        ${challenges.map(p=>`<a href="${link}/${p.slug}"><span>${isSolved(g,p.slug)?"✓ ":""}${esc(p.title)}</span><small>${Number(p.minutes)} min</small></a>`).join("")}
      </details>` : ""}
    </article>`;
  }).join("");
  view.innerHTML = `<div class="gd-map">
    <section class="gd-hero"><div><div class="gd-kicker">Hardware engineering &nbsp; / &nbsp; 8 courses</div>
      <h1>From Transistors<br>to Your Own GPU</h1>
      <p>Start with a single switch. Build an arithmetic lane, connect many lanes and design a processor that runs your own code.</p>
      <div class="gd-tabs" aria-label="Highlight a part of the GPU" role="group">${layers.map(([name,color],i)=>`<button type="button" style="--layer:${color}" data-layer="${i}">${name}</button>`).join("")}</div>
      <div class="gd-explain" aria-live="polite"></div></div>
      <figure>${die()}<figcaption>Conceptual GPU layout · 12 compute tiles</figcaption></figure></section>
    <h2>Available courses</h2>
    <p>Start with algebra and Python, or open the advanced exercises to tackle timing, arithmetic and processor design directly. The graded labs run on a CPU. Hardware simulations use Verilator.</p>
    <div class="gd-cards">${cards || "<p>No courses in this program are available on this board.</p>"}</div>
    <h2>Planned courses</h2>
    <p>Open any stage to explore its design project.</p>
    <section class="gd-future">${stages.map(([title,project,detail],i)=>`<details>
      <summary><span>0${i+5}</span><strong>${title}</strong><span>${project}</span></summary>
      <p>${detail}</p></details>`).join("")}</section>
  </div>`;
  const tabs = view.querySelectorAll(".gd-tabs button");
  function select(i) {
    tabs.forEach((tab,j)=>tab.setAttribute("aria-pressed",String(i===j)));
    view.querySelectorAll("[data-region]").forEach(g=>g.setAttribute("opacity",Number(g.dataset.region)===i ? 1 : 0.28));
    view.querySelector(".gd-explain").textContent = layers[i][2];
  }
  tabs.forEach((b,i)=>b.onclick=()=>select(i));
  select(0);
}
