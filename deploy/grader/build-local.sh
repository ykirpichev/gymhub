#!/usr/bin/env sh
# Build a grader image on this machine, under the tag the pool expects. Run from the repo root:
#   sh deploy/grader/build-local.sh l4t-r36    on a Jetson (JetPack 6 / L4T r36)
#   sh deploy/grader/build-local.sh cuda       on a DGX Spark, or any machine with an NVIDIA GPU (driver >= 580)
#   sh deploy/grader/build-local.sh cuda12     an x86 machine with an older NVIDIA GPU or driver (>= 525)
#   sh deploy/grader/build-local.sh cpu        anywhere, for CPU gyms
# The images CI publishes to ghcr.io are private and pool machines have no ghcr login, so build the
# GPU image a machine needs here (#163). The agent finds the image locally and does not pull it; a
# machine with neither fails the job with "ImageUnavailable" (gymhub/runner/pooled.py).
set -eu
FLAVOR="${1:-cuda}"
ARGS=""
case "$FLAVOR" in
  cpu|cuda) FILE="deploy/grader/Dockerfile.$FLAVOR" ;;
  cuda12) FILE=deploy/grader/Dockerfile.cuda
          ARGS="--build-arg CUDA_IMAGE=nvidia/cuda:12.6.3-devel-ubuntu24.04 --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu126" ;;
  l4t-r36) FILE=deploy/grader/Dockerfile.l4t ;;
  *) echo "flavor: cpu, cuda, cuda12 or l4t-r36" >&2; exit 2 ;;
esac
IMAGE="${GYMHUB_GRADER_IMAGE:-ghcr.io/ykirpichev/gymhub/grader}"
if [ "$FLAVOR" = cuda12 ]; then
  # shellcheck disable=SC2086
  docker build -f "$FILE" $ARGS --build-arg "TORCH_SPEC=torch<2.15" -t "$IMAGE:$FLAVOR" .
else
  docker build -f "$FILE" -t "$IMAGE:$FLAVOR" .
fi
echo "built $IMAGE:$FLAVOR"
