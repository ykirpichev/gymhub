"""No provider calls: isolated ownership, cleanup evidence, and bounded local child processes."""
import asyncio
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from gymhub.envtasks import modalhost, staging_limits

SCRIPT = Path(__file__).resolve().parents[1] / 'examples/modal-spike/supervisor.py'
spec = importlib.util.spec_from_file_location('modal_staging_supervisor', SCRIPT)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


class Provider:
    def __init__(self, samples=None):
        self.identities = {}
        self.stops = []
        self.names = []
        self.samples = iter(samples or [{'seen': 0, 'live': 0}] * 2)
        self.lost_reply = False
        self.fail_stop = False

    async def find(self, name):
        self.names.append(name)
        return self.identities.get(name)

    async def create(self, name):
        assert name.startswith('gymhub-staging-') and name not in self.identities
        self.identities[name] = 'ap-OWNED'
        if self.lost_reply:
            raise RuntimeError('PRIVATE provider token')
        return 'ap-OWNED'

    async def stop(self, identity):
        assert identity == 'ap-OWNED'
        self.stops.append(identity)
        if self.fail_stop:
            raise RuntimeError('PRIVATE provider token')

    async def inventory(self, identity):
        assert identity == 'ap-OWNED'
        return next(self.samples)


@pytest.fixture
def quick_cleanup(monkeypatch):
    original = s.cleanup
    async def quick(provider, identity):
        return await original(provider, identity, interval=0)
    monkeypatch.setattr(s, 'cleanup', quick)


async def child(scenario, identity, directory):
    assert identity == 'ap-OWNED'
    assert (directory / 'app-id.private').read_text().strip() == identity
    return {'code': 'exited', 'exit_code': 0}


def test_owned_run_stops_same_app_and_reports_only_observations(tmp_path, quick_cleanup):
    p = Provider()
    out = asyncio.run(s.supervise(p, 'agent', tmp_path / 'run', child=child))
    assert out['process_and_cleanup_passed']
    assert out['cleanup'] == {'state': 'observed_empty', 'samples': 2, 'live': 0}
    assert out['actual_provider_usd'] is None and p.stops == ['ap-OWNED']
    assert 'ap-OWNED' not in json.dumps(out) and 'checks_passed' not in out
    assert (tmp_path / 'run').stat().st_mode & 0o777 == 0o700


def test_lost_creation_reply_cleans_app_without_launching_child(tmp_path, quick_cleanup):
    p = Provider()
    p.lost_reply = True
    async def forbidden(*args):
        pytest.fail('child launched after ambiguous create')
    out = asyncio.run(s.supervise(p, 'agent', tmp_path / 'run', child=forbidden))
    assert not out['process_and_cleanup_passed'] and p.stops == ['ap-OWNED']
    assert out['cleanup']['state'] == 'observed_empty'
    assert (tmp_path / 'run/app-id.private').read_text().strip() == 'ap-OWNED'
    assert 'PRIVATE' not in json.dumps(out)


def test_namespace_collision_never_mutates_existing_app(tmp_path, quick_cleanup):
    p = Provider()
    async def existing(name):
        return 'ap-FOREIGN'
    p.find = existing
    out = asyncio.run(s.supervise(p, 'agent', tmp_path / 'run', child=child))
    assert not out['process_and_cleanup_passed'] and not p.stops
    assert not p.identities and out['cleanup']['live'] is None


def test_wrong_creation_identity_never_stops_foreign_app(tmp_path, quick_cleanup):
    p = Provider()
    async def wrong(name):
        p.identities[name] = 'ap-OWNED'
        return 'ap-FOREIGN'
    p.create = wrong
    out = asyncio.run(s.supervise(p, 'agent', tmp_path / 'run', child=child))
    assert not out['process_and_cleanup_passed'] and not p.stops


@pytest.mark.parametrize('result', [{'code': 'runner_timeout', 'exit_code': None},
                                  {'code': 'exited', 'exit_code': 1}, {'private': 'PRIVATE'}])
def test_failed_child_cannot_become_success_after_clean_inventory(tmp_path, quick_cleanup, result):
    async def failed(*args):
        return result
    out = asyncio.run(s.supervise(Provider(), 'agent', tmp_path / 'run', child=failed))
    assert not out['process_and_cleanup_passed'] and out['cleanup']['state'] == 'observed_empty'
    assert 'PRIVATE' not in json.dumps(out)


def test_late_live_inventory_requires_new_stop_and_two_clean_samples():
    p = Provider([{'seen': 1, 'live': n} for n in (0, 1, 0, 0)])
    out = asyncio.run(s.cleanup(p, 'ap-OWNED', interval=0))
    assert out == {'state': 'observed_empty', 'samples': 4, 'live': 0}
    assert p.stops == ['ap-OWNED', 'ap-OWNED']


@pytest.mark.parametrize('samples', [[{'seen': 1, 'live': 0}], [{'seen': 129, 'live': 0}],
                                    [{'seen': 0, 'live': True}], [{'seen': 0, 'live': 1}]])
def test_incomplete_or_invalid_inventory_is_unknown_not_zero(samples):
    out = asyncio.run(s.cleanup(Provider(samples), 'ap-OWNED', interval=0))
    assert out == {'state': 'not_verified', 'samples': None, 'live': None}


def test_failed_stop_prevents_empty_inventory_claim():
    p = Provider()
    p.fail_stop = True
    out = asyncio.run(s.cleanup(p, 'ap-OWNED', interval=0))
    assert out['state'] == 'not_verified' and out['live'] is None


def test_stalled_inventory_obeys_cleanup_deadline():
    p = Provider()
    async def stalled(identity):
        await asyncio.Future()
    p.inventory = stalled
    out = asyncio.run(s.cleanup(p, 'ap-OWNED', timeout=0.01, interval=0))
    assert out['state'] == 'not_verified'


@pytest.mark.parametrize('identity', ['', 'gymhub-taskhost', 'ap-../foreign', 'ap-foreign app'])
def test_invalid_bound_app_fails_before_provider_call(monkeypatch, identity):
    monkeypatch.setenv('GYMHUB_MODAL_APP_ID', identity)
    def forbidden(*args, **kwargs):
        pytest.fail('lookup for invalid ID')
    with pytest.raises(modalhost.ModalError):
        modalhost.sandbox_app(SimpleNamespace(App=SimpleNamespace(lookup=forbidden)))


def test_host_uses_existing_app_id_and_never_falls_back(monkeypatch):
    monkeypatch.setattr(staging_limits, '_binding', None)
    monkeypatch.setenv('GYMHUB_STAGING_PROFILE', 'agent-v1')
    monkeypatch.setenv('GYMHUB_MODAL_APP_ID', 'ap-OWNED')
    monkeypatch.setenv('GYMHUB_MODAL_APP', 'shared-app')
    calls = []
    def missing(name, **kwargs):
        calls.append((name, kwargs))
        raise RuntimeError('stopped')
    with pytest.raises(RuntimeError):
        modalhost.sandbox_app(SimpleNamespace(App=SimpleNamespace(lookup=missing)))
    assert calls == [('ap-OWNED', {'create_if_missing': False})]


@pytest.mark.parametrize('mode', ['success', 'timeout', 'flood'])
def test_local_child_is_bounded_without_provider(tmp_path, monkeypatch, mode):
    script = tmp_path / 'fake.py'
    script.write_text({'success': 'print("ok")', 'timeout': 'import time; time.sleep(30)',
                       'flood': 'print("x" * 10000)'}[mode])
    monkeypatch.setattr(s, 'PROFILES', {'agent': (str(script), 'unused', 'unused', 0.1 if mode == 'timeout' else 5)})
    monkeypatch.setattr(s, 'MAX_LOG_BYTES', 1024)
    out = asyncio.run(s.run_child('agent', 'ap-OWNED', tmp_path))
    assert out['code'] == {'success': 'exited', 'timeout': 'runner_timeout', 'flood': 'runner_failed'}[mode]
    assert (tmp_path / 'runner.raw.log').stat().st_size <= 1024
    if mode == 'success':
        assert out['exit_code'] == 0


def test_cancelled_controller_still_stops_owned_app(tmp_path, quick_cleanup):
    p = Provider()
    async def exercise():
        entered = asyncio.Event()
        async def blocked(*args):
            entered.set()
            await asyncio.Future()
        task = asyncio.create_task(s.supervise(p, 'agent', tmp_path / 'run', child=blocked))
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(exercise())
    assert p.stops == ['ap-OWNED']


def test_sdk_adapter_never_enumerates_or_stops_unscoped_resources(monkeypatch):
    calls = []
    async def stop():
        calls.append(('stop',))
    async def lookup(identity, **kw):
        calls.append(('lookup', identity, kw))
        return SimpleNamespace(app_id='ap-OWNED', stop=SimpleNamespace(aio=stop))
    async def poll():
        return 0
    async def inventory(**kw):
        calls.append(('inventory', kw))
        yield SimpleNamespace(object_id='sb-ONE', poll=SimpleNamespace(aio=poll))
    provider = s.ModalProvider.__new__(s.ModalProvider)
    provider.context = {'profile': 'test-profile', 'environment': 'test-staging'}
    monkeypatch.setenv('MODAL_PROFILE', 'test-profile')
    monkeypatch.setenv('MODAL_ENVIRONMENT', 'test-staging')
    for key in s.AMBIENT_MODAL_OVERRIDES:
        monkeypatch.delenv(key, raising=False)
    provider.modal = SimpleNamespace(config=SimpleNamespace(_profile='test-profile', _user_config={
        'test-profile': {'token_id': 'fake-id', 'token_secret': 'fake-secret'}}), App=SimpleNamespace(lookup=SimpleNamespace(aio=lookup)),
                                     Sandbox=SimpleNamespace(list=SimpleNamespace(aio=inventory)))
    async def exercise():
        assert await provider.find('unique-name') == 'ap-OWNED'
        assert await provider.create('unique-name') == 'ap-OWNED'
        await provider.stop('ap-OWNED')
        assert await provider.inventory('ap-OWNED') == {'seen': 1, 'live': 0}
    asyncio.run(exercise())
    assert calls == [('lookup', 'unique-name', {'environment_name': 'test-staging', 'create_if_missing': False}),
                     ('lookup', 'unique-name', {'environment_name': 'test-staging', 'create_if_missing': True}),
                     ('lookup', 'ap-OWNED', {'create_if_missing': False}), ('stop',),
                     ('inventory', {'app_id': 'ap-OWNED'})]


def test_failed_identity_confirmation_never_stops_unconfirmed_id(tmp_path, quick_cleanup):
    p = Provider()
    original = p.find
    async def unavailable(name):
        if p.identities:
            raise RuntimeError('confirmation unavailable')
        return await original(name)
    p.find = unavailable
    out = asyncio.run(s.supervise(p, 'agent', tmp_path / 'run', child=child))
    assert not p.stops and not out['process_and_cleanup_passed']
    assert out['cleanup']['state'] == 'not_verified'


def test_child_cannot_inherit_production_blob_or_pool_configuration(tmp_path, monkeypatch):
    script = tmp_path / 'envcheck.py'
    script.write_text('import os, json; print(json.dumps({k: os.environ[k] for k in '
                      '["GYMHUB_BLOBS", "GYMHUB_EXECUTOR", "GYMHUB_DISPATCH_ONLY", "GYMHUB_MODAL_APP_ID", "GYMHUB_STAGING_PROFILE"]}))')
    monkeypatch.setenv('GYMHUB_BLOBS', 'gs://unrelated-production')
    monkeypatch.setenv('GYMHUB_EXECUTOR', 'pool')
    monkeypatch.setenv('GYMHUB_DISPATCH_ONLY', '1')
    monkeypatch.setattr(s, 'PROFILES', {'agent': (str(script), 'unused', 'unused', 5)})
    out = asyncio.run(s.run_child('agent', 'ap-OWNED', tmp_path))
    assert out == {'code': 'exited', 'exit_code': 0}
    assert json.loads((tmp_path / 'runner.raw.log').read_text()) == {
        'GYMHUB_BLOBS': f'file:{tmp_path / "blobs"}', 'GYMHUB_EXECUTOR': 'local',
        'GYMHUB_DISPATCH_ONLY': '0', 'GYMHUB_MODAL_APP_ID': 'ap-OWNED', 'GYMHUB_STAGING_PROFILE': 'agent-v1'}


def test_cancelled_create_reconciles_without_starting_child(tmp_path, quick_cleanup):
    p = Provider()
    async def exercise():
        entered = asyncio.Event()
        async def cancelled(name):
            p.identities[name] = 'ap-OWNED'
            entered.set()
            await asyncio.Future()
        p.create = cancelled
        task = asyncio.create_task(s.supervise(p, 'agent', tmp_path / 'run', child=child))
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(exercise())
    assert p.stops == ['ap-OWNED']


@pytest.mark.parametrize('profile,environment', [
    (None, 'staging'), ('test', None), ('', 'staging'), ('test', 'main'),
    ('bad/profile', 'staging'), ('test', ' bad'), ('test', 'a' * 65), ([], 'staging'),
])
def test_staging_context_refuses_implicit_or_invalid_configuration(profile, environment):
    with pytest.raises(ValueError):
        s.ModalProvider(profile=profile, environment=environment)


@pytest.mark.parametrize('changed', ['profile', 'environment', 'token', 'sdk_profile'])
@pytest.mark.parametrize('operation', ['find', 'create', 'stop', 'inventory'])
def test_sdk_adapter_refuses_changed_context_before_provider_call(monkeypatch, changed, operation):
    provider = s.ModalProvider.__new__(s.ModalProvider)
    provider.context = {'profile': 'test-profile', 'environment': 'test-staging'}
    provider.modal = SimpleNamespace(config=SimpleNamespace(_profile='test-profile', _user_config={
        'test-profile': {'token_id': 'fake-id', 'token_secret': 'fake-secret'}}))
    monkeypatch.setenv('MODAL_PROFILE', 'test-profile')
    monkeypatch.setenv('MODAL_ENVIRONMENT', 'test-staging')
    for key in s.AMBIENT_MODAL_OVERRIDES:
        monkeypatch.delenv(key, raising=False)
    if changed == 'profile':
        monkeypatch.setenv('MODAL_PROFILE', 'other')
    elif changed == 'environment':
        monkeypatch.setenv('MODAL_ENVIRONMENT', 'other')
    elif changed == 'token':
        monkeypatch.setenv('MODAL_TOKEN_ID', 'fake-ambient-override')
    else:
        provider.modal.config._profile = 'other'
    async def exercise():
        return await getattr(provider, operation)('ap-OWNED')
    with pytest.raises(RuntimeError):
        asyncio.run(exercise())


@pytest.mark.parametrize('override', s.AMBIENT_MODAL_OVERRIDES)
@pytest.mark.parametrize('value', ['', 'fake-override'])
def test_ambient_modal_overrides_refused_before_sdk_import(monkeypatch, override, value):
    import importlib.metadata
    monkeypatch.setenv('MODAL_PROFILE', 'test-profile')
    monkeypatch.setenv('MODAL_ENVIRONMENT', 'test-staging')
    for key in s.AMBIENT_MODAL_OVERRIDES:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv(override, value)
    def forbidden(*args):
        pytest.fail('SDK metadata/import reached before rejecting ambient override')
    monkeypatch.setattr(importlib.metadata, 'version', forbidden)
    with pytest.raises(RuntimeError):
        s.ModalProvider(profile='test-profile', environment='test-staging')


@pytest.mark.parametrize('profile', [None, {}, {'token_id': 'fake-id'},
    {'token_id': '', 'token_secret': 'fake-secret'}, {'token_id': 'fake-id', 'token_secret': []},
    {'oauth_refresh_token': 'fake-refresh', 'oauth_client_id': 'fake-client', 'oauth_jwt_key': 'fake-jwt'}])
def test_missing_or_oauth_only_profile_refused_before_provider_call(monkeypatch, profile):
    provider = s.ModalProvider.__new__(s.ModalProvider)
    provider.context = {'profile': 'test-profile', 'environment': 'test-staging'}
    provider.modal = SimpleNamespace(config=SimpleNamespace(_profile='test-profile',
        _user_config={} if profile is None else {'test-profile': profile}))
    monkeypatch.setenv('MODAL_PROFILE', 'test-profile')
    monkeypatch.setenv('MODAL_ENVIRONMENT', 'test-staging')
    for key in s.AMBIENT_MODAL_OVERRIDES:
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(RuntimeError):
        asyncio.run(provider.find('unique-name'))
