// Guided cache exercise. The airlines are a visual example, not model output.
// Local experiments let the learner try a design freely. The existing Python
// team environment checks the resulting policies, including unseen requests.
const steps = ["Separate replies", "Make space", "Handle a change"];
const blocks = [
  {id:"P", name:"Boarding pass", age:18, hits:0, busy:true},
  {id:"Q", name:"Flight times", age:12, hits:3, busy:false},
  {id:"R", name:"Seat map", age:2, hits:2, busy:false}
];
// Replaying the identical requests makes Q the least recently used
// idle block and R the least frequently used one.
const policies = {Q:"free", R:"rare"};
const plane = `<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
  <path d="M2 13v-2l8-4V3a2 2 0 014 0v4l8 4v2l-8-2v6l3 2v2l-5-1-5 1v-2l3-2v-6z"/></svg>`;

function ticket(company, reply, correct) {
  return `<div class="pc-ticket ${company==="Cove"?"pc-cove":""} ${correct?"pc-fixed":""}">
    <div>${plane} ${company} Air</div>
    <p>“How much is my first bag?”</p>
    <strong>${reply}</strong>
    <small>${correct ? "✓ Matches policy" : "✕ Should be free"}</small>
  </div>`;
}

function teammate(name, text) {
  return `<div class="pc-note"><span class="eng-agent ${name.toLowerCase()}">${name[0]}</span>
    <div><b>${name}</b><p>${text}</p></div></div>`;
}

// Seed 2 starts with a missing tenant in Iris's key. Theo's first rule
// works until the client switches from recency to frequency.
function releaseCommands(design) {
  const fields = design.airline && design.model ? "tenant" : design.model ? "model" : "tokens";
  const commands = ["assign iris key lab", "assign theo evict", "probe key 1 0"];
  if (fields !== "model") commands.push("revise key "+fields);
  commands.push("probe key 1 0","probe key 0 1","probe key 0 0","approve key");
  if (policies[design.first] !== "free") commands.push("revise evict "+policies[design.first]);
  commands.push("probe evict 1 3","approve evict","integrate");
  if (design.last !== design.first) commands.push("revise evict "+policies[design.last]);
  return [...commands,"probe evict 1 3","probe evict 0 3","approve evict","integrate","submit"];
}

export function renderPrefix(storageKey) {
  setCrumbs([["Practice","#/tasks"],["Prefix cache",null]]);
  const lab = "#/tasks/engineering/prefix/lab";
  let design = {airline:false,model:true}, stage = 0, busy = false;
  // This walkthrough never overwrites an independent test-design run.
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey));
    if (saved && typeof saved.airline==="boolean" && typeof saved.model==="boolean") {
      design = {airline:saved.airline, model:saved.model};
      if (design.airline && design.model && saved.stage>=1) {
        stage = 1;
        if (saved.first==="Q" && saved.stage===2) { design.first="Q"; stage=2; }
      }
    }
  } catch {}
  view.innerHTML = `<div class="studio pc-mission">
    <header class="pc-top"><h1>Fix the baggage bot</h1><a href="#/tasks">All practice →</a></header>
    <div class="pc-play"></div>
    <footer>Guided simulation · Two simulated agents · No model calls
      <a data-lab href="${lab}">Open the advanced lab →</a></footer>
  </div>`;
  const root = view.querySelector(".pc-mission"), play = root.querySelector(".pc-play");
  const status = document.createElement("div");
  status.setAttribute("role","status");
  status.className = "pc-status";
  const evaluate = agentBench.practiceRunner(status);
  function save() {
    try {
      if (stage===3) localStorage.removeItem(storageKey);
      else localStorage.setItem(storageKey,JSON.stringify({...design,stage}));
    } catch {}
  }
  function lookup() {
    const field = (id,label)=>`<label><input type="checkbox" data-field="${id}" ${design[id]?"checked":""}>${label}</label>`;
    return `<h2 tabindex="-1">Why is Cove charging for a free bag?</h2>
      <p>Two airlines use the same AI assistant. Pine charges $30 for a bag. Cove includes it in the fare. Here’s what passengers see.</p>
      <div class="pc-tickets">${ticket("Pine","$30",true)}${ticket("Cove",design.airline?"Free":"$30",design.airline)}</div>
      ${teammate("Iris","I found the mix-up. A cache saves work so the bot can answer repeated questions faster. It used Pine’s work for Cove. Change the rule below and I’ll test it.")}
      <fieldset class="pc-fields"><legend>What must match before the bot can reuse work?</legend>
        <label><input type="checkbox" checked disabled>Question</label>
        ${field("model","AI model")}${field("airline","Airline")}
      </fieldset>
      <div class="pc-preview" aria-live="polite"></div>
      <button class="primary" data-test>Test my rule</button>`;
  }
  function preview() {
    const area = play.querySelector(".pc-preview");
    area.textContent = !design.airline ? "Current result · Both passengers get Pine’s price." :
      "Preview · Each passenger gets the right price. Try more requests.";
    play.querySelector(".pc-cove strong").textContent = design.airline ? "Free" : "$30";
    play.querySelector(".pc-cove small").textContent = design.airline ? "✓ Matches policy" : "✕ Should be free";
    play.querySelector(".pc-cove").classList.toggle("pc-fixed",design.airline);
  }
  function memory() {
    const changed = stage===2;
    const card = b=>`<button data-block="${b.id}" aria-pressed="${design[changed?"last":"first"]===b.id}">
      <span class="pc-id">${b.id}</span><b>${b.name}</b><span class="${b.busy?"pc-busy":""}">${b.busy?"In use":"Idle"}</span>
      <span>${b.busy?"Started":"Last used"} <strong>${b.age} min ago</strong></span>
      <span>Reused <strong>${b.hits} times</strong></span>
    </button>`;
    return `<h2 tabindex="-1">${changed?"Now keep the most popular answers":"Cove needs a slot. Memory is full."}</h2>
      <p>${changed?"The first replay worked. For the holiday rush the airlines want to keep the answers passengers use most often. Try the same requests under this new rule.":"Iris kept the airlines separate. That means Cove needs its own space. Three saved items fill the bot’s memory, and one is still helping a passenger."}</p>
      ${teammate("Theo",changed?"I’ll keep protecting active requests. Which idle item has been reused the fewest times? I’ll turn your choice into a rule for every flight.":"I manage memory. We can remove an idle item without interrupting anyone. Our policy is to free the one that’s been idle the longest.")}
      <h3>Choose one item to remove</h3>
      <div class="pc-blocks">${blocks.map(card).join("")}</div>
      <div class="pc-preview" aria-live="polite"></div>
      <button class="primary" data-test ${design[changed?"last":"first"]?"":"disabled"}>${changed?"Test the whole system":"Try making room for Cove"}</button>`;
  }
  function success(result) {
    return `<h2 tabindex="-1">Both airlines are back on track</h2>
      <p>Your team passed all ${Object.keys(result.checks).length} checks, including requests you hadn’t seen.</p>
      <div class="pc-tickets">${ticket("Pine","$30",true)}${ticket("Cove","Free",true)}</div>
      <p><b>Iris</b> now matches the airline, model and question. Those three fields form the cache key.</p>
      <p><b>Theo</b> kept the boarding pass in use and freed the seat map. With all slots busy, the bot waits for space.</p>
      <p><b>Your call</b> changed which requests could share work and what the bot kept when it ran out of room.</p>
      <details><summary>See the seven checks</summary><ul>${Object.keys(result.checks).map(label=>`<li>✓ ${esc(label)}</li>`).join("")}</ul></details>
      <div class="pc-finish"><a class="button primary" href="${lab}">Try the advanced lab →</a>
      <button data-reset>Play again</button></div>`;
  }
  function draw(result, focus=false) {
    const labels = steps.map((s,i)=>`<li ${i===stage?'aria-current="step"':""}><span>${i<stage?"✓":i+1}</span>${s}</li>`).join("");
    play.innerHTML = `<ol class="pc-steps" aria-label="Mission progress">${labels}</ol>
      <section class="pc-stage">${result?success(result):stage?memory():lookup()}
        <div class="pc-feedback" role="status"></div>
      </section>
      ${stage>0 && !result?'<button class="pc-back" data-back>← Previous step</button>':""}`;
    status.textContent = "";
    root.querySelector("[data-lab]").hidden = !!result;
    play.querySelector(".pc-stage").append(status);
    if (!stage) preview();
    if (focus) {
      play.querySelector("h2").focus({preventScroll:true});
      root.scrollIntoView({block:"start"});
    }
  }
  function feedback(text,ok=false) {
    const node = play.querySelector(".pc-feedback");
    play.querySelector("[data-test]").hidden=ok;
    node.classList.toggle("pc-pass",ok);
    node.textContent = text;
    if (ok) {
      const button = document.createElement("button");
      button.className = "primary";
      button.dataset.next = "";
      button.textContent = stage ? "See the client’s update →" : "Make room for Cove →";
      node.append(button);
    }
    if (ok) node.querySelector("button").focus({preventScroll:true});
    if (text) node.scrollIntoView({block:"nearest"});
  }
  function checkLookup() {
    if (!design.airline) return feedback("Cove still gets Pine’s $30 fee. Which detail is different between the two requests?");
    if (!design.model) return feedback("The fees are right, but Iris tried a second AI model. It reused work from the first model. Keep different models separate too.");
    feedback("Iris replayed three requests. Different airlines and models stayed separate. A repeat question on the same airline and model reused the saved work.",true);
  }
  async function checkMemory() {
    const choice = stage===1 ? design.first : design.last;
    if (!choice) return;
    if (choice==="P") return feedback("That boarding pass is still being generated. Removing it cuts off a passenger’s reply. Pick an idle item.");
    if (stage===1) {
      if (choice!=="Q") return feedback("The seat map was used just two minutes ago. Compare how long the two idle items have been waiting.");
      return feedback("Theo removed flight times, idle for 12 minutes. Cove’s reply fits, and the boarding pass is still running.",true);
    }

    busy = true;
    const button = play.querySelector("[data-test]");
    play.querySelectorAll("button").forEach(b=>b.disabled=true);
    feedback("");
    status.textContent = "Running both policies together…";
    try {
      const {result} = await evaluate({task:"prefix",seed:2,commands:releaseCommands(design)});
      if (!root.isConnected) return;
      if (!result?.passed) {
        status.textContent = choice==="Q"
          ? "The replay dropped flight times after three uses and kept the seat map after only two. Which idle item should the bot forget first?"
          : "The combined test didn’t pass. Revisit the rules or try the advanced lab.";
        return;
      }
      stage=3;
      save();
      draw(result,true);
    } catch {
      if (root.isConnected) status.textContent = "Couldn’t run the combined test. Your choices are saved. Try again when connected.";
    } finally {
      busy=false;
      if (button.isConnected) play.querySelectorAll("button").forEach(b=>b.disabled=false);
    }
  }
  play.onchange = e=>{
    if (busy || !e.target.matches("[data-field]")) return;
    design[e.target.dataset.field]=e.target.checked;
    save();
    preview();
    feedback("");
  };
  play.onclick = e=>{
    const button = e.target.closest("button");
    if (!button || busy) return;
    const d = button.dataset;
    if (d.block) {
      design[stage===1?"first":"last"]=d.block;
      for (const b of play.querySelectorAll("[data-block]")) b.setAttribute("aria-pressed",String(b===button));
      play.querySelector(".pc-preview").textContent = d.block==="P" ? "This would interrupt the passenger waiting for a boarding pass." : "Remove "+blocks.find(b=>b.id===d.block).name.toLowerCase()+" to store Cove’s reply.";
      play.querySelector("[data-test]").disabled=false;
      feedback("");
      save();
      status.textContent="";
    } else if ("test" in d) {
      if (stage===0) checkLookup();
      else checkMemory();
    } else {
      if ("next" in d) stage++;
      else if ("back" in d) stage--;
      else if ("reset" in d) { stage=0; design={airline:false,model:true}; }
      else return;
      save();
      draw(null,true);
    }
  };
  draw();
  root.scrollIntoView({block:"start"});
}
