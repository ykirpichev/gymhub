const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

(async () => {
  const [dir, file] = process.argv.slice(2), fixture = JSON.parse(fs.readFileSync(file, 'utf8'));
  const browser = await chromium.launch();
  const checked = [];
  try {
    for (const width of [1000, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 1000 } });
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('http://gymhub.test/**', r => r.fulfill({ contentType: 'text/html', body: '<main id="view"></main>' }));
      await page.goto('http://gymhub.test/#/admin/arena');
      await page.addStyleTag({ path: path.join(dir, 'style.css') });
      await page.evaluate(data => {
        window.fixture = data;
        window.view = document.querySelector('#view');
        window.state = { me: { user: { is_admin: true }, arena_preview: true } };
        window.esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
        window.setCrumbs = () => {};
        window.calls = [];
        window.pending = null;
        window.api = async (url, options) => {
          const body = JSON.parse(options.body);
          calls.push({ url, method: options.method, body });
          if (url.endsWith('/editions-preview')) {
            if (body.after) return { ...fixture.page, editions: [], next: null };
            return structuredClone(fixture.page);
          }
          return new Promise((resolve, reject) => {
            window.pending = { resolve, reject };
            options.signal.addEventListener('abort', () => { window.pending = null; reject(options.signal.reason); }, { once: true });
          });
        };
        window.deliver = () => { const p = pending; pending = null; p.resolve({ preview: structuredClone(fixture.preview) }); };
        window.rejectPreview = status => { const p = pending; pending = null; p.reject(Object.assign(new Error('<img src=x onerror="window.leak=1">'), { status })); };
      }, fixture);
      await page.addScriptTag({ path: path.join(dir, 'arena.js') });
      await page.evaluate(() => { state.me.user.is_admin = false; return renderArenaPreview(); });
      assert.equal(await page.getByRole('button').count(), 0);
      assert.equal(await page.evaluate(() => calls.length), 0);
      await page.evaluate(() => { state.me.user.is_admin = true; state.me.arena_preview = false; return renderArenaPreview(); });
      assert.equal(await page.getByRole('button').count(), 0);
      await page.evaluate(() => { state.me.arena_preview = true; return renderArenaPreview(); });
      assert.equal(await page.evaluate(() => calls.length), 0); // No automatic query/poll.
      await page.getByRole('button', { name: 'Load editions', exact: true }).focus();
      await page.keyboard.press('Enter');
      await page.getByRole('status').getByText('Loaded 1 editions on this page.').waitFor();
      assert.deepEqual(await page.evaluate(() => calls[0]), { url: '/api/admin/arena/editions-preview', method: 'POST', body: { after: null } });
      const edition = page.getByLabel('Edition / frozen policy');
      await edition.focus();
      await page.keyboard.press('r');
      await page.keyboard.press('Enter');
      assert.equal(await edition.inputValue(), 'round');
      await page.getByText('These are policy limits, not measured charges.', { exact: false }).waitFor();
      const roster = page.getByLabel('Entrant IDs (one per line)');
      await roster.fill('ann\neve\nempty');
      await page.keyboard.press('Tab');
      assert.equal(await page.evaluate(() => document.activeElement.id), 'arena-submit');
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => pending !== null);
      const count = await page.evaluate(() => calls.length);
      await page.keyboard.press('Enter');
      assert.equal(await page.evaluate(() => calls.length), count); // Busy click does not duplicate reads.
      assert.deepEqual(await page.evaluate(() => calls.at(-1)), {
        url: '/api/admin/arena/editions/round/standings-preview', method: 'POST', body: { entrant_ids: ['ann', 'eve', 'empty'] }
      });
      await roster.fill('ann');
      await page.evaluate(() => deliver());
      assert.equal(await page.locator('#arena-results').innerText(), ''); // Changed selection rejects old response.
      await roster.fill('ann\neve\nempty');
      await page.locator('#arena-submit').click();
      await page.waitForFunction(() => pending !== null);
      await page.evaluate(() => deliver());
      await page.getByRole('heading', { name: 'Standings preview', exact: true }).waitFor();
      assert.equal(await page.evaluate(() => document.activeElement.id), 'arena-result-heading');
      const text = await page.locator('#arena-results').innerText();
      assert.match(text, /Rank: not ranked · Resolved rate: No rate/);
      assert.match(text, /1 started; 0 completed; 0 scored; 0 resolved; 0 failed; 1 unfinished/);
      assert.match(text, /Model cost unknown for 1 \/ 1 starts/);
      assert.match(text, /not a certified or complete cohort/);
      assert.match(text, /Charge amounts are not provided/);
      assert.match(text, /not establish human-only work, autonomy, or ability/);
      assert.match(text, /Accepted submissions 1 · Awaiting a first result 0 · Revised starts 0/);
      assert.match(text, /0 of 1 starts reference participation evidence/);
      assert.match(text, /Rechecked starts 0 · Verdict changed at least once 0/);
      assert.match(text, /cannot verify the contents or completeness of a trace/);
      const summary = page.locator('#arena-results summary').first();
      await summary.focus();
      await page.keyboard.press('Enter');
      await page.getByRole('region', { name: 'Per-task results for ann' }).waitFor();
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      assert.equal(await page.evaluate(() => localStorage.length), 0);

      await page.getByRole('columnheader', { name: 'Revised starts' }).waitFor();
      // A plausible number can still contradict its policy, task totals or ranking.
      const accepted = await page.evaluate(() => {
        const edition = fixture.page.editions[0];
        const roster = fixture.preview.rows.map(r => r.entrant_id);
        const valid = report => {
          try { arenaReport(report, edition, roster); return true; } catch { return false; }
        };
        const corruptions = [
          rows => { rows[0].rank = 2; },
          rows => { rows[0].rechecked_starts = rows[0].tasks[0].rechecked_starts = 1; },
          rows => { rows[0].corrected_starts = rows[0].tasks[0].corrected_starts = 1; },
          rows => { rows[0].changed_verdict_starts = rows[0].tasks[0].changed_verdict_starts = 1; },
          rows => { rows[0].revised_starts = rows[0].tasks[0].revised_starts = 1; },
          rows => { rows[0].coverage.started_tasks = 0; },
          rows => { rows[0].tasks[0].revised_starts = 1; },
          rows => { rows[0].participation_claims.declared_modes.pending++; },
          rows => { rows[0].awaiting_result = rows[0].tasks[0].awaiting_result = 1; },
          rows => { rows[1].rank = 1; },
          rows => { rows.reverse(); },
        ];
        const tie = structuredClone(fixture.preview);
        tie.rows[1] = { ...structuredClone(tie.rows[0]), entrant_id: tie.rows[1].entrant_id };
        const validTie = valid(tie);
        tie.rows[1].rank = 2;
        const splitTie = valid(tie);
        tie.rows[1].rank = 1;
        [tie.rows[0], tie.rows[1]] = [tie.rows[1], tie.rows[0]];
        return [valid(fixture.preview), validTie, splitTie, valid(tie),
          valid({ ...fixture.preview, trace_basis: 'verified' }), ...corruptions.map(change => {
          const report = structuredClone(fixture.preview);
          change(report.rows);
          return valid(report);
        })];
      });
      assert.deepEqual(accepted.slice(0, 4), [true, true, false, false]);
      assert.ok(accepted.slice(4).every(value => value === false));

      // Invalid roster is refused in the UI; old results are cleared before any new request.
      await roster.fill('ann\nann');
      await page.locator('#arena-submit').click();
      assert.match(await page.getByRole('status').innerText(), /unique entrant IDs/);
      assert.equal(await page.locator('#arena-results').innerText(), '');
      assert.equal(await page.evaluate(() => pending), null);
      await roster.fill('ann\neve\nempty');
      await page.locator('#arena-submit').click();
      await page.waitForFunction(() => pending !== null);
      await page.evaluate(() => rejectPreview(409));
      await page.getByRole('status').getByText('The stored data cannot produce this complete preview. No partial results are shown.').waitFor();
      assert.equal(await roster.inputValue(), 'ann\neve\nempty');
      assert.equal(await page.locator('img').count(), 0);

      // A structurally invalid result produces no partial display.
      await page.locator('#arena-submit').click();
      await page.waitForFunction(() => pending !== null);
      await page.evaluate(() => {
        const bad = structuredClone(fixture.preview); bad.rows[0].started = 'injected';
        pending.resolve({ preview: bad }); pending = null;
      });
      await page.getByRole('status').getByText('The preview could not be loaded. Check the selection and try again.').waitFor();
      assert.equal(await page.locator('#arena-results').innerText(), '');

      // A hung request releases the busy state after a bounded timeout.
      await page.clock.install();
      await page.locator('#arena-submit').click();
      await page.waitForFunction(() => pending !== null);
      await page.clock.fastForward(31000);
      await page.getByRole('status').getByText('The preview request timed out. Try again.').waitFor();
      assert.equal(await page.locator('#arena-submit').getAttribute('aria-disabled'), 'false');
      await page.clock.resume();

      // An authorization failure clears private fields even if the roster changed while waiting.
      await page.locator('#arena-submit').click();
      await page.waitForFunction(() => pending !== null);
      await roster.fill('changed');
      await page.evaluate(() => rejectPreview(403));
      await page.getByRole('status').getByText('Admin access is no longer available. Sign in again to continue.').waitFor();
      assert.equal(await roster.inputValue(), '');
      assert.equal(await edition.locator('option').count(), 0);
      assert.equal(await page.locator('#arena-policy').innerText(), '');
      assert.equal(await page.locator('#arena-submit').isDisabled(), true);

      await page.evaluate(() => renderArenaPreview());
      assert.equal(await page.getByRole('button').count(), 0); // Denial persists across navigation.
      await page.evaluate(() => { state.me.arena_preview = true; return renderArenaPreview(); });
      await page.getByRole('button', { name: 'Load editions', exact: true }).click();
      await edition.selectOption('round');
      await page.getByRole('button', { name: 'Next page', exact: true }).click();
      await page.getByRole('status').getByText('No readable editions on this page.').waitFor();
      assert.deepEqual(await page.evaluate(() => calls.at(-1).body.after), fixture.page.next);
      assert.equal(await page.locator('#arena-submit').isDisabled(), true);
      assert.equal(await page.locator('#arena-policy').innerText(), '');
      await page.evaluate(() => { fixture.page.unreadable = 2; });
      await page.getByRole('button', { name: 'Load editions', exact: true }).click();
      await page.getByRole('status').getByText('2 unreadable edition records were omitted', { exact: false }).waitFor();
      await edition.selectOption('round');
      await roster.fill('ann\neve\nempty');
      await page.locator('#arena-submit').click();
      await page.waitForFunction(() => pending !== null);
      await page.evaluate(() => { view.innerHTML = '<h2>Different page</h2>'; deliver(); });
      assert.equal(await page.getByRole('heading').innerText(), 'Different page');
      assert.equal(await page.evaluate(() => window.leak), undefined);
      assert.deepEqual(errors, []);
      checked.push(width);
      await page.close();
    }
    process.stdout.write(JSON.stringify({ checked }) + '\n');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
