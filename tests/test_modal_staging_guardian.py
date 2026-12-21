"""Guarded staging runs with real processes and a file-backed fake provider; no Modal calls.

Every subprocess wait has its own deadline, and each test kills whatever processes it started.
"""
import asyncio
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

import pytest

from tests import modal_guardian_fake as fake

g = fake.load_guardian()
DEADLINE = 30


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def wait_until(predicate, timeout=DEADLINE, what='condition'):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(0.02)
    pytest.fail(f'timed out waiting for {what}')


class Run:
    def __init__(self, tmp_path, mode, env=None, **settings):
        self.root = tmp_path / 'fake'
        self.root.mkdir()
        self.dir = tmp_path / 'run'
        self.config = self.root / 'config.json'
        self.config.write_text(json.dumps({
            'root': str(self.root), 'run': str(self.dir), 'mode': mode, 'seconds': 15,
            'max_log': 1024 * 1024, 'rpc': 2, 'cleanup': 5, 'interval': 0.02, 'reap': 3,
            'margin': 2, 'grace': 3, **settings}))
        self.provider = fake.FileProvider(self.root)
        self.env = {**os.environ, **(env or {})}
        self.controller = None

    def flag(self, name, on=True):
        path = self.root / name
        path.touch() if on else path.unlink()

    def start(self):
        self.controller = subprocess.Popen([sys.executable, str(fake.HARNESS), 'controller', str(self.config)],
                                           env=self.env, stdin=subprocess.DEVNULL,
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return self

    def pids(self, role):
        path = self.root / 'pids'
        lines = path.read_text().splitlines() if path.exists() else []
        return [int(line.split()[1]) for line in lines if line.split()[0] == role]

    def pid(self, role):
        wait_until(lambda: self.pids(role), what=role)
        return self.pids(role)[0]

    def calls(self, op=None):
        state = self.provider.state()
        return [call for call in state['calls'] if op is None or call[1] == op]

    def report(self):
        self.controller.wait(timeout=DEADLINE)
        return json.loads((self.root / 'controller-report.json').read_text())

    def result(self):
        wait_until(lambda: g.read_result(self.dir) is not None, what='guardian result')
        return g.read_result(self.dir)

    def recover(self):
        return asyncio.run(g.recover(self.provider, self.dir))

    def kill_all(self):
        if self.controller and self.controller.poll() is None:
            self.controller.kill()
            self.controller.wait(timeout=5)
        for role in ('guardian', 'launcher', 'child', 'grandchild', 'escape'):
            for pid in self.pids(role):
                try:
                    os.kill(pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass


@pytest.fixture
def runs(tmp_path, monkeypatch):
    monkeypatch.setattr(g, 'CLEANUP_INTERVAL', 0.02)
    made = []
    def make(mode='hang', **kw):
        made.append(Run(tmp_path, mode, **kw))
        return made[-1]
    yield make
    for run in made:
        run.kill_all()


def private_text(report):
    text = json.dumps(report)
    return 'ap-' in text or 'gymhub-staging-' in text or 'PRIVATE' in text or 'x' * 100 in text


def assert_creator_gone(run, roles=('launcher', 'child')):
    for role in roles:
        for pid in run.pids(role):
            wait_until(lambda: not alive(pid), timeout=10, what=f'{role} exit')


def creator_stopped_before_cleanup(run):
    stops = run.calls('stop')
    ticks = run.calls('tick') + run.calls('gtick')
    return stops and ticks and max(t for t, *_ in ticks) < min(t for t, *_ in stops)


def test_guarded_run_passes_with_fixed_child_environment(runs):
    run = runs('ok', env={'GYMHUB_BLOBS': 'gs://unrelated-production', 'GYMHUB_EXECUTOR': 'pool',
                          'GYMHUB_DISPATCH_ONLY': '1', 'GYMHUB_MODAL_APP_ID': 'ap-FOREIGN',
                          'GYMHUB_STAGING_PROFILE': 'team-v1'}).start()
    report = run.report()
    assert report == g.read_result(run.dir)
    assert report['process_and_cleanup_passed'] and report['termination'] == 'none'
    assert report['local_termination'] == 'confirmed' and report['journal'] == 'ok'
    assert report['cleanup'] == {'state': 'observed_empty', 'samples': 2, 'live': 0}
    assert report['actual_provider_usd'] is None and not private_text(report)
    app = (run.dir / 'app-id.private').read_text().strip()
    seen = json.loads((run.root / 'child-env.json').read_text())
    assert seen['env'] == {
        'GYMHUB_BLOBS': f'file:{run.dir / "blobs"}', 'GYMHUB_EXECUTOR': 'local', 'GYMHUB_DISPATCH_ONLY': '0',
        'GYMHUB_MODAL_APP_ID': app, 'GYMHUB_STAGING_PROFILE': 'agent-v1', 'GYMHUB_IDE': '0',
        'GYMHUB_GPU_FALLBACK_IMAGE': '', 'GYMHUB_TASK_HOST': 'modal'}
    # The script inherits only the run lock: no lifeline, status or controller descriptors.
    assert seen['extra_fds'] == 1 and seen['same_group_as_launcher']
    assert [call[2] for call in run.calls('stop')] == [app] and creator_stopped_before_cleanup(run)
    assert run.dir.stat().st_mode & 0o777 == 0o700
    for name in ('journal.private', 'app-id.private', 'app-name.private', 'runner.raw.log', 'result.json'):
        assert (run.dir / name).stat().st_mode & 0o777 == 0o600
    assert (run.dir / 'runner.raw.log').read_text() == 'ok\n'
    # Repeated cleanup is idempotent and scoped to the same app.
    for count in (2, 3):
        out = run.recover()
        assert out == {'schema': 2, 'recovery': 'cleaned',
                       'cleanup': {'state': 'observed_empty', 'samples': 2, 'live': 0}}
        assert [call[2] for call in run.calls('stop')] == [app] * count


@pytest.mark.parametrize('target,sig,label', [
    ('controller', signal.SIGKILL, 'controller_lost'),
    ('controller', signal.SIGTERM, 'controller_lost'),
    ('guardian', signal.SIGTERM, 'guardian_signal'),
])
def test_controller_or_guardian_signal_stops_creator_then_cleans(runs, target, sig, label):
    run = runs('grandchild').start()
    wait_until(lambda: run.calls('gtick'), what='grandchild heartbeat')
    os.kill(run.pid(target), sig)
    report = run.result()
    assert report['termination'] == label and report['runner']['code'] == 'runner_aborted'
    assert report['local_termination'] == 'confirmed'
    assert report['cleanup']['state'] == 'observed_empty' and not report['process_and_cleanup_passed']
    assert_creator_gone(run, ('launcher', 'child', 'grandchild'))
    assert len(run.calls('stop')) == 1 and creator_stopped_before_cleanup(run)
    assert not private_text(report)
    if target == 'guardian':
        assert run.report() == report


def test_guardian_sigkill_stops_creator_and_recover_finishes_cleanup(runs):
    run = runs('hang').start()
    wait_until(lambda: run.calls('tick'), what='child heartbeat')
    os.kill(run.pid('guardian'), signal.SIGKILL)
    assert_creator_gone(run)
    report = run.report()
    assert report['termination'] == 'guardian_signal' and report['cleanup']['state'] == 'not_verified'
    assert not report['process_and_cleanup_passed'] and not run.calls('stop')
    assert g.read_result(run.dir) is None
    out = run.recover()
    assert out['recovery'] == 'cleaned' and out['cleanup']['state'] == 'observed_empty'
    assert len(run.calls('stop')) == 1 and creator_stopped_before_cleanup(run)
    assert run.recover()['recovery'] == 'cleaned' and len(run.calls('stop')) == 2


def test_cancelled_in_process_controller_leaves_cleanup_to_guardian(runs, monkeypatch):
    run = runs('hang')
    monkeypatch.setattr(g, 'GUARDIAN_COMMAND', [sys.executable, str(fake.HARNESS), 'guardian', str(run.config)])
    async def exercise():
        task = asyncio.create_task(g.supervise_guarded('agent', run.dir))
        await asyncio.to_thread(wait_until, lambda: run.calls('tick'), DEADLINE, 'child heartbeat')
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(exercise())
    report = run.result()
    assert report['termination'] == 'controller_lost' and report['cleanup']['state'] == 'observed_empty'
    assert_creator_gone(run)
    assert creator_stopped_before_cleanup(run)


def test_recover_refuses_without_provider_calls_while_run_alive(runs):
    run = runs('hang').start()
    wait_until(lambda: run.calls('tick'), what='child heartbeat')
    before = [call for call in run.calls() if call[1] != 'tick']
    assert run.recover() == {'schema': 2, 'recovery': 'refused_run_active', 'cleanup': g.NOT_VERIFIED}
    assert [call for call in run.calls() if call[1] != 'tick'] == before
    os.kill(run.pid('controller'), signal.SIGKILL)
    assert run.result()['cleanup']['state'] == 'observed_empty'


def test_blocked_create_then_controller_death_reconciles_without_child(runs):
    run = runs('hang')
    run.flag('create-block')
    run.start()
    wait_until(lambda: run.calls('create'), what='create call')
    os.kill(run.pid('controller'), signal.SIGKILL)
    report = run.result()
    assert report['termination'] == 'controller_lost' and report['runner']['code'] == 'setup_failed'
    assert report['local_termination'] == 'not_started' and report['cleanup']['state'] == 'observed_empty'
    assert len(run.calls('stop')) == 1 and not run.pids('child')
    assert g.Journal.load(run.dir).state == 'reconciled'


def test_create_timeout_reconciles_by_name_without_child(runs):
    run = runs('hang', rpc=0.3)
    run.flag('create-block')
    report = run.start().report()
    assert report['termination'] == 'none' and report['runner']['code'] == 'setup_failed'
    assert report['cleanup']['state'] == 'observed_empty' and not run.pids('child')
    assert len(run.calls('stop')) == 1


def test_unconfirmed_create_is_never_stopped_until_name_reconciles(runs):
    run = runs('hang')
    run.flag('create-lost')
    run.flag('find-fails-after-create')
    report = run.start().report()
    assert report['cleanup'] == g.NOT_VERIFIED and not run.calls('stop') and not run.pids('child')
    assert not private_text(report)
    assert run.recover()['recovery'] == 'unresolved' and not run.calls('stop')
    run.flag('find-fails-after-create', on=False)
    out = run.recover()
    assert out['recovery'] == 'cleaned' and out['cleanup']['state'] == 'observed_empty'
    assert len(run.calls('stop')) == 1


def test_name_collision_never_creates_or_stops(runs):
    run = runs('hang')
    run.flag('find-foreign')
    report = run.start().report()
    assert report['runner']['code'] == 'setup_failed' and report['cleanup'] == g.NOT_VERIFIED
    assert not run.calls('create') and not run.calls('stop')
    calls = len(run.calls())
    assert run.recover()['recovery'] == 'no_owned_app' and len(run.calls()) == calls


def test_mismatched_identity_is_never_stopped(runs):
    run = runs('hang')
    run.flag('create-wrong')
    report = run.start().report()
    assert not report['process_and_cleanup_passed'] and not run.calls('stop') and not run.pids('child')
    calls = len(run.calls())
    assert run.recover()['recovery'] == 'refused_identity_mismatch' and len(run.calls()) == calls


@pytest.mark.parametrize('mode', ['timeout', 'flood'])
def test_child_timeout_and_output_flood_are_bounded(runs, mode):
    run = runs('hang' if mode == 'timeout' else 'flood', seconds=0.5 if mode == 'timeout' else 15,
               max_log=1024).start()
    report = run.report()
    assert report['runner'] == {'code': 'runner_timeout' if mode == 'timeout' else 'runner_failed',
                                'exit_code': None}
    assert report['local_termination'] == 'confirmed' and report['cleanup']['state'] == 'observed_empty'
    assert not report['process_and_cleanup_passed'] and not private_text(report)
    assert (run.dir / 'runner.raw.log').stat().st_size <= 1024
    assert_creator_gone(run)


def test_escaped_descendant_holding_output_fails_local_termination(runs):
    run = runs('escape', seconds=0.5, reap=1).start()
    report = run.report()
    assert report['local_termination'] == 'not_confirmed' and not report['process_and_cleanup_passed']
    assert alive(run.pid('escape'))  # out of scope for the group kill; reported, not claimed handled
    assert_creator_gone(run)


@pytest.mark.parametrize('inherit_alarm', [False, True])
def test_stalled_sdk_call_is_ended_by_kernel_budget_then_recovered(runs, inherit_alarm):
    # A caller may ignore or block SIGALRM; neither may disable the guardian's own timer.
    run = runs('ok', budget=3, grace=60, inherit_alarm=inherit_alarm)
    run.flag('inventory-stall')
    report = run.start().report()
    assert report['termination'] == 'guardian_deadline' and report['cleanup'] == g.NOT_VERIFIED
    assert not report['process_and_cleanup_passed']
    assert g.Journal.load(run.dir).state == 'reaped'
    assert_creator_gone(run)
    run.flag('inventory-stall', on=False)
    out = run.recover()
    assert out['recovery'] == 'cleaned' and out['cleanup']['state'] == 'observed_empty'


def test_guardian_entry_refuses_without_lifeline_or_fresh_directory(runs, tmp_path):
    run = runs('hang')
    fresh = tmp_path / 'fresh'
    fresh.mkdir(mode=0o700)
    used = tmp_path / 'used'
    used.mkdir(mode=0o700)
    (used / 'leftover').touch()
    command = [sys.executable, str(fake.HARNESS), 'guardian', str(run.config), 'agent']
    no_lifeline = subprocess.run([*command, str(fresh)], stdin=subprocess.DEVNULL, timeout=DEADLINE)
    assert no_lifeline.returncode == 2
    read, write = os.pipe()
    try:
        not_fresh = subprocess.run([*command, str(used)], stdin=read, timeout=DEADLINE)
    finally:
        os.close(read)
        os.close(write)
    assert not_fresh.returncode == 2
    assert not (run.root / 'state.json').exists() and not any(fresh.iterdir())


def test_production_entry_is_fixed_and_refuses_before_any_provider_import(tmp_path):
    # No inherited lifeline and no fresh directory: two independent refusals precede ModalProvider.
    assert g.GUARDIAN_COMMAND[1:] == ['-I', str(fake.GUARDIAN)]
    out = subprocess.run([*g.GUARDIAN_COMMAND, 'agent', str(tmp_path / 'missing')], stdin=subprocess.DEVNULL,
                         capture_output=True, timeout=DEADLINE)
    assert out.returncode == 2 and not (tmp_path / 'missing').exists()
    probe = subprocess.run([sys.executable, '-I', '-c', (
        'import importlib.util, sys; spec = importlib.util.spec_from_file_location("g", sys.argv[1]); '
        'm = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); '
        'print("modal" in sys.modules, m.budget("agent"), m.budget("team"))'), str(fake.GUARDIAN)],
        capture_output=True, text=True, timeout=DEADLINE)
    assert probe.stdout.split() == ['False', '1180', '1480']  # within the 1830 s / 5430 s sandbox lifetimes


def test_launcher_refuses_without_inherited_lifeline(tmp_path):
    marker = tmp_path / 'started'
    out = subprocess.run([sys.executable, '-I', str(g.LAUNCHER), '0', '1', '2', '-c',
                          f'open({str(marker)!r}, "w")'], stdin=subprocess.DEVNULL,
                         capture_output=True, timeout=DEADLINE, start_new_session=True)
    assert out.returncode == 2 and not marker.exists()


# --- Journal and recovery without processes --------------------------------------------------

def journal_dir(tmp_path, events):
    directory = tmp_path / 'run'
    directory.mkdir(mode=0o700)
    journal = g.Journal.create(directory)
    for event in events:
        journal.append(*event)
    journal.close()
    return directory


VALID = [('name', 'gymhub-staging-' + 'a' * 32), ('absent',), ('create',), ('confirmed', 'ap-OWNED')]


def tampered(text):
    return text.replace('ap-OWNED', 'ap-OTHER0')


@pytest.mark.parametrize('corrupt', [
    lambda text: text[:-1],                                   # truncated final newline
    lambda text: text[:len(text) // 2],                       # cut mid-record
    tampered,                                                 # edited identity, chain breaks
    lambda text: '\n'.join(reversed(text.splitlines())) + '\n',  # reordered
    lambda text: text + text.splitlines()[-1] + '\n',         # replayed record
    lambda text: text + '{"e":"launch"}\n',                   # unchained record
    lambda text: '',                                          # empty
    lambda text: text + ' ' * g.MAX_JOURNAL,                  # oversized
])
def test_malformed_journal_refuses_recovery_without_provider_calls(tmp_path, corrupt):
    directory = journal_dir(tmp_path, VALID)
    path = directory / 'journal.private'
    path.write_text(corrupt(path.read_text()))
    provider = fake.FileProvider(tmp_path)
    out = asyncio.run(g.recover(provider, directory))
    assert out == {'schema': 2, 'recovery': 'refused_journal_invalid', 'cleanup': g.NOT_VERIFIED}
    assert not (tmp_path / 'state.json').exists()


def test_journal_refuses_out_of_order_or_invalid_records(tmp_path):
    directory = tmp_path / 'run'
    directory.mkdir(mode=0o700)
    journal = g.Journal.create(directory)
    with pytest.raises(g.JournalError):
        journal.append('create')  # creation before a durable name and preflight absence
    journal.append('name', 'gymhub-staging-' + 'b' * 32)
    for bad in [('confirmed', 'ap-OWNED'), ('name', 'gymhub-staging-' + 'c' * 32), ('absent', 'x'),
                ('abort', 'anything')]:
        with pytest.raises(g.JournalError):
            journal.append(*bad)
    journal.append('absent')
    journal.append('create')
    for bad in [('confirmed', 'ap-../foreign'), ('launch',)]:
        with pytest.raises(g.JournalError):
            journal.append(*bad)
    journal.close()
    assert g.Journal.load(directory).state == 'creating'


@pytest.mark.parametrize('events,label', [
    ([], 'no_journal'),
    (VALID[:1], 'no_owned_app'),
    (VALID[:2], 'no_owned_app'),
    (VALID[:1] + [('collision',)], 'no_owned_app'),
    (VALID[:3] + [('mismatch',)], 'refused_identity_mismatch'),
])
def test_recovery_without_owned_app_makes_no_provider_calls(tmp_path, events, label):
    if events:
        directory = journal_dir(tmp_path, events)
    else:
        directory = tmp_path / 'run'
        directory.mkdir(mode=0o700)
    assert asyncio.run(g.recover(fake.FileProvider(tmp_path), directory))['recovery'] == label
    assert not (tmp_path / 'state.json').exists()


def test_recovery_refuses_while_lock_is_held_in_every_phase(tmp_path):
    directory = journal_dir(tmp_path, VALID[:3])  # the create-in-flight phase
    holder = g._lock(directory)
    try:
        out = asyncio.run(g.recover(fake.FileProvider(tmp_path), directory))
    finally:
        os.close(holder)
    assert out['recovery'] == 'refused_run_active' and not (tmp_path / 'state.json').exists()


def test_recovery_refuses_shared_or_symlinked_directory(tmp_path):
    shared = tmp_path / 'shared'
    shared.mkdir(mode=0o755)
    os.chmod(shared, 0o755)
    link = tmp_path / 'link'
    link.symlink_to(journal_dir(tmp_path, VALID))
    for directory in (shared, link):
        assert asyncio.run(g.recover(fake.FileProvider(tmp_path), directory))['recovery'] == 'refused_directory'
    assert not (tmp_path / 'state.json').exists()


def test_controller_rejects_forged_or_private_result(tmp_path):
    directory = tmp_path / 'run'
    directory.mkdir(mode=0o700)
    good = g._report('agent', {'code': 'exited', 'exit_code': 0}, 'confirmed',
                     {'state': 'observed_empty', 'samples': 2, 'live': 0}, 'none', 'ok')
    for bad in [{**good, 'process_and_cleanup_passed': False}, {**good, 'termination': 'controller_lost'},
                {**good, 'app': 'ap-OWNED'}, {**good, 'cleanup': {'state': 'observed_empty', 'samples': 1, 'live': 0}}]:
        (directory / 'result.json').write_text(json.dumps(bad))
        assert g.read_result(directory) is None
    (directory / 'result.json').write_text(json.dumps({**good, 'local_termination': 'not_confirmed'}))
    assert g.read_result(directory) is None  # a pass without confirmed local termination is refused
    unconfirmed = g._report('agent', {'code': 'exited', 'exit_code': 0}, 'not_confirmed',
                            {'state': 'observed_empty', 'samples': 2, 'live': 0}, 'none', 'ok')
    (directory / 'result.json').write_text(json.dumps(unconfirmed))
    assert g.read_result(directory)['process_and_cleanup_passed'] is False
    (directory / 'result.json').write_text(json.dumps(good))
    assert g.read_result(directory)['process_and_cleanup_passed'] is True


@pytest.mark.parametrize('field,value', [
    ('schema', 2.0), ('scenario', []), ('scenario', {}),
    ('process_and_cleanup_passed', 1), ('runner', []), ('cleanup', []),
])
def test_malformed_report_types_fail_closed(tmp_path, field, value):
    report = g._report('agent', {'code': 'exited', 'exit_code': 0}, 'confirmed',
                       {'state': 'observed_empty', 'samples': 2, 'live': 0}, 'none', 'ok')
    report[field] = value
    (tmp_path / g.RESULT).write_text(json.dumps(report))
    assert g.read_result(tmp_path) is None


def test_report_fifo_is_rejected_without_blocking(tmp_path):
    os.mkfifo(tmp_path / g.RESULT)
    probe = subprocess.run([sys.executable, '-c',
        'import sys; from tests.modal_guardian_fake import load_guardian; '
        'assert load_guardian().read_result(sys.argv[1]) is None', str(tmp_path)],
        timeout=5, capture_output=True)
    assert probe.returncode == 0, probe.stderr


def test_launcher_status_pipe_failure_kills_leftover_descendant(tmp_path):
    heartbeat = tmp_path / 'heartbeat'
    pidfile = tmp_path / 'descendant.pid'
    script = tmp_path / 'creator.py'
    descendant = ('import os,time; from pathlib import Path; '
                  f'Path({str(pidfile)!r}).write_text(str(os.getpid()))\n'
                  f'p=Path({str(heartbeat)!r})\n'
                  'while True:\n p.write_text(str(time.monotonic()))\n time.sleep(.02)\n')
    script.write_text('import subprocess,sys,time; from pathlib import Path\n'
                      f'subprocess.Popen([sys.executable,"-c",{descendant!r}])\n'
                      f'while not Path({str(heartbeat)!r}).exists(): time.sleep(.01)\n')
    life_r, life_w = os.pipe()
    status_r, status_w = os.pipe()
    lock = os.open(tmp_path / 'lock', os.O_CREAT | os.O_RDWR, 0o600)
    proc = None
    try:
        os.close(status_r)  # guardian vanished just before the launcher reports script exit
        proc = subprocess.Popen([sys.executable, '-I', str(g.LAUNCHER), str(life_r),
                                 str(status_w), str(lock), str(script)],
                                pass_fds=(life_r, status_w, lock), start_new_session=True,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE)
        _, stderr = proc.communicate(timeout=5)
        assert proc.returncode == -signal.SIGKILL, stderr
        descendant_pid = int(pidfile.read_text())
        wait_until(lambda: not alive(descendant_pid), timeout=5, what='leftover descendant exit')
    finally:
        for fd in (life_r, life_w, status_w, lock):
            os.close(fd)
        if proc is not None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait(timeout=5)



def test_missing_confirmation_remains_recoverable(runs):
    run = runs('hang')
    run.flag('find-empty-after-create')
    report = run.start().report()
    assert report['cleanup'] == g.NOT_VERIFIED and not run.calls('stop') and not run.pids('child')
    journal = g.Journal.load(run.dir)
    try:
        assert journal.state == 'creating'
    finally:
        journal.close()
    assert run.recover()['recovery'] == 'unresolved'
    run.flag('find-empty-after-create', on=False)
    assert run.recover()['cleanup']['state'] == 'observed_empty'
    assert len(run.calls('stop')) == 1


def test_deeply_nested_result_and_journal_fail_closed(tmp_path):
    nested = b'[' * 1500 + b'0' + b']' * 1500
    (tmp_path / g.RESULT).write_bytes(nested)
    assert g.read_result(tmp_path) is None
    directory = journal_dir(tmp_path, VALID)
    (directory / g.JOURNAL).write_bytes(nested + b'\n')
    assert asyncio.run(g.recover(fake.FileProvider(tmp_path), directory))['recovery'] == 'refused_journal_invalid'
    assert not (tmp_path / 'state.json').exists()


def test_post_spawn_reader_setup_failure_still_reaps_creator(tmp_path, monkeypatch):
    script = tmp_path / 'child.py'
    script.write_text('import time; time.sleep(60)')
    monkeypatch.setattr(g.s, 'PROFILES', {'agent': (str(script), 'unused', 'unused', 5)})
    monkeypatch.setattr(g, 'REAP_SEC', .2)
    lock = g._lock(tmp_path)
    original = subprocess.Popen
    created = []
    def capture(*args, **kwargs):
        proc = original(*args, **kwargs)
        created.append(proc)
        return proc
    monkeypatch.setattr(g.subprocess, 'Popen', capture)
    async def probe():
        def fail(*args):
            raise OSError('simulated descriptor registration failure')
        monkeypatch.setattr(asyncio.get_running_loop(), 'add_reader', fail)
        with pytest.raises(OSError):
            await g._run_creator('agent', 'ap-OWNED', tmp_path, lock, asyncio.Event())
    try:
        asyncio.run(probe())
        assert len(created) == 1 and created[0].wait(timeout=2) is not None
    finally:
        os.close(lock)
        for proc in created:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait(timeout=2)


CONFIGURATION = {'profile': 'test-profile', 'environment': 'test-staging',
                 'app_name': 'gymhub-staging-' + 'f' * 32}


def test_configured_run_binds_preallocated_name_and_recovery_context(runs):
    run = runs('ok', configuration=CONFIGURATION,
               env={'MODAL_PROFILE': 'ambient-other', 'MODAL_ENVIRONMENT': 'main'}).start()
    assert run.report()['process_and_cleanup_passed']
    journal = g.Journal.load(run.dir)
    try:
        assert journal.name == CONFIGURATION['app_name']
        assert journal.context == {'profile': 'test-profile', 'environment': 'test-staging'}
    finally:
        journal.close()
    assert set(run.provider.state()['apps']) == {CONFIGURATION['app_name']}
    assert json.loads((run.root / 'child-env.json').read_text())['modal_context'] == {
        'profile': 'test-profile', 'environment': 'test-staging'}
    before = run.calls()
    run.provider.context = {'profile': 'other', 'environment': 'test-staging'}
    assert run.recover()['recovery'] == 'refused_context'
    assert run.calls() == before
    run.provider.context = {'profile': 'test-profile', 'environment': 'test-staging'}
    assert run.recover()['cleanup']['state'] == 'observed_empty'


@pytest.mark.parametrize('configuration', [
    {}, {**CONFIGURATION, 'environment': 'main'}, {**CONFIGURATION, 'profile': ''},
    {**CONFIGURATION, 'app_name': 'foreign-app'}, {**CONFIGURATION, 'extra': True},
])
def test_bad_configuration_refuses_before_directory_or_guardian(tmp_path, configuration):
    directory = tmp_path / 'not-created'
    with pytest.raises(ValueError):
        asyncio.run(g.supervise_guarded('agent', directory, configuration=configuration))
    assert not directory.exists()


def test_production_entry_requires_configuration_even_with_valid_lifeline(tmp_path):
    directory = tmp_path / 'fresh'
    directory.mkdir(mode=0o700)
    proc = subprocess.Popen([*g.GUARDIAN_COMMAND, 'agent', str(directory)],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, stderr = proc.communicate(timeout=5)
    assert proc.returncode == 2 and stdout == b'' and stderr == b''
    assert not any(directory.iterdir())


def test_journal_context_is_ordered_and_strict(tmp_path):
    directory = tmp_path / 'run'
    directory.mkdir(mode=0o700)
    journal = g.Journal.create(directory)
    try:
        for context in ({}, {'profile': 'test', 'environment': 'main'},
                        {'profile': [], 'environment': 'test-staging'}):
            with pytest.raises(g.JournalError):
                journal.append('context', context)
        journal.append('context', {'profile': 'test-profile', 'environment': 'test-staging'})
        with pytest.raises(g.JournalError):
            journal.append('create')
        journal.append('name', CONFIGURATION['app_name'])
        with pytest.raises(g.JournalError):
            journal.append('context', {'profile': 'other', 'environment': 'test-staging'})
    finally:
        journal.close()
