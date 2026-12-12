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
      await page.addStyleTag({ path: path.join(dir, 'practice.css') });
      await page.addStyleTag({ path: path.join(dir, 'competition.css') });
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
      assert(await page.getByLabel('Play as').isVisible());
      await page.getByLabel('Play as').focus();
      await page.getByLabel('Play as').selectOption('team_ann');
      assert.equal(await page.locator('#env-start').isEnabled(), true);
      await picker.selectOption('practice');
      await page.getByRole('button', { name: 'Play with my agent', exact: true }).click();
      await page.waitForFunction(() => typeof finishQuick === 'function');
      await page.locator('form[data-quick] input[value="agents"]').check();
      assert(await page.locator('form[data-quick] button.primary').isDisabled());
      await page.locator('form[data-quick] input[value="me"]').check();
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
      const showTasks = async () => {
        if (await panel.evaluate(el => !el.open)) await panel.locator(":scope > summary").click();
      };
      await showTasks();
      const text = await panel.innerText();
      assert.match(text, /Submitted on 1 of 2 tasks/);
      assert.match(text, /27 sessions · 24 submitted/);
      assert.match(text, /Entries with agents have a limit of 3/);
      assert.doesNotMatch(text, /attempts used|best recent grade/i);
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
      await showTasks();
      assert.equal(await panel.locator('form[data-quick]').count(), 0);
      assert.doesNotMatch(await panel.innerText(), /Submitted on|attempts used/);
      await page.evaluate(() => {
        data.open = false;
        data.remote.available = true;
        data.sessions[0].result.status = 'failed';
        return renderEnvChallenge();
      });
      await showTasks();
      assert.match(await panel.innerText(), /best recent grade 0\.00/i);
      assert.equal(await panel.locator('form[data-quick]').count(), 0);
      assert.equal(await page.evaluate(() => window.leaked), undefined);
      // Clicking an agent suggestion is a local draft, scoped to that chat.
      await page.evaluate(() => {
        calls.length = 0;
        view.innerHTML = '<div id="room"></div>';
        const board = window.roomBoard = {kinds: {ann: 'human', bot: 'agent'}, cards: [
          {id: 'money', kind: 'judgment', state: 'open', title: 'Policy'},
          {id: 'blocked', kind: 'exact', state: 'open', title: 'Blocked', depends_on: ['money']},
          {id: 'log', kind: 'exact', state: 'open', title: 'Fix log <parser>'},
        ]};
        const team = {roles: {ann: ['lead'], bot: ['worker']}, directed: true};
        window.drawRoom = () => envRoom(document.querySelector('#room'), board, team,
          {uid: 'ann', member: 'ann'}, {session_id: 'room'}, () => {});
        drawRoom();
      });
      const draft = page.locator('#env-room-text');
      const agent = page.locator('#env-room-tabs [data-room="bot"]');
      assert.equal(await page.locator('#agent-drafts button').count(), 0);
      await agent.click();
      await page.getByText('Delegate a card', {exact: true}).click();
      assert.match(await draft.inputValue(), /Take card log \(Fix log <parser>\)/);
      await draft.fill('Check this first');
      await page.evaluate(() => drawRoom());
      assert.equal(await draft.inputValue(), 'Check this first');
      await page.locator('#env-room-tabs [data-room="team"]').click();
      assert.equal(await draft.inputValue(), '');
      await agent.click();
      assert.equal(await draft.inputValue(), 'Check this first');
      assert.deepEqual(await page.evaluate(() => calls), []);
      await draft.press('Enter');
      assert.deepEqual(await page.evaluate(() => calls), [{url: '/api/env/sessions/room/team/messages',
        body: {to: 'bot', text: 'Check this first'}}]);
      const splitter = page.getByRole('separator', { name: 'Resize team graph' });
      const graph = page.locator('.env-room-left');
      if (width > 640) {
        const initial = (await graph.boundingBox()).width;
        assert((await page.locator('.env-room-right').boundingBox()).width > initial * 1.8);
        const handle = await splitter.boundingBox();
        const x = handle.x + handle.width / 2, y = handle.y + 30;
        await page.mouse.move(x, y);
        await page.mouse.down();
        await page.mouse.move(x + 90, y, { steps: 6 });
        await page.mouse.up();
        assert((await graph.boundingBox()).width > initial + 70);
        await page.evaluate(() => { document.querySelector('#room').replaceChildren(); drawRoom(); });
        assert((await graph.boundingBox()).width > initial + 70);
        await splitter.press('Enter');
        assert.equal((await graph.boundingBox()).width, initial);
        await splitter.press('ArrowRight');
        assert((await graph.boundingBox()).width > initial);
      } else {
        assert(await splitter.isHidden());
        assert(await page.locator('#env-room-graph').isHidden());
        await page.locator('.env-room-toggle').click();
        assert(await page.locator('#env-room-graph').isVisible());
      }
      await page.locator('.env-room-node', {hasText: 'person (you)'}).click();
      assert.equal(await draft.getAttribute('data-recipient'), 'team');

      // Exercise the sandbox and diagram controls without a CDN or real agent.
      await page.route('https://fixtures.test/mermaid.js', route => route.fulfill({
        contentType: 'application/javascript',
        body: 'window.mermaid = {initialize(){}, async render(id, text){ if (!text.startsWith("flowchart")) throw Error(); return {svg:"<svg><text>Rendered</text></svg>"}; }}'
      }));
      await page.evaluate(() => {
        window.MERMAID_URL = 'https://fixtures.test/mermaid.js';
        window.darkTheme = () => false;
        window.api = async (url, options) => {
          calls.push({ url, method: options.method, body: JSON.parse(options.body) });
          if (window.rejectEdit) throw new Error('Message changed');
          return {};
        };
      });
      await page.locator('[data-insert=diagram]').click();
      assert.match(await draft.inputValue(), /```mermaid\nflowchart/);
      await page.locator('[data-preview]').click();
      const frame = page.locator('.room-preview iframe');
      assert.equal(await frame.getAttribute('sandbox'), 'allow-scripts');
      await frame.contentFrame().getByText('Rendered').waitFor({state:'attached'});
      await page.locator('[data-source]').click();
      assert.match(await page.locator('.room-preview pre').innerText(), /Input --> Process/);
      await page.locator('[data-source]').click();
      await page.locator('[data-expand]').click();
      await page.getByLabel('Zoom in').click();
      assert.equal(await page.locator('dialog output').innerText(), '125%');
      await page.keyboard.press('Escape');
      await page.locator('[data-preview]').click();
      await draft.fill('Keep my draft');
      await draft.press('Shift+Enter');
      assert.equal(await draft.inputValue(), 'Keep my draft\n');
      await page.evaluate(() => {
        roomBoard.chat = [
          {by:'ann',to:'team',id:'m_1',n:1,text:'Fix this'},
          {by:'bot',to:'team',by_kind:'agent',id:'m_2',n:2,
            text:'<img src=x onerror="window.leaked=1">\n```diff\n-old\n+new\n```'}
        ];
        drawRoom();
      });
      assert.equal(await page.locator('.env-room-chat img').count(), 0);
      assert.equal(await page.locator('.room-block .added').innerText(), '+new');
      assert.equal(await page.locator('[data-edit]').count(), 1);
      await page.locator('[data-edit]').click();
      assert.equal(await draft.inputValue(), 'Fix this');
      await draft.fill('Revised');
      await page.evaluate(() => drawRoom());
      await agent.click();
      await page.locator('#env-room-tabs [data-room=team]').click();
      assert.equal(await draft.inputValue(), 'Revised');
      await page.locator('[data-cancel]').click();
      assert.equal(await draft.inputValue(), 'Keep my draft\n');
      await page.locator('[data-edit]').click();
      await draft.fill('Revised');
      await page.evaluate(() => { window.rejectEdit = true; });
      await draft.press('Enter');
      assert.equal(await page.locator('#env-room-out').innerText(), 'Message changed');
      assert.equal(await draft.inputValue(), 'Revised');
      await page.evaluate(() => { window.rejectEdit = false; });
      await page.getByRole('button', {name: 'Save edit'}).click();
      assert.deepEqual(await page.evaluate(() => calls.at(-1)), {url:'/api/env/sessions/room/team/messages/m_1',
        method:'PATCH', body:{n:1,text:'Revised'}});
      assert.equal(await draft.inputValue(), 'Keep my draft\n');
      await page.locator('[data-reuse]').click();
      assert.match(await draft.inputValue(), /Keep my draft[\s\S]*\+new/);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      assert.deepEqual(errors, []);
      checked.push(width);
      await page.close();
    }
    process.stdout.write(JSON.stringify({ checked }) + '\n');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
