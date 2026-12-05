"""deploy/gcp.sh domain: a custom domain for the production board, run against a fake gcloud."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

FAKE_GCLOUD = """#!/usr/bin/env bash
echo "$*" >> "$GCLOUD_LOG"
case "$*" in
  "domains list-user-verified"*) cat "$GCLOUD_VERIFIED" 2> /dev/null || true ;;
  "beta run domain-mappings describe"*"--format=json"*) cat "$GCLOUD_MAPPING" ;;
  "beta run domain-mappings describe"*) [[ -f "$GCLOUD_MAPPED" ]] || exit 1 ;;
  "beta run domain-mappings create"*) touch "$GCLOUD_MAPPED" ;;
esac
"""

MAPPING = {
    "status": {
        "resourceRecords": [
            {"type": "A", "rrdata": "216.239.32.21"},
            {"type": "AAAA", "rrdata": "2001:4860:4802:32::15"},
        ],
        "conditions": [{"type": "Ready", "status": "Unknown", "message": "Waiting for certificate provisioning."}],
    }
}


@pytest.fixture()
def gcp(tmp_path):
    if not shutil.which("bash") or (REPO / "deploy" / "gcp.env").exists():
        pytest.skip("needs bash, and no deploy/gcp.env (it would override the test's project)")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "gcloud").write_text(FAKE_GCLOUD)
    (bin_dir / "gcloud").chmod(0o755)
    log = tmp_path / "gcloud.log"
    (tmp_path / "mapping.json").write_text(json.dumps(MAPPING))

    def run(*args, **env):
        log.write_text("")
        result = subprocess.run(
            ["bash", str(REPO / "deploy" / "gcp.sh"), *args], capture_output=True, text=True, timeout=60,
            env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "GCLOUD_LOG": str(log),
                 "GCLOUD_VERIFIED": str(tmp_path / "verified"), "GCLOUD_MAPPING": str(tmp_path / "mapping.json"),
                 "GCLOUD_MAPPED": str(tmp_path / "mapped"), "PROJECT_ID": "test-project", "REGION": "us-central1",
                 **env},
        )
        return result, log.read_text().splitlines()

    run.verified = tmp_path / "verified"
    return run


def test_unverified_domain_asks_for_search_console_first(gcp):
    result, calls = gcp("domain", "gymhub.example.org")
    assert result.returncode == 1
    assert "gcloud domains verify gymhub.example.org" in result.stdout
    assert not any("domain-mappings create" in call for call in calls)


def test_parent_verified_maps_and_prints_records(gcp):
    gcp.verified.write_text("example.org\n")
    result, calls = gcp("domain", "https://GymHub.example.org/")
    assert result.returncode == 0, result.stderr
    create = next(call for call in calls if call.startswith("beta run domain-mappings create"))
    assert "--service gymhub-board" in create and "--domain gymhub.example.org" in create
    assert "--region us-central1" in create and "--project test-project" in create
    assert "A      @          216.239.32.21" in result.stdout
    assert "Waiting for certificate provisioning." in result.stdout
    assert "add https://gymhub.example.org to Authorized JavaScript origins" in result.stdout
    assert "add example.org to Authorized domains" in result.stdout
    # Re-running does not create the mapping again.
    result, calls = gcp("domain", "gymhub.example.org")
    assert result.returncode == 0, result.stderr
    assert not any("domain-mappings create" in call for call in calls)


def test_region_without_domain_mappings_is_refused(gcp):
    gcp.verified.write_text("example.org\n")
    result, calls = gcp("domain", "example.org", REGION="europe-west2")
    assert result.returncode == 1
    assert "cannot map domains in europe-west2" in result.stderr
    assert calls == []


def test_status_names_the_domain(gcp):
    result, _ = gcp("status", DOMAIN="gymhub.example.org", OWNER_EMAIL="owner@example.com")
    assert "domain   https://gymhub.example.org" in result.stdout
