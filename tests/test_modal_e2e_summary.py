"""Public smoke evidence cannot carry raw diagnostics, identities, terminal text or actual-cost claims."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'examples/modal-spike/public_summary.py'
spec = importlib.util.spec_from_file_location('modal_e2e_summary', SCRIPT)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)
SENTINEL = 'PRIVATE_SENTINEL_hidden_answer_token_terminal_url'


def sample(scenario):
    passed = {'status': 'passed', 'reward': 1, 'tier': 'trusted_worker', 'log': SENTINEL,
              'components': {SENTINEL: 1}, 'usage': {'private': SENTINEL}}
    raw = {'task': SENTINEL, 'failures': [], 'modal_spend': {'usd': 0.012, 'by_kind': {SENTINEL: {}}},
           'whoami': {'team': SENTINEL}, 'terminal_tail': SENTINEL, 'actual_provider_usd': 99}
    if scenario == 'agent':
        raw.update(solved={'result': passed, 'ready_s': 1.5, 'submit_to_verdict_s': 2,
                           'terminal_tail': SENTINEL, 'terminal_url': SENTINEL},
                   untouched={'result': {**passed, 'status': 'failed', 'reward': 0}})
    else:
        raw.update(result=passed, timings={'to_main_s': 42, SENTINEL: 100},
                   cards=[{'owner': SENTINEL}], merges=[{'author': SENTINEL}],
                   record=[{'text': SENTINEL}], person_inbox=[{'default': SENTINEL}])
    return raw


@pytest.mark.parametrize('scenario', ['agent', 'team'])
def test_allowlist_preserves_bounded_evidence_but_not_diagnostics(scenario):
    raw = sample(scenario)
    before = copy.deepcopy(raw)
    out = report.summary(raw, scenario, 0)
    assert out['checks_passed'] and out['code'] == 'passed'
    assert out['provider_cleanup'] == 'not_verified'
    assert out['cost'] == {'source': 'board_estimate', 'estimated_usd': 0.012, 'actual_provider_usd': None}
    assert SENTINEL not in json.dumps(out)
    assert len(json.dumps(out)) < 2000 and raw == before


@pytest.mark.parametrize('scenario', ['agent', 'team'])
@pytest.mark.parametrize('code,failures', [(1, []), (137, []), (0, [SENTINEL])])
def test_runner_failure_or_assertion_failure_cannot_turn_green(scenario, code, failures):
    raw = sample(scenario)
    raw['failures'] = failures
    out = report.summary(raw, scenario, code)
    assert not out['checks_passed'] and out['code'] in {'runner_failed', 'checks_failed'}
    assert out['failure_count'] == len(failures)
    assert SENTINEL not in json.dumps(out)


@pytest.mark.parametrize('scenario', ['agent', 'team'])
@pytest.mark.parametrize('value', [None, {}, 'unknown', {'status': SENTINEL}, {'status': []},
    {'status': 'passed', 'reward': True, 'tier': 'trusted_worker'},
    {'status': 'passed', 'reward': float('nan'), 'tier': 'trusted_worker'},
    {'status': 'passed', 'reward': 1, 'tier': SENTINEL},
    {'status': 'passed', 'reward': 1, 'tier': 'self_reported'}])
def test_partial_or_unrecognized_result_fails_closed(scenario, value):
    raw = sample(scenario)
    if scenario == 'agent':
        raw['solved']['result'] = value
    else:
        raw['result'] = value
    out = report.summary(raw, scenario, 0)
    assert not out['checks_passed'] and SENTINEL not in json.dumps(out)


@pytest.mark.parametrize('field,value', [('failures', None), ('failures', {}), ('failures', [None]),
    ('failures', ['x'] * 1001), ('modal_spend', []), ('modal_spend', False), ('timings', []), ('modal_spend', {'usd': -1}), ('modal_spend', {'usd': float('inf')}),
    ('modal_spend', {'usd': True}), ('timings', {'to_main_s': 86401}),
    ('timings', {'to_main_s': SENTINEL}), ('cards', [{}] * 1001), ('merges', [SENTINEL])])
def test_malformed_and_oversized_metadata_has_only_fixed_output(field, value):
    raw = sample('team')
    raw[field] = value
    out = report.summary(raw, 'team', 0)
    assert out['code'] == 'invalid_report' and not out['checks_passed']
    assert SENTINEL not in json.dumps(out)


def test_failed_team_checks_are_named_from_a_fixed_list():
    raw = sample('team')
    raw.update(failures=[SENTINEL], failed_checks=['agent_approved', SENTINEL, {'x': 1}])
    out = report.summary(raw, 'team', 1)
    assert out['failed_checks'] == ['agent_approved'] and SENTINEL not in json.dumps(out)
    raw['failed_checks'] = SENTINEL
    assert report.summary(raw, 'team', 1)['failed_checks'] == []


def test_unknown_estimated_cost_remains_null():
    raw = sample('team')
    raw.pop('modal_spend')
    out = report.summary(raw, 'team', 0)
    assert out['checks_passed'] and out['cost']['estimated_usd'] is None
    assert out['cost']['actual_provider_usd'] is None


@pytest.mark.parametrize('payload', [b'{', b'\xff', b'{' + b' ' * report.MAX_REPORT_BYTES,
    b'{"failures": [], "failures": ["private"]}', b'{"a":NaN}', b'{"a":Infinity}',
    b'[' * 10000 + b'0' + b']' * 10000])
def test_invalid_raw_files_fail_cli_without_echoing_input(tmp_path, payload):
    source, target = tmp_path / 'raw.json', tmp_path / 'summary.json'
    source.write_bytes(payload)
    done = subprocess.run([sys.executable, str(SCRIPT), '--scenario', 'agent', '--exit-code', '0',
                           '--report', str(source), '--out', str(target)], capture_output=True, text=True, timeout=10)
    assert done.returncode == 1 and not done.stderr
    out = json.loads(done.stdout)
    assert out['code'] == 'invalid_report' and json.loads(target.read_text()) == out
    assert 'private' not in done.stdout


def test_cli_missing_report_and_success_path(tmp_path):
    source, target = tmp_path / 'raw.json', tmp_path / 'summary.json'
    command = [sys.executable, str(SCRIPT), '--scenario', 'team', '--exit-code', '0',
               '--report', str(source), '--out', str(target)]
    missing = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert missing.returncode == 1 and json.loads(missing.stdout)['code'] == 'invalid_report'
    source.write_text(json.dumps(sample('team')))
    success = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert success.returncode == 0 and not success.stderr
    assert json.loads(success.stdout)['checks_passed'] and SENTINEL not in success.stdout


def test_workflows_capture_both_raw_streams_and_publish_only_summary():
    root = SCRIPT.parents[2]
    for scenario in ('agent', 'team'):
        text = (root / f'.github/workflows/modal-{scenario}-e2e.yml').read_text()
        assert f'> "$RUNNER_TEMP/{scenario}.raw.log" 2>&1 || rc=$?' in text
        assert f'--scenario {scenario} --exit-code "$rc"' in text
        assert f'cat "$RUNNER_TEMP/{scenario}.summary.json"' in text
        assert f'cat {scenario}.json' not in text and 'upload-artifact' not in text
