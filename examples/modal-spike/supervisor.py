"""Isolated scripted-run supervision. Importable preparation, not a workflow or spend approval.

Callers must first approve a concrete configuration and spending envelope. No CLI here launches
resources. `supervise` creates one unique app, runs a bounded child, stops that same immutable app,
and samples its provider inventory. A failed observation is never evidence of zero live resources.
This is not a platform-wide cleanup service or an absolute guarantee about delayed provider work.
`supervise` runs in the caller's process, so killing the caller skips its cleanup; guardian.py's
`supervise_guarded` and `recover` cover controller death (see README).
"""
from __future__ import annotations

import asyncio
import os
import math
from pathlib import Path
import re
import signal
import sys
import uuid

HERE = Path(__file__).resolve().parent
PROFILES = {
    'agent': ('agent_e2e.py', 'terminal', 'log_report', 900),
    'team': ('team_e2e.py', 'teams', 'inference_slo', 1200),
}
MAX_LOG_BYTES = 4 * 1024 * 1024
MAX_INVENTORY = 128
RPC_SEC = 30
CLEANUP_SEC = 90


def app_id(value):
    if type(value) is not str or not re.fullmatch(r'ap-[A-Za-z0-9]{1,100}', value):
        raise ValueError('invalid isolated app identity')
    return value


def staging_context(profile, environment):
    """An explicit local credential profile and dedicated environment; never implicit main."""
    for value in (profile, environment):
        if type(value) is not str or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', value):
            raise ValueError('invalid staging context')
    if environment == 'main':
        raise ValueError('staging cannot use the main environment')
    return {'profile': profile, 'environment': environment}


# The pinned SDK accepts both API-token and OAuth ambient credentials. Neither may override
# an explicitly approved local profile; endpoint/remote-mode overrides are also outside this path.
AMBIENT_MODAL_OVERRIDES = ('MODAL_TOKEN_ID', 'MODAL_TOKEN_SECRET', 'MODAL_OAUTH_REFRESH_TOKEN',
                           'MODAL_OAUTH_CLIENT_ID', 'MODAL_OAUTH_JWT_KEY', 'MODAL_SERVER_URL', 'MODAL_IS_REMOTE')


class ModalProvider:
    """Pinned SDK adapter; constructed only by an explicitly authorized caller, never on import."""
    def __init__(self, *, profile, environment):
        self.context = staging_context(profile, environment)
        self._assert_context(imported=False)
        import importlib.metadata
        if importlib.metadata.version('modal') != '1.7.0':
            raise RuntimeError('staging supervisor requires modal 1.7.0')
        import modal
        self.modal = modal
        self._assert_context()

    def _assert_context(self, *, imported=True):
        if (self.context != staging_context(os.environ.get('MODAL_PROFILE'), os.environ.get('MODAL_ENVIRONMENT'))
                or any(key in os.environ for key in AMBIENT_MODAL_OVERRIDES)):
            raise RuntimeError('staging context changed or ambient credentials override the profile')
        # Modal 1.7.0 snapshots this at import; changing os.environ afterwards is insufficient.
        if imported:
            if self.modal.config._profile != self.context['profile']:
                raise RuntimeError('Modal was imported under a different credential profile')
            profile = self.modal.config._user_config.get(self.context['profile'])
            if (type(profile) is not dict
                    or any(type(profile.get(key)) is not str or not profile[key].strip()
                           for key in ('token_id', 'token_secret'))):
                raise RuntimeError('staging requires API credentials stored in the named profile')

    async def find(self, name):
        self._assert_context()
        try:
            app = await self.modal.App.lookup.aio(name, environment_name=self.context['environment'], create_if_missing=False)
        except self.modal.exception.NotFoundError:
            return None
        return app_id(app.app_id)

    async def create(self, name):
        self._assert_context()
        app = await self.modal.App.lookup.aio(name, environment_name=self.context['environment'], create_if_missing=True)
        return app_id(app.app_id)

    async def stop(self, identity):
        self._assert_context()
        app = await self.modal.App.lookup.aio(app_id(identity), create_if_missing=False)
        await app.stop.aio()

    async def inventory(self, identity):
        self._assert_context()
        # Include all returned handles, checking their status independently of the host's live map.
        seen = set()
        live = 0
        async for sandbox in self.modal.Sandbox.list.aio(app_id=app_id(identity)):
            if sandbox.object_id in seen or len(seen) >= MAX_INVENTORY:
                raise RuntimeError('invalid or oversized staging inventory')
            seen.add(sandbox.object_id)
            live += await sandbox.poll.aio() is None
        return {'seen': len(seen), 'live': live}


async def _rpc(awaitable, seconds=RPC_SEC):
    return await asyncio.wait_for(awaitable, timeout=seconds)


async def cleanup(provider, identity, *, timeout=CLEANUP_SEC, interval=1):
    """Stop the owned app, then require two consecutive empty live inventories within a deadline.

    The caller must have stopped its local creator process first. A late live resource causes another
    scoped stop. No individual sandbox IDs or provider errors appear in this public result.
    """
    app_id(identity)
    if not 0 < timeout <= CLEANUP_SEC or not math.isfinite(timeout) or not 0 <= interval <= 5:
        raise ValueError("invalid cleanup bounds")
    async def observe():
        samples, empty, last_live = 0, 0, None
        await _rpc(provider.stop(identity))
        while samples < MAX_INVENTORY:
            inventory = await _rpc(provider.inventory(identity))
            if (type(inventory) is not dict or set(inventory) != {'seen', 'live'}
                    or any(type(inventory[k]) is not int for k in inventory)
                    or not 0 <= inventory['live'] <= inventory['seen'] <= MAX_INVENTORY):
                raise ValueError('invalid inventory')
            samples += 1
            last_live = inventory['live']
            empty = empty + 1 if last_live == 0 else 0
            if empty == 2:
                return {'state': 'observed_empty', 'samples': samples, 'live': 0}
            if last_live:
                await _rpc(provider.stop(identity))
            await asyncio.sleep(interval)
        raise TimeoutError("cleanup observation limit")
    try:
        return await asyncio.wait_for(observe(), timeout=timeout)
    except Exception:
        return {'state': 'not_verified', 'samples': None, 'live': None}


def child_env(scenario, identity, directory):
    """The fixed child environment: bound app and profile, local blobs/execution, no GPU or IDE."""
    return {**os.environ, 'GYMHUB_MODAL_APP_ID': app_id(identity), 'GYMHUB_IDE': '0',
            'GYMHUB_GPU_FALLBACK_IMAGE': '', 'GYMHUB_TASK_HOST': 'modal',
            'GYMHUB_BLOBS': f'file:{Path(directory) / "blobs"}', 'GYMHUB_EXECUTOR': 'local',
            'GYMHUB_DISPATCH_ONLY': '0', 'GYMHUB_STAGING_PROFILE': scenario + '-v1'}


def child_args(scenario, directory):
    """Fixed script and arguments for a profile (run with this interpreter, never a shell)."""
    script, gym, slug, _ = PROFILES[scenario]
    return [str(HERE / script), '--gym', gym, '--slug', slug,
            '--out', str(Path(directory) / 'report.raw.json')]


async def run_child(scenario, identity, directory):
    """Fixed script/arguments, private bounded log, hard process-group termination on timeout or flood."""
    seconds = PROFILES[scenario][3]
    directory = Path(directory)
    env = child_env(scenario, identity, directory)
    proc = await asyncio.create_subprocess_exec(
        sys.executable, *child_args(scenario, directory),
        env=env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        start_new_session=True)

    async def drain():
        size = 0
        with (directory / 'runner.raw.log').open('xb') as log:
            while chunk := await proc.stdout.read(64 * 1024):
                size += len(chunk)
                if size > MAX_LOG_BYTES:
                    raise ValueError('raw output limit')
                log.write(chunk)
        return await proc.wait()

    code = 'runner_failed'
    rc = None
    try:
        rc = await asyncio.wait_for(drain(), timeout=seconds)
        code = 'exited'
    except asyncio.TimeoutError:
        code = 'runner_timeout'
    except Exception:
        code = 'runner_failed'
    finally:
        # Kill descendants even if their parent already exited; the group belongs only to this child.
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        await asyncio.wait_for(proc.communicate(), timeout=10)
    return {'code': code, 'exit_code': rc}


async def supervise(provider, scenario, directory, *, child=run_child):
    """Own a fresh private directory and unique provider app for one approved scripted run.

    This helper does not grant approval, enforce a dollar cap or certify actual billing. Raw evidence
    stays in the supplied new directory (0700). The returned report has no identities or raw output.
    A lost app-creation reply is reconciled by the unique, preflight-absent name; the child never runs
    on that error path. Unknown creation/cleanup status fails the report.
    """
    if scenario not in PROFILES:
        raise ValueError('unknown staging scenario')
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    name = 'gymhub-staging-' + uuid.uuid4().hex
    (directory / 'app-name.private').write_text(name + '\n')
    identity = None
    owned = False
    run = {'code': 'setup_failed', 'exit_code': None}
    cleaned = {'state': 'not_verified', 'samples': None, 'live': None}
    try:
        # Do not touch an app that already exists, even in the improbable event of a name collision.
        if await _rpc(provider.find(name)) is not None:
            raise ValueError('staging namespace collision')
        owned = True
        try:
            candidate = app_id(await _rpc(provider.create(name)))
        except BaseException:
            identity = await _rpc(provider.find(name))
            if identity is not None:
                app_id(identity)
            raise
        if await _rpc(provider.find(name)) != candidate:
            raise ValueError('created app identity mismatch')
        identity = candidate  # Only the confirmed app belongs to this run.
        # Persist recovery identity before any child is allowed to create a sandbox.
        (directory / 'app-id.private').write_text(identity + '\n')
        run = await child(scenario, identity, directory)
        if (type(run) is not dict or set(run) != {'code', 'exit_code'}
                or run['code'] not in ('exited', 'runner_failed', 'runner_timeout')
                or (run['exit_code'] is not None and (type(run['exit_code']) is not int
                                                     or not -128 <= run['exit_code'] <= 255))):
            raise ValueError('invalid child result')
    except Exception:
        run = {'code': 'setup_or_runner_failed', 'exit_code': None}
    finally:
        if owned and identity is not None:
            try:
                (directory / 'app-id.private').write_text(app_id(identity) + '\n')
            finally:
                cleaned = await cleanup(provider, identity)
    # observed_empty describes these observations only. It does not erase an unsuccessful run.
    return {'schema': 1, 'scenario': scenario, 'runner': run, 'cleanup': cleaned,
            'process_and_cleanup_passed': run == {'code': 'exited', 'exit_code': 0} and cleaned['state'] == 'observed_empty',
            'actual_provider_usd': None}
