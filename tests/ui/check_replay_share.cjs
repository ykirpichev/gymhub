// Browser component check of sharing a sanitized team replay by consent (#291): real replay-player.js,
// envtasks.js and style.css, a mocked board API. Preview first, consent before the link, the exact previewed
// digest is sent, revoking works, the shared page plays the copy and says when it is gone.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

const dir = process.argv[2], shots = process.argv[3];
const ev = (kind, ref, refs, elapsed_s) => ({kind, actor: {ref}, refs, elapsed_s});
const events = [ev("card_added", "you", {card: "card-1"}, 0), ev("review_needed", "agent-1", {merge: "merge-1", card: "card-1"}, 30),
  ev("rejected", "board", {merge: "merge-1", card: "card-1"}, 60), ev("merged", "board", {merge: "merge-2", card: "card-1"}, 90)];
const copy = {schema: "gymhub.replay_share.v1", status: "available", task: {gym: "systems", slug: "pair", title: "Pair <b>task</b>"},
  events: events.map((e, i) => ({...e, index: i + 1, actor: {ref: e.actor.ref === "you" ? "sharer" : e.actor.ref}})),
  coverage: {history: "no_prefix_dropped", contiguous: true, not_shown: 2}, limitations: ["Only some events are kept."],
  notice: "A sanitized copy of one participant's view."};

(async () => {
  const browser = await chromium.launch();
  const checked = [];
  try {
    for (const width of [1000, 390]) {
      const page = await browser.newPage({viewport: {width, height: 900}, isMobile: width < 500, hasTouch: width < 500});
      const errors = [];
      page.on("pageerror", e => errors.push(e.message));
      await page.setContent('<!doctype html><html><body><main id="view"><div id="summary" data-session="ses_example"></div></main></body></html>');
      await page.addStyleTag({path: path.join(dir, "style.css")});
      await page.evaluate(({events, copy}) => {
        window.esc = (x) => String(x ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
        window.view = document.getElementById("view");
        window.setCrumbs = () => {};
        window.calls = [];
        const replay = {schema: "gymhub.team_replay.v1", kind: "team_board_event_projection", status: "available", events,
          coverage: {history: "no_prefix_dropped", contiguous: true, omitted: {}}};
        const share = {share_id: "rs_abc", url: "#/replay/rs_abc", events: 4};
        window.revoked = false;
        window.api = async (url, options = {}) => {
          const method = options.method || "GET";
          window.calls.push(`${method} ${url}${options.body ? " " + options.body : ""}`);
          if (url.endsWith("/team/summary")) return {summary: {members: [], cards: [], asks: [], notes: [], attention: {}, decisions: []}};
          if (url.endsWith("/team/replay")) return {replay};
          if (url.endsWith("/replay/share") && method === "GET") return {preview: copy, digest: "d1", shared: null, audience: "Signed-in people on this board who can open environment tasks"};
          if (url.endsWith("/replay/share") && method === "POST") return {shared: share};
          if (url === "/api/env/replay-shares/rs_abc" && method === "DELETE") { window.revoked = true; return {revoked: true}; }
          if (url === "/api/env/replay-shares/rs_abc") {
            if (window.revoked) throw Object.assign(new Error("gone"), {status: 410});
            return {replay: copy, yours: false};
          }
          throw Object.assign(new Error("unexpected " + url), {status: 404});
        };
      }, {events, copy});
      await page.addScriptTag({path: path.join(dir, "replay-player.js")});
      await page.addScriptTag({path: path.join(dir, "envtasks.js")});
      await page.evaluate(() => envSummaryLoad(document.querySelector("#summary")));
      await page.getByText("Coordination replay", {exact: true}).click();
      await page.getByRole("button", {name: "Load replay", exact: true}).click();
      await page.getByText("Share a sanitized copy", {exact: true}).click();
      assert.deepEqual((await page.evaluate(() => calls)).filter(c => c.includes("share")), [], "nothing is shared or previewed on load");
      await page.getByRole("button", {name: "Preview the shared copy"}).click();
      const preview = page.locator(".replay-share-preview");
      await preview.waitFor();
      assert.match(await preview.innerText(), /sharer/);
      // the preview has its own player: jump to the rejection without seeing the later merge
      await preview.getByRole("button", {name: "Next: Review decisions"}).click();
      const state = await preview.locator("[data-replay-state]").innerText();
      assert.match(state, /Merge request rejected/);
      assert.doesNotMatch(state, /merge-2/);
      const make = page.getByRole("button", {name: "Make a link"});
      assert.equal(await make.isDisabled(), true, "no link before consent");
      await page.getByLabel(/I agree to share this exact copy/).check();
      await make.click();
      const link = page.locator("[data-share-link]");
      await link.waitFor();
      assert.match(await link.inputValue(), /#\/replay\/rs_abc$/);
      if (shots) await page.screenshot({path: `${shots}/replay-share-${width}.png`, fullPage: true});
      const posts = (await page.evaluate(() => calls)).filter(c => c.startsWith("POST"));
      assert.deepEqual(posts, ['POST /api/env/sessions/ses_example/team/replay/share {"consent":true,"digest":"d1"}']);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true, "fits");

      // the shared page, as another member sees it
      await page.evaluate(() => renderSharedReplay("rs_abc"));
      await page.getByRole("heading", {name: "Shared replay: Pair <b>task</b>"}).waitFor();
      assert.equal(await page.locator("h2 b").count(), 0, "the title is escaped");
      await page.getByRole("button", {name: "Next: Review decisions"}).click();
      assert.match(await page.locator("[data-replay-state]").innerText(), /Merge request rejected · GymHub/);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true, "fits");

      // revoke from the attempt, then the link says it is gone
      await page.evaluate(() => { view.innerHTML = '<div id="summary" data-session="ses_example"></div>'; envSummaryLoad(document.querySelector("#summary")); });
      await page.getByText("Coordination replay", {exact: true}).click();
      await page.getByRole("button", {name: "Load replay", exact: true}).click();
      await page.getByText("Share a sanitized copy", {exact: true}).click();
      await page.evaluate(() => { const real = window.api; window.api = async (url, o = {}) => url.endsWith("/replay/share") && !o.method
        ? {preview: (await real("/api/env/replay-shares/rs_abc")).replay, digest: "d1", shared: {share_id: "rs_abc", url: "#/replay/rs_abc"}} : real(url, o); });
      await page.getByRole("button", {name: "Preview the shared copy"}).click();
      await page.getByRole("button", {name: "Stop sharing"}).click();
      await page.getByText(/No longer shared/).waitFor();
      await page.evaluate(() => renderSharedReplay("rs_abc"));
      await page.getByText("This replay is no longer shared.").waitFor();
      assert.deepEqual(errors, []);
      checked.push(width);
      await page.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify({checked}));
})().catch(e => { console.error(e); process.exit(1); });
