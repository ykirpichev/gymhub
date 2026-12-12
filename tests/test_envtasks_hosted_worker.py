"""The trusted supervisor cannot pass cloud/model credentials into the harness sandbox."""

import json
from types import SimpleNamespace

import pytest

from gymhub.envtasks import hosted_worker as worker


class Route:
    @staticmethod
    def https(**kw): return {"https": kw}
    @staticmethod
    def any(): return Route()
    def block(self): return {"block": True}


class Box:
    object_id = "sb-isolated"
    def __init__(self, events, result): self.events, self.result = events, result
    def exec(self, *args):
        self.events.append(("exec", args))
        return SimpleNamespace(wait=lambda: None, returncode=0)
    def poll(self): return self.result
    def terminate(self): self.events.append(("terminate",))


def fake_modal(events, result=0):
    box = Box(events, result)
    def create(*args, **kwargs):
        events.append(("create", args, kwargs))
        return box
    return SimpleNamespace(Sandbox=SimpleNamespace(create=create),
                           Image=SimpleNamespace(from_registry=lambda image: image), OutboundRoute=Route,
                           OutboundPolicy=lambda **kw: kw)


def claim():
    return {"id": "r1", "session_id": "s1", "seat": "helper", "model": "deepseek-v4-1-flash-1017",
            "deadline": worker.time.time() + 60, "board_url": "https://board.example.com",
            "image": "registry.example/agent@sha256:" + "a" * 64,
            "tokens": {"control": "trusted-controller", "mcp": "limited-tools", "inference": "limited-inference"}}


def test_native_modal_build_uses_immutable_image_id():
    modal = fake_modal([])
    modal.Image.from_id = lambda image: ("modal", image)
    image = "im-" + "A" * 22
    options = worker.sandbox_options(modal, "app", {**claim(), "image": image})
    assert options["image"] == ("modal", image)


def test_sandbox_has_scoped_credentials_exact_egress_and_no_privileged_mounts():
    options = worker.sandbox_options(fake_modal([]), "app", claim())
    assert options["image"].endswith("a" * 64)
    assert options["env"]["GYMHUB_MCP_TOKEN"] == "limited-tools"
    assert "trusted-controller" not in json.dumps(options)
    assert options["outbound_policy"] == {"allow_tls_decryption": True, "routes": [
        {"https": {"domains": ["board.example.com"]}}, {"block": True}]}
    assert options["include_oidc_identity_token"] is False
    assert not set(options) & {"secrets", "volumes", "encrypted_ports", "unencrypted_ports"}
    assert 1 <= options["timeout"] <= 60


@pytest.mark.parametrize("stop", [True, False])
def test_supervisor_registers_before_start_and_terminates_before_cleanup(stop):
    events = []
    def post(path, body, token):
        events.append(("post", body, token))
        return {"stop": stop}
    worker.supervise(fake_modal(events), "app", claim(), post, sleep=lambda _: None)
    assert events[0][0] == "create" and events[1] == ("post", {"sandbox_id": "sb-isolated"}, "trusted-controller")
    assert events[-2] == ("terminate",)
    assert events[-1][0] == "post" and events[-1][1]["finished"]
    assert any(event[0] == "exec" for event in events) is not stop


def test_control_failure_kills_worker_without_retrying_create():
    events = []
    def post(path, body, token):
        events.append(("post", body))
        if not body.get("finished"): raise RuntimeError("board unavailable")
    with pytest.raises(RuntimeError):
        worker.supervise(fake_modal(events), "app", claim(), post)
    assert sum(event[0] == "create" for event in events) == 1
    assert any(event[0] == "terminate" for event in events)
    assert not any(event[0] == "exec" for event in events)


def test_managed_config_only_allows_gymhub_tools_and_provider():
    config = worker.configuration()
    def decision(action, resource):
        import fnmatch
        matched = [p["effect"] for p in config["policies"]
                   if p["action"] == action and fnmatch.fnmatchcase(resource, p["resource"])]
        return matched[-1] if matched else "allow"
    for resource in ("shell:ls", "read:/etc/passwd", "webfetch:https://evil.example", "subagent:general"):
        assert decision("tool.use", resource) == "deny"
    assert decision("tool.use", "gymhub_run:pytest") == "allow"
    assert decision("provider.use", "openai") == "deny"
    assert decision("provider.use", "gymhub") == "allow"
    assert decision("mcp.use", "another") == "deny"
    assert config["mcp"]["servers"]["gymhub"]["codemode"] is False
    assert config["update"] == "disable"
