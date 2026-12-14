// A cell's row and column identify the two input cells used to compute it.
const range = n => Array.from({length:n}, (_, i) => i);
function grid(rows, cols, name, cells) {
  return `<div class="np-grid ${name}" style="--cols:${cols}">${range(rows).map(r =>
    range(cols).map(c => cells(r,c)).join("")).join("")}</div>`;
}

export function playground(host, pass) {
  const values = [3,1,1,3];
  const labels = ["A rows","A columns","B rows","B columns"];
  function control(i) {
    return `<select aria-label="${labels[i]}" data-dimension="${i}">${[1,2,3,4,5].map(n =>
      `<option ${values[i] === n ? "selected" : ""}>${n}</option>`).join("")}</select>`;
  }
  function operand(name,i) {
    return `<section><label>${name}</label><div class="np-dims">${control(i)} × ${control(i+1)}</div><div data-array="${name}"></div></section>`;
  }
  host.innerHTML = `<div class="np-equation">${operand("A",0)}<b>+</b>${operand("B",2)}<b>=</b>
    <section><label>Result</label><strong class="np-shape"></strong><div data-array="C"></div></section></div>
    <output class="np-readout"></output>
    <p class="np-rule">Match dimensions from the right. Each pair must be equal or include a 1. Select a result cell to trace its inputs.</p>
    <div class="np-actions"><button class="primary" disabled>Continue to prediction →</button><span role="status"></span></div>`;
  const button = host.querySelector("button");
  const note = host.querySelector('[role="status"]');
  const output = host.querySelector("output");
  const shape = host.querySelector(".np-shape");
  const target = name => host.querySelector(`[data-array="${name}"]`);
  function draw() {
    const [ar,ac,br,bc] = values;
    const a = (r,c) => 1+r*ac+c, b = (r,c) => 10+r*bc+c;
    target("A").innerHTML = grid(ar,ac,"np-a",(r,c) => `<span>${a(r,c)}</span>`);
    target("B").innerHTML = grid(br,bc,"np-b",(r,c) => `<span>${b(r,c)}</span>`);
    const bad = (x,y) => x !== y && Math.min(x,y) !== 1;
    button.disabled = values.join() !== "3,1,1,4";
    note.textContent = button.disabled ? "Target: (3, 1) + (1, 4)" : "You made 12 sums using just 7 inputs.";
    if (bad(ar,br) || bad(ac,bc)) {
      target("C").innerHTML = '<strong class="np-error">×</strong>';
      shape.textContent = "Incompatible";
      output.textContent = (bad(ac,bc) ? `Columns ${ac} and ${bc}` : `Rows ${ar} and ${br}`) + " conflict. Make them equal or set one to 1.";
      return;
    }
    const rows = Math.max(ar,br), cols = Math.max(ac,bc);
    shape.textContent = `(${rows}, ${cols})`;
    const sum = (r,c) => a(r%ar,c%ac) + b(r%br,c%bc);
    target("C").innerHTML = grid(rows,cols,"np-c",(r,c) =>
      `<button aria-label="Row ${r}, column ${c}, sum ${sum(r,c)}">${sum(r,c)}</button>`);
    const cells = [...target("C").querySelectorAll("button")];
    function highlight(i) {
      const r = Math.floor(i/cols), c = i%cols;
      for (const el of host.querySelectorAll(".np-used")) el.classList.remove("np-used");
      cells[i].classList.add("np-used");
      target("A").firstChild.children[(r%ar)*ac+c%ac].classList.add("np-used");
      target("B").firstChild.children[(r%br)*bc+c%bc].classList.add("np-used");
      output.textContent = `A[${r%ar}, ${c%ac}] + B[${r%br}, ${c%bc}] = ${a(r%ar,c%ac)} + ${b(r%br,c%bc)} = ${sum(r,c)}`;
    }
    cells.forEach((el,i) => el.onclick = el.onfocus = el.onpointerenter = () => highlight(i));
    highlight(cells.length-1);
  }
  host.onchange = ({target}) => {
    values[Number(target.dataset.dimension)] = Number(target.value);
    draw();
  };
  button.onclick = pass;
  draw();
}

// Keep indices and expressions together so the target and feedback agree.
const slices = [
  [":", [0,1,2,3,4]], ["1:4", [1,2,3]], ["::2", [0,2,4]], ["1::2", [1,3]],
  [":3", [0,1,2]], ["::-1", [4,3,2,1,0]], ["::-2", [4,2,0]], ["3:0:-1", [3,2,1]]
];

export function slicePuzzle(host, level, seed, grade) {
  const r = 1 + seed%4, c = level === 1 ? 0 : level === 2 ? 1 + (seed>>>8)%4 : 5 + (seed>>>8)%3;
  const expr = (i,j) => `a[${slices[i][0]}, ${slices[j][0]}]`;
  const matrix = (i,j) => slices[i][1].flatMap(y => slices[j][1].map(x => y*5+x));
  const goal = matrix(r,c);
  const options = slices.map(([name],i) => `<option value="${i}">${name}</option>`).join("");
  host.innerHTML = `<p>Recreate the target in order. Choose a slice for each axis of <code>a = np.arange(25).reshape(5, 5)</code>.</p>
    <div class="np-puzzle">
      <section><b>Source</b>${grid(5,5,"np-a",(row,col) => `<span>${row*5+col}</span>`)}</section>
      <section><b>Target</b>${grid(slices[r][1].length,slices[c][1].length,"np-c",(y,x) =>
        `<span>${slices[r][1][y]*5+slices[c][1][x]}</span>`)}</section>
      <section><b>Your slice</b><div data-preview></div></section>
    </div>
    <form class="np-actions"><code>a[</code><select aria-label="Row slice">${options}</select>,
    <select aria-label="Column slice">${options}</select><code>]</code><button class="primary">Check slice</button></form>`;
  const [rows,cols] = host.querySelectorAll("select");
  const selected = () => [+rows.value,+cols.value];
  function draw() {
    const [i,j] = selected();
    const picked = matrix(i,j);
    host.querySelectorAll(".np-a span").forEach((el,index) => el.classList.toggle("np-used",picked.includes(index)));
    host.querySelector("[data-preview]").innerHTML = grid(slices[i][1].length,slices[j][1].length,"np-b",
      (y,x) => `<span>${slices[i][1][y]*5+slices[j][1][x]}</span>`);
  }
  host.onchange = draw;
  host.querySelector("form").onsubmit = e => {
    e.preventDefault();
    const [i,j] = selected(), ok = i===r && j===c;
    const note = ok ? `${expr(r,c)} selects ${goal.length} entries. Slice stops are excluded.` :
      i!==r ? "Check which rows supply the first column." : "The rows match. Check the column order and step.";
    grade(ok,expr(i,j),note,`Match this array: ${JSON.stringify(slices[r][1].map(y=>slices[c][1].map(x=>y*5+x)))}`);
    if (ok) for (const el of host.querySelectorAll("button, select")) el.disabled = true;
  };
  draw();
}
