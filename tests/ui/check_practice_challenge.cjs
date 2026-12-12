// Actual task-page rendering with synthetic API replies; no compute or real accounts.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');

(async () => {
  const dir = process.argv[2];
  const browser = await chromium.launch();
  const checked = [];
  try {
    for (const width of [1000, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 1000 } });
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('http://gymhub.test/**', route => route.fulfill({ contentType: 'text/html', body: '<main id="view"></main>' }));
      await page.goto('http://gymhub.test/#/task/systems/pair');
      await page.addStyleTag({ path: path.join(dir, 'style.css') });
      await page.evaluate(() => {
        window.view = document.querySelector('#view');
        window.state = { me: { can_run: true, user: { uid: 'ann' } } };
        window.esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
        window.md = window.esc;
        window.setCrumbs = () => {};
        window.ago = () => 'just now';
        window.fail = e => { throw e; };
        window.calls = [];
        window.data = { task: { title: 'Example task', modes: ['practice'], statement: 'Practice safely.', env: {}, hints: [] },
          week: { competition_id: 'week/example', title: '<img src=x onerror="window.leaked=1">' }, sessions: [], remote: { available: false } };
        window.entrants = { entrants: [
          { entrant_id: 'solo_ann', solo: true, members: [{ kind: 'human', id: 'ann' }] },
          { entrant_id: 'team_ann', name: 'Our team', view: 'hybrid-team', members: [{ kind: 'human', id: 'ann' }] }
        ] };
        window.api = async (url, options) => {
          if (!options) return url === '/api/env/entrants' ? entrants : data;
          calls.push({ url, body: JSON.parse(options.body) });
          if (url === '/api/env/entrants/quick') return new Promise(resolve => { window.finishQuick = resolve; });
          if (window.rejectStart) throw new Error('Attempt limit reached');
          return new Promise(() => {}); // Keep the attempt request pending to inspect the selected route.
        };
        window.reset = () => { view.dataset.envSign = ''; calls.length = 0; return renderEnvTask('systems', 'pair'); };
      });
      await page.addScriptTag({ path: path.join(dir, 'hosted.js') });
      await page.addScriptTag({ path: path.join(dir, 'envtasks.js') });
      await page.evaluate(() => reset());
      const picker = page.getByLabel('Attempt type');
      assert.equal(await picker.inputValue(), 'challenge'); // Preserve the existing weekly default.
      assert.equal(await page.locator('#env-work img').count(), 0);
      await picker.focus();
      await page.keyboard.press('p');
      await page.keyboard.press('Enter');
      await page.keyboard.press('Tab');
      assert.equal(await picker.inputValue(), 'practice');
      assert.match(await page.getByRole('status').innerText(), /does not enter the weekly leaderboard/);
      await page.getByLabel('Play as').selectOption('team_ann');
      await page.locator('#env-start').focus();
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => calls.length === 1);
      assert.deepEqual(await page.evaluate(() => calls[0]), { url: '/api/env/sessions', body: { gym: 'systems', slug: 'pair', entrant_id: 'team_ann', where: 'local' } });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);

      await page.evaluate(() => reset());
      await page.locator('#env-start').click();
      assert.equal(await page.evaluate(() => calls[0].url), '/api/env/competitions/week%2Fexample/sessions');

      // Errors preserve the user's choice; no automatic fallback to the other mode.
      await page.evaluate(() => { rejectStart = true; return reset(); });
      await picker.selectOption('practice');
      await page.locator('#env-start').click();
      await page.getByText('Attempt limit reached', { exact: true }).waitFor();
      assert.equal(await picker.inputValue(), 'practice');
      assert.equal(await page.locator('#env-start').isEnabled(), true);
      await page.evaluate(() => { rejectStart = false; });

      // Quick-agent creation captures the choice before its network reply, for remote work too.
      await page.evaluate(() => {
        data.task.team = { parts: [{ id: 'one', title: 'One', kind: 'exact', paths: [] }] };
        data.remote.available = true;
        localStorage.setItem('gymhub.quickAgents', JSON.stringify(['claude']));
        return reset();
      });
      await picker.selectOption('practice');
      await page.getByRole('button', { name: 'Play with my agent', exact: true }).click();
      await page.waitForFunction(() => typeof finishQuick === 'function');
      await picker.selectOption('challenge');
      await page.evaluate(() => finishQuick({ entrant: { entrant_id: 'quick_team' } }));
      await page.waitForFunction(() => calls.length === 2);
      assert.deepEqual(await page.evaluate(() => calls[1]), { url: '/api/env/sessions', body: { gym: 'systems', slug: 'pair', entrant_id: 'quick_team', where: 'remote' } });

      // Only advertise practice when the task permits it, and drop the weekly route when it closes.
      await page.evaluate(() => { data.task.team = null; data.task.modes = ['competition']; return reset(); });
      assert.equal(await picker.count(), 0);
      await page.locator('#env-start').click();
      assert.equal(await page.evaluate(() => calls[0].url), '/api/env/competitions/week%2Fexample/sessions');
      await page.evaluate(() => { data.week = null; data.task.modes = ['practice']; return reset(); });
      assert.equal(await picker.count(), 0);
      await page.locator('#env-start').click();
      assert.equal(await page.evaluate(() => calls[0].url), '/api/env/sessions');
      const finish = await page.evaluate(() => envFinish({ session_id: 'practice', result: { status: 'passed', reward: 1, tier: 'trusted_worker' }, entrant: {} }, {}));
      assert.match(finish, /Practice result/);
      assert.doesNotMatch(finish, /start a new weekly challenge attempt/);
      const failed = await page.evaluate(() => envFinish({ result: { message: "Not graded" } }, {}, { competition_id: 'open-week' }));
      assert.match(failed, /Not scored/);
      assert.doesNotMatch(failed, /Practice completed/);
      assert.match(failed, /start a new weekly challenge attempt/);
      assert.equal(await page.evaluate(() => window.leaked), undefined);
      assert.deepEqual(errors, []);
      checked.push(width);
      await page.close();
    }
    process.stdout.write(JSON.stringify({ checked }) + '\n');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
