#!/bin/sh
# Human Gym worker installer. The board's Compute page ("Add a worker") shows a `docker run` command
# with a one-time code; this script is the same thing for older links:
#
#   curl -fsSL __BOARD__/install.sh | sh -s -- --code ABCD-1234
#
# Starts the worker as the Docker container gymhub-worker (deploy/worker/Dockerfile), with the image
# that fits this machine: worker:cuda with an NVIDIA GPU, worker:l4t-r36 on a Jetson, worker:cpu
# otherwise. Needs Docker (and the NVIDIA Container Toolkit for a GPU). Nothing runs on the host itself:
# no checkout, no Python environment, no systemd unit.
#
# Options: --code CODE (required)  --kind cpu|gpu|jetson  --name NAME (container name)
set -eu

BOARD="__BOARD__"
CODE=""
KIND=""
NAME="gymhub-worker"
IMAGES="${GYMHUB_IMAGES:-ghcr.io/ykirpichev/gymhub}"

while [ $# -gt 0 ]; do
  case "$1" in
    --code) CODE="$2"; shift 2 ;;
    --kind) KIND="$2"; shift 2 ;;
    --name) NAME="$2"; shift 2 ;;
    --cpu-only) KIND=cpu; shift ;;
    --dir|--no-service|--no-deps) echo "note: $1 is not used any more (the worker runs in Docker)" >&2; case "$1" in --dir) shift 2 ;; *) shift ;; esac ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

say() { printf '\033[1m==>\033[0m %s\n' "$*"; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

[ -n "$CODE" ] || die "pass the code from the board: --code ABCD-1234"
command -v docker > /dev/null || die "Docker is required: https://docs.docker.com/engine/install/ (then run this command again)"
docker info > /dev/null 2>&1 || die "cannot talk to Docker: start it, or add yourself to the docker group (sudo usermod -aG docker \$USER, then log in again)"

if [ -z "$KIND" ]; then
  if [ -f /etc/nv_tegra_release ]; then KIND=jetson
  elif command -v nvidia-smi > /dev/null && nvidia-smi > /dev/null 2>&1; then KIND=gpu
  else KIND=cpu; fi
fi
case "$KIND" in
  gpu) TAG=cuda; set -- --gpus all ;;
  jetson) TAG=l4t-r36; set -- --runtime nvidia ;;
  cpu) TAG=cpu; set -- ;;
  *) die "--kind is cpu, gpu or jetson" ;;
esac

if docker container inspect "$NAME" > /dev/null 2>&1; then
  say "Replacing the container $NAME (its volume keeps nothing it needs: the new code registers it again)"
  docker rm -f "$NAME" > /dev/null
  docker volume rm "$NAME" > /dev/null 2>&1 || true
fi
say "Starting the worker ($KIND: $IMAGES/worker:$TAG)"
docker run -d --name "$NAME" --restart unless-stopped "$@" \
  --cap-drop ALL --security-opt no-new-privileges --pids-limit 4096 \
  -e GYMHUB_API="$BOARD" -e GYMHUB_CODE="$CODE" \
  -v "$NAME:/state" "$IMAGES/worker:$TAG" > /dev/null
say "Done. It appears on the board's Compute page within a minute."
echo "    Logs: docker logs -f $NAME"
