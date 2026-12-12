"""Fixed limits for the single child process of an approved isolated staging run.

Task hosts can cap CPU and memory independently of staging allowances. An isolated run
must specify both an app and a profile. The first valid binding is pinned for this process, and every provider creation attempt
consumes a slot before the RPC (including ambiguous failures). This is a local call bound, not a
provider billing meter or a distributed quota: no process restarts under the same app are allowed.
"""
from __future__ import annotations

import math
import os
import re
import threading
from types import MappingProxyType

PROFILES = MappingProxyType({
    'agent-v1': MappingProxyType({'cpu': 1, 'memory': 2048, 'timeout': 1830, 'creates': 4}),
    'team-v1': MappingProxyType({'cpu': 2, 'memory': 4096, 'timeout': 5430, 'creates': 16}),
})
_ALLOWED = frozenset({'app', 'image', 'cpu', 'memory', 'timeout', 'idle_timeout', 'tags',
                      'encrypted_ports', 'block_network', 'outbound_policy', 'outbound_cidr_allowlist'})
_lock = threading.Lock()
_binding = None
_calls = 0


class StagingLimitError(RuntimeError):
    """Refuse before a provider creation when the fixed staging envelope cannot be enforced."""


def context():
    """Validate and pin (immutable app ID, fixed profile), or return None for an ordinary host."""
    global _binding
    identity, profile = os.environ.get('GYMHUB_MODAL_APP_ID'), os.environ.get('GYMHUB_STAGING_PROFILE')
    with _lock:
        if identity is None and profile is None:
            if _binding is not None:
                raise StagingLimitError('cannot remove an active staging binding')
            return None
        if (type(identity) is not str or not re.fullmatch(r'ap-[A-Za-z0-9]{1,100}', identity)
                or profile not in PROFILES):
            raise StagingLimitError('isolated staging requires a valid app ID and fixed profile')
        binding = (identity, profile)
        if _binding is not None and _binding != binding:
            raise StagingLimitError('cannot change an active staging binding')
        _binding = binding
        return binding


def create(modal, *args, cap_resources: bool = False, **kwargs):
    """Bound resources and reserve one creation attempt before calling the provider.

    CPU and RAM use SDK (request, hard limit) tuples. A requested value beyond the profile is refused,
    never silently truncated. Slots are not refunded on exceptions or sandbox termination.
    """
    global _calls
    binding = context()
    if binding is None and not cap_resources:
        return modal.Sandbox.create(*args, **kwargs)
    cpu, memory, timeout = (kwargs.get(key) for key in ('cpu', 'memory', 'timeout'))
    if (type(cpu) not in (int, float) or not math.isfinite(cpu) or cpu < 0.001
            or type(memory) is not int or memory < 1 or type(timeout) is not int or timeout < 1):
        raise StagingLimitError('invalid bounded sandbox resources')
    bounded = {**kwargs, 'cpu': (cpu, cpu), 'memory': (memory, memory)}
    if binding is None:
        return modal.Sandbox.create(*args, **bounded)
    if set(kwargs) - _ALLOWED:
        raise StagingLimitError('unsupported staging sandbox option')
    identity, profile = binding
    limits = PROFILES[profile]
    if getattr(kwargs.get('app'), 'app_id', None) != identity:
        raise StagingLimitError('sandbox app differs from the isolated binding')
    if cpu > limits['cpu'] or memory > limits['memory'] or timeout > limits['timeout']:
        raise StagingLimitError('sandbox resources exceed the fixed staging profile')
    idle = kwargs.get('idle_timeout')
    if idle is not None and (type(idle) is not int or not 0 < idle <= timeout):
        raise StagingLimitError('invalid staging idle timeout')
    with _lock:
        if _binding != binding or _calls >= limits['creates']:
            raise StagingLimitError('staging creation allowance exhausted')
        _calls += 1
    return modal.Sandbox.create(*args, **bounded)
