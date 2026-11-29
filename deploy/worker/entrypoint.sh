#!/bin/sh
# The worker image's entrypoint (deploy/worker/Dockerfile): one machine that grades its owner's runs.
#
#   first start   registers with the one-time code from "Add a worker" on the board's Compute page
#                 (GYMHUB_API + GYMHUB_CODE) and keeps the token in the /state volume
#   every start   python3 -m gymhub.runner --api $GYMHUB_API, with that token
#
# Not configured, or the code was refused: it waits and says why, instead of a restart loop.
set -eu
for name in GYMHUB_API GYMHUB_CODE GYMHUB_WORKER_TOKEN GYMHUB_RUNNER_NAME; do
  eval "[ -n \"\${$name:-}\" ] || unset $name"
done
mkdir -p /state/cache  # <repo>/.cache links here

case "${1:-}" in
  ''|--*)
    if [ -z "${GYMHUB_WORKER_TOKEN:-}" ]; then
      until python3 -m gymhub.runner.register; do
        echo "worker: waiting; fix the above, then recreate the container (docker rm -f gymhub-worker, and the command from the board)" >&2
        sleep 300
      done
    fi
    [ -n "${GYMHUB_API:-}" ] || { echo "worker: set GYMHUB_API to the board's URL" >&2; exec sleep infinity; }
    NAME="${GYMHUB_RUNNER_NAME:-$(cat /state/.config/gymhub/worker-name 2>/dev/null || hostname)}"
    python3 -m gymhub.runner --api "$GYMHUB_API" --name "$NAME" "$@" || status=$?
    if [ "${status:-0}" = 78 ]; then
      # The board revoked this worker's token: restarting would only be refused again.
      rm -f /state/.config/gymhub/worker-token
      echo "worker: this worker was removed on the board. Add it again there and run the new command." >&2
      exec sleep infinity
    fi
    exit "${status:-0}" ;;
  *)
    exec "$@" ;;
esac
