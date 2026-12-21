"""Hosted-agent catalog and side-effect-free launch planning (RFC 004, milestone 1).

This module does not launch workers, issue credentials, or charge for inference. Model keys are
GymHub identifiers, never provider endpoints supplied by a client. Live execution remains gated
on a pinned harness, the metered gateway, and a sandboxed worker.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from gymhub.envtasks import rosters

CATALOG_REVISION = "2026-12-09.1"
DEFAULT_MODEL = "deepseek-v4-1-flash-1017"
DEFAULT_LIMITS = {"inference_budget_usd": 5, "runtime_minutes": 30, "max_parallel": 2}
MAX_AGENTS = 4
ACTIVE_STATES = {"queued", "provisioning", "ready", "running"}


class PlanError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Model:
    id: str
    name: str
    # Decimal strings, USD per million tokens. Snapshot these on a future run record.
    input: str
    cached_input: str
    output: str

    def public(self) -> dict:
        return {"id": self.id, "name": self.name, "provider": "modal", "harness": "opencode",
                "status": "candidate", "default": self.id == DEFAULT_MODEL,
                "usd_per_million_tokens": {k: float(getattr(self, k)) for k in ("input", "cached_input", "output")}}


MODELS = (
    Model(DEFAULT_MODEL, "DeepSeek V4.1 Flash 1017", "0.25", "0.005", "1"),
    Model("kimi-k3-1-pro", "Kimi K3.1 Pro", "2", "0.20", "10"),
)


def model(model_id: str) -> Model:
    found = next((item for item in MODELS if item.id == model_id), None)
    if found is None:
        raise PlanError(400, "Choose a model from the hosted catalog")
    return found


def estimate_usd(model_id: str, *, input_tokens: int, cached_input_tokens: int = 0, output_tokens: int) -> Decimal:
    """Inference estimate only; cached tokens are a subset of total input, not extra input.

    Not a gateway reservation algorithm: billing usage and safe pre-call bounds still need the
    pinned model tokenizer/protocol. Keep decimal precision until presentation or settlement.
    """
    counts = (input_tokens, cached_input_tokens, output_tokens)
    if any(type(n) is not int or n < 0 for n in counts) or cached_input_tokens > input_tokens:
        raise PlanError(400, "Token counts must be nonnegative integers; cached input cannot exceed input")
    item = model(model_id)
    return (Decimal(item.input) * (input_tokens - cached_input_tokens)
            + Decimal(item.cached_input) * cached_input_tokens
            + Decimal(item.output) * output_tokens) / 1_000_000


def catalog(*, is_admin: bool = True) -> dict:
    return {"revision": CATALOG_REVISION, "harness": "opencode", "provider": "modal",
            "launch_available": False, "models": [item.public() for item in MODELS if is_admin or item.id == DEFAULT_MODEL],
            "defaults": dict(DEFAULT_LIMITS), "max_agents": MAX_AGENTS,
            "pricing_source": "https://modal.com/docs/guide/model-api-pricing"}


def _object(value, allowed: set[str], label: str) -> dict:
    if not isinstance(value, dict) or set(value) - allowed:
        raise PlanError(400, f"{label} must be an object containing only: {', '.join(sorted(allowed))}")
    return value


def require_team_lead(session: dict, uid: str, seats: list[str]) -> None:
    team = session.get("team") or {}
    roles = team.get("roles", {})
    if session.get("competition_id") or not team.get("directed"):
        raise PlanError(409, "Team lead needs a directed practice attempt")
    if not {"lead", "reviewer"}.issubset(roles.get(uid, [])):
        raise PlanError(403, "The human lead must require their own review before starting both agents")
    if any(set(roles.get(seat, [])) != {"worker"} for seat in seats):
        raise PlanError(409, "Choose worker seats without review permissions for Team lead")


def preview(session: dict, entrant: dict, uid: str, body: dict, *, is_admin: bool = True) -> dict:
    """Validate a sponsor's proposed seats against both frozen and current rosters.

    The HTTP layer separately checks session visibility, human identity, and can_run. A preview
    grants nothing; the eventual launch endpoint must revalidate all of these checks atomically.
    """
    body = _object(body, {"agents", "limits", "mode"}, "Plan")
    if body.get("mode", "standard") not in ("standard", "team_lead"):
        raise PlanError(400, "Unknown hosted mode")
    if session.get("state") not in ACTIVE_STATES:
        raise PlanError(409, "This attempt has ended")
    if session.get("where") != "remote" or not session.get("team"):
        raise PlanError(409, "Hosted agents need a remote team attempt")
    if not entrant or entrant.get("archived") or entrant.get("entrant_id") != session.get("entrant_id"):
        raise PlanError(409, "This attempt's team is no longer available")
    frozen = (session.get("entrant") or {}).get("members") or []
    roles = (session.get("team") or {}).get("roles") or {}
    if not any(m.get("kind") == "human" and "lead" in roles.get(m.get("id"), []) for m in frozen):
        raise PlanError(409, "Hosted v1 requires a human lead for final submission")
    agents = body.get("agents")
    if not isinstance(agents, list) or not 1 <= len(agents) <= MAX_AGENTS:
        raise PlanError(400, f"Choose between 1 and {MAX_AGENTS} agent seats")
    seats, seen = [], set()
    for requested in agents:
        requested = _object(requested, {"seat", "model"}, "Agent")
        seat = requested.get("seat")
        if not isinstance(seat, str) or not seat or seat in seen:
            raise PlanError(400, "Each agent needs a unique seat")
        member = next((m for m in frozen if m.get("kind") == "agent" and m.get("id") == seat), None)
        current = next((m for m in entrant.get("members", []) if m.get("kind") == "agent" and m.get("id") == seat), None)
        if not member or not current:
            raise PlanError(404, "No such agent seat on this attempt's team")
        # Sessions preserve sponsorship separately as well as in newer member snapshots.
        frozen_sponsor = (session.get("sponsors") or {}).get(seat) or rosters.sponsor(member, entrant)
        if (rosters.sponsor(current, entrant) != uid
                or frozen_sponsor != uid):
            raise PlanError(403, "Only the agent's sponsor may plan a hosted run for its seat")
        seat_roles = roles.get(seat, [])
        if "lead" in seat_roles or not set(seat_roles) & {"worker", "reviewer"}:
            raise PlanError(409, "Hosted seats must be workers or reviewers; the human lead submits")
        selected = model(requested.get("model", DEFAULT_MODEL))
        if not is_admin and selected.id != DEFAULT_MODEL:
            raise PlanError(403, "This model is unavailable for your account.")
        seats.append({"seat": seat, "name": member.get("name") or seat, "roles": list(seat_roles),
                      "harness": "opencode", "model": selected.public()})
        seen.add(seat)
    limits = dict(DEFAULT_LIMITS)
    limits.update(_object(body.get("limits", {}), set(DEFAULT_LIMITS), "Limits"))
    amount = limits["inference_budget_usd"]
    if type(amount) not in (int, float) or not 0 < amount <= 25:
        raise PlanError(400, "Inference budget must be above $0 and at most $25")
    for key, maximum in (("runtime_minutes", 60), ("max_parallel", MAX_AGENTS)):
        if type(limits[key]) is not int or not 1 <= limits[key] <= maximum:
            raise PlanError(400, f"{key} must be an integer from 1 to {maximum}")
    # A later launch may fill only one seat of a previously configured multi-seat attempt.
    if "max_parallel" not in body.get("limits", {}):
        limits["max_parallel"] = min(limits["max_parallel"], len(seats))
    if body.get("mode") == "team_lead":
        if len(seats) != 2 or limits["max_parallel"] < 2:
            raise PlanError(400, "Team lead needs two seats and two parallel slots")
        require_team_lead(session, uid, [a["seat"] for a in seats])
        for agent in seats:
            agent["review_by"] = uid
    return {"status": "preview", "launch_available": False, "catalog_revision": CATALOG_REVISION,
            "session_id": session["session_id"], "agents": seats, "limits": limits,
            "billing": {"payer": "gymhub", "budget_scope": "inference across all listed seats",
                        "compute_included": False, "note": "Worker and task sandbox compute is separate; preview incurs no charges."},
            "final_submission": "human_lead",
            "blockers": ["hosted_execution_not_enabled_or_validated"]}
