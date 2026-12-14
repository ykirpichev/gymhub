"use strict";

const roundFamily = (() => {
  function summary(rows, course, form) {
    const bySlug = new Map(course.problems.map(p => [p.slug, p]));
    const today = Math.floor(Date.now()/86400000);
    const days = new Set(rows.map(r => Math.floor(r.at/86400000)).filter(d => d <= today && d > today - 7));
    const topics = form.topics.map(t => {
      const track = bySlug.get(t.lesson)?.track;
      const attempts = rows.filter(r => track && bySlug.get(r.slug)?.track === track);
      const distinct = items => new Set(items.map(r => r.slug)).size;
      return {attempted:distinct(attempts), solved:distinct(attempts.filter(r => r.ok))};
    });
    const runs = new Map();
    for (const r of rows) {
      if (r.source !== "mock" || !bySlug.has(r.slug)) continue;
      const start = r.id.split("/")[1];
      if (!runs.has(start)) runs.set(start, {questions:0, coding:0});
      if (r.ok) runs.get(start)[bySlug.get(r.slug).kind === "code" ? "coding" : "questions"]++;
    }
    return {days:days.size, topics, mocks:[...runs.values()].slice(-5)};
  }

  function report(data, form) {
    return `<p>Active days in the past week (UTC) · ${data.days} of 7</p>
      <h2>Activities solved / tried</h2>
      <ul>${data.topics.map((t,i) => `<li>${esc(form.topics[i].title)} · ${t.solved} / ${t.attempted}</li>`).join("")}</ul>
      <h2>Recent mocks</h2>
      ${data.mocks.length ? `<ol>${data.mocks.map(m => `<li>${m.questions} correct answers · ${m.coding} coding tasks passed</li>`).join("")}</ol>` : "<p>No graded mocks yet.</p>"}
      <p class="small muted">Learner-provided snapshot of up to 500 recent graded attempts on one browser, including assisted practice. Mocks show recorded successes from oldest to newest and may be incomplete.</p>`;
  }

  async function render(gym, course, form, mode) {
    const scope = state.selectionScope;
    const base = "#/gym/"+encodeURIComponent(gym);
    const endpoint = "/api/gyms/"+encodeURIComponent(gym)+"/sharing";
    const post = (path,body) => api(endpoint+path, {method:"POST",body:JSON.stringify(body)});
    const expires = time => "Link expires " + new Date(time*1000).toLocaleString();
    const viewer = mode.startsWith("view-");
    const info = await (viewer ? post("/read", {token:mode.slice(5)}) : api(endpoint));
    if (state.selectionScope !== scope) return;
    setCrumbs([["Learn","#/gyms"],[course.gym.title,base],["Progress sharing",null]]);
    const panel = document.createElement("section");
    panel.className = "panel diagnostic question-page";
    view.replaceChildren(panel);
    const el = s => panel.querySelector(s);
    const back = `<a href="${base}">← Course</a>`;
    if (viewer) {
      panel.innerHTML = back + `<h1>Shared ${gym === "usaaio-round-2" ? "Round 2" : "Round 1"} progress</h1><p>Read only · ${esc(expires(info.until))}</p>` +
        report(info.snapshot, form);
      return;
    }
    const snapshot = summary(roundReview.read(gym),course,form);
    const ready = snapshot.topics.some(t => t.attempted);
    panel.innerHTML = back + `<h1>Share progress</h1><p>${esc(course.gym.title)}</p>
      <p id="sharing-status"></p><button id="revoke">Revoke link</button>
      <details><summary>I’m the viewer</summary>
        <p>Give your code privately to the learner. They’ll see your account name. A new code replaces the previous code for this round.</p>
        <button id="generate">Get my viewer code</button>
        <label hidden>My code · valid for 30 minutes<input class="q-input" readonly id="my-code"></label>
      </details>
      <h2>Preview of your summary</h2>
      ${report(snapshot, form)}
      <p>No messages, code, notes or individual answers are shared. A new link replaces your previous link for this round. It lasts seven days and stays fixed. Revoking blocks future views. Anyone who has viewed the summary can keep a copy.</p>
      ${ready ? `<p>Ask the intended viewer to open Share progress in their own account and generate a code.</p>
        <label>Viewer code<input class="q-input" id="viewer" autocomplete="off" maxlength="32"></label>
        <button id="verify">Check viewer</button>
        <div hidden id="confirm"><p id="who"></p><button class="primary" id="publish">Create private link</button></div>
        <label hidden>Copy and send this link privately to the viewer<input readonly class="q-input" id="link"></label>` :
        "<p>Complete a graded activity on this browser to enable sharing.</p>"}
      <p role="alert"></p>`;
    const status = until => {
      const active = until*1000 > Date.now();
      el("#sharing-status").textContent = active ? expires(until) : "Sharing is off.";
      el("#revoke").hidden = !active;
    };
    status(info.until);
    function bind(selector, action) {
      el(selector).onclick = async () => {
        el("[role=alert]").textContent = "";
        panel.querySelectorAll("button, #viewer").forEach(n => n.disabled = true);
        try { await action(); }
        catch (err) { el("[role=alert]").textContent = err.message; }
        finally { panel.querySelectorAll("button, #viewer").forEach(n => n.disabled = false); }
      };
    }
    function reveal(id, value) {
      const input = el(id);
      input.parentElement.hidden = false;
      input.value = value;
      input.select();
    }
    bind("#generate", async () => reveal("#my-code", (await post("/code",{})).code));
    bind("#revoke", async () => {
      status((await api(endpoint,{method:"DELETE"})).until);
      if (ready) {
        el("#link").value = "";
        el("#link").parentElement.hidden = true;
      }
    });
    if (!ready) return;
    let code;
    el("#viewer").oninput = () => { el("#confirm").hidden = true; code = null; };
    bind("#verify", async () => {
      const candidate = el("#viewer").value.trim();
      if (!/^[a-f0-9]{32}$/.test(candidate)) throw Error("Paste the 32 characters from the viewer’s code.");
      const {name} = await post("/check",{code:candidate});
      code = candidate;
      el("#who").textContent = "Share the preview above with "+name+"?";
      el("#confirm").hidden = false;
    });
    bind("#publish", async () => {
      const created = await post("",{code,snapshot});
      el("#confirm").hidden = true;
      status(created.until);
      reveal("#link", location.origin + location.pathname + base + "/diagnostic/view-" + created.token);
    });
  }
  return {render};
})();
