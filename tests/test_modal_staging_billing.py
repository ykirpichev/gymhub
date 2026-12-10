"""No provider calls: scoped metered evidence, unknown costs and public-output hygiene."""
import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

path = Path(__file__).resolve().parents[1] / 'examples/modal-spike/billing_evidence.py'
spec = importlib.util.spec_from_file_location('staging_billing_evidence', path)
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
T = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
ARGS = dict(environment='gymhub-staging', identity='ap-OWNED', start=T, end=T + timedelta(hours=2),
            observed_at=T + timedelta(hours=3))


def row(**changes):
    return {'object_id': 'ap-OWNED', 'environment_name': 'gymhub-staging', 'interval_start': T,
            'cost': Decimal('0.10'), 'description': 'PRIVATE', 'tags': {'answer': 'PRIVATE'}, **changes}


def test_reports_only_matching_app_metered_cost_without_claiming_invoice_finality():
    rows = [row(), row(interval_start=T + timedelta(hours=1), cost=Decimal('0.00000001')),
            row(object_id='ap-OTHER', cost=Decimal('999'))]
    out = b.summarize(rows, **ARGS)
    assert out['code'] == 'observed' and out['provider_metered_usd'] == '0.10000001'
    assert out['matched_rows'] == out['observed_intervals'] == 2 and out['other_object_rows'] == 1
    assert out['actual_provider_usd'] is None and out['final_invoice'] is False
    assert 'PRIVATE' not in json.dumps(out) and 'ap-' not in json.dumps(out)


@pytest.mark.parametrize('rows', [[], [row(object_id='ap-OTHER')]])
def test_missing_app_rows_remain_unknown_not_zero(rows):
    out = b.summarize(rows, **ARGS)
    assert out['code'] == 'not_reported' and out['provider_metered_usd'] is None


def test_explicit_zero_is_distinct_from_missing_and_sdk_rows_are_supported():
    out = b.summarize([SimpleNamespace(**row(cost=Decimal('0')))], **ARGS)
    assert out['code'] == 'observed' and out['provider_metered_usd'] == '0'
    assert out['actual_provider_usd'] is None


@pytest.mark.parametrize('change', [
    {'environment_name': 'main'}, {'object_id': 'PRIVATE text'}, {'interval_start': T.replace(tzinfo=None)},
    {'interval_start': T - timedelta(hours=1)}, {'interval_start': T + timedelta(hours=2)},
    {'interval_start': T + timedelta(seconds=1)}, {'cost': 0.1}, {'cost': True},
    {'cost': Decimal('NaN')}, {'cost': Decimal('Infinity')}, {'cost': Decimal('-0.1')},
    {'cost': Decimal('1e-1000')}, {'cost': Decimal('1000001')}, {'cost': '1e9'},
])
def test_invalid_rows_never_leak_or_return_partial_totals(change):
    out = b.summarize([row(interval_start=T + timedelta(hours=1)), row(**change)], **ARGS)
    assert out['code'] == 'invalid_report' and out['provider_metered_usd'] is None
    assert out['matched_rows'] is None and 'PRIVATE' not in json.dumps(out)


@pytest.mark.parametrize('rows', [[row(), row()], [row()] * (b.MAX_ROWS + 1), [{}], None])
def test_duplicate_oversized_or_malformed_reports_fail_closed(rows):
    assert b.summarize(rows, **ARGS)['code'] == 'invalid_report'


@pytest.mark.parametrize('change', [
    {'environment': 'main'}, {'environment': ''}, {'identity': 'shared-app'},
    {'start': T.replace(tzinfo=None)}, {'end': T + timedelta(minutes=30)},
    {'end': T}, {'end': T + timedelta(hours=25), 'observed_at': T + timedelta(hours=26)},
    {'observed_at': T + timedelta(hours=1, minutes=59)},
])
def test_invalid_scope_or_incomplete_hour_refused_before_provider(change):
    async def forbidden(*args):
        pytest.fail('provider called for invalid request')
    with pytest.raises(ValueError):
        asyncio.run(b.collect(SimpleNamespace(report=forbidden), **{**ARGS, **change}))


def test_adapter_uses_only_explicit_existing_environment_hourly_report():
    calls = []
    async def report(**kwargs):
        calls.append(('report', kwargs))
        return [row()]
    def from_name(name, **kwargs):
        calls.append(('environment', name, kwargs))
        return SimpleNamespace(billing=SimpleNamespace(report=SimpleNamespace(aio=report)))
    adapter = b.ModalBilling.__new__(b.ModalBilling)
    adapter.modal = SimpleNamespace(Environment=SimpleNamespace(from_name=from_name))
    out = asyncio.run(b.collect(adapter, **ARGS))
    assert out['code'] == 'observed'
    assert calls == [('environment', 'gymhub-staging', {'create_if_missing': False}),
                     ('report', {'start': ARGS['start'], 'end': ARGS['end'], 'resolution': 'h', 'tag_names': []})]


@pytest.mark.parametrize('mode', ['failure', 'timeout'])
def test_read_failures_are_unknown_without_provider_diagnostics(monkeypatch, mode):
    async def report(*args):
        if mode == 'timeout':
            await asyncio.Future()
        raise RuntimeError('PRIVATE provider diagnostic')
    monkeypatch.setattr(b, 'RPC_SEC', 0.01)
    out = asyncio.run(b.collect(SimpleNamespace(report=report), **ARGS))
    assert out['code'] == 'unavailable' and out['provider_metered_usd'] is None
    assert 'PRIVATE' not in json.dumps(out)


def test_adapter_itself_refuses_default_environment_without_lookup():
    adapter = b.ModalBilling.__new__(b.ModalBilling)
    adapter.modal = SimpleNamespace()
    with pytest.raises(ValueError):
        asyncio.run(adapter.report('main', ARGS['start'], ARGS['end']))
