"use strict";

// One FIFO worker, 100 arrivals/s. Time is in milliseconds. Retries add work even when
// the original later succeeds. A fixed loss pattern keeps every policy on the same trace.
function retryTrace(retries, timeout, budget) {
  const events = [];
  const latency = Array.from({length: 40}, () => []);
  let available = 0, credits = 0, attempts = 0, recovered = 0;
  const schedule = (at, fn) => (events[at] ??= []).push(fn);
  for (let start = 0; start < 40000; start += 10) {
    const request = start / 10;
    let response = Infinity;
    const send = (time, index) => {
      if (time >= response || time >= start + 1000) return;
      if (index === 0) credits = Math.min(500, credits + budget);
      else if (budget < 100) {
        if (credits < 100) return;
        credits -= 100;
      }
      attempts++;
      const begin = Math.max(available, time);
      available = begin + (begin >= 10000 && begin < 15000 ? 16 : 8);
      if (index || request % 50 !== 0) response = Math.min(response, available);
      if (index < retries) schedule(time + timeout, () => send(time + timeout, index + 1));
    };
    schedule(start, () => send(start, 0));
    schedule(start + 1000, () => {
      latency[Math.floor(start / 1000)].push(Math.min(response - start, 1000));
      if (start >= 30000 && response <= start + 1000) recovered++;
    });
  }
  for (const batch of events) if (batch) for (const run of batch) run();
  const p99 = values => values.sort((a, b) => a - b)[Math.ceil(values.length * .99) - 1];
  const tail = p99(latency.slice(30).flat());
  return {series: latency.map(p99), tail, recovered, attempts,
    passed: recovered >= 995 && tail <= 400 && attempts <= 4400};
}

function retryPoints(series) {
  return series.map((ms, i) => `${(i + .5) * 15},${200 - ms / 5}`).join(" ");
}

function mountRetryLab() {
  const byId = id => document.getElementById(id);
  const form = byId("policy");
  if (location.protocol === "file:") {
    document.querySelector(".brand").removeAttribute("href");
    const link = document.querySelector("#verdict a");
    link.replaceWith("Open Practice on a GymHub board to continue.");
  }
  const guest = location.protocol !== "file:" && new URLSearchParams(location.search).get("guest") === "1";
  if (guest) {
    document.querySelector(".brand").href = "/guest";
    const back = document.querySelector("#verdict a");
    back.href = "/guest#/tasks";
    back.textContent = "More guest challenges →";
  }
  const baseline = retryTrace(3, 100, 100);
  const initial = new URLSearchParams(location.search).get("budget");
  if (/^(0|5|10|15|20|25)$/.test(initial)) byId("budget").value = initial;
  const review = byId("policy-review");
  const example = retryTrace(1, 300, 5);
  byId("original").setAttribute("points", retryPoints(baseline.series));
  function update() {
    const [budgetSetting, retries, timeout] = Array.from(form.querySelectorAll("input"), input => input.valueAsNumber);
    const budget = budgetSetting === 30 ? 100 : budgetSetting;
    byId("budget").setAttribute("aria-valuetext", budget === 100 ? "Unlimited" : budget + "%");
    byId("tries").textContent = retries;
    byId("delay").textContent = timeout + " ms";
    byId("limit").textContent = budget === 100 ? "Unlimited" : budget + "%";
    const {series, tail, recovered, attempts, passed} = retryTrace(retries, timeout, budget);
    byId("current").setAttribute("points", retryPoints(series));
    const metric = (id, text, ok) => {
      const el = byId(id);
      el.textContent = text;
      el.className = ok ? "ok" : "miss";
      el.parentElement.querySelector("small").textContent = ok ? "Met" : "Missed";
    };
    metric("goodput", (recovered / 10).toFixed(1) + "%", recovered >= 995);
    metric("tail", tail + " ms", tail <= 400);
    metric("attempts", (attempts / 4000).toFixed(4).replace(/0+$/, "").replace(/\.$/, ".00"), attempts <= 4400);
    byId("verdict").classList.toggle("solved", passed);
    if (guest && passed) {
      try { localStorage.setItem("gymhub:guest:v1:retry", "1"); } catch {}
    }
    if (passed) review.hidden = false;
    if (!review.hidden) {
      const rows = [
        ["Budget", budget === 100 ? "Unlimited" : budget + "%", "5%"],
        ["Max retries", retries, 1], ["Retry after", timeout + " ms", "300 ms"],
        ["On time", (recovered / 10).toFixed(1) + "%", (example.recovered / 10).toFixed(1) + "%"],
        ["p99", tail + " ms", example.tail + " ms"], ["Total sends", attempts, example.attempts],
        ["Targets", passed ? "Met" : "Missed", example.passed ? "Met" : "Missed"],
      ];
      review.querySelector("tbody").innerHTML = rows.map(([label, yours, ai]) =>
        `<tr><th scope="row">${label}</th><td>${yours}</td><td>${ai}</td></tr>`).join("");
      const latency = tail === example.tail ? "the same p99" : `a p99 ${Math.abs(tail - example.tail)} ms ${tail < example.tail ? "lower" : "higher"}`;
      const load = attempts === example.attempts ? "the same number of sends" : `${Math.abs(attempts - example.attempts)} ${attempts < example.attempts ? "fewer" : "more"} sends`;
      byId("policy-tradeoff").textContent = `Your policy had ${latency} with ${load}. Compare on-time responses before choosing a trade-off.`;
    }
    byId("status").textContent = passed ? "Service recovered" : recovered < 900 ? "Retry storm" : "Almost there";
    byId("advice").textContent = passed
      ? "You kept spare capacity for the backlog and still retried lost responses. Try disabling retries to see the trade-off."
      : recovered < 900 ? "A timeout adds another request while the original is still queued. Limit the retry budget so the queue can drain."
      : recovered < 995 ? "Some responses get lost. Allow at least one retry and give it enough budget to run."
      : tail > 400 ? "Lost responses wait too long for a retry. Shorten the timeout."
      : "The queue drains, but retries cost too much. Try a smaller budget.";
  }
  form.addEventListener("input", update);
  byId("reset-policy").onclick = () => { form.reset(); review.open = false; review.hidden = true; update(); };
  update();
}
if (typeof document !== "undefined" && document.getElementById("policy")) mountRetryLab();
