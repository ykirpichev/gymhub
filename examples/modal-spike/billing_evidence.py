"""Read-only provider-metered evidence for an isolated staging app; not a final invoice.

No operations run on import. Only an explicit caller may query an existing, non-main environment.
The provider API reports complete hourly buckets; missing rows do not establish zero cost or finality.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal, localcontext
import re

UTC = timezone.utc
MAX_ROWS = 4096
MAX_USD = Decimal('1000000')
RPC_SEC = 30


def _environment(environment):
    if (type(environment) is not str or environment == 'main'
            or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}', environment)):
        raise ValueError('invalid staging billing environment')


def _request(environment, identity, start, end, observed_at):
    _environment(environment)
    if type(identity) is not str or not re.fullmatch(r'ap-[a-zA-Z0-9]{1,100}', identity):
        raise ValueError('invalid staging billing scope')
    for value in (start, end, observed_at):
        if type(value) is not datetime or value.tzinfo != UTC:
            raise ValueError('billing times must be explicit UTC datetimes')
    if (any(value.minute or value.second or value.microsecond for value in (start, end))
            or not timedelta(0) < end - start <= timedelta(hours=24) or end > observed_at):
        raise ValueError('billing range must contain complete past hours, at most one day')


def _money(value):
    if type(value) is str:
        if len(value) > 40 or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', value):
            raise ValueError('invalid billing amount')
        value = Decimal(value)
    if (type(value) is not Decimal or not value.is_finite() or value < 0 or value > MAX_USD
            or not -12 <= value.as_tuple().exponent <= 6 or len(value.as_tuple().digits) > 24):
        raise ValueError('invalid billing amount')
    return Decimal(0) if value == 0 else value


def _value(row, field):
    return row[field] if type(row) is dict else getattr(row, field)


def _base(start, end, observed_at, code):
    return {'schema': 1, 'kind': 'staging_billing_evidence', 'source': 'modal_environment_billing',
            'code': code, 'start': start.isoformat(), 'end': end.isoformat(),
            'observed_at': observed_at.isoformat(), 'matched_rows': None,
            'observed_intervals': None, 'other_object_rows': None,
            'provider_metered_usd': None, 'actual_provider_usd': None, 'final_invoice': False}


def summarize(rows, *, environment, identity, start, end, observed_at):
    """Allowlisted public summary of SDK BillingReportItem rows or equivalent private dictionaries.

    Cost is a provider report observation, not complete invoice attribution. A later report may change.
    Descriptions, tags, object IDs and resource names are never copied into this result.
    """
    _request(environment, identity, start, end, observed_at)
    invalid = _base(start, end, observed_at, 'invalid_report')
    try:
        if type(rows) is not list or len(rows) > MAX_ROWS:
            raise ValueError('invalid billing rows')
        seen, matched, other = set(), [], 0
        with localcontext() as ctx:
            ctx.prec = 50
            total = Decimal(0)
            for row in rows:
                object_id = _value(row, 'object_id')
                interval = _value(row, 'interval_start')
                if (type(object_id) is not str or not re.fullmatch(r'[a-zA-Z0-9_-]{1,128}', object_id)
                        or _value(row, 'environment_name') != environment
                        or type(interval) is not datetime or interval.tzinfo != UTC
                        or interval.minute or interval.second or interval.microsecond
                        or not start <= interval < end or (object_id, interval) in seen):
                    raise ValueError('invalid billing row scope')
                seen.add((object_id, interval))
                cost = _money(_value(row, 'cost'))
                if object_id == identity:
                    matched.append(interval)
                    total += cost
                    if total > MAX_USD:
                        raise ValueError('oversized aggregate cost')
                else:
                    other += 1
        result = _base(start, end, observed_at, 'observed' if matched else 'not_reported')
        result.update(matched_rows=len(matched), observed_intervals=len(set(matched)), other_object_rows=other)
        if matched:
            result['provider_metered_usd'] = format(total, 'f')
        return result
    except (ValueError, TypeError, AttributeError, KeyError, ArithmeticError):
        return invalid  # Never include provider diagnostics or partial totals after invalid input.


class ModalBilling:
    """Explicit read-only adapter; no workspace-wide fallback or implicit environment creation."""
    def __init__(self):
        import importlib.metadata
        if importlib.metadata.version('modal') != '1.7.0':
            raise RuntimeError('billing evidence requires modal 1.7.0')
        import modal
        self.modal = modal

    async def report(self, environment, start, end):
        _environment(environment)
        target = self.modal.Environment.from_name(environment, create_if_missing=False)
        return await target.billing.report.aio(start=start, end=end, resolution='h', tag_names=[])


async def collect(provider, *, environment, identity, start, end, observed_at):
    """Query only the named environment, then select the app's reported costs locally.

    The 30-second RPC timeout is cooperative. The public SDK materializes its response before our
    MAX_ROWS check; this limits accepted evidence, not transport memory. No polling or retries here.
    """
    _request(environment, identity, start, end, observed_at)
    try:
        rows = await asyncio.wait_for(provider.report(environment, start, end), timeout=RPC_SEC)
    except Exception:
        return _base(start, end, observed_at, 'unavailable')
    return summarize(rows, environment=environment, identity=identity, start=start, end=end, observed_at=observed_at)
