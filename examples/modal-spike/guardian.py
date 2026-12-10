"""Guarded isolated staging runs: a detached guardian owns the app and the creator process.

Importable preparation, not a workflow, CLI or spend approval. `supervise_guarded(scenario,
directory, configuration=...)` is the caller API. It creates a new private directory and starts one guardian process
in a new session. The caller keeps only the write end of a lifeline pipe and makes no provider
calls. The guardian holds an exclusive run lock for its whole life. It writes a private journal and
performs every provider operation. It runs the fixed profile script through `lifeline_launcher.py`,
then stops that script and cleans up the one app it created. `recover(provider, directory)` finishes
cleanup from the journal once the run lock is free. It refuses to act, with no provider call, while
the guardian or a trusted creator process (launcher or script) still holds the lock.

What each failure leaves behind:
  caller exits, is killed (even SIGKILL) or cancels: the lifeline reaches EOF. The guardian stops
      the creator, cleans up and writes result.json. No caller remains to read it; use read_result.
  guardian SIGTERM: the same path, labelled guardian_signal.
  guardian SIGKILL, or its kernel-enforced budget (SIGALRM): no cleanup runs. The launcher's
      lifeline closes, so the launcher SIGKILLs the creator's process group. Provider cleanup is
      unverified until recover() succeeds.
  whole runner, container/cgroup or host lost: nothing local survives. Only the provider-side
      sandbox lifetimes bound the run. This guardian is not a defence against that.

Deadlines. The guardian sets an ITIMER_REAL budget at startup. SIGALRM has no handler, so the
kernel terminates the guardian even if the interpreter or SDK stalls; the lifeline then stops the
creator. Every other deadline (RPCs, child runtime, cleanup) is cooperative asyncio. An SDK call
that blocks the event loop can only be stopped by that budget. The caller enforces budget plus a
grace by SIGKILLing the guardian; that bound holds only while the caller lives.
"""
from __future__ import annotations

import asyncio
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
import uuid

HERE = Path(__file__).resolve().parent
LAUNCHER = HERE / 'lifeline_launcher.py'


def _load_supervisor():
    # Loaded by path: the guardian runs with -I, so its own directory is not on sys.path.
    spec = importlib.util.spec_from_file_location('modal_staging_supervisor', HERE / 'supervisor.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


s = _load_supervisor()

# Fixed internal entry point; the scenario and directory are appended. Not a user-facing CLI.
GUARDIAN_COMMAND = [sys.executable, '-I', str(Path(__file__).resolve())]
REAP_SEC = 10          # local termination must be confirmed within this
MARGIN_SEC = 20
CONTROLLER_GRACE = 10  # the caller waits this long past the guardian's own budget
CLEANUP_INTERVAL = 1
MAX_JOURNAL = 64 * 1024
MAX_RESULT = 4096
JOURNAL, LOCK, RESULT = 'journal.private', 'run.lock', 'result.json'
NOT_VERIFIED = {'state': 'not_verified', 'samples': None, 'live': None}
RUN_CODES = ('setup_failed', 'exited', 'runner_failed', 'runner_timeout', 'runner_aborted', 'unknown')
LOCAL_STATES = ('confirmed', 'not_confirmed', 'not_started')
TERMINATIONS = ('none', 'controller_lost', 'guardian_signal', 'guardian_deadline', 'guardian_failed')
RECOVERY = ('cleaned', 'cleaned_unjournaled', 'no_journal', 'no_owned_app', 'unresolved',
            'refused_run_active', 'refused_journal_invalid', 'refused_identity_mismatch',
            'refused_directory', 'refused_context')


def budget(scenario):
    """Seconds the guardian may live: setup RPCs, profile runtime, reaping, cleanup and a margin."""
    return 5 * s.RPC_SEC + s.PROFILES[scenario][3] + 2 * REAP_SEC + s.CLEANUP_SEC + MARGIN_SEC


# --- Journal ---------------------------------------------------------------------------------
# One canonical JSON line per record, fsynced, hash-chained, in a fixed order. Any deviation,
# truncation or oversize makes the whole journal invalid; recovery then refuses (fail closed).

class JournalError(Exception):
    pass


_NAME = re.compile(r'gymhub-staging-[0-9a-f]{32}')
_SEED = 'gymhub-staging-journal-v1'
_TRANSITIONS = {
    'start': {'context': 'configured', 'name': 'named'},
    'configured': {'name': 'named'},
    'named': {'absent': 'absent', 'collision': 'foreign'},
    'absent': {'create': 'creating'},
    'creating': {'confirmed': 'confirmed', 'reconciled': 'reconciled', 'mismatch': 'mismatch',
                 'unresolved': 'creating'},
    'confirmed': {'launch': 'launched', 'cleanup': 'confirmed'},
    'launched': {'reaped': 'reaped', 'cleanup': 'launched'},
    'reaped': {'cleanup': 'reaped'},
    'reconciled': {'cleanup': 'reconciled'},
    'mismatch': {},
    'foreign': {},
}


def _configuration(value):
    if type(value) is not dict or set(value) != {'profile', 'environment', 'app_name'}:
        raise ValueError('expected explicit staging profile, environment and app name')
    context = s.staging_context(value['profile'], value['environment'])
    if type(value['app_name']) is not str or _NAME.fullmatch(value['app_name']) is None:
        raise ValueError('invalid preallocated staging app name')
    return {**context, 'app_name': value['app_name']}


def _value_ok(event, value):
    if event == 'context':
        try:
            return (type(value) is dict and set(value) == {'profile', 'environment'}
                    and value == s.staging_context(value['profile'], value['environment']))
        except ValueError:
            return False
    if event == 'name':
        return type(value) is str and _NAME.fullmatch(value) is not None
    if event in ('confirmed', 'reconciled'):
        try:
            s.app_id(value)
            return True
        except ValueError:
            return False
    if event == 'cleanup':
        return value in ('observed_empty', 'not_verified')
    if event == 'reaped':
        return value in ('confirmed', 'not_confirmed')
    if event == 'abort':
        return value in TERMINATIONS[1:]
    return value is None


def _line(n, event, value, prev):
    digest = hashlib.sha256(json.dumps([prev, n, event, value], sort_keys=True).encode()).hexdigest()[:16]
    text = json.dumps({'n': n, 'e': event, 'v': value, 'h': digest}, sort_keys=True, separators=(',', ':'))
    return (text + '\n').encode(), digest


def _private_file(fd):
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o777 != 0o600:
        raise JournalError('journal file is not private')
    return info


class Journal:
    def __init__(self, fd):
        self.fd, self.state, self.n, self.prev, self.size = fd, 'start', 0, _SEED, 0
        self.name = self.identity = self.context = None

    def _advance(self, event, value):
        if event == 'abort' and self.state != 'start':
            nxt = self.state
        else:
            nxt = _TRANSITIONS[self.state].get(event)
        if nxt is None or not _value_ok(event, value):
            raise JournalError('invalid journal transition')
        if event == 'context':
            self.context = dict(value)
        elif event == 'name':
            self.name = value
        elif event in ('confirmed', 'reconciled'):
            self.identity = value
        self.state = nxt

    @classmethod
    def create(cls, directory):
        return cls(os.open(Path(directory) / JOURNAL, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND
                           | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600))

    @classmethod
    def load(cls, directory):
        """Parse and verify the whole journal; FileNotFoundError when there is none."""
        fd = os.open(Path(directory) / JOURNAL, os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC)
        journal = cls(fd)
        try:
            if _private_file(fd).st_size > MAX_JOURNAL:
                raise JournalError('oversized journal')
            data = os.pread(fd, MAX_JOURNAL + 1, 0)
            if not data or len(data) > MAX_JOURNAL or not data.endswith(b'\n'):
                raise JournalError('empty or truncated journal')
            for raw in data.split(b'\n')[:-1]:
                try:
                    record = json.loads(raw)
                except (ValueError, RecursionError):
                    raise JournalError('corrupt journal') from None
                if type(record) is not dict or set(record) != {'n', 'e', 'v', 'h'} or type(record['e']) is not str:
                    raise JournalError('corrupt journal')
                expected, digest = _line(journal.n, record['e'], record['v'], journal.prev)
                if raw + b'\n' != expected:
                    raise JournalError('journal chain mismatch')
                journal._advance(record['e'], record['v'])
                journal.n, journal.prev = journal.n + 1, digest
            journal.size = len(data)
        except BaseException:
            os.close(fd)
            raise
        return journal

    def append(self, event, value=None):
        """Validate, write and fsync one record before returning (never on a hard-deadline path)."""
        line, digest = _line(self.n, event, value, self.prev)
        if self.size + len(line) > MAX_JOURNAL:
            raise JournalError('journal limit')
        state = (self.state, self.name, self.identity, self.context)
        self._advance(event, value)
        try:
            if os.write(self.fd, line) != len(line):
                raise JournalError('short journal write')
            os.fsync(self.fd)
        except BaseException:
            self.state, self.name, self.identity, self.context = state
            self.size = MAX_JOURNAL  # a partial write invalidates the file; refuse further appends
            raise
        self.n, self.prev, self.size = self.n + 1, digest, self.size + len(line)

    def close(self):
        os.close(self.fd)


# --- Shared helpers --------------------------------------------------------------------------

def _private_dir(directory, *, empty):
    info = os.lstat(directory)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o777 != 0o700:
        raise ValueError('run directory is not private')
    if empty and any(os.scandir(directory)):
        raise ValueError('run directory is not fresh')


def _lock(directory):
    """Nonblocking exclusive run lock, or None while a guardian or trusted creator holds it."""
    fd = os.open(Path(directory) / LOCK, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError('run lock is not a file')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    except BaseException:
        os.close(fd)
        raise
    return fd


def _write_private(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)


async def _rpc(awaitable):
    return await asyncio.wait_for(awaitable, timeout=s.RPC_SEC)


async def _reconcile(provider, name):
    """Our app after an ambiguous create: only two equal lookups of the preflight-absent name."""
    try:
        first = await _rpc(provider.find(name))
        second = await _rpc(provider.find(name))
        if first is not None and first == second:
            return s.app_id(first)
    except Exception:
        pass
    return None


async def _cleanup(provider, identity):
    return await s.cleanup(provider, identity, timeout=s.CLEANUP_SEC, interval=CLEANUP_INTERVAL)


def _cleanup_ok(value):
    if type(value) is not dict or set(value) != {'state', 'samples', 'live'}:
        return False
    if value['state'] == 'observed_empty':
        return type(value['samples']) is int and 2 <= value['samples'] <= s.MAX_INVENTORY and value['live'] == 0 \
            and type(value['live']) is int
    return value == NOT_VERIFIED


def _report(scenario, run, local, cleaned, termination, journal):
    passed = (run == {'code': 'exited', 'exit_code': 0} and local == 'confirmed'
              and cleaned['state'] == 'observed_empty' and termination == 'none' and journal == 'ok')
    return {'schema': 2, 'scenario': scenario, 'runner': run, 'local_termination': local,
            'cleanup': cleaned, 'termination': termination, 'journal': journal,
            'process_and_cleanup_passed': passed, 'actual_provider_usd': None}


def _valid_report(report):
    if type(report) is not dict or set(report) != {'schema', 'scenario', 'runner', 'local_termination', 'cleanup',
                                                   'termination', 'journal', 'process_and_cleanup_passed',
                                                   'actual_provider_usd'}:
        return False
    run = report['runner']
    if (type(report['schema']) is not int or report['schema'] != 2
            or type(report['scenario']) is not str or report['scenario'] not in s.PROFILES
            or type(report['process_and_cleanup_passed']) is not bool or type(run) is not dict
            or set(run) != {'code', 'exit_code'} or run['code'] not in RUN_CODES
            or not (run['exit_code'] is None or (type(run['exit_code']) is int and -128 <= run['exit_code'] <= 255))
            or report['local_termination'] not in LOCAL_STATES or report['termination'] not in TERMINATIONS
            or report['journal'] not in ('ok', 'failed', 'unknown') or not _cleanup_ok(report['cleanup'])
            or report['actual_provider_usd'] is not None):
        return False
    return report == _report(report['scenario'], run, report['local_termination'], report['cleanup'],
                             report['termination'], report['journal'])


def read_result(directory):
    """The guardian's validated public report, or None when missing, oversized or malformed."""
    try:
        fd = os.open(Path(directory) / RESULT, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError:
        return None
    try:
        with os.fdopen(fd, 'rb') as file:
            if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
                return None
            data = file.read(MAX_RESULT + 1)
        report = json.loads(data) if len(data) <= MAX_RESULT else None
    except (OSError, ValueError, RecursionError):
        return None
    return report if _valid_report(report) else None


# --- Guardian process --------------------------------------------------------------------------

class _Abort(Exception):
    pass


async def _abortable(awaitable, abort):
    task = asyncio.ensure_future(awaitable)
    waiter = asyncio.ensure_future(abort.wait())
    try:
        await asyncio.wait({task, waiter}, return_when=asyncio.FIRST_COMPLETED)
    finally:
        waiter.cancel()
    if task.done():
        return task.result()
    task.cancel()
    await asyncio.wait({task}, timeout=1)
    raise _Abort()


async def _run_creator(scenario, identity, directory, lock_fd, abort):
    """Run the fixed script under the launcher; always stop its process group before returning.

    Returns (runner result, local termination). 'confirmed' means: the launcher was reaped, its
    process group no longer exists, and the captured output pipe reached EOF, so no process still
    holds it. A descendant that left the group and closed that pipe cannot be detected here.
    """
    loop = asyncio.get_running_loop()
    seconds = s.PROFILES[scenario][3]
    env = s.child_env(scenario, identity, directory)
    log = os.open(directory / 'runner.raw.log',
                  os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    r_life, w_life = os.pipe()
    r_stat, w_stat = os.pipe()
    r_log, w_log = os.pipe()
    try:
        proc = subprocess.Popen(
            [sys.executable, '-I', str(LAUNCHER), str(r_life), str(w_stat), str(lock_fd),
             *s.child_args(scenario, directory)],
            stdin=subprocess.DEVNULL, stdout=w_log, stderr=w_log, env=env,
            pass_fds=(r_life, w_stat, lock_fd), start_new_session=True)
    except OSError:
        for fd in (log, r_life, w_life, r_stat, w_stat, r_log, w_log):
            os.close(fd)
        return {'code': 'runner_failed', 'exit_code': None}, 'confirmed'
    out = {'size': 0, 'eof': False, 'flood': False, 'status': b'', 'status_eof': False}
    settled = loop.create_future()

    def settle(label):
        if not settled.done():
            settled.set_result(label)

    def on_log():
        try:
            chunk = os.read(r_log, 64 * 1024)
        except BlockingIOError:
            return
        except OSError:
            settle('lost')
            return
        if not chunk:
            out['eof'] = True
            loop.remove_reader(r_log)
            if out['status_eof']:
                settle('exited')
            return
        if out['flood']:
            return  # keep draining (discarding) so EOF stays observable
        if out['size'] + len(chunk) > s.MAX_LOG_BYTES:
            out['flood'] = True
            settle('flood')
            return
        view = memoryview(chunk)
        try:
            while view:
                written = os.write(log, view)
                if written <= 0:
                    raise OSError('short log write')
                view = view[written:]
        except OSError:
            out['flood'] = True  # discard later output while awaiting termination
            settle('lost')
            return
        out['size'] += len(chunk)

    def on_status():
        try:
            chunk = os.read(r_stat, 64)
        except BlockingIOError:
            return
        except OSError:
            settle('lost')
            return
        if chunk and len(out['status']) < 32:
            out['status'] += chunk
            return
        loop.remove_reader(r_stat)
        out['status_eof'] = True
        if not chunk and re.fullmatch(rb'-?[0-9]{1,3}\n', out['status']):
            if out['eof']:
                settle('exited')
        else:
            settle('lost')

    run = {'code': 'runner_failed', 'exit_code': None}
    local = 'not_confirmed'
    aborted = asyncio.ensure_future(abort.wait())
    try:
        for fd in (r_life, w_stat, w_log):
            os.close(fd)
        os.set_blocking(r_log, False)
        os.set_blocking(r_stat, False)
        loop.add_reader(r_log, on_log)
        loop.add_reader(r_stat, on_status)
        done, _ = await asyncio.wait({settled, aborted}, timeout=seconds, return_when=asyncio.FIRST_COMPLETED)
        if settled in done and settled.result() == 'exited':
            code = int(out['status'])
            run = {'code': 'exited', 'exit_code': code if -128 <= code <= 255 else None}
        elif settled in done:
            run = {'code': 'runner_failed', 'exit_code': None}
        elif aborted in done:
            run = {'code': 'runner_aborted', 'exit_code': None}
        else:
            run = {'code': 'runner_timeout', 'exit_code': None}
    finally:
        aborted.cancel()
        local = await _terminate(proc, w_life, out)
        for fd in (r_log, r_stat):
            loop.remove_reader(fd)
            os.close(fd)
        os.close(log)
    return run, local


async def _terminate(proc, w_life, out):
    """Close the lifeline (the launcher SIGKILLs its group), SIGKILL the group, then confirm."""
    os.close(w_life)
    try:
        # The launcher is not reaped yet, so its pid still reserves this process group id.
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    end = time.monotonic() + REAP_SEC
    while proc.poll() is None and time.monotonic() < end:
        await asyncio.sleep(0.02)
    gone = False
    while proc.returncode is not None and time.monotonic() < end:
        try:
            os.killpg(proc.pid, 0)
        except ProcessLookupError:
            gone = True
            break
        except PermissionError:
            pass
        await asyncio.sleep(0.02)
    while not out['eof'] and time.monotonic() < end:
        await asyncio.sleep(0.02)
    return 'confirmed' if proc.returncode is not None and gone and out['eof'] else 'not_confirmed'


async def _guard(provider_factory, scenario, directory, lock_fd, configuration=None):
    loop = asyncio.get_running_loop()
    abort = asyncio.Event()
    reason = []

    def lost(label):
        if not reason:
            reason.append(label)
        abort.set()

    def on_lifeline():
        try:
            os.read(0, 64)
        except BlockingIOError:
            return
        except OSError:
            pass
        loop.remove_reader(0)
        lost('controller_lost')  # EOF or any byte: the protocol never writes to the lifeline

    os.set_blocking(0, False)
    loop.add_reader(0, on_lifeline)
    loop.add_signal_handler(signal.SIGTERM, lost, 'guardian_signal')

    run = {'code': 'setup_failed', 'exit_code': None}
    local, cleaned, journal_state = 'not_started', NOT_VERIFIED, 'ok'
    identity = journal = provider = None
    try:
        provider = provider_factory()
        journal = Journal.create(directory)
        if configuration is not None:
            context = {key: configuration[key] for key in ('profile', 'environment')}
            if getattr(provider, 'context', None) != context:
                raise ValueError('provider context differs from staging configuration')
            journal.append('context', context)
        name = configuration['app_name'] if configuration else 'gymhub-staging-' + uuid.uuid4().hex
        journal.append('name', name)
        _write_private(directory / 'app-name.private', (name + '\n').encode())
        if abort.is_set():
            raise _Abort()
        # Never touch an app that already exists under this name.
        if await _abortable(_rpc(provider.find(name)), abort) is not None:
            journal.append('collision')
            raise _Abort()
        journal.append('absent')
        if abort.is_set():
            raise _Abort()
        journal.append('create')  # durable before the provider can create anything
        try:
            candidate = s.app_id(await _abortable(_rpc(provider.create(name)), abort))
        except Exception:
            # Ambiguous: reconcile only by the unique preflight-absent name. No child on this path.
            found = await _reconcile(provider, name)
            if found is not None:
                identity = found
                journal.append('reconciled', found)
            else:
                journal.append('unresolved')
            raise _Abort()
        try:
            confirmed = await _rpc(provider.find(name))
        except Exception:
            journal.append('unresolved')  # recover() may later reconcile by name
            raise _Abort()
        if confirmed is None:
            journal.append('unresolved')  # absence may be propagation lag, not a foreign identity
            raise _Abort()
        if confirmed != candidate:
            journal.append('mismatch')  # never stop an identity we cannot attribute
            raise _Abort()
        identity = candidate
        _write_private(directory / 'app-id.private', (identity + '\n').encode())
        journal.append('confirmed', identity)
        if abort.is_set():
            raise _Abort()
        journal.append('launch')
        local = 'not_confirmed'
        run, local = await _run_creator(scenario, identity, directory, lock_fd, abort)
        journal.append('reaped', local)
    except Exception as error:
        if not isinstance(error, _Abort):
            journal_state = 'failed'
    # The creator has been stopped (or never started) before any cleanup.
    if identity is not None:
        cleaned = await _cleanup(provider, identity)
        try:
            journal.append('cleanup', cleaned['state'])
        except Exception:
            journal_state = 'failed'
    termination = reason[0] if reason else 'none'
    if reason and journal is not None:
        try:
            journal.append('abort', termination)
        except Exception:
            journal_state = 'failed'
    if journal is None:
        journal_state = 'failed'
    report = _report(scenario, run, local, cleaned, termination, journal_state)
    tmp = directory / '.result.tmp'
    _write_private(tmp, json.dumps(report).encode())
    os.replace(tmp, directory / RESULT)
    return report


def main(argv, provider_factory=None):
    """Internal guardian entry point. Refuses unless started by supervise_guarded's handshake."""
    sys.dont_write_bytecode = True
    if len(argv) not in (2, 5) or argv[0] not in s.PROFILES:
        return 2
    try:
        configuration = _configuration(dict(zip(('profile', 'environment', 'app_name'), argv[2:]))) if len(argv) == 5 else None
    except ValueError:
        return 2
    if configuration is None and provider_factory is None:
        return 2  # real providers require explicit configuration; no ambient default
    if configuration is not None:
        os.environ['MODAL_PROFILE'] = configuration['profile']
        os.environ['MODAL_ENVIRONMENT'] = configuration['environment']
    scenario, directory = argv[0], Path(argv[1])
    # Kernel-enforced bound first: SIGALRM's default action ends this process however it stalls.
    signal.signal(signal.SIGALRM, signal.SIG_DFL)  # ignored dispositions survive exec
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})
    signal.setitimer(signal.ITIMER_REAL, budget(scenario))
    for sig in (signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, signal.SIG_IGN)
    try:
        if not stat.S_ISFIFO(os.fstat(0).st_mode) or os.isatty(0):
            return 2  # the inherited lifeline is required
        _private_dir(directory, empty=True)
        lock_fd = _lock(directory)
    except (OSError, ValueError):
        return 2
    if lock_fd is None:
        return 3
    factory = provider_factory or (lambda: s.ModalProvider(profile=configuration['profile'], environment=configuration['environment']))
    asyncio.run(_guard(factory, scenario, directory, lock_fd, configuration))
    return 0


# --- Caller API ----------------------------------------------------------------------------------

async def supervise_guarded(scenario, directory, *, configuration=None):
    """Run one fixed scenario under a detached guardian; return its public report.

    Production requires explicit profile/environment/app_name configuration. Retain the preallocated
    name and context privately off-host before launch; this API does not perform that retention.
    Requires prior approval of the configuration and spending envelope; importing or calling this
    grants none. The caller makes no provider call. If this coroutine is cancelled or the caller
    dies, the lifeline closes and the guardian stops the creator and cleans up on its own; the
    report is then only in `directory` (read_result). A report without `process_and_cleanup_passed`
    means recover() is the next step. The report holds fixed labels and counts only.
    """
    if scenario not in s.PROFILES:
        raise ValueError('unknown staging scenario')
    configuration = _configuration(configuration) if configuration is not None else None
    configured_args = [configuration[key] for key in ('profile', 'environment', 'app_name')] if configuration else []
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    os.chmod(directory, 0o700)
    deadline = time.monotonic() + budget(scenario) + CONTROLLER_GRACE
    read, write = os.pipe()
    try:
        try:
            proc = subprocess.Popen([*GUARDIAN_COMMAND, scenario, str(directory), *configured_args], stdin=read,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    start_new_session=True)
        finally:
            os.close(read)
        while proc.poll() is None and time.monotonic() < deadline:
            await asyncio.sleep(0.05)
        enforced = proc.returncode is None
        if enforced:
            proc.kill()  # the guardian's lifeline to the launcher closes with it
            end = time.monotonic() + 5
            while proc.poll() is None and time.monotonic() < end:
                await asyncio.sleep(0.05)
    finally:
        os.close(write)
    report = read_result(directory)
    if report is not None:
        return report
    code = proc.returncode
    if enforced or code == -signal.SIGALRM:
        termination = 'guardian_deadline'
    elif code is not None and code < 0:
        termination = 'guardian_signal'
    else:
        termination = 'guardian_failed'
    return _report(scenario, {'code': 'unknown', 'exit_code': None}, 'not_confirmed', NOT_VERIFIED,
                   termination, 'unknown')


async def recover(provider, directory):
    """Finish cleanup from the journal, idempotently. Never acts while the run lock is held.

    The lock is taken before any provider operation in every journal phase. It is free only when
    the guardian, launcher and script have all exited; escaped descendants are not covered. With
    no journal, a name collision, or an unstarted create, nothing is touched. An ambiguous create is
    reconciled only by two equal lookups of its preflight-absent name. An identity mismatch or an
    invalid journal is refused for manual recovery (app-name.private / app-id.private).
    """
    directory = Path(directory)

    def result(label, cleaned=NOT_VERIFIED):
        return {'schema': 2, 'recovery': label, 'cleanup': cleaned}
    try:
        _private_dir(directory, empty=False)
        lock_fd = _lock(directory)
    except (OSError, ValueError):
        return result('refused_directory')
    if lock_fd is None:
        return result('refused_run_active')
    try:
        try:
            journal = Journal.load(directory)
        except FileNotFoundError:
            return result('no_journal')
        except (JournalError, OSError):
            return result('refused_journal_invalid')
        try:
            if journal.context is not None and getattr(provider, 'context', None) != journal.context:
                return result('refused_context')
            if journal.context is None and isinstance(provider, s.ModalProvider):
                return result('refused_context')
            if journal.state in ('configured', 'named', 'absent', 'foreign'):
                return result('no_owned_app')
            if journal.state == 'mismatch':
                return result('refused_identity_mismatch')
            identity = journal.identity
            if journal.state == 'creating':
                identity = await _reconcile(provider, journal.name)
                try:
                    journal.append(*(('reconciled', identity) if identity else ('unresolved',)))
                except (JournalError, OSError):
                    pass  # still stop a reconciled app; the result below says it is unjournaled
                if identity is None:
                    return result('unresolved')
            cleaned = await _cleanup(provider, identity)
            try:
                journal.append('cleanup', cleaned['state'])
            except (JournalError, OSError):
                return result('cleaned_unjournaled', cleaned)
            return result('cleaned', cleaned)
        finally:
            journal.close()
    finally:
        os.close(lock_fd)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
