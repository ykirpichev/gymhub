"use strict";

// A client-only review of a fictional patch. The simulation never edits the repository,
// posts a message, provisions a workspace or contributes to an attempt's grade.
const checkoutChecks = [
  ["part_money", "Money", "Split a dollar both ways and check each share. Also try parsing 0.29 and formatting negative amounts."],
  ["part_payments", "Payments", "Simulate a timeout after a successful charge. Retry the same payment and count the charges."],
  ["part_pricing", "Pricing", "Check a basket with a gift card and a coupon against POLICY.md. Compare the tax and discount separately."],
  ["part_ledger", "Ledger", "Trace a partial refund across the debit and credit entries. Verify that the books balance to the cent."],
  ["system", "Full day", "Run python3 /app/loadtest.py and trace the first order that fails to balance across modules."],
];

function checkoutAvailable(task) {
  const parts = task.team?.parts || [];
  return task.gym_id === "teams" && task.task_id === "checkout_ledger" && task.modes?.includes("practice") &&
    task.team?.system && parts.length === 4 && checkoutChecks.slice(0, 4).every(([key]) => parts.some(p => key === "part_" + p.id));
}

function checkoutProgress(components, result = null) {
  const live = !result;
  const score = components || {};
  const passed = checkoutChecks.filter(([key]) => score[key] === 1);
  const needsWork = ([key]) => score[key] === 0 || (live && score[key] == null);
  const next = checkoutChecks.find(check => check[0] !== "system" && needsWork(check)) ||
    (passed.length === 4 && needsWork(checkoutChecks[4]) ? checkoutChecks[4] : null);
  const items = checkoutChecks.map(([key, title]) => {
    const ok = score[key] === 1;
    const label = ok ? "Passed" : score[key] === 0 ? "Needs work" : live ? "Unchecked" : "Unreported";
    return `<li class="${ok ? "cl-ok" : ""}"><b>${title}</b><span>${ok ? "✓ " : ""}${label}</span></li>`;
  }).join("");
  const tip = next ? `<b>${live ? "Next" : "Try next"} · ${next[1]}</b> ${next[2]}` :
    passed.length === checkoutChecks.length ? (live ? "All checks passed on main. The lead can submit for a fresh grade." :
      "Every check passed. Try the same task with a different team and compare time and cost.") : "Some checks have no reported result.";
  const usage = result?.usage;
  const cost = usage?.sandbox_pending || usage?.hosted_pending ? "Cost pending" :
    usage?.cost_usd == null ? "Cost unknown" : "Est. $" + Number(usage.cost_usd).toFixed(6);
  const grade = live ? "Latest checks on main · provisional" :
    `Last practice · ${result.tier === "trusted_worker" ? "Worker verified" : "Unverified"} · ${envElapsed(result)} · ${cost}`;
  return `<div class="cl-progress">
    <div class="cl-line"><strong>${passed.length} of 5 checks passed</strong>
      <span class="muted small">${esc(grade)}</span></div>
    <ol>${items}</ol><div>${tip}</div>
    ${live && next ? `<button type="button" data-cl-draft="${next[0]}" class="small-button">Draft an instruction in chat</button>` : ""}
  </div>`;
}

function checkoutUpdate(root, main) {
  const input = document.getElementById("env-room-text");
  const html = checkoutProgress(main?.components);
  const previous = root.querySelector("[data-cl-draft]");
  if (root.dataset.html === html && (!previous || previous.hidden === !input)) return;
  root.dataset.html = html;
  root.innerHTML = html;
  const draft = root.querySelector("[data-cl-draft]");
  if (!draft) return;
  draft.hidden = !input;
  draft.onclick = () => {
    const selected = checkoutChecks.find(([key]) => key === draft.dataset.clDraft);
    if (!input.value.trim()) {
      input.value = `Focus on ${selected[1]}. ${selected[2]} Show me a failing test, then propose a fix for review.`;
      input.dispatchEvent(new Event("input", {bubbles: true}));
    }
    input.focus();
  };
}

function checkoutGuide(data, current, last) {
  const task = data.task;
  const live = current?.team && ENV_ACTIVE.includes(current.state);
  const graded = last && last.task_version_id === task.id && last.mode === "practice" && !last.competition_id &&
    ["passed", "failed"].includes(last.result?.status) && !last.result.message && last.result.components;
  const catalog = state.me?.hosted_agents;
  const hosted = state.me?.can_run && data.remote?.available && catalog?.launch_available;
  const model = catalog?.models?.find(m => m.default)?.name;
  return `<section class="panel cl-guide" data-version="${esc(task.id)}" aria-label="Guided Checkout Ledger practice">
    <div class="cl-kicker">Checkout Ledger &nbsp; / &nbsp; Guided practice</div>
    <h2>${esc(task.title)}</h2>
    ${live ? '<div id="cl-live" aria-live="polite">Reading the latest checks on main…</div>' : `
    <p>Customers are getting charged twice. Refunds are off by a cent. Review the proposed fix, then lead the repair of the shop’s checkout.</p>
    ${graded ? checkoutProgress(last.result.components, last.result) : ""}
    <div class="cl-exercise">
      <div class="cl-review">
        <div class="cl-line"><span class="cl-kicker">Review a patch</span><span class="small muted">2 min · Free · Ungraded simulation</span></div>
        <h3>Would you approve this refund fix?</h3>
        <p>Split $1 between two customers. Round each share down, then give any extra cent to the larger fractional remainder. A wins ties.</p>
        <div class="cl-proposal"><div class="cl-line"><b data-cl-author>OpenCode proposes</b><code>shop/money.py</code></div>
          <p data-cl-patch></p></div>
      </div>
      <div class="cl-test">
        <b>Test the split</b><span class="small muted"> · A to B</span>
        <div class="cl-options" role="group" aria-label="Share weights">
          <button data-split="0">Equal</button><button data-split="1">2 to 1</button><button data-split="2">1 to 2</button>
        </div>
        <div aria-live="polite" aria-atomic="true"><div class="cl-receipt" data-cl-amounts></div>
        <div data-cl-feedback></div></div>
      </div>
      <div class="cl-decision"><div role="status" data-cl-decision></div>
        <div class="cl-actions"><button data-cl-fix>Request changes</button><button class="primary" data-cl-approve>Approve patch</button>
        <button data-cl-reset hidden>Try again</button></div></div>
    </div>
    <div class="cl-continue" hidden>
      <div><b>Take the lead in the real repository</b>
      <p class="small">${hosted ? `Open a fresh practice workspace with OpenCode${model ? " and " + esc(model) : ""}. Workspace costs may apply. Review your budget and choose “Require my review” before starting the agent.` :
        "The simulation leaves the repository untouched. Test the actual money module and review all four parts."}</p></div>
      ${hosted ? `<div><button class="primary" data-hosted-quick data-gym="teams" data-slug-hosted="checkout_ledger">Open practice workspace</button>
        <span role="alert" class="error-text small"></span></div>` : ""}
    </div>
    <button class="small-button" data-cl-work>${state.me?.can_run ? "View full task and start options ↓" : "View full task ↓"}</button>`}
  </section>`;
}

function checkoutWire(root) {
  const get = name => root.querySelector("[data-cl-" + name + "]");
  if (!get("approve")) return;
  const storeKey = "checkout-review-v1:" + state.me?.user?.uid + ":" + root.dataset.version;
  let phase = "review", split = 0, missed = false;
  try {
    const saved = sessionStorage.getItem(storeKey);
    if (saved === "recovered" || saved === "caught") {
      phase = "done";
      split = 2;
      missed = saved === "recovered";
    }
  } catch {}
  function draw() {
    const fixed = phase === "revised" || phase === "done";
    const complete = phase === "done";
    const expected = [[50, 50], [67, 33], [33, 67]][split];
    const failed = !fixed && split === 2;
    const actual = failed ? [34, 66] : expected;
    get("author").textContent = fixed ? "OpenCode revised" : "OpenCode proposes";
    get("patch").textContent = fixed ? "I compare fractional remainders and give the extra cent to the larger one. A wins ties. I added the 1 to 2 case as a regression test." :
      "I give any leftover cent to A. The total always comes to $1.00, and the equal split test passes.";
    root.querySelectorAll("[data-split]").forEach(b => b.setAttribute("aria-pressed", Number(b.dataset.split) === split));
    get("amounts").innerHTML = actual.map((value, i) => `<div><span>Customer ${i ? "B" : "A"}</span><strong>${value}¢</strong><span>Expected ${expected[i]}¢</span></div>`).join("") +
      '<div><span>Total</span><strong>$1.00</strong><span>Balanced</span></div>';
    get("feedback").className = failed ? "cl-fail" : "cl-pass";
    get("feedback").textContent = failed ? "Failed · B’s share is 66⅔¢. B should get the extra cent." :
      split === 0 ? "Passed · No extra cent to distribute." : "Passed · The extra cent went to " + (split === 1 ? "A." : "B.");
    get("decision").textContent = ({
      review: failed ? "The total balances, but B is short by 1¢." : "Is a balanced total enough?",
      missed: "The simulated checkout caught a 1¢ error after approval. Review the failing split.",
      evidence: "Find a split that shows the agent which customer loses a cent.",
      revised: "All three splits pass. Review the revised rule before approving.",
      done: missed ? "Review complete. You caught the error on the second pass. Next time, swap the weights before approving." :
        "Review complete. You caught a 1¢ error before approval by checking individual shares as well as the total.",
    })[phase];
    get("approve").hidden = complete || phase === "missed" || phase === "evidence";
    get("approve").textContent = fixed ? "Approve revised patch" : "Approve patch";
    get("fix").hidden = fixed || phase === "evidence";
    get("fix").classList.toggle("primary", failed);
    get("approve").classList.toggle("primary", !failed);
    get("reset").hidden = !complete;
    root.querySelector(".cl-continue").hidden = !complete;
  }
  root.querySelectorAll("[data-split]").forEach(b => b.onclick = () => {
    split = Number(b.dataset.split);
    if (phase === "missed" || phase === "evidence" && split === 2) phase = "review";
    draw();
  });
  get("approve").onclick = () => {
    phase = phase === "revised" ? "done" : "missed";
    split = 2;
    if (phase === "missed") missed = true;
    if (phase === "done") {
      try { sessionStorage.setItem(storeKey, missed ? "recovered" : "caught"); } catch {}
    }
    draw();
    get(phase === "done" ? "reset" : "fix").focus();
  };
  get("fix").onclick = () => {
    phase = split === 2 ? "revised" : "evidence";
    draw();
    (phase === "revised" ? get("approve") : root.querySelector("[data-split]")).focus();
  };
  get("reset").onclick = () => {
    try { sessionStorage.removeItem(storeKey); } catch {}
    phase = "review";
    split = 0;
    missed = false;
    draw();
    root.querySelector("[data-split]").focus();
  };
  get("work").onclick = () => {
    const details = document.getElementById("cl-brief");
    details.open = true;
    const again = document.getElementById("env-again");
    if (again) again.open = true;
    details.querySelector("summary").focus();
    details.scrollIntoView({block: "start"});
  };
  draw();
}
