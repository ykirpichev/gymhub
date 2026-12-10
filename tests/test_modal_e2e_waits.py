"""Harness failures are bounded without a board, provider, credentials or terminal."""
import asyncio
import importlib.util
from pathlib import Path
import sys
import threading
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'examples/modal-spike/agent_e2e.py'
spec = importlib.util.spec_from_file_location('modal_e2e_waits', SCRIPT)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class Clock:
    def __init__(self):
        self.now = 0
        self.sleeps = []

    def read(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


def test_poll_stops_at_deadline_without_extra_probe():
    clock, calls = Clock(), []
    with pytest.raises(TimeoutError, match='readiness timed out'):
        runner.wait_until(lambda: calls.append(clock.now), timeout=1, interval=0.4,
                          label='readiness', clock=clock.read, sleep=clock.sleep)
    assert calls == [0, 0.4, 0.8]
    assert clock.now == 1 and clock.sleeps[-1] == pytest.approx(0.2)


def test_poll_rejects_late_success():
    clock = Clock()
    def slow():
        clock.now = 2
        return {'ready': True}
    with pytest.raises(TimeoutError):
        runner.wait_until(slow, timeout=1, label='readiness', clock=clock.read, sleep=clock.sleep)
    assert clock.sleeps == []


def test_poll_returns_ready_value_and_does_not_retry_errors():
    clock = Clock()
    value = {'ready': True}
    assert runner.wait_until(lambda: value, timeout=1, label='ready', clock=clock.read,
                             sleep=clock.sleep) is value
    def broken():
        raise ValueError('broken')
    with pytest.raises(ValueError, match='broken'):
        runner.wait_until(broken, timeout=1, label='ready', clock=clock.read, sleep=clock.sleep)
    assert not clock.sleeps


@pytest.mark.parametrize('verdict,states', [
    (False, [{'state': 'queued'}, {'state': 'provisioning'}, {'state': 'ready'}]),
    (True, [{'state': 'verifying'}, {'state': 'done', 'result': {'reward': 0}}]),
    (True, [{'state': 'verifying'}, {'state': 'failed'}]),
    (False, [{'state': 'expired'}]),
])
def test_session_polls_choose_terminal_state(monkeypatch, verdict, states):
    clock, actual, calls = Clock(), runner.wait_until, []
    def wait(probe, **kwargs):
        assert kwargs['timeout'] == (runner.VERDICT_SEC if verdict else runner.WORKSPACE_READY_SEC)
        return actual(probe, **kwargs, clock=clock.read, sleep=clock.sleep)
    monkeypatch.setattr(runner, 'wait_until', wait)
    queue = iter(states)
    def call(method, path):
        calls.append((method, path))
        return {'session': next(queue)}
    assert runner.wait_session(SimpleNamespace(call=call), 'test', verdict=verdict) == states[-1]
    assert calls == [('GET', '/api/env/sessions/test')] * len(states)


class Socket:
    def __init__(self, messages):
        self.messages = iter(messages)
        self.sent = []
        self.closed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        self.closed = True

    async def send(self, message):
        self.sent.append(message)

    async def recv(self):
        return next(self.messages)


def connect(monkeypatch, sock):
    def factory(url, **kwargs):
        assert url == 'wss://example.invalid/ws'
        assert kwargs['max_size'] == 64 * 1024
        assert kwargs['max_queue'] == 16 and kwargs['close_timeout'] == 5
        return sock
    monkeypatch.setitem(sys.modules, 'websockets', SimpleNamespace(connect=factory))


def test_terminal_marker_can_span_frames(monkeypatch):
    sock = Socket([b'0prompt', b'0hello DONE0-', b'01000'])
    connect(monkeypatch, sock)
    out = asyncio.run(runner.type_lines('https://example.invalid', ['echo hello']))
    assert out == 'prompthello DONE0-1000' and sock.closed
    assert len(sock.sent) == 2


@pytest.mark.parametrize('prefix', [b'0', b'1'])
def test_terminal_output_and_control_floods_exhaust_allowance(monkeypatch, prefix):
    sock = Socket([b'0prompt', prefix + b'x' * 20])
    connect(monkeypatch, sock)
    monkeypatch.setattr(runner, 'TERMINAL_TOTAL_BYTES', 20)
    with pytest.raises(RuntimeError, match='terminal output exceeds limit'):
        asyncio.run(runner.type_lines('https://example.invalid', ['echo test']))
    assert sock.closed


def test_busy_terminal_without_marker_expires(monkeypatch):
    clock = Clock()
    sock = Socket([b'0prompt'])
    async def recv():
        clock.now += 1
        return b'0noise'
    sock.recv = recv
    connect(monkeypatch, sock)
    monkeypatch.setattr(runner, 'time', SimpleNamespace(monotonic=clock.read))
    monkeypatch.setattr(runner, 'TERMINAL_MARKER_SEC', 2)
    with pytest.raises(TimeoutError):
        asyncio.run(runner.type_lines('https://example.invalid', ['echo test']))
    assert sock.closed and clock.now <= 3


def test_terminal_total_deadline_covers_stalled_send(monkeypatch):
    sock = Socket([])
    async def send(message):
        await asyncio.Future()
    sock.send = send
    connect(monkeypatch, sock)
    monkeypatch.setattr(runner, 'TERMINAL_TOTAL_SEC', 0.01)
    with pytest.raises(TimeoutError):
        asyncio.run(runner.type_lines('https://example.invalid', []))
    assert sock.closed


def test_stopped_actor_cannot_start_an_http_request(monkeypatch):
    stop = threading.Event()
    stop.set()
    def forbidden(*args, **kwargs):
        pytest.fail('network request after stop')
    monkeypatch.setattr(runner.urllib.request, 'urlopen', forbidden)
    with pytest.raises(RuntimeError, match='actor stopped'):
        runner.Http('http://example.invalid', stop=stop).call('POST', '/submit', {})


def test_http_body_read_is_capped(monkeypatch):
    class Reply:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def read(self, size):
            assert size == runner.HTTP_RESPONSE_BYTES + 1
            return b'x' * size
    monkeypatch.setattr(runner.urllib.request, 'urlopen', lambda *a, **kw: Reply())
    with pytest.raises(RuntimeError, match='response exceeds limit'):
        runner.Http('http://example.invalid').call('GET', '/test')


@pytest.mark.parametrize('unfinished', [False, True])
def test_team_actors_share_one_join_allowance(unfinished):
    clock, stop, waits = Clock(), threading.Event(), []
    def first_join(timeout):
        waits.append(timeout)
        clock.now += 40
    def second_join(timeout):
        waits.append(timeout)
        clock.now += timeout
    workers = [SimpleNamespace(join=first_join, is_alive=lambda: False),
               SimpleNamespace(join=second_join, is_alive=lambda: unfinished)]
    if unfinished:
        with pytest.raises(TimeoutError, match='agents did not finish'):
            runner.finish_actors(workers, stop, clock=clock.read)
    else:
        runner.finish_actors(workers, stop, clock=clock.read)
    assert waits == [60, 20] and stop.is_set() is unfinished


def test_silent_terminal_times_out_and_closes(monkeypatch):
    sock = Socket([])
    async def recv():
        await asyncio.Future()
    sock.recv = recv
    connect(monkeypatch, sock)
    monkeypatch.setattr(runner, 'TERMINAL_MARKER_SEC', 0.01)
    with pytest.raises(TimeoutError):
        asyncio.run(runner.type_lines('https://example.invalid', []))
    assert sock.closed



def test_terminal_rejects_marker_returned_after_deadline(monkeypatch):
    clock, sock = Clock(), Socket([])
    async def recv():
        clock.now += 2
        return b'0prompt'
    sock.recv = recv
    connect(monkeypatch, sock)
    monkeypatch.setattr(runner, 'time', SimpleNamespace(monotonic=clock.read))
    monkeypatch.setattr(runner, 'TERMINAL_MARKER_SEC', 1)
    with pytest.raises(TimeoutError):
        asyncio.run(runner.type_lines('https://example.invalid', []))
    assert sock.closed
