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
        window.data = { task: { id: 'v1', title: 'Example task', modes: ['practice'], statement: 'Practice safely.', env: {}, hints: [] },
          attempt_policy: { id: 'policy1', attempt_limit: 5, agent_attempt_limit: 2,
            budget: { usd: 2.5, agent_minutes: 30, merge_checks: 4 } },
          practice_budget: { usd: 10, agent_minutes: 120, merge_checks: 20 },
          week: { competition_id: 'week/example', title: '<img src=x onerror="window.leaked=1">' }, sessions: [], remote: { available: false } };
        window.entrants = { entrants: [
          { entrant_id: 'solo_ann', solo: true, members: [{ kind: 'human', id: 'ann' }] },
          { entrant_id: 'team_ann', name: 'Our <img src=x onerror="window.leaked=1">', view: 'hybrid-team',
            members: [{ kind: 'human', id: 'ann' }, { kind: 'agent', id: 'bot' }, { kind: 'agent', id: 'bot2' }] }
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
      const policy = page.locator('#env-attempt-policy');
      assert.match(await policy.innerText(), /entry is 5/);
      assert.match(await policy.innerText(), /\$2\.5 · 30 agent-minutes · 4 merge checks/);
      await page.getByLabel('Play as').selectOption('team_ann');
      assert.match(await policy.innerText(), /entry is 2/);
      assert.match(await policy.innerText(), /With 2 agents.*15 min 0 sec/);
      assert.equal(await policy.locator('img').count(), 0);
      await picker.focus();
      await page.keyboard.press('p');
      await page.keyboard.press('Enter');
      await page.keyboard.press('Tab');
      assert.equal(await picker.inputValue(), 'practice');
      assert.match(await page.getByRole('status').innerText(), /does not enter the weekly leaderboard/);
      await page.getByLabel('Play as').selectOption('team_ann');
      assert.match(await policy.innerText(), /\$10 · 120 agent-minutes/);
      assert.doesNotMatch(await policy.innerText(), /Submission limit/);
      assert.match(await policy.innerText(), /With 2 agents.*60 min 0 sec/);
      await page.locator('#env-start').focus();
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => calls.length === 1);
      assert.deepEqual(await page.evaluate(() => calls[0]), { url: '/api/env/sessions', body: { gym: 'systems', slug: 'pair', entrant_id: 'team_ann', practice_version: 'v1', where: 'local' } });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);

      await page.evaluate(() => reset());
      await page.locator('#env-start').click();
      assert.equal(await page.evaluate(() => calls[0].url), '/api/env/competitions/week%2Fexample/sessions');

      assert.equal(await page.evaluate(() => calls[0].body.policy_id), 'policy1');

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
      assert.equal(await page.locator('#env-start').isEnabled(), true);
      await picker.selectOption('challenge');
      assert.equal(await page.locator('#env-start').isEnabled(), false);
      await page.locator('summary').filter({ hasText: 'Or start alone' }).focus();
      await page.keyboard.press('Enter');
      await page.getByLabel('Play as').selectOption('team_ann');
      assert.equal(await page.locator('#env-start').isEnabled(), true);
      await picker.selectOption('practice');
      await page.getByRole('button', { name: 'Play with my agent', exact: true }).click();
      await page.waitForFunction(() => typeof finishQuick === 'function');
      await picker.selectOption('challenge');
      await page.evaluate(() => finishQuick({ entrant: { entrant_id: 'quick_team' } }));
      await page.waitForFunction(() => calls.length === 2);
      assert.deepEqual(await page.evaluate(() => calls[1]), { url: '/api/env/sessions', body: { gym: 'systems', slug: 'pair', entrant_id: 'quick_team', practice_version: 'v1', where: 'remote' } });

      // Only advertise practice when the task permits it, and drop the weekly route when it closes.
      await page.evaluate(() => { data.task.team = null; data.weekly_task = { id: 'v0', team: false }; data.task.modes = ['competition']; return reset(); });
      assert.equal(await picker.count(), 0);
      assert.match(await policy.innerText(), /different pinned version/);
      await page.locator('#env-start').click();
      assert.equal(await page.evaluate(() => calls[0].url), '/api/env/competitions/week%2Fexample/sessions');
      await page.evaluate(() => { data.week = null; return reset(); });
      assert.equal(await page.locator('#env-start').count(), 0);
      assert.match(await page.locator('#env-work').innerText(), /Practice is unavailable/);
      await page.evaluate(() => { data.task.modes = ['practice']; return reset(); });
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
      // Weekly coverage is independent of the recent session preview. Two gyms share a slug.
      await page.evaluate(() => {
        calls.length = 0;
        entrants.entrants.push(...[true, false].map(is_owner => ({
          entrant_id: is_owner ? 'swarm' : 'other', name: 'Agents', is_owner, view: 'agent-team',
          members: [{ kind: 'agent', id: 'bot' }]
        })));
        data.open = true;
        data.now = 1;
        data.competition = { competition_id: 'week/test', title: 'Weekly', starts_at: 0, ends_at: 100,
          attempt_limit: 5, tasks: ['systems', 'other'].map(gym => ({ gym, slug: 'pair', title: gym, task_version_id: gym })) };
        data.standings = { view: 'all', rows: [] };
        data.coverage = { systems: { sessions: 27, submitted: 24 }, other: { sessions: 1, submitted: 0 } };
        data.agent_attempt_limit = 3;
        data.sessions = [{ slug: 'pair', task_version_id: 'systems', state: 'completed',
          result: { status: 'infra_error', tier: 'trusted_worker', reward: 0 } }];
        return renderEnvChallenge();
      });
      const panel = page.locator('.panel').first();
      const text = await panel.innerText();
      assert.match(text, /Submitted on 1 of 2 tasks/);
      assert.match(text, /27 sessions · 24 submitted/);
      assert.match(text, /Entries with agents have a limit of 3/);
      assert.doesNotMatch(text, /attempts used|best recent grade/);
      assert.match(await page.evaluate(() => envTrust('observed')), />hosted</);
      const second = panel.locator('li').nth(1);
      assert.equal(await second.locator('option[value="other"]').count(), 0);
      await second.getByLabel('Play as').selectOption('swarm');
      await second.getByRole('button', { name: 'Start in the browser' }).click();
      assert.deepEqual(await page.evaluate(() => calls[0]), { url: '/api/env/competitions/week%2Ftest/sessions',
        body: { gym: 'other', slug: 'pair', entrant_id: 'swarm', policy_id: 'policy1', where: 'remote' } });
      const first = panel.locator('li').first();
      await first.locator('summary').focus();
      await page.keyboard.press('Enter');
      await first.locator('input[value="opencode"]').check();
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await first.getByRole('button', { name: 'Play with my agent', exact: true }).focus();
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => calls.length === 2);
      assert.equal(await page.evaluate(() => calls[1].body.agents[0].kind), 'opencode');
      await page.evaluate(() => finishQuick({ entrant: { entrant_id: 'quick_week' } }));
      await page.waitForFunction(() => calls.length === 3);
      assert.deepEqual(await page.evaluate(() => calls[2]), { url: '/api/env/competitions/week%2Ftest/sessions',
        body: { gym: 'systems', slug: 'pair', entrant_id: 'quick_week', policy_id: 'policy1', where: 'remote' } });
      await page.evaluate(() => { data.remote.available = false; delete data.coverage; return renderEnvChallenge(); });
      assert.equal(await panel.locator('form[data-quick]').count(), 0);
      assert.doesNotMatch(await panel.innerText(), /Submitted on|attempts used/);
      await page.evaluate(() => {
        data.open = false;
        data.remote.available = true;
        data.sessions[0].result.status = 'failed';
        return renderEnvChallenge();
      });
      assert.match(await panel.innerText(), /best recent grade 0.00/);
      assert.equal(await panel.locator('form[data-quick]').count(), 0);
      assert.equal(await page.evaluate(() => window.leaked), undefined);
      assert.deepEqual(errors, []);
      checked.push(width);
      await page.close();
    }
    process.stdout.write(JSON.stringify({ checked }) + '\n');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
