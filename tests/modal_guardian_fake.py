"""File-backed fake provider and process roles for the guardian tests. Never contacts Modal.

Roles (run as a script):
  controller CONFIG                    supervise_guarded() with the fake provider, report to a file
  guardian CONFIG SCENARIO DIRECTORY   the guardian entry point with the fake provider
  --gym ROOT --slug MODE --out PATH    the fake creator script (the profile's child)
  grandchild ROOT KIND                 a descendant of the fake creator
State lives in ROOT/state.json under an flock. Behaviour switches are files in ROOT.
"""
import asyncio
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

HARNESS = Path(__file__).resolve()
GUARDIAN = HARNESS.parents[1] / 'examples/modal-spike/guardian.py'
CHILD_ENV = ['GYMHUB_BLOBS', 'GYMHUB_EXECUTOR', 'GYMHUB_DISPATCH_ONLY', 'GYMHUB_MODAL_APP_ID',
             'GYMHUB_STAGING_PROFILE', 'GYMHUB_IDE', 'GYMHUB_GPU_FALLBACK_IMAGE', 'GYMHUB_TASK_HOST']


def load_guardian():
    spec = importlib.util.spec_from_file_location('modal_staging_guardian', GUARDIAN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FileProvider:
    """Provider state shared across processes. Calls are logged with wall-clock times."""

    def __init__(self, root):
        self.root = Path(root)
        self.context = {'profile': os.environ.get('MODAL_PROFILE'), 'environment': os.environ.get('MODAL_ENVIRONMENT')}

    def flag(self, name):
        return (self.root / name).exists()

    def _update(self, op, arg=None, apply=None):
        with open(self.root / 'state.lock', 'a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            path = self.root / 'state.json'
            state = json.loads(path.read_text()) if path.exists() else {
                'apps': {}, 'stopped': [], 'sandboxes': [], 'calls': []}
            if op:
                state['calls'].append([time.time(), op, arg])
            result = apply(state) if apply else None
            tmp = self.root / 'state.tmp'
            tmp.write_text(json.dumps(state))
            os.replace(tmp, path)
            return result

    def state(self):
        return self._update(None, apply=lambda state: json.loads(json.dumps(state)))

    async def find(self, name):
        if self.flag('find-foreign'):
            self._update('find')
            return 'ap-FOREIGN'
        found = self._update('find', apply=lambda state: state['apps'].get(name))
        if found and self.flag('find-empty-after-create'):
            return None
        if found and self.flag('find-fails-after-create'):
            raise RuntimeError('PRIVATE find failure')
        return found

    async def create(self, name):
        fresh = 'ap-' + os.urandom(8).hex()
        identity = self._update('create', apply=lambda state: state['apps'].setdefault(name, fresh))
        while self.flag('create-block'):
            await asyncio.sleep(0.02)
        if self.flag('create-lost'):
            raise RuntimeError('PRIVATE provider token')
        return 'ap-WRONG' if self.flag('create-wrong') else identity

    async def stop(self, identity):
        def apply(state):
            assert identity in state['apps'].values(), 'stop of an app this run did not create'
            state['stopped'].append(identity)
            for sandbox in state['sandboxes']:
                if sandbox['app'] == identity:
                    sandbox['live'] = False
        self._update('stop', identity, apply)

    async def inventory(self, identity):
        while self.flag('inventory-stall'):
            time.sleep(0.02)  # a stall that blocks the event loop, like a hung synchronous SDK call
        def apply(state):
            mine = [sandbox for sandbox in state['sandboxes'] if sandbox['app'] == identity]
            return {'seen': len(mine), 'live': sum(1 for sandbox in mine if sandbox['live'])}
        return self._update('inventory', identity, apply)

    def tick(self, app, op, create=False):
        """A creator heartbeat; creates a sandbox only while the app is not stopped."""
        def apply(state):
            if create and app not in state['stopped']:
                state['sandboxes'].append({'app': app, 'live': True})
        self._update(op, app, apply)


def record_pid(root, role, pid=None):
    fd = os.open(Path(root) / 'pids', os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    os.write(fd, f'{role} {pid or os.getpid()}\n'.encode())
    os.close(fd)


def configure(g, config_path):
    config = json.loads(Path(config_path).read_text())
    g.s.PROFILES = {'agent': (str(HARNESS), config['root'], config['mode'], config['seconds'])}
    g.s.MAX_LOG_BYTES = config['max_log']
    g.s.RPC_SEC = config['rpc']
    g.s.CLEANUP_SEC = config['cleanup']
    g.CLEANUP_INTERVAL = config['interval']
    g.REAP_SEC = config['reap']
    g.MARGIN_SEC = config['margin']
    g.CONTROLLER_GRACE = config['grace']
    if config.get('budget'):
        g.budget = lambda scenario: config['budget']
    g.GUARDIAN_COMMAND = [sys.executable, str(HARNESS), 'guardian', str(config_path)]
    return config


def open_fds():
    count = 0
    for fd in range(3, 256):
        try:
            os.fstat(fd)
            count += 1
        except OSError:
            pass
    return count


def child(root, mode):
    root = Path(root)
    provider = FileProvider(root)
    app = os.environ['GYMHUB_MODAL_APP_ID']
    (root / 'child-env.json').write_text(json.dumps({
        'env': {key: os.environ.get(key) for key in CHILD_ENV}, 'extra_fds': open_fds(),
        'same_group_as_launcher': os.getpgrp() == os.getppid(),
        'modal_context': provider.context}))
    record_pid(root, 'child')
    record_pid(root, 'launcher', os.getppid())
    if mode == 'flood':
        sys.stdout.write('x' * 100_000)
        sys.stdout.flush()
        time.sleep(60)
        return 0
    provider.tick(app, 'tick', create=True)
    if mode == 'ok':
        print('ok', flush=True)
        return 0
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    if mode in ('grandchild', 'escape'):
        subprocess.Popen([sys.executable, str(HARNESS), 'grandchild', str(root), mode],
                         start_new_session=mode == 'escape')
    while True:
        provider.tick(app, 'tick')
        time.sleep(0.05)


def grandchild(root, kind):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    record_pid(root, kind)
    provider = FileProvider(root)
    while True:
        if kind == 'grandchild':
            provider.tick(os.environ['GYMHUB_MODAL_APP_ID'], 'gtick')
        time.sleep(0.05)


def main(argv):
    if argv[0] == '--gym':
        return child(argv[1], argv[3])
    if argv[0] == 'grandchild':
        return grandchild(argv[1], argv[2])
    g = load_guardian()
    config = configure(g, argv[1])
    record_pid(config['root'], argv[0])
    if argv[0] == 'guardian':
        return g.main(argv[2:], provider_factory=lambda: FileProvider(config['root']))
    if config.get('inherit_alarm'):
        signal.signal(signal.SIGALRM, signal.SIG_IGN)
        signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
    report = asyncio.run(g.supervise_guarded('agent', config['run'], configuration=config.get('configuration')))
    (Path(config['root']) / 'controller-report.json').write_text(json.dumps(report))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
