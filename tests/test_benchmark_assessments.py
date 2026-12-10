"""Synthetic held-out plans and signed claims: binding, freshness and revocation boundaries."""
import copy
import json
import shutil
import subprocess

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gymhub.envtasks.benchmarks import assessments as a, contracts as c

NOW = 1800000000
SHA = lambda n: 'sha256:' + f'{n:064x}'
TASK = lambda n: 'bt_' + f'{n:064x}'
REF = lambda n: f'{n:032x}'


@pytest.fixture
def example():
    key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))  # public, synthetic test key only
    plan = {'schema': 1, 'kind': 'synthetic_assessment_plan',
            'practice': [{'task_version_id': TASK(1), 'family_digest': SHA(1)}],
            'held_out': [{'task_version_id': TASK(n), 'family_digest': SHA(n)} for n in (2, 3)],
            'resource_policy_digest': SHA(10), 'participation_policy_digest': SHA(11),
            'rubric': {'rule': 'resolved-count@1', 'minimum_resolved': 1,
                       'completion': 'all-planned-tasks', 'calibration': 'uncalibrated'}}
    observations = {'schema': 1, 'kind': 'synthetic_assessment_observations', 'attempts': [
        {'task_version_id': TASK(2), 'attempt_ref': REF(2), 'outcome': 'resolved', 'result_digest': SHA(22)},
        {'task_version_id': TASK(3), 'attempt_ref': REF(3), 'outcome': 'unresolved', 'result_digest': SHA(33)}]}
    metadata = {'key': key, 'issuer': 'fixture-issuer', 'claim_id': REF(100), 'subject_ref': REF(200),
                'issued_at': NOW, 'expires_at': NOW + 3600}
    return key, plan, observations, metadata


def issue(example):
    _, plan, observations, metadata = example
    return a.issue(plan, observations, **metadata)


def verify(example, bundle, **changes):
    key, plan, observations, _ = example
    args = {'key': key.public_key(), 'expected_issuer': 'fixture-issuer', 'expected_claim_id': REF(100),
            'expected_subject_ref': REF(200), 'now': NOW, 'minimum_status_version': 1}
    args.update(changes)
    return a.verify(bundle['claim'], bundle['status'], plan, observations, **args)


def test_claim_binds_declared_plan_capture_and_scope(example):
    bundle = issue(example)
    result = verify(example, bundle)
    assert result['status'] == 'active-as-of' and result['scope'] == 'prototype-only'
    assert result['rubric_met'] is True
    assert result['resolved_rate'] == {'numerator': 1, 'denominator': 2}
    assert result['score'] == {'planned': 2, 'started': 2, 'completed': 2, 'resolved': 1,
                               'infra_errors': 0, 'unfinished': 0, 'not_started': 0}
    assert result['identity_assurance'] == 'unverified' and result['calibration'] == 'uncalibrated'
    assert result['source_authenticity'] == 'not-established'
    text = json.dumps(bundle)
    assert TASK(2) not in text and REF(2) not in text  # capture stays separate, not anonymous


@pytest.mark.parametrize('mode', ['none', 'unfinished', 'infra'])
def test_zero_starts_missing_results_and_infra_are_visible(example, mode):
    rows = example[2]['attempts']
    if mode == 'none':
        rows.clear()
    elif mode == 'unfinished':
        rows[1].update(outcome='unfinished', result_digest=None)
    else:
        rows[1]['outcome'] = 'infra_error'
    result = verify(example, issue(example))
    if mode == 'none':
        assert result['score']['not_started'] == 2 and result['resolved_rate'] is None
        assert result['rubric_met'] is False
    elif mode == 'unfinished':
        assert result['score']['unfinished'] == 1 and result['rubric_met'] is False
        assert result['resolved_rate']['denominator'] == 2
    else:
        assert result['score']['infra_errors'] == 1 and result['resolved_rate']['denominator'] == 2
        assert result['rubric_met'] is True  # explicitly configured threshold, no infrastructure exclusion


@pytest.mark.parametrize('mutation', [
    lambda p: p['held_out'].append(copy.deepcopy(p['held_out'][0])),
    lambda p: p['held_out'][0].update(task_version_id=TASK(1)),
    lambda p: p['held_out'][0].update(family_digest=SHA(1)),
    lambda p: p.update(identity_verified=True),
    lambda p: p['rubric'].update(calibration='validated'),
    lambda p: p['rubric'].update(minimum_resolved=True),
    lambda p: p['rubric'].update(minimum_resolved=3),
    lambda p: p.update(schema=True),
    lambda p: p.update(held_out=[]),
    lambda p: p.update(practice=[p['practice'][0]] * 65),
])
def test_invalid_or_overlapping_declared_plans_refuse(example, mutation):
    mutation(example[1])
    with pytest.raises(c.ContractError):
        issue(example)


@pytest.mark.parametrize('mutation', [
    lambda o: o['attempts'][1].update(task_version_id=TASK(2)),
    lambda o: o['attempts'][1].update(attempt_ref=REF(2)),
    lambda o: o['attempts'][0].update(task_version_id=TASK(1)),
    lambda o: o['attempts'][0].update(outcome='unfinished'),
    lambda o: o['attempts'][0].update(result_digest=None),
    lambda o: o['attempts'][0].update(outcome='verified-human'),
    lambda o: o['attempts'][0].update(actor_email='not-allowed@example.test'),
    lambda o: o.update(attempts='bad'),
])
def test_attempts_cannot_duplicate_change_task_or_inject_disclosure_fields(example, mutation):
    mutation(example[2])
    with pytest.raises(c.ContractError):
        issue(example)


@pytest.mark.parametrize('change', [
    {'expected_issuer': 'other'}, {'expected_claim_id': REF(999)}, {'expected_subject_ref': REF(999)},
    {'now': NOW - 1}, {'now': NOW + 300}, {'minimum_status_version': 2}, {'minimum_status_version': True},
    {'now': True}, {'now': float(NOW)},
])
def test_context_and_freshness_are_required(example, change):
    with pytest.raises(c.ContractError):
        verify(example, issue(example), **change)


def test_wrong_key_payload_signature_and_algorithm_refuse(example):
    bundle = issue(example)
    with pytest.raises(c.ContractError):
        verify(example, bundle, key=Ed25519PrivateKey.generate().public_key())
    for target, field, value in [('claim', 'algorithm', 'none'), ('claim', 'signature', '00' * 64),
                                  ('status', 'key_id', SHA(123))]:
        modified = copy.deepcopy(bundle); modified[target][field] = value
        with pytest.raises(c.ContractError):
            verify(example, modified)
    bundle['claim']['payload']['score']['resolved'] = 2
    with pytest.raises(c.ContractError):
        verify(example, bundle)


def test_capture_and_plan_mismatch_refuse_even_when_claim_signature_is_valid(example):
    bundle = issue(example)
    example[2]['attempts'][0]['result_digest'] = SHA(555)
    with pytest.raises(c.ContractError, match='capture'):
        verify(example, bundle)
    example[1]['resource_policy_digest'] = SHA(556)
    with pytest.raises(c.ContractError, match='context'):
        verify(example, bundle)


def test_signed_inconsistent_or_stronger_assurance_claim_is_refused(example):
    key = example[0]
    for field, value in [('identity_assurance', 'verified'), ('calibration', 'validated')]:
        bundle = issue(example); payload = bundle['claim']['payload']; payload[field] = value
        bundle['claim'] = a._sign(payload, key)
        with pytest.raises(c.ContractError):
            verify(example, bundle)
    bundle = issue(example); payload = bundle['claim']['payload']; payload['score']['resolved'] = 2
    bundle['claim'] = a._sign(payload, key)
    with pytest.raises(c.ContractError, match='capture'):
        verify(example, bundle)


def test_revocation_is_sticky_and_status_rollback_is_detected(example):
    key = example[0]; bundle = issue(example)
    active = bundle['status']
    fresh = a.advance_status(bundle['claim'], active, key=key, as_of=NOW + 100)
    bundle['status'] = fresh
    assert verify(example, bundle, now=NOW + 100, minimum_status_version=2)['status_version'] == 2
    revoked = a.advance_status(bundle['claim'], fresh, key=key, as_of=NOW + 101, revoke=True)
    refreshed = a.advance_status(bundle['claim'], revoked, key=key, as_of=NOW + 102)
    assert refreshed['payload']['state'] == 'revoked' and refreshed['payload']['version'] == 4
    for status in (revoked, refreshed):
        bundle['status'] = status
        with pytest.raises(c.ContractError, match='revoked'):
            verify(example, bundle, now=NOW + 102, minimum_status_version=3)
    bundle['status'] = active
    with pytest.raises(c.ContractError, match='rolled back'):
        verify(example, bundle, now=NOW + 102, minimum_status_version=3)
    # A new verifier cannot discover a withheld revocation inside a still-fresh old status window.
    assert verify(example, bundle, now=NOW + 102)['as_of'] == NOW
    with pytest.raises(c.ContractError):
        verify(example, bundle, now=NOW + 300)


def test_status_cannot_be_substituted_from_another_claim(example):
    first = issue(example)
    example[3]['claim_id'] = REF(101)
    second = issue(example)
    second['status'] = first['status']
    with pytest.raises(c.ContractError, match='bind'):
        verify(example, second, expected_claim_id=REF(101))


def test_status_clock_and_claim_expiration_boundaries(example):
    key = example[0]; bundle = issue(example)
    for at in (NOW - 1, NOW + 3600):
        with pytest.raises(c.ContractError):
            a.advance_status(bundle['claim'], bundle['status'], key=key, as_of=at)
    bundle['status'] = a.advance_status(bundle['claim'], bundle['status'], key=key, as_of=NOW + 3599)
    assert verify(example, bundle, now=NOW + 3599)['as_of'] == NOW + 3599
    with pytest.raises(c.ContractError):
        verify(example, bundle, now=NOW + 3600)


def test_signature_wire_format_verifies_with_node_crypto(example):
    if not shutil.which('node'):
        pytest.skip('Node is unavailable for independent signature verification')
    bundle = issue(example)
    public = example[0].public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    message = b'GymHub synthetic assessment v1\x00' + c.canonical_json(bundle['claim']['payload'])
    data = {'public': public.hex(), 'message': message.hex(), 'signature': bundle['claim']['signature']}
    script = '''const c = require('node:crypto'); let s=''; process.stdin.on('data',x=>s+=x);
process.stdin.on('end',()=>{const v=JSON.parse(s);const key=c.createPublicKey({key:Buffer.from(v.public,'hex'),format:'der',type:'spki'});
if(!c.verify(null,Buffer.from(v.message,'hex'),key,Buffer.from(v.signature,'hex')))process.exit(1);});'''
    run = subprocess.run(['node', '-e', script], input=json.dumps(data), text=True, capture_output=True, timeout=20)
    assert run.returncode == 0, run.stderr


def test_same_version_fork_is_not_detected_by_a_version_floor(example):
    # Deliberate prototype limit: a pure signer has no durable single-writer state.
    key = example[0]; bundle = issue(example)
    previous = a.advance_status(bundle['claim'], bundle['status'], key=key, as_of=NOW + 1)
    revoked = a.advance_status(bundle['claim'], previous, key=key, as_of=NOW + 2, revoke=True)
    active = a.advance_status(bundle['claim'], previous, key=key, as_of=NOW + 2)
    assert revoked['payload']['version'] == active['payload']['version'] == 3
    bundle['status'] = revoked
    with pytest.raises(c.ContractError, match='revoked'):
        verify(example, bundle, now=NOW + 2, minimum_status_version=3)
    bundle['status'] = active
    assert verify(example, bundle, now=NOW + 2, minimum_status_version=3)['status'] == 'active-as-of'


def test_status_advance_requires_original_signing_key(example):
    bundle = issue(example)
    with pytest.raises(c.ContractError):
        a.advance_status(bundle['claim'], bundle['status'], key=Ed25519PrivateKey.generate(), as_of=NOW + 1)


def test_held_out_order_is_bound_to_claim(example):
    bundle = issue(example)
    before = c.digest(a.assessment(example[1]))
    example[1]['held_out'].reverse()
    assert c.digest(a.assessment(example[1])) != before
    with pytest.raises(c.ContractError, match='context'):
        verify(example, bundle)
