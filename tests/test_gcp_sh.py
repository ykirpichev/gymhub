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

# The public board answers /api/version with the commit of the last deploy (or FAKE_SERVED_COMMIT).
FAKE_CURL = """#!/usr/bin/env bash
echo "curl $*" >> "$GCLOUD_LOG"
commit="$(grep '^run deploy ' "$GCLOUD_LOG" | grep -o 'GYMHUB_COMMIT=[^|]*' | tail -1 | cut -d= -f2 | cut -d' ' -f1)"
echo "{\\"commit\\": \\"${FAKE_SERVED_COMMIT:-$commit}\\"}"
"""

FAKE_GCLOUD = """#!/usr/bin/env bash
echo "$*" >> "$GCLOUD_LOG"
case "$*" in
  "billing projects describe"*) echo "billingAccounts/AAA-BBB" ;;
  "billing budgets list"*) cat "$GCLOUD_BUDGETS" 2> /dev/null || true ;;
  "run services describe gymhub-board-staging-workers "*"status.url"*) echo https://gymhub-board-staging-workers-test.run.app ;;
  "run deploy "*"--source "*)
    while [[ $# -gt 0 && "$1" != --source ]]; do shift; done
    cp "$2/Dockerfile" "$GCLOUD_LOG.dockerfile" ;;
  "run services describe "*"json(status.traffic"*)
    if [[ "$4" == gymhub-board-staging && -n "${FAKE_STAGING:-}" ]]; then echo "$FAKE_STAGING"; exit; fi
    # Traffic as Cloud Run reports it after update-traffic --to-latest: the last deployed revision of this service.
    # FAKE_PINNED: traffic stays on a named revision, as prod's did when it was pinned by hand.
    suffix="$(grep "^run deploy $4 " "$GCLOUD_LOG" | grep -o -- '--revision-suffix [^ ]*' | tail -1 | cut -d' ' -f2)"
    echo "{\\"status\\": {\\"latestReadyRevisionName\\": \\"$4-$suffix\\", \\"traffic\\": [{\\"revisionName\\": \\"${FAKE_PINNED:-$4-$suffix}\\", \\"percent\\": 100}]}}" ;;
  "run services describe "*"value(status.url)"*) echo "https://$4-test.run.app" ;;
  "run services list"*) echo "${FAKE_SERVICES:-[]}" ;;
  "run revisions describe prod-live "*) echo "$FAKE_PROD" ;;
  "run revisions describe"*) cat "$GCLOUD_SERVICE_ENV" ;;
  "run services describe"*) cat "$GCLOUD_SERVICE_ENV" 2> /dev/null || true ;;
esac
"""


# Python for gcp.sh: packing the courses and the worker bundle takes seconds per deploy and no test reads
# them, so those steps only leave an empty stand-in; everything else runs on the real interpreter.
FAKE_PYTHON = f"""#!/usr/bin/env bash
case "$1 $2 $3" in
  "-m gymhub.courses pack") mkdir -p "$4"; exit ;;
  "-m gymhub.bundle "*) touch "$3"; exit ;;
  "-m gymhub.gymsfetch ") exit ;;
esac
exec {sys.executable} "$@"
"""


@pytest.fixture()
def gcp(tmp_path):
    if not shutil.which("bash") or (REPO / "deploy" / "gcp.env").exists():
        pytest.skip("needs bash, and no deploy/gcp.env (it would override the test's project)")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "gcloud").write_text(FAKE_GCLOUD)
    (bin_dir / "gcloud").chmod(0o755)
    (bin_dir / "curl").write_text(FAKE_CURL)
    (bin_dir / "curl").chmod(0o755)
    (bin_dir / "python").write_text(FAKE_PYTHON)
    (bin_dir / "python").chmod(0o755)
    log = tmp_path / "gcloud.log"

    def run(*args, **env):
        if env.get("PYTHON", sys.executable) == sys.executable:
            env["PYTHON"] = str(bin_dir / "python")
        log.write_text("")
        result = subprocess.run(
            ["bash", str(REPO / "deploy" / "gcp.sh"), *args], capture_output=True, text=True, timeout=60,
            env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "GCLOUD_LOG": str(log),
                 "GCLOUD_BUDGETS": str(tmp_path / "budgets"), "GCLOUD_SERVICE_ENV": str(tmp_path / "service_env"), "PROJECT_ID": "test-project", **env},
        )
        return result, log.read_text().splitlines()

    run.budgets = tmp_path / "budgets"
    run.service_env = tmp_path / "service_env"
    run.dockerfile = tmp_path / "gcloud.log.dockerfile"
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
    assert triggers["push"]["tags"] == ["v*"] and triggers["push"]["branches"] == ["main"]
    assert triggers["workflow_run"]["workflows"] == ["tests"] and triggers["workflow_run"]["branches"] == ["main"]
    job = workflow["jobs"]["deploy"]
    # A push to main deploys staging at once; a tag deploys production; a green main run only auto-promotes.
    assert "vars.AUTO_PROMOTE == '1' && github.event.workflow_run.conclusion == 'success'" in job["if"]
    assert "startsWith(github.ref, 'refs/tags/v') && 'production'" in job["env"]["TARGET"]
    assert job["env"]["TARGET"].endswith("|| 'staging' }}")
    steps = {step.get("name"): step for step in job["steps"]}
    # Staging deploys every push at once, so every production path checks the full suite on main first.
    gate = steps["Tests passed on main for the commit production gets"]
    assert "refs/tags/v" in gate["if"] and "rebuild" in gate["if"] and "main-tests-passed.sh" in gate["run"]
    assert steps["Deploy"]["env"]["PROMOTE_REQUIRES_MAIN_TESTS"] == "1"
    script = (REPO / "deploy" / "main-tests-passed.sh").read_text()
    assert "tests.yml/runs?head_sha=$sha&event=push&branch=main" in script and '"completed success")' in script
    assert 'main-tests-passed.sh" "$commit"' in (REPO / "deploy" / "gcp.sh").read_text()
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


def test_a_deploy_never_drops_the_study_planner_from_production(gcp):
    """The selection assistant and study chat need the planner settings; settings without them must not switch them off."""
    service = {"metadata": {"name": "gymhub-board"}, "status": {"url": "https://board.test", "latestReadyRevisionName": "unreleased",
               "traffic": [{"revisionName": "live", "percent": 100}, {"revisionName": "unreleased", "tag": "preview"}]}}
    env = _app_env(FAKE_SERVICES=json.dumps([service]))
    # An unreadable production revision is not evidence that the planner is off.
    result, calls = gcp("deploy", **env)
    assert result.returncode and not any(call.startswith("run deploy") for call in calls)
    gcp.service_env.write_text(json.dumps({"spec": {"containers": [{"env": [
        {"name": "GYMHUB_AUTH", "value": "app"}, {"name": "GYMHUB_PLANNER_ENDPOINT", "value": "ds.us-west.modal.direct"}]}]}}))
    result, calls = gcp("deploy", **env)
    assert result.returncode == 1 and "PRODUCTION_PLANNER_ENDPOINT" in result.stderr
    assert any(call.startswith("run revisions describe live ") for call in calls)
    assert not any(call.startswith("run deploy") for call in calls)
    result, calls = gcp("deploy", PRODUCTION_PLANNER="off", DEPLOY_IMAGE="test-image", **env)
    assert result.returncode == 0, result.stderr
    assert any(call.startswith("run deploy") for call in calls)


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
    assert any(call.startswith("run deploy") and "GYMHUB_OPEN_COURSES=flash-attention flash-kernels pytorch-numpy|" in call
               for call in calls)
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
    assert not any("GYMHUB_PLANNER_ENDPOINT" in c or "/var/run/gymhub-planner" in c or "inference:1" in c for c in calls)
    assert any("GYMHUB_BUILD_OPENCODE=1" in c for c in calls)
    dockerfile = gcp.dockerfile.read_text()
    assert "COPY --from=planner-harness" in dockerfile and "RUN test -x /app/.tools/opencode" in dockerfile
    assert "deepseek.us-west.modal.direct" not in dockerfile and "inference:1" not in dockerfile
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


def _app_env(**extra):
    return dict(OWNER_EMAIL="owner@example.com", DEPLOY_CI="1", AUTH_MODE="app", PYTHON=sys.executable,
                GOOGLE_CLIENT_ID="example", RETRY_SECONDS="0", **extra)


def test_production_read_limit_survives_deploys_without_changing_staging(gcp):
    service = {"metadata": {"name": "gymhub-board"}, "status": {"url": "https://board.test", "traffic": [
        {"revisionName": "preview", "tag": "candidate"}, {"revisionName": "live", "percent": 100}]}}
    env = _app_env(FAKE_SERVICES=json.dumps([service]), DEPLOY_IMAGE="test-image")
    setting = {"name": "GYMHUB_DAILY_READS", "value": "100000"}
    gcp.service_env.write_text(json.dumps({"spec": {"containers": [{"env": [setting]}]}}))
    result, calls = gcp("deploy", **env)
    assert result.returncode == 0, result.stderr
    assert any(c.startswith("run revisions describe live ") for c in calls)
    deployment = next(c for c in calls if c.startswith("run deploy"))
    assert "GYMHUB_DAILY_READS=100000" in deployment
    assert "GYMHUB_BUNDLE_GRADING=1" in deployment
    result, calls = gcp("deploy", PRODUCTION_DAILY_READS="40000", **env)
    assert result.returncode == 0, result.stderr
    assert "GYMHUB_DAILY_READS=40000" in next(c for c in calls if c.startswith("run deploy"))
    result, calls = gcp("deploy", "staging", PRODUCTION_DAILY_READS="100000", **env)
    assert result.returncode == 0, result.stderr
    assert not any("GYMHUB_DAILY_READS=" in c for c in calls)
    result, calls = gcp("deploy", PRODUCTION_DAILY_READS="3|GYMHUB_AUTH=dev", **env)
    assert result.returncode and not any(c.startswith("run deploy") for c in calls)


def test_a_deploy_fails_unless_its_revision_serves_and_reports_its_commit(gcp):
    """Prod kept serving a hand-pinned revision through two "successful" deploys (2026-12-14)."""
    if not shutil.which("rsync"):
        pytest.skip("gcp.sh deploy needs rsync")
    result, calls = gcp("deploy", **_app_env())
    assert result.returncode == 0, result.stderr
    deploy = next(c for c in calls if c.startswith("run deploy gymhub-board "))
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    assert f"GYMHUB_COMMIT={commit}" in deploy and "--source " in deploy
    assert "serves gymhub-board-g" in result.stdout and "(100% of traffic)" in result.stdout
    assert any(c.startswith("curl ") and c.endswith("https://gymhub-board-test.run.app/api/version") for c in calls)
    result, _calls = gcp("deploy", **_app_env(FAKE_PINNED="gymhub-board-learn-fa4522c"))
    assert result.returncode != 0 and "serves gymhub-board-learn-fa4522c, not the revision just deployed" in result.stderr
    result, _calls = gcp("deploy", **_app_env(FAKE_SERVED_COMMIT="0ld"))
    assert result.returncode != 0 and "reports commit '0ld'" in result.stderr


def test_promote_deploys_staging_image_to_production_without_building(gcp, tmp_path):
    staging = {"status": {"latestReadyRevisionName": "gymhub-board-staging-gabc1234-1214",
                          "traffic": [{"latestRevision": True, "percent": 100}]}}
    digest = "us-central1-docker.pkg.dev/test-project/cloud-run-source-deploy/gymhub-board-staging@sha256:" + "a" * 64
    commit = "abc1234" + "0" * 33
    gcp.service_env.write_text(json.dumps({"spec": {"containers": [{"env": [
        {"name": "GYMHUB_AUTH", "value": "iap"}, {"name": "GYMHUB_COMMIT", "value": commit}]}]},
        "status": {"imageDigest": digest}}))
    env = _app_env(FAKE_STAGING=json.dumps(staging))
    result, calls = gcp("promote", **env)
    assert result.returncode == 0, result.stderr
    assert "run revisions describe gymhub-board-staging-gabc1234-1214 " in "\n".join(calls) + " "
    deploy = next(c for c in calls if c.startswith("run deploy "))
    assert deploy.startswith("run deploy gymhub-board ") and f"--image {digest}" in deploy and "--source" not in deploy
    assert f"GYMHUB_COMMIT={commit}" in deploy and "--revision-suffix gabc1234-" in deploy
    assert "GYMHUB_STORE_PREFIX" not in deploy and "GYMHUB_AUTH=app" in deploy  # production's settings, not staging's
    # In a workflow, the live commit goes to the job that updates the task host.
    output = tmp_path / "output"
    result, _ = gcp("promote", GITHUB_OUTPUT=str(output), **env)
    assert result.returncode == 0 and output.read_text() == f"commit={commit}\n"
    # A tag promotes only the commit staging runs.
    result, calls = gcp("promote", "abc1234", **env)
    assert result.returncode == 0, result.stderr
    result, calls = gcp("promote", "def5678", **env)
    assert result.returncode != 0 and "Staging runs" in result.stderr and not any(c.startswith("run deploy") for c in calls)
    # Staging deployed before promote existed (no commit stamp): build instead.
    gcp.service_env.write_text(json.dumps({"spec": {"containers": [{"env": []}]}, "status": {"imageDigest": digest}}))
    result, calls = gcp("promote", **env)
    assert result.returncode != 0 and "deploy/gcp.sh deploy" in result.stderr and not any(c.startswith("run deploy") for c in calls)


def test_promote_uses_the_live_production_read_cap_instead_of_staging(gcp):
    # Cloud Run can return latestRevision without a revisionName for the traffic target.
    live = {"metadata": {"name": "gymhub-board"}, "status": {"url": "https://board.test",
            "latestReadyRevisionName": "prod-live", "traffic": [{"latestRevision": True, "percent": 100}]}}
    staging = {"status": {"traffic": [{"revisionName": "stage-live", "percent": 100}]}}
    digest = "us-central1-docker.pkg.dev/test-project/cloud-run-source-deploy/gymhub-board-staging@sha256:" + "a" * 64
    gcp.service_env.write_text(json.dumps({"spec": {"containers": [{"env": [
        {"name": "GYMHUB_COMMIT", "value": "a" * 40}, {"name": "GYMHUB_DAILY_READS", "value": "10000"}]}]},
        "status": {"imageDigest": digest}}))
    production = {"spec": {"containers": [{"env": [{"name": "GYMHUB_DAILY_READS", "value": "100000"}]}]}}
    env = _app_env(FAKE_STAGING=json.dumps(staging), FAKE_SERVICES=json.dumps([live]), FAKE_PROD=json.dumps(production))
    result, calls = gcp("promote", **env)
    assert result.returncode == 0, result.stderr
    deploy = next(c for c in calls if c.startswith("run deploy gymhub-board "))
    assert re.findall(r"GYMHUB_DAILY_READS=([0-9]+)", deploy) == ["100000"]


def test_local_settings_save_keeps_planner_metadata(tmp_path):
    script = (REPO / "deploy/gcp.sh").read_text().split("\ncase ")[0]
    # Exercise save_env in an isolated directory without running a cloud command.
    path = tmp_path / "save.sh"
    path.write_text(script + "\nsave_env\n")
    settings = {"PROJECT_ID": "test", "OWNER_EMAIL": "test@example.com", "PRODUCTION_PLANNER_ENDPOINT": "ds.us-west.modal.direct",
                "PRODUCTION_PLANNER_SECRET": "inference:3", "PRODUCTION_PLANNER": "off"}
    subprocess.run(["bash", str(path)], env={**os.environ, **settings}, check=True)
    saved = (tmp_path / "gcp.env").read_text().splitlines()
    for name, value in settings.items():
        assert f"{name}={value}" in saved


def test_ci_planner_settings_are_an_atomic_pair(tmp_path):
    yaml = pytest.importorskip("yaml")
    workflow = yaml.safe_load((REPO / ".github/workflows/deploy.yml").read_text())
    steps = {s.get("name"): s for s in workflow["jobs"]["deploy"]["steps"]}
    settings = steps["Settings"]
    assert settings["env"]["PLANNER_ENDPOINT"] == "${{ secrets.PRODUCTION_PLANNER_ENDPOINT }}"
    assert settings["env"]["PLANNER_REF"] == "${{ secrets.PRODUCTION_PLANNER_SECRET }}"
    assert "env.TARGET == 'production'" in steps["Deploy"]["env"]["GYMHUB_QWEN4_ENDPOINT"]
    assert "secrets.PRODUCTION_QWEN4_ENDPOINT" in steps["Deploy"]["env"]["GYMHUB_QWEN4_ENDPOINT"]
    (tmp_path / "deploy").mkdir()
    legacy = "PROJECT_ID=project\nPRODUCTION_PLANNER_ENDPOINT=old\nPRODUCTION_PLANNER_SECRET=old:1"
    for host, ref, expected in [
        ("", "", "old old:1"),
        ("new", "new:2", "new new:2"),
        ("new", "", "new "),
        ("", "new:2", " new:2"),
        ("$(touch unexpected)", "new:2", "$(touch unexpected) new:2"),
    ]:
        result = subprocess.run(["bash", "-e", "-c", settings["run"] + """
source deploy/gcp.env
printf '%s %s %s' "$PROJECT_ID" "$PRODUCTION_PLANNER_ENDPOINT" "$PRODUCTION_PLANNER_SECRET"
"""], cwd=tmp_path, check=True, capture_output=True, text=True,
            env={**os.environ, "GCP_ENV": legacy, "PLANNER_ENDPOINT": host, "PLANNER_REF": ref})
        assert result.stdout == "project " + expected
        assert not (tmp_path / "unexpected").exists()


def test_planner_promotion_requires_a_compatible_image(gcp):
    staging = {"status": {"traffic": [{"revisionName": "stage", "percent": 100}]}}
    digest = "registry.example/board@sha256:" + "a" * 64
    commit = "b" * 40
    fields = [{"name": "GYMHUB_COMMIT", "value": commit}]
    revision = {"spec": {"containers": [{"env": fields}]}, "status": {"imageDigest": digest}}
    env = _app_env(FAKE_STAGING=json.dumps(staging), PRODUCTION_PLANNER_ENDPOINT="model.us-west.modal.direct",
                   PRODUCTION_PLANNER_SECRET="inference:7")
    gcp.service_env.write_text(json.dumps(revision))
    result, calls = gcp("promote", commit, **env)
    assert result.returncode and "planner executable" in result.stderr
    assert not any(c.startswith("run deploy") for c in calls)
    fields.append({"name": "GYMHUB_BUILD_OPENCODE", "value": "1"})
    gcp.service_env.write_text(json.dumps(revision))
    result, calls = gcp("promote", commit, **env)
    assert result.returncode == 0, result.stderr
    deploy = next(c for c in calls if c.startswith("run deploy "))
    assert f"--image {digest}" in deploy and "--memory 1Gi" in deploy
    assert "GYMHUB_PLANNER_ENDPOINT=model.us-west.modal.direct" in deploy
    assert "/var/run/gymhub-planner/inference=inference:7" in deploy
    assert "GYMHUB_BUILD_OPENCODE" not in deploy
    for change in ({"PRODUCTION_PLANNER_SECRET": ""}, {"PRODUCTION_PLANNER_ENDPOINT": ""},
                   {"PRODUCTION_PLANNER_SECRET": "inference:latest"}, {"AUTH_MODE": "iap"}):
        result, calls = gcp("promote", **{**env, **change})
        assert result.returncode and not any(c.startswith("run deploy") for c in calls)
    result, calls = gcp("promote", **env, PRODUCTION_PLANNER="off")
    assert result.returncode == 0, result.stderr
    assert not any("GYMHUB_PLANNER_ENDPOINT" in c or "inference:7" in c for c in calls)


def test_deploy_workflow_promotes_staging_image_for_production():
    yaml = pytest.importorskip("yaml")
    workflow = yaml.safe_load((REPO / ".github" / "workflows" / "deploy.yml").read_text())
    assert workflow[True]["workflow_dispatch"]["inputs"]["rebuild"]["default"] is False
    steps = {step.get("name"): step for step in workflow["jobs"]["deploy"]["steps"]}
    run = steps["Deploy"]["run"]
    assert 'deploy/gcp.sh promote "$SHA"' in run and "deploy/gcp.sh deploy staging" in run
    assert "github.event_name == 'workflow_run'" in steps["Deploy"]["env"]["TAG"]  # auto-promote names its commit


def test_sync_courses_runs_a_job_with_staging_image_account_and_store(gcp):
    """deploy.yml's fast path for course-only pushes: no build, no deploy, staging's own settings."""
    image = "us-central1-docker.pkg.dev/test-project/cloud-run-source-deploy/gymhub-board-staging@sha256:" + "b" * 64
    gcp.service_env.write_text(json.dumps({
        "spec": {"template": {"spec": {"serviceAccountName": "gymhub-board@test-project.iam.gserviceaccount.com",
                                       "containers": [{"image": image, "env": [
                                           {"name": "GYMHUB_STORE", "value": "firestore:test-project"},
                                           {"name": "GYMHUB_STORE_PREFIX", "value": "staging-"},
                                           {"name": "GYMHUB_ADMIN_EMAILS", "value": "a@example.com,b@example.com"},
                                           {"name": "GYMHUB_AUTH", "value": "iap"},
                                           {"name": "ANTHROPIC_API_KEY", "valueFrom": {"secretKeyRef": {}}}]}]}}},
        "status": {"latestReadyRevisionName": "gymhub-board-staging-g1"}}))
    commit = "c" * 40
    result, calls = gcp("sync-courses", commit, "gymhub/curricula/golang.gym.md", "gymhub/curricula/cpp.gym.md")
    assert result.returncode == 0, result.stderr
    job = next(c for c in calls if c.startswith("run jobs deploy "))
    assert job.startswith("run jobs deploy gymhub-board-staging-courses ") and f"--image {image}" in job
    assert "--service-account gymhub-board@test-project.iam.gserviceaccount.com" in job
    # Split as gcloud does: the delimiter must not occur in a value, and email addresses hold "@" and ",".
    delimiter, pairs = re.search(r"--set-env-vars \^(.)\^(\S+)", job).groups()
    assert dict(pair.split("=", 1) for pair in pairs.split(delimiter)) == {
        "GYMHUB_STORE": "firestore:test-project", "GYMHUB_STORE_PREFIX": "staging-",
        "GYMHUB_ADMIN_EMAILS": "a@example.com,b@example.com"}
    assert "GYMHUB_AUTH" not in job and "ANTHROPIC" not in job  # only what the upload needs
    assert (f"--args -m,gymhub.courses,sync,--ref,{commit},--repo,ykirpichev/gymhub,"
            "gymhub/curricula/golang.gym.md,gymhub/curricula/cpp.gym.md ") in job
    assert "--execute-now --wait" in job and not any(c.startswith("run deploy") for c in calls)
    # Only production's and staging's own courses, at a full commit.
    for bad in [("main", "gymhub/curricula/cpp.gym.md"), (commit, "deploy/gcp.sh"), (commit,)]:
        result, calls = gcp("sync-courses", *bad)
        assert result.returncode != 0 and not any(c.startswith("run jobs") for c in calls)


@pytest.mark.parametrize("files, expected", [
    (["modified gymhub/curricula/cpp.gym.md", "added gymhub/curricula/new-one.gym.md"],
     "paths=gymhub/curricula/cpp.gym.md gymhub/curricula/new-one.gym.md"),
    (["modified gymhub/curricula/cpp.gym.md", "modified gymhub/courses.py"], "paths="),
    (["removed gymhub/curricula/cpp.gym.md"], "paths="),
    (["modified gymhub/curricula/README.md"], "paths="),
    (["modified gymhub/curricula/rust.gym.md", "modified CHANGELOG.md", "modified tests/test_language_courses.py",
      "added tests/ui/check_rust.cjs", "modified docs/rust.md"], "paths=gymhub/curricula/rust.gym.md"),
    (["modified CHANGELOG.md", "modified tests/test_x.py"], "paths="),  # no course: a deploy as before
    (["modified gymhub/curricula/rust.gym.md", "modified gymhub/board/static/refresher-rust.js"], "paths="),
    (["-"], "paths="),  # 300+ files, or not a fast-forward
])
def test_courses_only_decides_the_fast_path(tmp_path, files, expected):
    if not shutil.which("bash"):
        pytest.skip("needs bash")
    gh = tmp_path / "gh"
    gh.write_text("#!/usr/bin/env bash\ncat \"$FAKE_FILES\"\n")
    gh.chmod(0o755)
    (tmp_path / "files").write_text("\n".join(files) + "\n")
    env = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "FAKE_FILES": str(tmp_path / "files"),
           "GITHUB_REPOSITORY": "o/r"}
    run = lambda *args: subprocess.run(["bash", str(REPO / "deploy/courses-only.sh"), *args],  # noqa: E731
                                       capture_output=True, text=True, env=env, timeout=30)
    assert run("a" * 40, "b" * 40).stdout.strip() == expected
    assert run("0" * 40, "b" * 40).stdout.strip() == "paths="  # a new branch: no before


def test_deploy_workflow_uploads_course_only_pushes_and_falls_back_to_a_deploy():
    yaml = pytest.importorskip("yaml")
    steps = {s.get("name"): s for s in yaml.safe_load((REPO / ".github/workflows/deploy.yml").read_text())["jobs"]["deploy"]["steps"]}
    decide, sync = steps["Only course text changed?"], steps["Upload the changed courses to staging"]
    assert "env.TARGET == 'staging'" in decide["if"] and "courses-only.sh" in decide["run"]
    assert sync["continue-on-error"] is True and "sync-courses" in sync["run"]
    for name in ["Deploy", "Fetch the gyms (gyms.lock pins a commit of the gyms repository)",
                 "Install standalone study reader build dependencies"]:
        assert "steps.sync.outcome != 'success'" in steps[name]["if"]


def test_production_release_updates_the_task_host_to_the_same_commit():
    """The host grades and publishes Rattle with the code it was deployed with, and nothing else wakes it."""
    yaml = pytest.importorskip("yaml")
    load = lambda name: yaml.safe_load((REPO / ".github/workflows" / name).read_text())  # noqa: E731
    jobs, host = load("deploy.yml")["jobs"], load("modal-taskhost.yml")
    assert jobs["deploy"]["outputs"]["commit"].startswith("${{ steps.deploy.outputs.commit")
    call = jobs["taskhost"]
    assert call["uses"] == "./.github/workflows/modal-taskhost.yml" and call["secrets"] == "inherit"
    assert call["with"] == {"target": "production", "ref": "${{ needs.deploy.outputs.commit }}"}
    assert call["if"] == "needs.deploy.outputs.commit != ''"  # staging and failed releases leave it alone
    assert set(host[True]["workflow_call"]["inputs"]) == set(call["with"])  # YAML reads the key `on` as true
    checkout = next(s for s in host["jobs"]["deploy"]["steps"] if str(s.get("uses")).startswith("actions/checkout"))
    assert checkout["with"]["ref"] == "${{ inputs.ref || github.sha }}"


def test_reading_emails_are_optional_and_only_the_job_uses_smtp(gcp):
    env = _app_env(DEPLOY_IMAGE="test-image", PRODUCTION_READING_EMAIL_URL="https://board.test",
                   READING_EMAIL_SA="mail@test-project.example", GYMHUB_READING_SMTP_HOST="smtp.test",
                   GYMHUB_READING_FROM="hello@board.test")
    result, calls = gcp("deploy", **env)
    assert result.returncode == 0, result.stderr
    deploy = next(c for c in calls if c.startswith("run deploy"))
    assert "GYMHUB_READING_EMAIL_URL=https://board.test" in deploy and "SMTP" not in deploy
    result, calls = gcp("deploy", "staging", **env)
    assert result.returncode == 0, result.stderr
    assert not any("GYMHUB_READING_" in c for c in calls)
    result, calls = gcp("indexes", **env)
    assert any("collection-group=reading_emails" in c and "field-path=due" in c for c in calls)

    digest = "example/image@sha256:" + "a" * 64
    settings = [{"name": "GYMHUB_READING_EMAIL_URL", "value": "https://board.test"}]
    gcp.service_env.write_text(json.dumps({"spec": {"containers": [{"env": settings}]}, "status": {"imageDigest": digest}}))
    for args in [(), ("--send",)]:
        result, calls = gcp("reading-email-job", *args, **env)
        assert result.returncode == 0, result.stderr
        job = next(c for c in calls if c.startswith("run jobs deploy gymhub-reading-email"))
        assert digest in job and "GYMHUB_READING_EMAIL_URL=https://board.test" in job
        assert ("--send" in job) == ("reading-smtp-password:latest" in job) == bool(args)
        assert "--execute-now" not in job
