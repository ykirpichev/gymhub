#!/usr/bin/env bash
# deploy/main-tests-passed.sh <commit>: wait (up to 40 minutes) until the tests workflow on a push to main has
# passed for <commit>; exit 1 if they failed, were cancelled or never ran. Production deploys from CI call it:
# staging deploys every push to main at once, so staging's commit may not have passed the full suite yet.
# Needs gh with GH_TOKEN and GITHUB_REPOSITORY (GitHub Actions).
set -euo pipefail
sha="${1:?usage: deploy/main-tests-passed.sh <commit>}"
for _ in $(seq 80); do
  state="$(gh api "repos/$GITHUB_REPOSITORY/actions/workflows/tests.yml/runs?head_sha=$sha&event=push&branch=main" \
    --jq '[.workflow_runs[] | "\(.status) \(.conclusion)"] | first // "none"')"
  case "$state" in
    "completed success") echo "Tests passed on main for $sha."; exit 0 ;;
    none) echo "::error::$sha was never tested on main (not pushed to main, or the run was replaced by a newer push). Not deploying it to production."; exit 1 ;;
    "completed cancelled") echo "::error::The tests on main for $sha were cancelled (a newer push replaced them). Promote again once staging runs a tested commit."; exit 1 ;;
    completed*) echo "::error::Tests for $sha on main ended: $state. Not deploying it to production."; exit 1 ;;
  esac
  echo "Tests for $sha on main: $state; waiting."
  sleep 30
done
echo "::error::Tests for $sha on main did not finish in 40 minutes."; exit 1
