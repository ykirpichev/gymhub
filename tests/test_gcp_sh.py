"""deploy/gcp.sh budget and ttl (issue #24), run against a fake gcloud that records its arguments."""

import json
import re
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

FAKE_GCLOUD = """#!/usr/bin/env bash
echo "$*" >> "$GCLOUD_LOG"
case "$*" in
  "billing projects describe"*) echo "billingAccounts/AAA-BBB" ;;
  "billing budgets list"*) cat "$GCLOUD_BUDGETS" 2> /dev/null || true ;;
  "run services describe gymhub-board-staging-workers "*"status.url"*) echo https://gymhub-board-staging-workers-test.run.app ;;
  "run services list"*) echo "${FAKE_SERVICES:-[]}" ;;
  "run revisions describe"*) cat "$GCLOUD_SERVICE_ENV" ;;
  "run services describe"*) cat "$GCLOUD_SERVICE_ENV" 2> /dev/null || true ;;
esac
"""


@pytest.fixture()
def gcp(tmp_path):
    if not shutil.which("bash") or (REPO / "deploy" / "gcp.env").exists():
        pytest.skip("needs bash, and no deploy/gcp.env (it would override the test's project)")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "gcloud").write_text(FAKE_GCLOUD)
    (bin_dir / "gcloud").chmod(0o755)
    log = tmp_path / "gcloud.log"

    def run(*args, **env):
        log.write_text("")
        result = subprocess.run(
            ["bash", str(REPO / "deploy" / "gcp.sh"), *args], capture_output=True, text=True, timeout=60,
            env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "GCLOUD_LOG": str(log),
                 "GCLOUD_BUDGETS": str(tmp_path / "budgets"), "GCLOUD_SERVICE_ENV": str(tmp_path / "service_env"), "PROJECT_ID": "test-project", **env},
        )
        return result, log.read_text().splitlines()

    run.budgets = tmp_path / "budgets"
    run.service_env = tmp_path / "service_env"
    return run


def test_budget_from_env_with_alert_thresholds(gcp):
    result, calls = gcp("budget", BUDGET_USD="12.50", BUDGET_ALERT_CHANNEL="projects/p/notificationChannels/7")
    assert result.returncode == 0, result.stderr
    create = next(call for call in calls if call.startswith("billing budgets create"))
    assert "--billing-account=AAA-BBB" in create and "--budget-amount=12.50USD" in create
    assert "--filter-projects=projects/test-project" in create
    for rule in ("percent=0.5", "percent=0.9", "percent=1.0", "percent=1.0,basis=forecasted-spend"):
        assert f"--threshold-rule={rule} " in create + " "
    assert "--notifications-rule-monitoring-notification-channels=projects/p/notificationChannels/7" in create
    assert "$12.50/month" in result.stdout


def test_budget_argument_wins_and_rerun_updates(gcp):
    result, calls = gcp("budget", "7", BUDGET_USD="12")
    assert "--budget-amount=7USD" in next(call for call in calls if call.startswith("billing budgets create"))
    gcp.budgets.write_text("billingAccounts/AAA-BBB/budgets/b1\n")
    result, calls = gcp("budget", "9")
    assert result.returncode == 0, result.stderr
    assert not any(call.startswith("billing budgets create") for call in calls)
    assert any(call.startswith("billing budgets update billingAccounts/AAA-BBB/budgets/b1") and "--budget-amount=9USD" in call
               for call in calls)
    result, calls = gcp("budget", "lots")
    assert result.returncode != 0 and not any("budgets" in call for call in calls)


def test_ttl_policies_for_production_and_staging(gcp):
    from gymhub.store import EXPIRING

    result, calls = gcp("ttl")
    assert result.returncode == 0, result.stderr
    groups = sorted(call.split("--collection-group=")[1].split()[0] for call in calls)
    assert groups == sorted([*EXPIRING, *(f"staging-{name}" for name in EXPIRING)])
    assert all(call.startswith("firestore fields ttls update expire_at") and "--enable-ttl" in call for call in calls)


def test_deploy_workflow_staging_on_green_main_production_on_tags():
    yaml = pytest.importorskip("yaml")
    text = (REPO / ".github" / "workflows" / "deploy.yml").read_text()
    workflow = yaml.safe_load(text)
    triggers = workflow[True]  # YAML 1.1 reads the key `on` as True
    assert triggers["push"]["tags"] == ["v*"] and "branches" not in triggers["push"]
    assert triggers["workflow_run"]["workflows"] == ["tests"] and triggers["workflow_run"]["branches"] == ["main"]
    job = workflow["jobs"]["deploy"]
    assert "startsWith(github.ref, 'refs/tags/v')" in job["if"]
    assert "github.event_name == 'push' && 'production'" in job["env"]["TARGET"]
    gate = job["steps"][0]
    assert gate["if"] == "github.event_name == 'push'" and "tests.yml/runs?head_sha=$SHA&event=push&branch=main" in gate["run"]
    # The deployer's identity accepts exactly what the workflow deploys from: main and v* tags.
    script = (REPO / "deploy" / "gcp.sh").read_text()
    assert ("assertion.repository == '$repo' && (assertion.ref == 'refs/heads/main' || "
            "assertion.ref.startsWith('refs/tags/v'))") in script


def test_guard_sets_up_the_kill_switch_and_its_budget(gcp):
    result, calls = gcp("guard", "5", OWNER_EMAIL="me@example.com")
    assert result.returncode == 0, result.stderr
    deploy = next(call for call in calls if call.startswith("functions deploy gymhub-guard"))
    assert "--trigger-topic gymhub-guard" in deploy and "--max-instances 1" in deploy
    assert "GUARD_SERVICES=gymhub-board,gymhub-board-workers,gymhub-board-staging,gymhub-board-staging-workers" in deploy
    assert any("topics add-iam-policy-binding gymhub-guard" in call and "gymhub-board@test-project" in call for call in calls)
    create = next(call for call in calls if call.startswith("billing budgets create"))
    assert "--budget-amount=5USD" in create and "--notifications-rule-pubsub-topic=projects/test-project/topics/gymhub-guard" in create


def test_reopen_opens_the_board_and_its_workers(gcp):
    result, calls = gcp("reopen")
    assert result.returncode == 0, result.stderr
    updates = [call for call in calls if call.startswith("run services update")]
    assert [call.split()[3] for call in updates] == ["gymhub-board", "gymhub-board-workers"]
    assert all("--ingress all" in call for call in updates)


def test_a_ci_deploy_never_puts_an_open_board_back_behind_iap(gcp):
    """Prod went public with Google sign-in (2026-12-03); a GCP_ENV secret still saying AUTH_MODE=iap must not revert it."""
    service = lambda auth: json.dumps({"spec": {"template": {"spec": {"containers": [{"env": [  # noqa: E731
        {"name": "GYMHUB_STORE", "value": "firestore:x"}, {"name": "GYMHUB_AUTH", "value": auth}]}]}}}})
    gcp.service_env.write_text(service("app"))
    result, calls = gcp("deploy", AUTH_MODE="iap", DEPLOY_CI="1")
    assert result.returncode == 1 and "Not deploying" in result.stderr
    assert not any(call.startswith("run deploy") for call in calls)
    # Staging is IAP by design: its check reads the staging service, which runs IAP.
    gcp.service_env.write_text(service("iap"))
    result, _calls = gcp("deploy", "staging", AUTH_MODE="app", DEPLOY_CI="1")
    assert "Not deploying" not in result.stderr


def test_environment_tasks_are_on_for_staging_only(gcp):
    if not shutil.which("rsync"):
        pytest.skip("gcp.sh deploy stages the board image with rsync")
    gcp.service_env.write_text(json.dumps({"spec": {"template": {"spec": {"containers": [{"env": [
        {"name": "GYMHUB_AUTH", "value": "iap"}]}]}}}}))
    _result, calls = gcp("deploy", "staging", AUTH_MODE="iap", OWNER_EMAIL="owner@example.com")
    assert _result.returncode == 0, _result.stderr
    assert any(call.startswith("run deploy") and "GYMHUB_ENV_TASKS=1" in call for call in calls)
    _result, calls = gcp("deploy", "staging", AUTH_MODE="iap", OWNER_EMAIL="owner@example.com", STAGING_ENV_TASKS="0")
    deploys = [call for call in calls if call.startswith("run deploy")]
    assert deploys and not any("GYMHUB_ENV_TASKS" in call for call in deploys)
    # Production runs tasks as a pilot (admins and invited members) unless gcp.env says otherwise.
    _result, calls = gcp("deploy", AUTH_MODE="iap", OWNER_EMAIL="owner@example.com")
    assert any(call.startswith("run deploy") and "GYMHUB_ENV_TASKS=pilot" in call for call in calls)
    _result, calls = gcp("deploy", AUTH_MODE="iap", OWNER_EMAIL="owner@example.com", PRODUCTION_ENV_TASKS="0")
    deploys = [call for call in calls if call.startswith("run deploy")]
    assert deploys and not any("GYMHUB_ENV_TASKS" in call for call in deploys)
    _result, calls = gcp("deploy", AUTH_MODE="iap", OWNER_EMAIL="owner@example.com", PRODUCTION_ENV_TASKS="1")
    assert any(call.startswith("run deploy") and "GYMHUB_ENV_TASKS=1" in call for call in calls)


def test_hosted_configuration_is_staging_only_and_secrets_stay_on_workers(gcp):
    if not shutil.which("rsync"):
        pytest.skip("gcp.sh deploy needs rsync")
    settings = {"sponsors": "pilot-user", "image": "im-" + "a"*22, "validated": "opencode-2.5.1",
                "endpoints": {"deepseek-v4-1-flash-1017": "deepseek.us-west.modal.direct",
                              "kimi-k3-1-pro": "kimi.us-west.modal.direct"}}
    env = dict(OWNER_EMAIL="owner@example.com", DEPLOY_CI="1", AUTH_MODE="iap", PYTHON=sys.executable,
               STAGING_HOSTED_CONFIG=json.dumps(settings))
    result, calls = gcp("deploy", "staging", **env)
    assert result.returncode == 0, result.stderr
    web, worker = [call for call in calls if call.startswith("run deploy")]
    for call in (web, worker):
        # Every deploy names a new revision: reusing a fixed name left prod on an old revision.
        assert re.search(r"--revision-suffix g[0-9a-z]+-\d{10}\b", call)
        assert "GYMHUB_HOSTED_BOARD_URL=https://gymhub-board-staging-workers-test.run.app" in call
        assert "GYMHUB_HOSTED_SPONSORS=pilot-user" in call
    assert "GYMHUB_WORKER_URL=https://gymhub-board-staging-workers-test.run.app" in web
    # ...and serves it, even if traffic was once pinned to a named revision.
    for service in ("gymhub-board-staging", "gymhub-board-staging-workers"):
        assert any(c.startswith(f"run services update-traffic {service} ") and "--to-latest" in c for c in calls)
    for secret in ("GYMHUB_HOSTED_DISPATCH_KEY", "GYMHUB_MODAL_PROXY_TOKEN"):
        assert secret in worker and secret not in web
    result, calls = gcp("deploy", **env)
    assert result.returncode == 0, result.stderr
    assert not any("GYMHUB_HOSTED" in call or "GYMHUB_MODAL_PROXY_TOKEN" in call for call in calls)
    settings["sponsors"] = "pilot-user|GYMHUB_AUTH=app"
    result, calls = gcp("deploy", "staging", **{**env, "STAGING_HOSTED_CONFIG": json.dumps(settings)})
    assert result.returncode != 0 and not any(call.startswith("run deploy") for call in calls)


def test_planner_opt_in_is_production_only(gcp):
    if not shutil.which("rsync"):
        pytest.skip("gcp.sh deploy needs rsync")
    env = dict(OWNER_EMAIL="owner@example.com", DEPLOY_CI="1", AUTH_MODE="app", PYTHON=sys.executable,
               STAGING_AUTH_MODE="app", GOOGLE_CLIENT_ID="example", PRODUCTION_PLANNER_SECRET="inference:1",
               PRODUCTION_PLANNER_ENDPOINT="deepseek.us-west.modal.direct")
    result, calls = gcp("deploy", **env)
    assert result.returncode == 0, result.stderr
    deploy = next(c for c in calls if c.startswith("run deploy"))
    assert "GYMHUB_PLANNER_ENDPOINT=deepseek.us-west.modal.direct" in deploy
    assert "/var/run/gymhub-planner/inference=inference:1" in deploy
    assert "--memory 1Gi" in deploy
    result, calls = gcp("deploy", "staging", **env)
    assert result.returncode == 0, result.stderr
    assert not any("GYMHUB_PLANNER_ENDPOINT" in c or "/var/run/gymhub-planner" in c for c in calls)
    result, calls = gcp("deploy", **{**env, "PRODUCTION_PLANNER_ENDPOINT": "wrong|GYMHUB_AUTH=dev"})
    assert result.returncode != 0 and not any(c.startswith("run deploy") for c in calls)


def test_production_deploy_keeps_only_the_live_hosted_pilot(gcp):
    if not shutil.which("rsync"):
        pytest.skip("gcp.sh deploy needs rsync")
    origin = "https://gymhub-board-test.run.app"
    service = {"metadata": {"name": "gymhub-board"}, "status": {"url": origin, "traffic": [
        {"revisionName": "candidate", "tag": "new"}, {"revisionName": "live", "percent": 100}]}}
    env = dict(OWNER_EMAIL="owner@example.com", DEPLOY_CI="1", AUTH_MODE="app", PYTHON=sys.executable,
               GOOGLE_CLIENT_ID="example", FAKE_SERVICES=json.dumps([service]))
    fields = {"GYMHUB_AUTH": "app", "GYMHUB_HOSTED_AGENTS": "pilot", "GYMHUB_HOSTED_BOARD_URL": origin,
              "GYMHUB_HOSTED_SPONSORS": "g_1,g_2", "GYMHUB_HOSTED_VALIDATED": "opencode-2.5.1",
              "GYMHUB_HOSTED_MODEL_ENDPOINTS": '{"model":"example"}', "GYMHUB_OPENCODE_IMAGE": "im-test",
              "UNRELATED": "unused"}
    values = [{"name": k, "value": v} for k, v in fields.items()]
    for name, secret in (("GYMHUB_HOSTED_DISPATCH_KEY", "dispatch"), ("GYMHUB_MODAL_PROXY_TOKEN", "model")):
        values.append({"name": name, "valueFrom": {"secretKeyRef": {"name": secret, "key": "2"}}})
    gcp.service_env.write_text(json.dumps({"spec": {"containers": [{"env": values}]}}))
    result, calls = gcp("deploy", **env)
    assert result.returncode == 0, result.stderr
    assert any(call.startswith("run revisions describe live ") for call in calls)
    deploy = next(c for c in calls if c.startswith("run deploy"))
    assert "GYMHUB_HOSTED_SPONSORS=g_1,g_2" in deploy and "UNRELATED" not in deploy
    assert "GYMHUB_HOSTED_DISPATCH_KEY=dispatch:2,GYMHUB_MODAL_PROXY_TOKEN=model:2" in deploy
    result, calls = gcp("deploy", **env, PRODUCTION_HOSTED_AGENTS="off")
    assert result.returncode == 0, result.stderr
    assert not any("GYMHUB_HOSTED" in c for c in calls)
