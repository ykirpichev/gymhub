"""Fixed per-process staging launch envelopes; no credentials or provider operations."""
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from gymhub.envtasks import modalhost, staging_limits as limits


@pytest.fixture(autouse=True)
def isolated_state(monkeypatch):
    monkeypatch.delenv('GYMHUB_MODAL_APP_ID', raising=False)
    monkeypatch.delenv('GYMHUB_STAGING_PROFILE', raising=False)
    monkeypatch.setattr(limits, '_binding', None)
    monkeypatch.setattr(limits, '_calls', 0)


def bind(monkeypatch, profile='agent-v1'):
    monkeypatch.setenv('GYMHUB_MODAL_APP_ID', 'ap-OWNED')
    monkeypatch.setenv('GYMHUB_STAGING_PROFILE', profile)


def kwargs(**change):
    return {'app': SimpleNamespace(app_id='ap-OWNED'), 'cpu': 1, 'memory': 1024, 'timeout': 90, **change}


def fake(provider):
    return SimpleNamespace(Sandbox=SimpleNamespace(create=provider))


def test_ordinary_host_arguments_are_unchanged():
    supplied = kwargs(cpu=3, memory=(2048, 4096), timeout=9000, gpu='T4')
    observed = []
    sentinel = object()
    modal = fake(lambda *args, **kw: observed.append((args, kw)) or sentinel)
    assert limits.create(modal, 'bash', **supplied) is sentinel
    assert observed == [(('bash',), supplied)] and limits._calls == 0


@pytest.mark.parametrize('profile', ['agent-v1', 'team-v1'])
def test_concurrent_creations_cannot_exceed_profile(monkeypatch, profile):
    bind(monkeypatch, profile)
    cap = limits.PROFILES[profile]
    observed = []
    modal = fake(lambda *a, **kw: observed.append(kw) or 'sandbox')
    def launch(_):
        try:
            return limits.create(modal, 'sh', **kwargs(cpu=cap['cpu'], memory=cap['memory'], timeout=cap['timeout']))
        except limits.StagingLimitError:
            return None
    with ThreadPoolExecutor(max_workers=12) as pool:
        outcomes = list(pool.map(launch, range(40)))
    assert outcomes.count('sandbox') == len(observed) == limits._calls == cap['creates']
    assert all(k['cpu'] == (cap['cpu'], cap['cpu']) and k['memory'] == (cap['memory'], cap['memory'])
               and k['timeout'] == cap['timeout'] for k in observed)


def test_ambiguous_provider_failure_consumes_attempt(monkeypatch):
    bind(monkeypatch)
    attempts = []
    def ambiguous(*args, **kw):
        attempts.append(kw)
        raise RuntimeError('reply lost after create')
    for _ in range(4):
        with pytest.raises(RuntimeError, match='reply lost'):
            limits.create(fake(ambiguous), **kwargs())
    with pytest.raises(limits.StagingLimitError, match='allowance exhausted'):
        limits.create(fake(ambiguous), **kwargs())
    assert len(attempts) == 4


@pytest.mark.parametrize('change', [
    {'cpu': 2}, {'cpu': 0.0009}, {'cpu': True}, {'cpu': float('nan')}, {'cpu': float('inf')}, {'cpu': (1, 2)},
    {'memory': 4096}, {'memory': True}, {'memory': 0}, {'memory': 1024.0},
    {'timeout': 1831}, {'timeout': 0}, {'timeout': True}, {'timeout': 90.0},
    {'gpu': 'T4'}, {'secrets': ['hidden']}, {'volumes': {'/data': 'shared'}},
    {'region': 'us-east'}, {'_experimental_persistent': True}, {'env': {'X': 'y'}},
    {'idle_timeout': 91}, {'idle_timeout': True}, {'app': SimpleNamespace(app_id='ap-FOREIGN')},
])
def test_invalid_envelope_never_reaches_provider_or_consumes_slot(monkeypatch, change):
    bind(monkeypatch)
    def forbidden(*args, **kwargs):
        pytest.fail('provider called outside staging envelope')
    with pytest.raises(limits.StagingLimitError):
        limits.create(fake(forbidden), **kwargs(**change))
    assert limits._calls == 0


@pytest.mark.parametrize('change', ['app', 'profile', 'remove', 'partial'])
def test_binding_cannot_be_changed_or_removed_to_reset_allowance(monkeypatch, change):
    bind(monkeypatch)
    modal = fake(lambda *a, **kw: 'created')
    limits.create(modal, **kwargs())
    if change == 'app':
        monkeypatch.setenv('GYMHUB_MODAL_APP_ID', 'ap-OTHER')
    elif change == 'profile':
        monkeypatch.setenv('GYMHUB_STAGING_PROFILE', 'team-v1')
    elif change == 'remove':
        monkeypatch.delenv('GYMHUB_MODAL_APP_ID')
        monkeypatch.delenv('GYMHUB_STAGING_PROFILE')
    else:
        monkeypatch.delenv('GYMHUB_STAGING_PROFILE')
    with pytest.raises(limits.StagingLimitError):
        limits.create(modal, **kwargs())
    assert limits._calls == 1


@pytest.mark.parametrize('identity,profile', [('ap-OWNED', None), (None, 'agent-v1'),
                                              ('ap-OWNED', 'unknown'), ('bad', 'agent-v1')])
def test_partial_or_unknown_context_fails_before_lookup(monkeypatch, identity, profile):
    if identity is not None:
        monkeypatch.setenv('GYMHUB_MODAL_APP_ID', identity)
    if profile is not None:
        monkeypatch.setenv('GYMHUB_STAGING_PROFILE', profile)
    def forbidden(*args, **kw):
        pytest.fail('provider lookup without valid staging context')
    with pytest.raises((limits.StagingLimitError, modalhost.ModalError)):
        modalhost.sandbox_app(SimpleNamespace(App=SimpleNamespace(lookup=forbidden)))


def test_verifier_uses_staging_factory(monkeypatch, tmp_path):
    from tests.test_envtasks_modal import FakeSandbox, IMAGE, CONFIG, _tests, _snap
    import sys
    bind(monkeypatch)
    FakeSandbox.created, FakeSandbox.reward, FakeSandbox.fail_exec = [], b'{"reward": 1}', False
    modal = SimpleNamespace(App=SimpleNamespace(lookup=lambda *a, **kw: SimpleNamespace(app_id='ap-OWNED')),
                            Image=SimpleNamespace(from_registry=lambda ref: ref), Sandbox=FakeSandbox)
    monkeypatch.setitem(sys.modules, 'modal', modal)
    assert modalhost.verify(IMAGE, _tests(tmp_path), _snap(), CONFIG)['status'] == 'passed'
    assert limits._calls == 1
    assert FakeSandbox.created[0].kwargs['cpu'] == (1.0, 1.0)
    assert FakeSandbox.created[0].kwargs['memory'] == (1024, 1024)


def test_workspace_profile_refuses_oversize_before_provider_creation(monkeypatch, tmp_path):
    import sys
    from tests.test_envtasks_modal import IMAGE
    bind(monkeypatch)
    ttyd = tmp_path / 'ttyd'
    ttyd.write_bytes(b'fake')
    monkeypatch.setenv('GYMHUB_TTYD', str(ttyd))
    monkeypatch.setattr(modalhost, '_no_egress', lambda modal: {})
    def forbidden(*args, **kwargs):
        pytest.fail('oversize workspace created')
    modal = SimpleNamespace(App=SimpleNamespace(lookup=lambda *a, **kw: SimpleNamespace(app_id='ap-OWNED')),
                            Image=SimpleNamespace(from_registry=lambda ref: ref),
                            Sandbox=SimpleNamespace(create=forbidden))
    monkeypatch.setitem(sys.modules, 'modal', modal)
    with pytest.raises(modalhost.ModalError, match='fixed staging profile'):
        modalhost.start_session(IMAGE, {'environment': {'cpus': 2, 'memory_mb': 2048}}, 1800, 300,
                                'session', with_ide=False)
    assert limits._calls == 0


def test_isolated_profile_refuses_ide_before_image_build(monkeypatch, tmp_path):
    import sys
    from tests.test_envtasks_modal import IMAGE
    from gymhub.envtasks import ide
    bind(monkeypatch)
    ttyd = tmp_path / 'ttyd'
    ttyd.write_bytes(b'fake')
    monkeypatch.setenv('GYMHUB_TTYD', str(ttyd))
    monkeypatch.setitem(sys.modules, 'modal', SimpleNamespace())
    def forbidden(*args, **kwargs):
        pytest.fail('IDE image build outside fixed staging envelope')
    monkeypatch.setattr(ide, 'built', forbidden)
    with pytest.raises(modalhost.ModalError, match='terminal-only'):
        modalhost.start_session(IMAGE, {'environment': {'cpus': 1, 'memory_mb': 2048}}, 1800, 300,
                                'session', with_ide=True)
    assert limits._calls == 0


def test_staging_gpu_fallback_refuses_before_provider_or_runner_import(monkeypatch):
    from gymhub.envtasks import modalgpu
    import importlib
    bind(monkeypatch)
    monkeypatch.setenv('GYMHUB_GPU_FALLBACK_IMAGE', 'image@sha256:' + 'a' * 64)
    assert modalgpu.enabled() is False
    def forbidden(*args, **kwargs):
        pytest.fail('GPU path reached runner setup under staging binding')
    monkeypatch.setattr(importlib, 'import_module', forbidden)
    result = modalgpu.grade({'action': 'run', 'code': 'x'}, object())
    assert result['status'] == 'error' and 'isolated staging' in result['output']
    assert limits._calls == 0


def test_gpu_fallback_refuses_partial_or_removed_staging_binding(monkeypatch):
    from gymhub.envtasks import modalgpu
    monkeypatch.setenv('GYMHUB_MODAL_APP_ID', 'ap-OWNED')
    with pytest.raises(limits.StagingLimitError):
        modalgpu.enabled()
    with pytest.raises(limits.StagingLimitError):
        modalgpu.grade({}, object())
    bind(monkeypatch)
    limits.context()
    monkeypatch.delenv('GYMHUB_MODAL_APP_ID')
    monkeypatch.delenv('GYMHUB_STAGING_PROFILE')
    with pytest.raises(limits.StagingLimitError):
        modalgpu.grade({}, object())


def test_invalidated_binding_cannot_leave_host_permanently_busy():
    """Use a subprocess deadline so a regression fails instead of hanging the pytest worker."""
    import subprocess
    import sys
    source = """
import os, time
from pathlib import Path
from gymhub.envtasks import modalhost
os.environ.update(GYMHUB_MODAL_APP_ID='ap-OWNED', GYMHUB_STAGING_PROFILE='agent-v1')
class Backend:
    job = {'id': 'gpu-job', 'action': 'run'}
    def heartbeat(self, info): pass
    def lease(self, gyms):
        job, self.job = self.job, None
        return job
    def complete(self, identity, final):
        os.environ.pop('GYMHUB_STAGING_PROFILE')
backend = Backend()
modalhost._run = lambda *a: {'status': 'error'}
modalhost.watch = lambda *a: None
sleep = time.sleep
modalhost.time.sleep = lambda seconds: sleep(0.001)
assert modalhost.serve(backend, Path('.'), idle_s=0.02, log=lambda *a: None) == 0
"""
    result = subprocess.run([sys.executable, '-c', source], capture_output=True, text=True, timeout=5)
    assert result.returncode == 0, result.stderr
