"""Public tool traces, rollout limits and independent release checks."""
import json
import itertools

import pytest

from examples.agent_bench_reference import reference
from gymhub import agent_bench as bench
from tests.test_board_auth import H, board  # noqa: F401
from tests.test_gym_access import people  # noqa: F401


@pytest.mark.parametrize("task", bench.MISSIONS)
def test_missions_solvable_from_public_observations(task):
    for seed in range(1, 101):
        episode = bench.Episode(task, seed)
        result = list(bench.events(episode, "reference", reference(task)))[-1]["result"]
        assert result["turns"] <= episode.limit and result["passed"]
        replay = bench.practice(task, seed, [step["command"] for step in result["trace"]])
        assert replay["result"]["checks"] == result["checks"]
        assert replay["team"]["reproduced"]
        assert not bench.practice(task, seed, ["submit"])["result"]["passed"]


@pytest.mark.parametrize("task", bench.MISSIONS)
def test_unseen_cases_detect_bad_patches_under_each_contract(task):
    sim = bench.Episode(task, 1).team
    for variant in range(4):
        sim.variant = variant
        for pair in itertools.product(*sim.spec["choices"].values()):
            sim.proposals = dict(zip(sim.roles, pair))
            assert sim.replay(17) == all(sim.expected(r) == sim.proposals[r] for r in sim.roles)


def test_change_invalidates_only_the_affected_approval_and_cannot_fake_reproduction():
    ep = bench.Episode("forecast", 1)
    for cmd in ["assign iris window", "assign theo split", "probe window", "probe split",
                "revise window prior", "probe window", "approve window", "approve split"]:
        ep.step(cmd)
    assert ep.team.probes == {"window": True, "split": True}
    update = ep.step("integrate")
    assert "Client update" in update["observation"] and update["changed_role"] == "window"
    assert ep.history[-2]["tested"] and ep.history[-3]["tested"]
    assert ep.team.integrated is None and ep.team.changed
    assert ep.team.approved == {"split"} and ep.team.probes == {"split": True}
    assert ep.step("approve window")["tested"] is False
    ep.step("revise window today")
    ep.step("probe window")
    ep.step("approve window")
    ep.step("integrate")
    ep.step("submit")
    assert ep.report("test", 0)["passed"]
    with pytest.raises(ValueError):
        ep.step("submit")
    other = bench.Episode("buzzer", 1)
    for cmd in ["assign iris clock", "revise clock seconds", "revise clock millis", "probe clock"]:
        other.step(cmd)
    assert not other.team.failed


def test_agent_ownership_and_limit():
    ep = bench.Episode("prefix", 1)
    assert ep.limit == 16
    ep.step("assign iris key")
    assert "Invalid" in ep.step("assign iris evict")["observation"]
    assert "Invalid" in ep.step("assign theo key")["observation"]
    assert ep.team.owner == {"key": "iris"}
    ep.step("assign theo evict")
    other = bench.practice("prefix", 1, ["assign theo key", "assign iris evict"])
    assert other["team"]["patches"] != ep.team.proposals
    for _ in range(ep.limit-len(ep.history)):
        ep.step("probe key")
    assert ep.report("test", 0)["status"] == "turn_limit"


def test_http_and_mcp_use_same_team_scorer(board, people):
    import io
    path = "/api/agent-benchmarks/"
    body = {"task": "prefix", "seed": 1, "commands": ["assign iris key", "probe key"]}
    result = people["eve"].post(path+"practice", json=body, headers=H)
    assert result.json() == bench.practice(**body)
    assert "initial" not in result.json()["team"] and "variant" not in result.json()["team"]
    assert people["eve"].post(path+"practice", json={**body, "commands": ["oops"]*17}, headers=H).status_code == 422
    assert people["owner"].post(path+"run", json={"task":"prefix", "seed":1, "confirm_paid":True}, headers=H).status_code == 422
    source = [json.dumps({"jsonrpc":"2.0", "id":i, "method":"tools/call",
                          "params":{"name":"act", "arguments":{"command":cmd}}}) for i, cmd in enumerate(body["commands"])]
    sink = io.StringIO()
    bench.serve(bench.Episode("prefix", 1), "test", source, sink)
    reply = json.loads(json.loads(sink.getvalue().splitlines()[-1])["result"]["content"][0]["text"])
    assert reply["remaining"] == 14 and reply["step"] == result.json()["trace"][-1]


def test_test_design_false_green_and_retest():
    ep = bench.Episode("buzzer", 1)
    ep.step("assign iris clock lab")
    ep.step("assign theo gate")
    assert "Invalid" in ep.step("probe clock")["observation"]
    assert "Invalid" in ep.step("probe gate -11")["observation"]
    assert ep.step("probe clock 0")["tested"]
    assert not ep.team.failed
    ep.step("approve clock")
    assert not ep.step("probe clock 5")["tested"]
    assert not ep.team.approved
    assert not ep.step("probe clock 0")["tested"]
    ep.step("revise clock seconds")
    assert ep.step("probe clock 6")["tested"]
    assert not ep.team.retested
    assert ep.step("probe clock 5")["tested"] and ep.team.retested


@pytest.mark.parametrize("task", bench.MISSIONS)
def test_design_counterexamples_work_on_each_contract(task):
    options = dict(clock=["0", "5"], gate=["-1", "0", "1"], window=["0 0", "1 2"],
                   split=["1 1", "0 0", "-1 1"], key=["0 0", "0 1", "1 0"], evict=["0 1", "1 1", "1 8"])
    for seed in range(1, 101):
        ep = bench.Episode(task, seed)
        t = ep.team
        ep.limit = bench.practice_limit(task, ["assign iris " + t.roles[0] + " lab"])
        for agent, role in zip(["iris", "theo"], t.roles):
            ep.step(f"assign {agent} {role}" + (" lab" if agent == "iris" else ""))

        def verify(role):
            def fails(args):
                _, actual, expected = t.experiment(role, args.split())
                return actual != expected
            bad = next((args for args in options[role] if fails(args)), None)
            assert bool(bad) == (t.proposals[role] != t.expected(role))
            if bad:
                assert not ep.step(f"probe {role} {bad}")["tested"]
                ep.step(f"revise {role} {t.expected(role)}")
            assert ep.step(f"probe {role} {bad or options[role][0]}")["tested"]
            ep.step(f"approve {role}")

        for role in t.roles:
            verify(role)
        update = ep.step("integrate")
        if t.changed:
            verify(update["changed_role"])
            ep.step("integrate")
        ep.step("submit")
        result = bench.practice(task, seed, [e["command"] for e in ep.history])
        assert result["result"]["passed"] and result["team"]["retested"]


def test_lab_turns_only_apply_to_explicit_practice(board, people):
    agent = bench.Episode("buzzer", 1)
    agent.step("assign iris clock lab")
    assert agent.limit == 12
    url = "/api/agent-benchmarks/practice"
    actions = ["assign iris clock lab", "assign theo gate", "probe clock 0", "probe clock 5",
               "revise clock seconds", "probe clock 5", "approve clock", "probe gate 0",
               "revise gate open", "probe gate 0", "approve gate", "integrate", "submit"]
    def practice(commands):
        return people["eve"].post(url, json={"task": "buzzer", "seed": 1, "commands": commands}, headers=H)
    assert practice(actions).json()["result"]["passed"]
    assert practice(["assign iris clock"] + actions[1:]).status_code == 422
    assert practice(actions + ["oops"] * 4).status_code == 422
