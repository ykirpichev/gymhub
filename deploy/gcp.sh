#!/usr/bin/env bash
# Human Gym on Google Cloud: a new project, Firestore, the board on Cloud Run behind IAP.
#
#   deploy/gcp.sh create <BILLING_ACCOUNT_ID>   new project, APIs, Firestore, service account
#   deploy/gcp.sh deploy [staging]              build and deploy the board (AUTH_MODE=app: in-app Google
#                                               sign-in with invites; AUTH_MODE=iap: only your account via IAP).
#                                               "staging" deploys gymhub-board-staging behind IAP (STAGING_AUTH_MODE=app
#                                               to change that): same project and database,
#                                               every collection prefixed "staging-", bundles under staging/
#   deploy/gcp.sh promote [commit]             production from the image staging serves (no build, about a
#                                               minute); with a commit, only if staging runs it. Every deploy
#                                               checks that its revision has all traffic and (public boards)
#                                               that /api/version reports its commit
#   deploy/gcp.sh github-ci [owner/repo]        let GitHub Actions deploy (Workload Identity Federation, no key):
#                                               staging after every green push to main, production on a tag v*
#                                               or on request
#   deploy/gcp.sh iap-client <client.json>      give IAP its OAuth client (projects without an organization)
#   deploy/gcp.sh runner                        how to connect this machine's runner with a worker token
#   deploy/gcp.sh budget [USD]                  monthly budget with alerts at 50/90/100% and on forecast
#                                               (amount: argument, else BUDGET_USD, else 5)
#   deploy/gcp.sh guard [USD]                   the kill switch: at the budget (or when a board answers too many
#                                               requests in a day) the boards stop taking requests; also sets the budget
#   deploy/gcp.sh reopen [staging]              open a board the kill switch closed
#   deploy/gcp.sh ttl                           let Firestore delete scratch documents (their expire_at passed)
#   deploy/gcp.sh reading-email-job [--send]    configure a weekly reminder job (dry run by default)
#   deploy/gcp.sh indexes                       Firestore indexes the board's queries need (also run by deploy)
#   deploy/gcp.sh anthropic-key                 store an Anthropic API key (read from stdin) so essays are
#                                               graded by Claude; takes effect on the next deploy
#   deploy/gcp.sh ai-key openai|anthropic|modal store a tutor model key (gymhub/llm.py; read from stdin;
#                                               modal = a Modal proxy token "id.secret" for Qwen4/DeepSeek);
#                                               pick the model on Admin > AI spend after a deploy
#   deploy/gcp.sh sync-courses <commit> <path>... upload these gymhub/curricula courses, read at <commit>, to
#                                               staging now (a Cloud Run job with staging's image), no deploy:
#                                               deploy.yml's fast path for pushes that change only course text
#   deploy/gcp.sh status                        print the URL and what is configured
#   deploy/gcp.sh domain <name>                 serve the production board at your own domain (Cloud Run
#                                               domain mapping) and print the DNS records to add
#
# Settings are kept in deploy/gcp.env (git-ignored). Every step is safe to re-run.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(dirname "$HERE")"
ENV_FILE="$HERE/gcp.env"
SERVICE=gymhub-board
BOARD_SA_NAME=gymhub-board
DEPLOYER_SA_NAME=gymhub-deployer
WIF_POOL=github
WIF_PROVIDER=human-gym
GUARD_NAME=gymhub-guard  # the kill switch's topic, function and service account (deploy/gcp.sh guard)
# Packing the board needs only the standard library: the checkout's .venv when there is one, else python3.
if [[ -z "${PYTHON:-}" ]]; then
  if [[ -x "$REPO/.venv/bin/python" ]]; then PYTHON="$REPO/.venv/bin/python"; else PYTHON=python3; fi
fi
# DEPLOY_CI=1 (GitHub Actions): only build and deploy. Buckets, secrets and IAM were set up by a deploy
# from your machine, and the deployer account is not allowed to change them.
DEPLOY_CI="${DEPLOY_CI:-}"

[[ -f "$ENV_FILE" ]] && source "$ENV_FILE"
REGION="${REGION:-us-central1}"

save_env() {
  cat > "$ENV_FILE" << EOF
PROJECT_ID=$PROJECT_ID
REGION=$REGION
OWNER_EMAIL=$OWNER_EMAIL
AUTH_MODE=${AUTH_MODE:-app}
GOOGLE_CLIENT_ID=${GOOGLE_CLIENT_ID:-}
IAP_ACCESS=${IAP_ACCESS:-owner}
BUDGET_USD=${BUDGET_USD:-}
BUDGET_ALERT_CHANNEL=${BUDGET_ALERT_CHANNEL:-}
STAGING_AUTH_MODE=${STAGING_AUTH_MODE:-iap}
EOF
  [[ -z "${DOMAIN:-}" ]] || echo "DOMAIN=$DOMAIN" >> "$ENV_FILE"  # deploy/gcp.sh domain
  # Keep deploy-only planner fields out of BOARD_SETTINGS, which also reaches staging.
  local name
  for name in $BOARD_SETTINGS PRODUCTION_READING_EMAIL_URL PRODUCTION_DAILY_READS PRODUCTION_PLANNER PRODUCTION_PLANNER_ENDPOINT PRODUCTION_PLANNER_SECRET; do
    [[ -z "${!name:-}" ]] || printf '%s=%q\n' "$name" "${!name}" >> "$ENV_FILE"
  done
}

# Optional board settings: a line NAME=value in deploy/gcp.env reaches the board's environment on every
# deploy (gcloud run deploy --set-env-vars replaces the service's variables, so one set by hand in the
# console is lost at the next deploy). GYMHUB_OPERATOR, GYMHUB_CONTACT_EMAIL, GYMHUB_LEGAL_UPDATED and
# GYMHUB_LEGAL_REVIEWED fill in the privacy policy and terms (gymhub/board/legal.py).
BOARD_SETTINGS="GYMHUB_OPERATOR GYMHUB_CONTACT_EMAIL GYMHUB_LEGAL_UPDATED GYMHUB_LEGAL_REVIEWED GYMHUB_PUBLIC_URL GYMHUB_SOURCE_URL GYMHUB_AI_MONTHLY_USD GYMHUB_TUTOR_MODEL GYMHUB_ESSAY_MODEL GYMHUB_OPENAI_MODEL GYMHUB_TUTOR_PROVIDER GYMHUB_CHAT_PROVIDER GYMHUB_LLM_PROVIDERS GYMHUB_QWEN4_ENDPOINT GYMHUB_DEEPSEEK_ENDPOINT GYMHUB_KIMI_ENDPOINT GYMHUB_AI_CONCURRENCY GYMHUB_DAILY_MODAL_USD GYMHUB_GPU_FALLBACK_USER_USD"

board_settings() {
  local name
  for name in $BOARD_SETTINGS; do
    [[ -n "${!name:-}" ]] || continue
    if [[ "${!name}" == *"|"* ]]; then
      echo "$name in deploy/gcp.env must not contain '|'." >&2
      return 1
    fi
    printf '|%s=%s' "$name" "${!name}"
  done
}

# A fresh revision name on every deploy. A service once deployed with a fixed --revision-suffix keeps that
# name in its template, and later deploys without one reuse it: gcloud reports the old revision as deployed
# and serving while the new build never runs (prod stayed on a hand-deployed revision this way). So every
# deploy names its own revision: commit and time.
revision_suffix() {
  printf 'g%s-%s' "$(deploy_commit | cut -c1-7)" "$(date -u +%m%d%H%M%S)"
}

# The commit a deploy ships: the checkout's, or (promote) the one staging runs. Stamped on the revision as
# GYMHUB_COMMIT, which /api/version reports, so anyone can check what a board actually serves.
deploy_commit() {
  [[ -z "${DEPLOY_COMMIT:-}" ]] || { echo "$DEPLOY_COMMIT"; return; }
  git -C "$REPO" rev-parse HEAD 2>/dev/null || echo local
}

# Send all traffic to the revision just deployed. A service whose traffic was once pinned to a named
# revision (gcloud run services update-traffic --to-revisions) keeps serving that one after every deploy,
# and gcloud's "deployed and serving 100 percent" line then names the pinned revision, not the new one.
# Then check it: the deploy fails unless the revision named $2 has all of the traffic.
serve_latest() {
  local service="$1" expected="$1-$2" serving
  gcloud run services update-traffic "$service" --project "$PROJECT_ID" --region "$REGION" --to-latest --quiet > /dev/null
  serving="$(gcloud run services describe "$service" --project "$PROJECT_ID" --region "$REGION" \
    --format='json(status.traffic,status.latestReadyRevisionName)' | "$PYTHON" -c 'import json, sys
status = json.load(sys.stdin).get("status", {})
full = [t.get("revisionName") or (status.get("latestReadyRevisionName") if t.get("latestRevision") else "")
        for t in status.get("traffic", []) if t.get("percent") == 100]
print(full[0] if full else "split traffic")')"
  if [[ "$serving" != "$expected" ]]; then
    echo "$service serves $serving, not the revision just deployed ($expected). Not done." >&2
    return 1
  fi
  echo "$service serves $serving (100% of traffic)"
}

# A public board's /api/version must report the commit just deployed (the revision is live and is this build).
# Skipped behind IAP (staging), and with DEPLOY_HEALTHCHECK=0.
check_live() {
  local service="$1" url got try
  [[ "${DEPLOY_HEALTHCHECK:-1}" == 1 && "${AUTH_MODE:-app}" == app ]] || return 0
  url="$(gcloud run services describe "$service" --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)')"
  for try in 1 2 3 4 5 6; do
    got="$(curl -fsS --max-time 20 "$url/api/version" 2> /dev/null | "$PYTHON" -c 'import json, sys; print(json.load(sys.stdin).get("commit", ""))' 2> /dev/null || true)"
    if [[ "$got" == "$(deploy_commit)" ]]; then
      echo "$url/api/version reports commit $got"
      # For the workflow's next job, which updates the task host to the same commit.
      if [[ -n "${GITHUB_OUTPUT:-}" ]]; then echo "commit=$got" >> "$GITHUB_OUTPUT"; fi
      return 0
    fi
    sleep "${RETRY_SECONDS:-10}"
  done
  echo "$url/api/version reports commit '${got:-nothing}', expected $(deploy_commit). Check the board." >&2
  return 1
}

retry() {
  # A new service account can take a minute to be visible to IAM: retry what fails for that.
  local try
  for try in 1 2 3 4 5 6; do
    "$@" && return 0
    [[ $try == 6 ]] && return 1
    echo "Retrying in ${RETRY_SECONDS:-20} s (IAM may not see a new account yet)" >&2
    sleep "${RETRY_SECONDS:-20}"
  done
}

need_project() {
  if [[ -z "${PROJECT_ID:-}" ]]; then
    echo "No project yet. Run: deploy/gcp.sh create <BILLING_ACCOUNT_ID>" >&2
    exit 1
  fi
}

cmd_create() {
  local billing="${1:-}"
  if [[ -z "$billing" ]]; then
    echo "usage: deploy/gcp.sh create <BILLING_ACCOUNT_ID>   (see: gcloud billing accounts list)" >&2
    exit 1
  fi
  OWNER_EMAIL="${OWNER_EMAIL:-$(gcloud config get-value account 2> /dev/null)}"
  if [[ -z "$OWNER_EMAIL" ]]; then
    echo "Sign in first: gcloud auth login" >&2
    exit 1
  fi
  PROJECT_ID="${PROJECT_ID:-human-gym-$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \n')}"
  save_env

  if gcloud projects describe "$PROJECT_ID" > /dev/null 2>&1; then
    echo "Project $PROJECT_ID exists."
  else
    echo "Creating project $PROJECT_ID"
    gcloud projects create "$PROJECT_ID" --name="Human gym"
  fi
  gcloud billing projects link "$PROJECT_ID" --billing-account="$billing" > /dev/null
  gcloud config set project "$PROJECT_ID" > /dev/null

  echo "Enabling APIs (takes a minute)"
  gcloud services enable --project "$PROJECT_ID" \
    run.googleapis.com firestore.googleapis.com cloudbuild.googleapis.com \
    artifactregistry.googleapis.com iap.googleapis.com iam.googleapis.com \
    cloudresourcemanager.googleapis.com

  if ! gcloud firestore databases describe --project "$PROJECT_ID" --database='(default)' > /dev/null 2>&1; then
    echo "Creating Firestore (native mode) in $REGION"
    gcloud firestore databases create --project "$PROJECT_ID" --location="$REGION" --type=firestore-native
  fi

  local sa="$BOARD_SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"
  if ! gcloud iam service-accounts describe "$sa" --project "$PROJECT_ID" > /dev/null 2>&1; then
    gcloud iam service-accounts create "$BOARD_SA_NAME" --project "$PROJECT_ID" \
      --display-name="Human Gym board (Cloud Run)"
  fi
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$sa" \
    --role=roles/datastore.user --condition=None > /dev/null

  # Image repository for `run deploy --source`. On a brand-new project the owner's permissions
  # take a minute or two to reach Artifact Registry, so retry.
  local tries=0
  until gcloud artifacts repositories describe cloud-run-source-deploy --location "$REGION" --project "$PROJECT_ID" > /dev/null 2>&1 \
    || gcloud artifacts repositories create cloud-run-source-deploy --repository-format=docker \
      --location "$REGION" --project "$PROJECT_ID" --description="Human Gym board images" > /dev/null 2>&1; do
    tries=$((tries + 1))
    if ((tries > 15)); then
      echo "Could not create the Artifact Registry repository. Re-run this step in a few minutes." >&2
      exit 1
    fi
    echo "Waiting for Artifact Registry permissions..."
    sleep 20
  done
  # Keep only the 5 newest board images; every deploy adds one.
  local policy
  policy="$(mktemp --suffix=.json)"
  echo '[{"name":"keep-newest-5","action":{"type":"Keep"},"mostRecentVersions":{"keepCount":5}},
         {"name":"delete-older","action":{"type":"Delete"},"condition":{"tagState":"any","olderThan":"1d"}}]' > "$policy"
  gcloud artifacts repositories set-cleanup-policies cloud-run-source-deploy --location "$REGION" --project "$PROJECT_ID" \
    --policy="$policy" --no-dry-run > /dev/null
  rm -f "$policy"
  echo "Project ready: $PROJECT_ID. Next: deploy/gcp.sh deploy"
}

cmd_deploy() {
  need_project
  local number sa stage target="${1:-production}" service="$SERVICE" prefix="" max=2 suffix
  # DEPLOY_IMAGE (gcp.sh promote): deploy this already-built image instead of building one.
  local image="${DEPLOY_IMAGE:-}" build_from
  local endpoint="${PRODUCTION_PLANNER_ENDPOINT:-}" planner_ref="${PRODUCTION_PLANNER_SECRET:-}"
  if [[ "${PRODUCTION_PLANNER:-}" == off ]]; then
    endpoint=""; planner_ref=""
  elif [[ -n "$endpoint" || -n "$planner_ref" ]]; then
    if [[ ! "$endpoint" =~ ^[a-z0-9-]+\.us-west\.modal\.direct$ ||
          ! "$planner_ref" =~ ^[a-zA-Z0-9_-]+:[1-9][0-9]*$ ]]; then
      echo "Set PRODUCTION_PLANNER_ENDPOINT and PRODUCTION_PLANNER_SECRET together to a Modal host and a versioned secret reference." >&2
      return 1
    fi
    if [[ "$target" == production && ( "${AUTH_MODE:-app}" != app || "${OWNER_EMAIL:-}" == *,* || -z "${OWNER_EMAIL:-}" ) ]]; then
      echo "Study planner needs app authentication and one owner." >&2
      return 1
    fi
    if [[ -n "$image" && "${DEPLOY_HAS_PLANNER:-}" != 1 ]]; then
      echo "Cannot promote an image without the planner executable. Redeploy staging with the planner settings or rebuild production." >&2
      return 1
    fi
  fi
  suffix="$(revision_suffix)"
  case "$target" in
    production) ;;
    # Staging stays behind IAP (your account only) even when production uses AUTH_MODE=app, unless
    # STAGING_AUTH_MODE=app: the same gcp.env (and the GCP_ENV secret) deploys both.
    staging) service="$SERVICE-staging"; prefix="staging-"; max=1; AUTH_MODE="${STAGING_AUTH_MODE:-iap}" ;;
    *) echo "deploy takes no argument (production) or 'staging', not '$target'" >&2; exit 1 ;;
  esac
  # A CI deploy never puts a board that is open with Google sign-in back behind IAP (a GCP_ENV secret
  # from before going public would): that locks everyone out. Change the mode with a local deploy.
  if [[ -n "$DEPLOY_CI" && "${AUTH_MODE:-app}" != "app" ]]; then
    local live
    live="$(gcloud run services describe "$service" --project "$PROJECT_ID" --region "$REGION" --format=json 2> /dev/null \
      | "${PYTHON:-python3}" -c 'import json, sys
env = json.load(sys.stdin)["spec"]["template"]["spec"]["containers"][0].get("env", [])
print(next((e.get("value", "") for e in env if e.get("name") == "GYMHUB_AUTH"), ""))' 2> /dev/null || true)"
    if [[ "$live" == "app" ]]; then
      echo "$service runs with Google sign-in (GYMHUB_AUTH=app), but these settings say AUTH_MODE=${AUTH_MODE}." >&2
      echo "Not deploying: put AUTH_MODE=app (and GOOGLE_CLIENT_ID) in the GCP_ENV secret, or change the mode with a local deploy." >&2
      exit 1
    fi
  fi
  # The study planner's DeepSeek connection (PRODUCTION_PLANNER_ENDPOINT/SECRET) turns on the selection
  # assistant, study chat and plan generator. Settings without it would quietly switch them off on a
  # production board that has them (a GCP_ENV secret missing the lines a local gcp.env had did, 2026-12-14).
  # PRODUCTION_PLANNER=off deploys without them on purpose.
  if [[ "$target" == production && -z "$endpoint" && "${PRODUCTION_PLANNER:-}" != off ]]; then
    # A failed lookup must stop the deploy too. Only a confirmed first deployment
    # or a serving revision without a planner can safely proceed unconfigured.
    "$PYTHON" "$HERE/hosted_production.py" "$PROJECT_ID" "$REGION" --check-planner
  fi
  local hosted_env="" hosted_secrets="" worker_url=""
  if [[ "$target" == staging && -n "${STAGING_HOSTED_CONFIG:-}" ]]; then
    if [[ "$AUTH_MODE" != iap ]]; then
      echo "Hosted staging requires the separate IAP frontend and worker service." >&2
      return 1
    fi
    worker_url="$(gcloud run services describe "$service-workers" --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)')"
    hosted_env="$(STAGING_HOSTED_CONFIG="$STAGING_HOSTED_CONFIG" "$PYTHON" "$HERE/hosted_staging.py" "$worker_url")"
    hosted_secrets="GYMHUB_MODAL_PROXY_TOKEN=gymhub-hosted-staging-inference:1,GYMHUB_HOSTED_DISPATCH_KEY=gymhub-hosted-staging-dispatch:1"
  fi
  number="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
  sa="$BOARD_SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"

  if [[ -n "$image" ]]; then
    build_from=(--image "$image")
  else
    # Upload only what the board image needs.
    stage="$(mktemp -d)"
    trap 'rm -rf "$stage"' RETURN
    build_from=(--source "$stage")
    mkdir -p "$stage/gymhub"
    cp "$HERE/Dockerfile.board" "$stage/Dockerfile"
    # The owner-only study planner's harness (opencode). Built into staging's image too, unused there, so that
    # production can run the very image staging was checked with (gcp.sh promote).
    if [[ -n "$endpoint" ]]; then
      cat "$HERE/Dockerfile.planner" "$HERE/Dockerfile.board" > "$stage/Dockerfile"
      printf '\nCOPY --from=planner-harness /usr/local/bin/opencode /app/.tools/opencode\nRUN test -x /app/.tools/opencode\n' >> "$stage/Dockerfile"
    fi
    cp "$HERE/requirements-board.txt" "$stage/"
    mkdir -p "$stage/papers/import"
    cp "$REPO/papers/import/"{chapters.cjs,package.json,package-lock.json} "$stage/papers/import/"
    cp "$REPO/gymhub/paper_summaries.py" "$REPO/gymhub/paperbatch.py" "$stage/gymhub/"
    cp "$REPO/gymhub/__init__.py" "$REPO/gymhub/store.py" "$REPO/gymhub/jobqueue.py" "$REPO/gymhub/quotas.py" "$REPO/gymhub/bundle.py" "$REPO/gymhub/routing.py" "$REPO/gymhub/packages.py" "$REPO/gymhub/gymversions.py" "$REPO/gymhub/blobs.py" "$REPO/gymhub/gymaccess.py" "$REPO/gymhub/gymdraft.py" "$REPO/gymhub/gymmd.py" "$REPO/gymhub/GYM_MARKDOWN.md" "$REPO/gymhub/kinds.py" "$REPO/gymhub/tutor.py" "$REPO/gymhub/llm.py" "$REPO/gymhub/paperagent.py" "$REPO/gymhub/paperpaths.py" "$REPO/gymhub/reviews.py" "$REPO/gymhub/flashweek.py" "$REPO/gymhub/leaderboard.py" "$REPO/gymhub/medals.py" "$REPO/gymhub/health.py" "$REPO/gymhub/poolview.py" "$REPO/gymhub/accounts.py" "$REPO/gymhub/courses.py" "$REPO/gymhub/catalog.py" "$REPO/gymhub/guard.py" "$REPO/gymhub/metrics.py" "$REPO/gymhub/gpufallback.py" "$REPO/gymhub/flashgpu.py" "$stage/gymhub/"
    (cd "$REPO" && "$PYTHON" -m gymhub.gymsfetch)  # the courses come from gyms/ at the commit gyms.lock pins
    (cd "$REPO" && "$PYTHON" -m gymhub.bundle "$stage/worker-bundle.tar.gz")
    (cd "$REPO" && "$PYTHON" -m gymhub.courses pack "$stage/courses")  # uploaded by the board when it starts
    rsync -a --exclude __pycache__ "$REPO/gymhub/board" "$stage/gymhub/"
    (cd "$stage" && "$PYTHON" gymhub/board/build_study.py)  # public, read-only FlashAttention edition
    rsync -a --exclude __pycache__ "$REPO/gymhub/envtasks" "$stage/gymhub/"  # packages.py validates environment tasks
    mkdir -p "$stage/pool" && cp "$REPO/pool/__init__.py" "$REPO/pool/client.py" "$stage/pool/"  # the Compute page reads the pool server
    mkdir -p "$stage/gymkit" && cp "$REPO/gymkit/compare.py" "$REPO/gymkit/examples.py" "$stage/gymkit/"  # served to browsers (/browser/)
  fi

  [[ -n "$DEPLOY_CI" ]] || ensure_bundle_bucket "$sa"
  [[ -n "$DEPLOY_CI" ]] || cmd_indexes  # the deployer account may not create indexes
  # Optional: an Anthropic API key for essay grading (deploy/gcp.sh anthropic-key).
  local claude_secret=""
  if gcloud secrets describe gymhub-anthropic-key --project "$PROJECT_ID" --quiet < /dev/null > /dev/null 2>&1; then
    [[ -n "$DEPLOY_CI" ]] || gcloud secrets add-iam-policy-binding gymhub-anthropic-key --project "$PROJECT_ID" \
      --member="serviceAccount:$sa" --role=roles/secretmanager.secretAccessor --condition=None > /dev/null
    claude_secret="ANTHROPIC_API_KEY=gymhub-anthropic-key:latest"
  fi
  # Other tutor models' keys (deploy/gcp.sh ai-key), each only if stored. Modal's hosted models (Qwen4, DeepSeek, Kimi;
  # gymhub/llm.py) use GYMHUB_MODAL_DIRECT_TOKEN, else the Modal proxy token the board already has.
  local pair modal_key=""
  for pair in OPENAI_API_KEY=gymhub-openai-key GYMHUB_MODAL_DIRECT_TOKEN=gymhub-modal-direct-token \
      GYMHUB_GITHUB_ISSUES_TOKEN=gymhub-github-issues-token; do
    if gcloud secrets describe "${pair#*=}" --project "$PROJECT_ID" --quiet < /dev/null > /dev/null 2>&1; then
      [[ -n "$DEPLOY_CI" ]] || gcloud secrets add-iam-policy-binding "${pair#*=}" --project "$PROJECT_ID" \
        --member="serviceAccount:$sa" --role=roles/secretmanager.secretAccessor --condition=None > /dev/null
      claude_secret="${claude_secret:+$claude_secret,}$pair:latest"
      [[ "$pair" != GYMHUB_MODAL_DIRECT_TOKEN=* ]] || modal_key=1
    fi
  done
  # Staging's IAP frontend has no Modal token of its own (only its worker service does): give it the
  # staging hosted-agent token under the tutor's name, so the admin can try Qwen4/DeepSeek there.
  if [[ -z "$modal_key" && -n "$hosted_secrets" && "$target" == staging ]]; then
    claude_secret="${claude_secret:+$claude_secret,}GYMHUB_MODAL_DIRECT_TOKEN=gymhub-hosted-staging-inference:1"
  fi
  local env="GYMHUB_STORE=firestore:$PROJECT_ID|GOOGLE_CLOUD_PROJECT=$PROJECT_ID|GYMHUB_BLOBS=gs://$PROJECT_ID-gym-bundles${prefix:+/staging}"
  env="$env|GYMHUB_OPEN_COURSES=flash-attention flash-kernels pytorch-numpy"
  [[ -z "$prefix" ]] || env="$env|GYMHUB_STORE_PREFIX=$prefix"
  # Where the board asks the kill switch to close it (gymhub/guard.py); harmless before `gcp.sh guard`.
  env="$env|GYMHUB_GUARD_TOPIC=projects/$PROJECT_ID/topics/$GUARD_NAME|GYMHUB_COMMIT=$(deploy_commit)"
  # Only the build capability travels with the staging revision. No planner access there.
  if [[ "$target" == staging && -n "$endpoint" ]]; then
    env="$env|GYMHUB_BUILD_OPENCODE=1"
  fi
  local settings
  settings="$(board_settings)"
  env="$env$settings$hosted_env"
  # --set-env-vars replaces the service configuration. Keep the serving board's
  # read limit on rebuilds and promotions without raising the staging limit.
  if [[ "$target" == production ]]; then
    # Production readers already understand version-bound keys. Newly validated
    # repository courses can now skip copying each private key to Firestore.
    env="$env|GYMHUB_BUNDLE_GRADING=1"
    if [[ -n "${PRODUCTION_READING_EMAIL_URL:-}" ]]; then
      if [[ ! "$PRODUCTION_READING_EMAIL_URL" =~ ^https://[a-zA-Z0-9.-]+$ ]]; then
        echo "Expected an HTTPS origin for PRODUCTION_READING_EMAIL_URL." >&2
        return 1
      fi
      env="$env|GYMHUB_READING_EMAIL_URL=$PRODUCTION_READING_EMAIL_URL"
    fi
    local daily_reads="${PRODUCTION_DAILY_READS:-}"
    if [[ -z "$daily_reads" ]]; then
      daily_reads="$("$PYTHON" "$HERE/hosted_production.py" "$PROJECT_ID" "$REGION" --daily-reads)"
    fi
    if [[ -n "$daily_reads" ]]; then
      if [[ ! "$daily_reads" =~ ^[0-9]+$ ]]; then
        echo "Expected an integer for PRODUCTION_DAILY_READS." >&2
        return 1
      fi
      env="$env|GYMHUB_DAILY_READS=$daily_reads"
    fi
  fi
  # Environment tasks (docs/design/stateful-tasks/): on for every member of staging (STAGING_ENV_TASKS=0 turns
  # it off); production runs them as a pilot by default: admins and members with a pilot invite
  # (docs/design/stateful-tasks/pilot.md). PRODUCTION_ENV_TASKS=1 opens them to every member, 0 turns them off.
  local env_tasks=""
  if [[ "$target" == staging ]]; then env_tasks="${STAGING_ENV_TASKS:-1}"; else env_tasks="${PRODUCTION_ENV_TASKS:-pilot}"; fi
  if [[ "$env_tasks" == 1 || "$env_tasks" == pilot ]]; then
    env="$env|GYMHUB_ENV_TASKS=$env_tasks"
  fi
  # The cloud GPU fallback (gymhub/gpufallback.py): members' GPU runs go to the Modal task host's T4 when none
  # of their workers is online. On for staging and production (STAGING_GPU_FALLBACK=0 / PRODUCTION_GPU_FALLBACK=0 turn it off).
  # GYMHUB_GPU_FALLBACK_USER_USD (per member per day, default 0.10; admins have none) is a board setting.
  local gpu_fallback
  if [[ "$target" == staging ]]; then gpu_fallback="${STAGING_GPU_FALLBACK:-1}"; else gpu_fallback="${PRODUCTION_GPU_FALLBACK:-1}"; fi
  if [[ "$gpu_fallback" == 1 ]]; then
    env="$env|GYMHUB_GPU_FALLBACK=1"
    # Reuse the same admin host and daily budget. Only upgraded hosts can lease CPU jobs.
    local python_fallback="${PRODUCTION_PYTHON_FALLBACK:-1}"
    if [[ "$target" == staging ]]; then python_fallback="${STAGING_PYTHON_FALLBACK:-1}"; fi
    [[ "$python_fallback" != 1 ]] || env="$env|GYMHUB_PYTHON_FALLBACK=1"
  fi
  # Production at your own domain (deploy/gcp.sh domain): the links the board hands out (install.sh) use it.
  if [[ "$target" == production && -n "${DOMAIN:-}" && -z "${GYMHUB_PUBLIC_URL:-}" ]]; then
    env="$env|GYMHUB_PUBLIC_URL=https://$DOMAIN"
  fi
  if [[ "${AUTH_MODE:-app}" == "app" ]]; then
    # Paid study plans have a separate opt-in from Arena. Only the sole authenticated
    # production owner can generate. The secret is a mounted file, never a build input.
    local planner_secret="" web_memory=512Mi
    if [[ "$target" == production && -n "$endpoint" ]]; then
      env="$env|GYMHUB_PLANNER_ENDPOINT=$endpoint"
      planner_secret=",/var/run/gymhub-planner/inference=$planner_ref"
      web_memory=1Gi
    fi
    if [[ -z "${GOOGLE_CLIENT_ID:-}" ]]; then
      echo "Set GOOGLE_CLIENT_ID in deploy/gcp.env (the OAuth client's ID; see docs/self-hosting.md 'Sign-in')." >&2
      exit 1
    fi
    # --set-env-vars and --set-secrets replace the entire configuration. Carry forward
    # the serving production pilot only, never a tagged candidate or staging settings.
    if [[ "$target" == production && ( "$env_tasks" == pilot || "$env_tasks" == 1 ) && "${PRODUCTION_HOSTED_AGENTS:-preserve}" == preserve ]]; then
      local hosted_config
      hosted_config="$("$PYTHON" "$HERE/hosted_production.py" "$PROJECT_ID" "$REGION")"
      if [[ -n "$hosted_config" ]]; then
        env="$env${hosted_config%%$'\n'*}"
        hosted_secrets="${hosted_config#*$'\n'}"
      fi
    fi
    [[ -n "$DEPLOY_CI" ]] || ensure_session_secret "$sa"
    echo "Building and deploying $service with in-app Google sign-in (Cloud Build, a few minutes)"
    gcloud run deploy "$service" \
      --project "$PROJECT_ID" --region "$REGION" \
      "${build_from[@]}" \
      --revision-suffix "$suffix" \
      --service-account "$sa" \
      --allow-unauthenticated \
      --no-iap \
      --min-instances 0 --max-instances "$max" \
      --cpu 1 --memory "$web_memory" --concurrency 40 --timeout 3600 \
      --set-env-vars "^|^GYMHUB_AUTH=app|$env|GYMHUB_GOOGLE_CLIENT_ID=$GOOGLE_CLIENT_ID|GYMHUB_ADMIN_EMAILS=$OWNER_EMAIL" \
      --set-secrets "GYMHUB_SESSION_KEY=gymhub-session-key:latest${claude_secret:+,$claude_secret}$planner_secret${hosted_secrets:+,$hosted_secrets}" \
      --quiet
    serve_latest "$service" "$suffix"
    check_live "$service"
  else
    echo "Building and deploying $service behind IAP (Cloud Build, a few minutes)"
    gcloud run deploy "$service" \
      --project "$PROJECT_ID" --region "$REGION" \
      "${build_from[@]}" \
      --revision-suffix "$suffix" \
      --service-account "$sa" \
      --no-allow-unauthenticated \
      --iap \
      --min-instances 0 --max-instances "$max" \
      --cpu 1 --memory 512Mi --concurrency 40 --timeout 3600 \
      --set-env-vars "^|^GYMHUB_AUTH=iap|$env${worker_url:+|GYMHUB_WORKER_URL=$worker_url}|GYMHUB_ADMIN_EMAILS=$OWNER_EMAIL|GYMHUB_IAP_AUDIENCE=/projects/$number/locations/$REGION/services/$service" \
      ${claude_secret:+--set-secrets "$claude_secret"} \
      --quiet
    serve_latest "$service" "$suffix"
    # Machines cannot pass IAP without a Google login, so they get the same image a second time,
    # serving only the worker API (GYMHUB_SURFACE=workers) and authenticated by worker tokens.
    deploy_workers "$service" "$sa" "$max" "$env" "$number" "$hosted_secrets"
    if [[ -n "$DEPLOY_CI" ]]; then
      cmd_status "$service"
      return
    fi
    echo "Locking the board to $OWNER_EMAIL"
    # IAP's service agent may invoke the service; nobody else can call Cloud Run directly.
    gcloud run services add-iam-policy-binding "$service" --project "$PROJECT_ID" --region "$REGION" \
      --member="serviceAccount:service-$number@gcp-sa-iap.iam.gserviceaccount.com" \
      --role=roles/run.invoker > /dev/null
    gcloud run services remove-iam-policy-binding "$service" --project "$PROJECT_ID" --region "$REGION" \
      --member=allUsers --role=roles/run.invoker > /dev/null 2>&1 || true
    # Who gets past IAP. IAP_ACCESS=everyone: any Google account; the board then admits only admins,
    # invited users and allowed domains. Otherwise only your account.
    gcloud iap web add-iam-policy-binding --project "$PROJECT_ID" --region "$REGION" \
      --resource-type=cloud-run --service="$service" \
      --member="user:$OWNER_EMAIL" --role=roles/iap.httpsResourceAccessor --condition=None > /dev/null
    if [[ "${IAP_ACCESS:-owner}" == "everyone" ]]; then
      gcloud iap web add-iam-policy-binding --project "$PROJECT_ID" --region "$REGION" \
        --resource-type=cloud-run --service="$service" \
        --member=allAuthenticatedUsers --role=roles/iap.httpsResourceAccessor --condition=None > /dev/null
    else
      gcloud iap web remove-iam-policy-binding --project "$PROJECT_ID" --region "$REGION" \
        --resource-type=cloud-run --service="$service" \
        --member=allAuthenticatedUsers --role=roles/iap.httpsResourceAccessor --condition=None > /dev/null 2>&1 || true
    fi
  fi
  cmd_status "$service"
}

serving_revision() {
  gcloud run services describe "$1" --project "$PROJECT_ID" --region "$REGION" \
    --format='json(status.traffic,status.latestReadyRevisionName)' | "$PYTHON" -c 'import json, sys
status = json.load(sys.stdin).get("status", {})
full = [t.get("revisionName") or (status.get("latestReadyRevisionName") if t.get("latestRevision") else "")
        for t in status.get("traffic", []) if t.get("percent") == 100]
print(full[0] if full else "")'
}

# Configure separately from deploy. The job uses the production board's exact catalog
# and origin. Only its dedicated identity needs access to the SMTP credentials.
cmd_reading_email_job() {
  need_project
  local revision image origin env args="-m,gymhub.board.reading_email" found
  local -a secrets=()
  if [[ $# -gt 1 || ( $# == 1 && "$1" != --send ) ]]; then
    echo "usage: deploy/gcp.sh reading-email-job [--send]" >&2
    return 1
  fi
  : "${READING_EMAIL_SA:?Set READING_EMAIL_SA to the job service account}"
  revision="$(serving_revision "$SERVICE")"
  [[ -n "$revision" ]] || { echo "Production traffic is split." >&2; return 1; }
  found="$(gcloud run revisions describe "$revision" --project "$PROJECT_ID" --region "$REGION" --format=json \
    | "$PYTHON" -c 'import json, sys
revision = json.load(sys.stdin)
env = {e["name"]: e.get("value", "") for e in revision["spec"]["containers"][0].get("env", [])}
print(revision["status"]["imageDigest"], env.get("GYMHUB_READING_EMAIL_URL", ""))')"
  read -r image origin <<< "$found"
  if [[ "$image" != *@sha256:* || ! "$origin" =~ ^https://[a-zA-Z0-9.-]+$ ]]; then
    echo "Deploy production with PRODUCTION_READING_EMAIL_URL first." >&2
    return 1
  fi
  env="GYMHUB_STORE=firestore:$PROJECT_ID|GYMHUB_READING_EMAIL_URL=$origin"
  if [[ "${1:-}" == --send ]]; then
    : "${GYMHUB_READING_SMTP_HOST:?Set the SMTP host}" "${GYMHUB_READING_FROM:?Set the sender address}"
    args="$args,--send"
    env="$env|GYMHUB_READING_SMTP_HOST=$GYMHUB_READING_SMTP_HOST|GYMHUB_READING_FROM=$GYMHUB_READING_FROM"
    secrets=(--set-secrets GYMHUB_READING_SMTP_USER=reading-smtp-user:latest,GYMHUB_READING_SMTP_PASSWORD=reading-smtp-password:latest)
  else
    secrets=(--clear-secrets)
  fi
  gcloud run jobs deploy gymhub-reading-email --project "$PROJECT_ID" --region "$REGION" --quiet \
    --image "$image" --service-account "$READING_EMAIL_SA" --set-env-vars "^|^$env" "${secrets[@]}" \
    --command python --args="$args" --tasks 1 --max-retries 0 --task-timeout 1200
}

# Production from the image staging serves: no build, so a prod deploy takes about a minute, and prod runs
# exactly what was checked on staging. With a commit, refuse unless staging runs that commit.
cmd_promote() {
  need_project
  local want="${1:-}" staging="$SERVICE-staging" revision found image commit has_planner
  revision="$(serving_revision "$staging")"
  if [[ -z "$revision" ]]; then
    echo "$staging has no revision serving all of its traffic: nothing to promote." >&2
    exit 1
  fi
  found="$(gcloud run revisions describe "$revision" --project "$PROJECT_ID" --region "$REGION" --format=json \
    | "$PYTHON" -c 'import json, sys
revision = json.load(sys.stdin)
env = {e.get("name"): e.get("value", "") for e in revision["spec"]["containers"][0].get("env", [])}
print(revision.get("status", {}).get("imageDigest") or "-", env.get("GYMHUB_COMMIT") or "-", env.get("GYMHUB_BUILD_OPENCODE", "0"))')"
  read -r image commit has_planner <<< "$found"
  if [[ "$image" != *@sha256:* || "$commit" == - || -z "$commit" ]]; then
    echo "$staging revision $revision has no image digest or GYMHUB_COMMIT (deployed before promote existed)." >&2
    echo "Deploy staging again, or build production from source: deploy/gcp.sh deploy" >&2
    exit 1
  fi
  if [[ -n "$want" && "$commit" != "$want"* ]]; then
    echo "Staging runs $commit, not $want. Wait for staging to deploy $want, or build: deploy/gcp.sh deploy" >&2
    exit 1
  fi
  # CI (deploy.yml): staging deploys each push to main before main's full suite has run; production waits for it.
  if [[ -n "${PROMOTE_REQUIRES_MAIN_TESTS:-}" ]]; then
    "$(dirname "$0")/main-tests-passed.sh" "$commit"
  fi
  echo "Promoting staging's $revision (commit $commit) to production, no rebuild"
  echo "  image $image"
  DEPLOY_IMAGE="$image" DEPLOY_COMMIT="$commit" DEPLOY_HAS_PLANNER="$has_planner" cmd_deploy production
}

cmd_sync_courses() {
  need_project
  local commit="${1:-}" staging="$SERVICE-staging" job found image sa env
  shift || true
  if [[ ! "$commit" =~ ^[0-9a-f]{40}$ || $# -eq 0 ]]; then
    echo "usage: deploy/gcp.sh sync-courses <full commit sha> gymhub/curricula/<id>.gym.md..." >&2
    exit 1
  fi
  # Staging's own image, account and store settings: the job writes where staging's board reads.
  found="$(gcloud run services describe "$staging" --project "$PROJECT_ID" --region "$REGION" --format=json \
    | "$PYTHON" -c 'import json, sys
service = json.load(sys.stdin)
spec = service["spec"]["template"]["spec"]
container = spec["containers"][0]
keep = ("GYMHUB_STORE", "GYMHUB_STORE_PREFIX", "GYMHUB_BLOBS", "GYMHUB_ADMIN_EMAILS", "GYMHUB_ALLOWED_EMAILS",
        "GOOGLE_CLOUD_PROJECT")
env = "|".join(e["name"] + "=" + e.get("value", "") for e in container.get("env", []) if e.get("name") in keep)
image = service.get("status", {}).get("latestReadyRevisionName") and container["image"]
print(image or "-", spec.get("serviceAccountName") or "-", env or "-")')"
  read -r image sa env <<< "$found"
  if [[ "$image" == - || "$sa" == - || "$env" != *GYMHUB_STORE=* ]]; then
    echo "$staging has no ready revision with GYMHUB_STORE: deploy staging first." >&2
    exit 1
  fi
  job="$staging-courses"
  local args="-m,gymhub.courses,sync,--ref,$commit,--repo,${GITHUB_REPOSITORY:-ykirpichev/gymhub}" path
  for path in "$@"; do
    [[ "$path" =~ ^gymhub/curricula/[a-z0-9][a-z0-9_-]*\.gym\.md$ ]] || { echo "not a course: $path" >&2; exit 1; }
    args="$args,$path"
  done
  echo "Uploading $* (commit ${commit:0:12}) to $staging with its image $image"
  gcloud run jobs deploy "$job" --project "$PROJECT_ID" --region "$REGION" --quiet \
    --image "$image" --service-account "$sa" --set-env-vars "^|^$env" \
    --command python --args "$args" --max-retries 0 --task-timeout 600 --memory 1Gi \
    --execute-now --wait
}

deploy_workers() {
  local service="$1" sa="$2" max="$3" env="$4" number="$5" workers="$1-workers" image url
  local hosted_secrets="${6:-}" suffix
  suffix="$(revision_suffix)"
  image="$(gcloud run services describe "$service" --project "$PROJECT_ID" --region "$REGION" \
    --format='value(spec.template.spec.containers[0].image)')"
  echo "Deploying $workers: only the worker API, without IAP, so a machine needs just its worker token"
  gcloud run deploy "$workers" \
    --project "$PROJECT_ID" --region "$REGION" \
    --image "$image" \
    --revision-suffix "$suffix" \
    --service-account "$sa" \
    --allow-unauthenticated \
    --no-iap \
    --min-instances 0 --max-instances "$max" \
    --cpu 1 --memory 512Mi --concurrency 40 --timeout 3600 \
    --set-env-vars "^|^GYMHUB_AUTH=iap|GYMHUB_SURFACE=workers|$env|GYMHUB_ADMIN_EMAILS=$OWNER_EMAIL|GYMHUB_IAP_AUDIENCE=/projects/$number/locations/$REGION/services/$service" \
    ${hosted_secrets:+--update-secrets "$hosted_secrets"} \
    --quiet
  serve_latest "$workers" "$suffix"
  url="$(gcloud run services describe "$workers" --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)')"
  # The board shows machines this URL in the install command (Compute page).
  gcloud run services update "$service" --project "$PROJECT_ID" --region "$REGION" \
    --update-env-vars "GYMHUB_WORKER_URL=$url" --quiet > /dev/null
  echo "Worker URL: $url  (RUNNER_API in deploy/gcp.env for deploy/install-runner.sh)"
}

# Uploaded gym bundles (gymhub/blobs.py). us-central1 Standard storage is in the free tier up to 5 GB.
ensure_bundle_bucket() {
  local sa="$1" bucket="gs://$PROJECT_ID-gym-bundles"
  if ! gcloud storage buckets describe "$bucket" --project "$PROJECT_ID" > /dev/null 2>&1; then
    echo "Creating $bucket for uploaded gyms"
    gcloud services enable storage.googleapis.com --project "$PROJECT_ID"
    gcloud storage buckets create "$bucket" --project "$PROJECT_ID" --location="$REGION" \
      --uniform-bucket-level-access --public-access-prevention > /dev/null
  fi
  gcloud storage buckets add-iam-policy-binding "$bucket" --member="serviceAccount:$sa" \
    --role=roles/storage.objectAdmin > /dev/null
}

ensure_session_secret() {
  # A random key that signs session cookies. Created once; rotate it to sign everyone out.
  local sa="$1"
  gcloud services enable secretmanager.googleapis.com --project "$PROJECT_ID" > /dev/null
  if ! gcloud secrets describe gymhub-session-key --project "$PROJECT_ID" > /dev/null 2>&1; then
    head -c 48 /dev/urandom | base64 | tr -d '\n' |
      gcloud secrets create gymhub-session-key --project "$PROJECT_ID" --replication-policy=automatic --data-file=- > /dev/null
  fi
  gcloud secrets add-iam-policy-binding gymhub-session-key --project "$PROJECT_ID" \
    --member="serviceAccount:$sa" --role=roles/secretmanager.secretAccessor --condition=None > /dev/null
}

cmd_runner() {
  # The runner talks to the board with a worker token and holds no Google login (issue #52).
  need_project
  local url
  url="$(gcloud run services describe "$SERVICE-workers" --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)' 2> /dev/null || true)"
  [[ -n "$url" ]] || url="$(gcloud run services describe "$SERVICE" --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)' 2> /dev/null || true)"
  echo "The runner uses a worker token, not this machine's Google login."
  echo "  1. On the board's Compute page, create a worker token for this machine."
  echo "  2. Save it:  install -m 600 /dev/stdin ~/.config/gymhub/worker-token   (paste, then Ctrl+D)"
  echo "  3. Add to deploy/gcp.env:  RUNNER_API=${url:-<the worker URL from deploy/gcp.sh status>}"
  echo "  4. Install the service:  deploy/install-runner.sh"
  if gcloud auth application-default print-access-token > /dev/null 2>&1; then
    echo "  5. Remove the Google login the runner used before:  gcloud auth application-default revoke"
  fi
}

cmd_iap_client() {
  # Projects outside a Google Workspace organization need their own OAuth client for IAP.
  # Create it in the console (see docs/self-hosting.md), download its JSON, then run this with the file.
  need_project
  local file="${1:-}" settings
  if [[ ! -f "$file" ]]; then
    echo "usage: deploy/gcp.sh iap-client <downloaded-oauth-client.json>" >&2
    exit 1
  fi
  settings="$(mktemp --suffix=.yaml)"
  trap 'rm -f "$settings"' RETURN
  chmod 600 "$settings"
  python3 - "$file" > "$settings" << 'PY'
import json, sys
web = json.load(open(sys.argv[1]))["web"]
print("access_settings:\n  oauth_settings:")
print(f"    client_id: {web['client_id']}\n    client_secret: {web['client_secret']}")
PY
  local service
  for service in "$SERVICE" "$SERVICE-staging"; do  # every board that exists; run again after a first staging deploy
    gcloud run services describe "$service" --project "$PROJECT_ID" --region "$REGION" > /dev/null 2>&1 || continue
    gcloud iap settings set "$settings" --project "$PROJECT_ID" --region "$REGION" \
      --resource-type=cloud-run --service="$service" > /dev/null
    echo "IAP sign-in configured for $service"
  done
  GOOGLE_CLIENT_ID="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["web"]["client_id"])' "$file")"
  save_env
  echo "IAP now uses OAuth client $GOOGLE_CLIENT_ID (also saved for in-app sign-in)"
}

cmd_anthropic_key() {
  need_project
  gcloud services enable secretmanager.googleapis.com --project "$PROJECT_ID" > /dev/null
  echo "Paste the Anthropic API key, then press Enter (it is not echoed):" >&2
  local key
  read -rs key
  [[ "$key" == sk-ant-* ]] || { echo "That does not look like an Anthropic API key (sk-ant-...)." >&2; exit 1; }
  if gcloud secrets describe gymhub-anthropic-key --project "$PROJECT_ID" --quiet < /dev/null > /dev/null 2>&1; then
    printf '%s' "$key" | gcloud secrets versions add gymhub-anthropic-key --project "$PROJECT_ID" --data-file=- > /dev/null
  else
    printf '%s' "$key" | gcloud secrets create gymhub-anthropic-key --project "$PROJECT_ID" --replication-policy=automatic --data-file=- > /dev/null
  fi
  echo "Stored. Run deploy/gcp.sh deploy to start grading essays with Claude."
}

cmd_ai_key() {
  need_project
  local name secret
  case "${1:-}" in
    openai) secret=gymhub-openai-key ;;
    anthropic) secret=gymhub-anthropic-key ;;
    modal) secret=gymhub-modal-direct-token ;;  # a Modal proxy token "id.secret" (Qwen4, DeepSeek)
    github) secret=gymhub-github-issues-token ;;  # fine-grained token, Issues read+write on gymhub and gymhub-gyms (gymhub/board/feedback.py)
    *) echo "usage: deploy/gcp.sh ai-key anthropic|openai|modal|github" >&2; exit 1 ;;
  esac
  name="$1"
  gcloud services enable secretmanager.googleapis.com --project "$PROJECT_ID" > /dev/null
  echo "Paste the $name key, then press Enter (it is not echoed):" >&2
  local key
  read -rs key
  [[ ${#key} -ge 16 && "$key" != *[[:space:]]* ]] || { echo "That does not look like an API key." >&2; exit 1; }
  if gcloud secrets describe "$secret" --project "$PROJECT_ID" --quiet < /dev/null > /dev/null 2>&1; then
    printf '%s' "$key" | gcloud secrets versions add "$secret" --project "$PROJECT_ID" --data-file=- > /dev/null
  else
    printf '%s' "$key" | gcloud secrets create "$secret" --project "$PROJECT_ID" --replication-policy=automatic --data-file=- > /dev/null
  fi
  # The board reads it at run time; CI deploys cannot grant this themselves.
  gcloud secrets add-iam-policy-binding "$secret" --project "$PROJECT_ID" \
    --member="serviceAccount:$BOARD_SA_NAME@$PROJECT_ID.iam.gserviceaccount.com" --role=roles/secretmanager.secretAccessor --condition=None > /dev/null
  if [[ "$name" == github ]]; then
    echo "Stored as $secret. The next deploy (staging, then promote) files content comments as GitHub issues."
  else
    echo "Stored as $secret. Run deploy/gcp.sh deploy (staging first), then pick the model on Admin > AI spend."
  fi
}

cmd_budget() {
  # A monthly budget for this project. The billing account's admins get emails at 50%, 90% and 100%
  # of actual spend, and when the month's forecast passes 100%. BUDGET_ALERT_CHANNEL (a Cloud
  # Monitoring notification channel, projects/<p>/notificationChannels/<id>) also notifies there.
  # The amount: the argument, else BUDGET_USD (deploy/gcp.env or the environment), else 5.
  # Re-running changes the amount of the existing budget instead of adding a second one.
  need_project
  local amount="${1:-${BUDGET_USD:-5}}" billing name existing
  if ! [[ "$amount" =~ ^[0-9]+([.][0-9]{1,2})?$ ]]; then
    echo "The budget is an amount in USD, like 5 or 12.50, not '$amount'" >&2
    exit 1
  fi
  billing="$(gcloud billing projects describe "$PROJECT_ID" --format='value(billingAccountName)' | sed 's|billingAccounts/||')"
  if [[ -z "$billing" ]]; then
    echo "Project $PROJECT_ID has no billing account" >&2
    exit 1
  fi
  name="Human gym (gymhub)"  # the name earlier versions created, so re-running finds theirs too
  gcloud services enable billingbudgets.googleapis.com --project "$PROJECT_ID" > /dev/null
  existing="$(gcloud billing budgets list --billing-account="$billing" --billing-project="$PROJECT_ID" \
    --filter="displayName=\"$name\"" --format='value(name)' | head -n 1)"
  # With the kill switch set up (cmd_guard), notifications also go to its topic.
  local topic=""
  if gcloud pubsub topics describe "$GUARD_NAME" --project "$PROJECT_ID" > /dev/null 2>&1; then
    topic="projects/$PROJECT_ID/topics/$GUARD_NAME"
  fi
  if [[ -n "$existing" ]]; then
    gcloud billing budgets update "$existing" --billing-account="$billing" --billing-project="$PROJECT_ID" \
      --budget-amount="${amount}USD" ${topic:+--notifications-rule-pubsub-topic="$topic"} > /dev/null
    echo "Budget updated to \$$amount/month."
    return
  fi
  gcloud billing budgets create --billing-account="$billing" --billing-project="$PROJECT_ID" \
    --display-name="$name" --budget-amount="${amount}USD" --calendar-period=month \
    --filter-projects="projects/$PROJECT_ID" \
    --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 --threshold-rule=percent=1.0 \
    --threshold-rule=percent=1.0,basis=forecasted-spend \
    ${topic:+--notifications-rule-pubsub-topic="$topic"} \
    ${BUDGET_ALERT_CHANNEL:+--notifications-rule-monitoring-notification-channels="$BUDGET_ALERT_CHANNEL"} > /dev/null
  echo "Budget of \$$amount/month set; alerts go to the billing account's admins${BUDGET_ALERT_CHANNEL:+ and $BUDGET_ALERT_CHANNEL}."
}

cmd_guard() {
  # The kill switch (deploy/killswitch/main.py), a small function on a Pub/Sub topic. It closes the boards
  # (Cloud Run ingress "internal": visitors are turned away before they reach the board, so they cost
  # nothing) when the month's bill reaches the budget, or when a board answers more requests in a day
  # than GYMHUB_DAILY_REQUESTS (gymhub/guard.py). Nothing is deleted; deploy/gcp.sh reopen opens them.
  # The budget is the argument, else BUDGET_USD, else 5. Safe to re-run.
  need_project
  local amount="${1:-${BUDGET_USD:-5}}" guard_sa board_sa services
  gcloud services enable pubsub.googleapis.com cloudfunctions.googleapis.com cloudbuild.googleapis.com \
    eventarc.googleapis.com artifactregistry.googleapis.com run.googleapis.com --project "$PROJECT_ID" > /dev/null
  gcloud pubsub topics describe "$GUARD_NAME" --project "$PROJECT_ID" > /dev/null 2>&1 \
    || gcloud pubsub topics create "$GUARD_NAME" --project "$PROJECT_ID" > /dev/null
  guard_sa="$GUARD_NAME@$PROJECT_ID.iam.gserviceaccount.com"
  board_sa="$BOARD_SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"
  gcloud iam service-accounts describe "$guard_sa" --project "$PROJECT_ID" > /dev/null 2>&1 \
    || gcloud iam service-accounts create "$GUARD_NAME" --project "$PROJECT_ID" --display-name "Human Gym kill switch" > /dev/null
  # The switch may change Cloud Run services (the boards run as the board's account, so it acts as that).
  retry gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$guard_sa" \
    --role=roles/run.developer --condition=None > /dev/null
  # Its Pub/Sub trigger runs as it too: Eventarc checks that it may use the project and receive events.
  local role
  for role in roles/serviceusage.serviceUsageConsumer roles/eventarc.eventReceiver; do
    retry gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$guard_sa" \
      --role="$role" --condition=None > /dev/null
  done
  retry gcloud iam service-accounts add-iam-policy-binding "$board_sa" --project "$PROJECT_ID" \
    --member="serviceAccount:$guard_sa" --role=roles/iam.serviceAccountUser > /dev/null
  # The boards may publish to this topic and nothing else: that is how one asks to be closed.
  gcloud pubsub topics add-iam-policy-binding "$GUARD_NAME" --project "$PROJECT_ID" \
    --member="serviceAccount:$board_sa" --role=roles/pubsub.publisher > /dev/null
  # Budget notifications are published by Cloud Billing's own account.
  gcloud pubsub topics add-iam-policy-binding "$GUARD_NAME" --project "$PROJECT_ID" \
    --member="serviceAccount:billing-budget-alert@system.gserviceaccount.com" --role=roles/pubsub.publisher > /dev/null 2>&1 || true
  services="$SERVICE,$SERVICE-workers,$SERVICE-staging,$SERVICE-staging-workers"
  echo "Deploying the kill switch $GUARD_NAME (Cloud Build, a few minutes)"
  # A first deploy right after the grants above can be refused while they propagate: retried.
  retry gcloud functions deploy "$GUARD_NAME" --gen2 --project "$PROJECT_ID" --region "$REGION" \
    --runtime python312 --source "$HERE/killswitch" --entry-point guard \
    --trigger-topic "$GUARD_NAME" --service-account "$guard_sa" --trigger-service-account "$guard_sa" \
    --memory 256Mi --max-instances 1 --no-allow-unauthenticated \
    --set-env-vars "^|^GUARD_PROJECT=$PROJECT_ID|GUARD_REGION=$REGION|GUARD_SERVICES=$services|GUARD_AT=1" --quiet > /dev/null
  retry gcloud functions add-invoker-policy-binding "$GUARD_NAME" --project "$PROJECT_ID" --region "$REGION" \
    --member="serviceAccount:$guard_sa" > /dev/null
  cmd_budget "$amount"
  echo "Kill switch on: at \$$amount this month (or too many requests in a day) the boards close."
  echo "Billing data can lag by a few hours, so the bill can pass the budget a little before it acts."
  echo "To open a closed board again: deploy/gcp.sh reopen (or reopen staging)."
}

cmd_reopen() {
  need_project
  local target="${1:-production}" service="$SERVICE" name
  case "$target" in
    production) ;;
    staging) service="$SERVICE-staging" ;;
    *) echo "reopen takes no argument (production) or 'staging', not '$target'" >&2; exit 1 ;;
  esac
  for name in "$service" "$service-workers"; do
    gcloud run services describe "$name" --project "$PROJECT_ID" --region "$REGION" > /dev/null 2>&1 || continue
    gcloud run services update "$name" --project "$PROJECT_ID" --region "$REGION" --ingress all --quiet > /dev/null
    echo "$name: open"
  done
  echo "If the board still answers 503 (resting until 00:00 UTC), an admin can resume it: Admin > Daily limits > Resume."
}

# Collections whose documents may carry expire_at: keep equal to EXPIRING in gymhub/store.py
# (tests/test_retention.py checks). Submissions and everything else never get the field, so stay.
TTL_COLLECTIONS="jobs usage attempts throttle registrations board_usage metrics_active plan_runs"

cmd_ttl() {
  # A TTL policy per collection group: Firestore deletes a document some time (usually within a day)
  # after its expire_at timestamp. Staging's collections are prefixed, so they get their own policies.
  # Creating a policy takes a while on the server side; --async returns at once. Safe to re-run.
  need_project
  local prefix collection
  for prefix in "" "staging-"; do
    for collection in $TTL_COLLECTIONS; do
      echo "TTL on $prefix$collection.expire_at"
      gcloud firestore fields ttls update expire_at --project "$PROJECT_ID" \
        --collection-group="$prefix$collection" --enable-ttl --async --quiet > /dev/null
    done
  done
  echo "Check progress with: gcloud firestore fields ttls list --project $PROJECT_ID"
}

cmd_indexes() {
  # Composite indexes for recent_where: a member's newest jobs and an exercise's shared solutions.
  # Without one the board still works, reading every matching document instead. Creating an index
  # takes a few minutes on the server side; --async returns at once. Safe to re-run.
  need_project
  local prefix
  if [[ -n "${PRODUCTION_READING_EMAIL_URL:-}" ]]; then
    gcloud firestore indexes composite create --project "$PROJECT_ID" --collection-group=reading_emails \
      --field-config=field-path=state,order=ascending --field-config=field-path=due,order=ascending \
      --async --quiet || echo "Check that the reading_emails state/due index already exists." >&2
  fi
  for prefix in "" "staging-"; do
    gcloud firestore indexes composite create --project "$PROJECT_ID" --collection-group="${prefix}jobs" \
      --field-config=field-path=uid,order=ascending --field-config=field-path=created_at,order=descending \
      --async --quiet > /dev/null 2>&1 || true  # already there
    gcloud firestore indexes composite create --project "$PROJECT_ID" --collection-group="${prefix}ml_solutions" \
      --field-config=field-path=feed,order=ascending --field-config=field-path=published,order=descending \
      --async --quiet > /dev/null 2>&1 || true
  done
}

cmd_status() {
  need_project
  local url service="${1:-$SERVICE}"
  url="$(gcloud run services describe "$service" --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)' 2> /dev/null || true)"
  echo
  echo "project  $PROJECT_ID ($REGION)"
  echo "owner    $OWNER_EMAIL"
  echo "board    ${url:-not deployed} ($service)"
  local workers_url
  workers_url="$(gcloud run services describe "$service-workers" --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)' 2> /dev/null || true)"
  [[ -z "$workers_url" ]] || echo "workers  $workers_url ($service-workers: worker API only, RUNNER_API for machines)"
  if [[ -n "${DOMAIN:-}" && "$service" == "$SERVICE" ]]; then
    echo "domain   https://$DOMAIN (deploy/gcp.sh domain $DOMAIN shows its DNS records and certificate)"
  fi
  echo "IAP members:"
  gcloud iap web get-iam-policy --project "$PROJECT_ID" --region "$REGION" --resource-type=cloud-run \
    --service="$service" --flatten='bindings[].members' --format='value(bindings.members)' 2> /dev/null || echo "  (none yet)"
}

# Regions where Cloud Run maps domains itself (docs.cloud.google.com/run/docs/mapping-custom-domains).
# Elsewhere it takes a global external load balancer (about $18 a month) or Firebase Hosting.
DOMAIN_MAPPING_REGIONS="asia-east1 asia-northeast1 asia-southeast1 europe-north1 europe-west1 europe-west4 us-central1 us-east1 us-east4 us-west1"

cmd_domain() {
  # Serve the production board at a domain you own. Cloud Run's domain mapping is free, and Google
  # issues and renews the certificate. Your account must have verified the domain (or a parent) in
  # Search Console, so a free subdomain of someone else's domain (is-a.dev and the like) cannot be
  # mapped, while a domain delegated to you (a bought one, or yours.eu.org) can.
  need_project
  local name="${1:-${DOMAIN:-}}" service="$SERVICE" verified candidate owned="" mapping
  name="$(printf %s "$name" | tr "[:upper:]" "[:lower:]")"; name="${name#https://}"; name="${name%/}"  # bash 3.2 (macOS) has no ${name,,}
  if [[ -z "$name" || "$name" != *.* || "$name" == */* ]]; then
    echo "Usage: deploy/gcp.sh domain <name>   (for example gymhub.dev or learn.example.org)" >&2
    exit 1
  fi
  if [[ " $DOMAIN_MAPPING_REGIONS " != *" $REGION "* ]]; then
    echo "Cloud Run cannot map domains in $REGION. It can in: $DOMAIN_MAPPING_REGIONS." >&2
    echo "Elsewhere use a global external Application Load Balancer (docs.cloud.google.com/run/docs/mapping-custom-domains)." >&2
    exit 1
  fi
  # Verified by you: the name itself or a parent (example.org covers learn.example.org).
  verified="$(gcloud domains list-user-verified --format='value(id)' 2> /dev/null || true)"
  candidate="$name"
  while [[ "$candidate" == *.* ]]; do
    if grep -qxF "$candidate" <<< "$verified"; then owned="$candidate"; break; fi
    candidate="${candidate#*.}"
  done
  if [[ -z "$owned" ]]; then
    echo "First prove to Google that $name is yours (once). This opens Search Console, which gives you a TXT record:"
    echo "  gcloud domains verify $name"
    echo "Add that TXT record at your DNS provider, click Verify, then run again: deploy/gcp.sh domain $name"
    exit 1
  fi
  if ! gcloud beta run domain-mappings describe --domain "$name" --project "$PROJECT_ID" --region "$REGION" > /dev/null 2>&1; then
    echo "Mapping $name to $service"
    gcloud beta run domain-mappings create --service "$service" --domain "$name" \
      --project "$PROJECT_ID" --region "$REGION" --quiet > /dev/null
  fi
  if [[ "${DOMAIN:-}" != "$name" ]]; then
    if [[ -f "$ENV_FILE" ]]; then
      { grep -v '^DOMAIN=' "$ENV_FILE" || true; echo "DOMAIN=$name"; } > "$ENV_FILE.tmp" && mv "$ENV_FILE.tmp" "$ENV_FILE"
      echo "Saved DOMAIN=$name in deploy/gcp.env. GitHub Actions deploys read that file from the GCP_ENV secret:"
      echo "  gh secret set GCP_ENV < deploy/gcp.env"
    else
      echo "Add DOMAIN=$name to deploy/gcp.env, so that deploys give the board its public URL."
    fi
  fi
  mapping="$(gcloud beta run domain-mappings describe --domain "$name" --project "$PROJECT_ID" --region "$REGION" --format=json)"
  echo
  echo "DNS records for $name (at your DNS provider; on Cloudflare, 'DNS only' (grey cloud) for now):"
  python3 -c '
import json, sys
status = json.loads(sys.argv[1] or "{}").get("status") or {}
for r in status.get("resourceRecords") or []:
    print("  %-6s %-10s %s" % (r.get("type", ""), r.get("name") or "@", r.get("rrdata", "")))
ready = next((c for c in status.get("conditions") or [] if c.get("type") == "Ready"), {})
state = "active" if ready.get("status") == "True" else (ready.get("message") or "being issued")
print("Certificate: %s. Usually about 15 minutes after the records resolve, at most a day." % state)
' "$mapping"
  echo
  echo "Then, once:"
  echo "  1. Google Auth Platform > Clients > the board's OAuth client: add https://$name to Authorized JavaScript origins."
  echo "  2. Google Auth Platform > Branding: add $owned to Authorized domains."
  echo "  3. deploy/gcp.sh deploy   (the board then puts https://$name in the links it hands out)"
  echo "The run.app URL keeps working. To put Cloudflare's proxy (orange cloud) in front later: wait until the"
  echo "certificate is active, set SSL/TLS to Full (strict), and turn off 'Always Use HTTPS' so renewals pass."
}

cmd_github_ci() {
  # GitHub Actions deploys as gymhub-deployer through Workload Identity Federation: GitHub's OIDC token
  # for this repository is exchanged for short-lived credentials, so no key is stored anywhere.
  # The deployer may build and deploy the two board services, and nothing else: buckets, secrets
  # and who may sign in stay with deploys from your machine.
  need_project
  local repo="${1:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}" number deployer board build_sa
  number="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
  deployer="$DEPLOYER_SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"
  board="$BOARD_SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"
  build_sa="$number-compute@developer.gserviceaccount.com"  # Cloud Build's default for --source deploys
  gcloud services enable iamcredentials.googleapis.com sts.googleapis.com --project "$PROJECT_ID"
  if ! gcloud iam service-accounts describe "$deployer" --project "$PROJECT_ID" > /dev/null 2>&1; then
    gcloud iam service-accounts create "$DEPLOYER_SA_NAME" --project "$PROJECT_ID" \
      --display-name="GitHub Actions: deploys the board" > /dev/null
  fi
  # storage.bucketViewer: bucket metadata only (no objects), so `run deploy --source` can find its source bucket.
  local role
  for role in roles/run.admin roles/cloudbuild.builds.editor roles/artifactregistry.writer \
    roles/serviceusage.serviceUsageConsumer roles/secretmanager.viewer roles/logging.viewer \
    roles/storage.bucketViewer; do
    gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$deployer" --role="$role" \
      --condition=None > /dev/null
  done
  # roles/storage.bucketViewer (above): `gcloud run deploy --source` lists the project's buckets to find
  # its upload bucket. It sees bucket names and settings, never objects.
  # Source uploads only: not the bundle bucket, where learners' gyms live.
  local sources="gs://run-sources-$PROJECT_ID-$REGION"
  gcloud storage buckets describe "$sources" > /dev/null 2>&1 ||
    gcloud storage buckets create "$sources" --project "$PROJECT_ID" --location="$REGION" --uniform-bucket-level-access > /dev/null
  gcloud storage buckets add-iam-policy-binding "$sources" --member="serviceAccount:$deployer" \
    --role=roles/storage.admin > /dev/null
  for sa in "$board" "$build_sa"; do  # deploy as the board's account; Cloud Build runs as the build account
    gcloud iam service-accounts add-iam-policy-binding "$sa" --project "$PROJECT_ID" \
      --member="serviceAccount:$deployer" --role=roles/iam.serviceAccountUser > /dev/null
  done
  if ! gcloud iam workload-identity-pools describe "$WIF_POOL" --project "$PROJECT_ID" --location=global > /dev/null 2>&1; then
    gcloud iam workload-identity-pools create "$WIF_POOL" --project "$PROJECT_ID" --location=global \
      --display-name="GitHub Actions" > /dev/null
  fi
  # Only workflows of this repository, running on main or on a tag v* (production), may become the deployer.
  local condition="assertion.repository == '$repo' && (assertion.ref == 'refs/heads/main' || assertion.ref.startsWith('refs/tags/v'))"
  if gcloud iam workload-identity-pools providers describe "$WIF_PROVIDER" --project "$PROJECT_ID" --location=global \
    --workload-identity-pool="$WIF_POOL" > /dev/null 2>&1; then
    gcloud iam workload-identity-pools providers update-oidc "$WIF_PROVIDER" --project "$PROJECT_ID" --location=global \
      --workload-identity-pool="$WIF_POOL" --attribute-condition="$condition" > /dev/null
  else
    gcloud iam workload-identity-pools providers create-oidc "$WIF_PROVIDER" --project "$PROJECT_ID" --location=global \
      --workload-identity-pool="$WIF_POOL" --issuer-uri="https://token.actions.githubusercontent.com" \
      --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
      --attribute-condition="$condition" > /dev/null
  fi
  gcloud iam service-accounts add-iam-policy-binding "$deployer" --project "$PROJECT_ID" \
    --role=roles/iam.workloadIdentityUser \
    --member="principalSet://iam.googleapis.com/projects/$number/locations/global/workloadIdentityPools/$WIF_POOL/attribute.repository/$repo" > /dev/null
  # The workflow reads these. deploy/gcp.env holds no secrets, but it names your account, so it is a secret.
  gh variable set GCP_WIF_PROVIDER --repo "$repo" \
    --body "projects/$number/locations/global/workloadIdentityPools/$WIF_POOL/providers/$WIF_PROVIDER"
  gh variable set GCP_DEPLOYER --repo "$repo" --body "$deployer"
  gh secret set GCP_ENV --repo "$repo" < "$ENV_FILE"
  echo "GitHub Actions in $repo can now deploy: staging after every green push to main,"
  echo "production on a pushed tag v* (git tag v1.2.3 && git push origin v1.2.3) or from the Actions tab."
  echo "Tip: protect v* tags (Settings > Rules > Tag rulesets) so only you can create them."
}

case "${1:-}" in
  create) shift; cmd_create "$@" ;;
  deploy) shift; cmd_deploy "$@" ;;
  promote) shift; cmd_promote "$@" ;;
  github-ci) shift; cmd_github_ci "$@" ;;
  runner) cmd_runner ;;
  iap-client) shift; cmd_iap_client "$@" ;;
  budget) shift; cmd_budget "$@" ;;
  guard) shift; cmd_guard "$@" ;;
  reopen) shift; cmd_reopen "$@" ;;
  ttl) cmd_ttl ;;
  indexes) cmd_indexes ;;
  reading-email-job) shift; cmd_reading_email_job "$@" ;;
  anthropic-key) cmd_anthropic_key ;;
  ai-key) shift; cmd_ai_key "$@" ;;
  status) cmd_status ;;
  sync-courses) shift; cmd_sync_courses "$@" ;;
  domain) shift; cmd_domain "$@" ;;
  *) sed -n '2,38p' "$0"; exit 1 ;;
esac
