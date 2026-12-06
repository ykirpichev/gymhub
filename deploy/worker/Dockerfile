# A worker in a container (docs/self-hosting.md, "Adding a worker"): one machine that grades its owner's
# runs, started with one `docker run` from the board's Compute page ("Add a worker"). It is the gymhub
# runner on top of a grader image (deploy/grader/), so it has the same toolchain the pool's jobs use:
#
#   FLAVOR=cpu       g++, numpy                          amd64 + arm64
#   FLAVOR=cuda      nvcc, PyTorch, Triton (CUDA 13)     amd64 + arm64 (driver >= 580, RTX 20 series and newer,
#                                                        DGX Spark; Windows through Docker Desktop's WSL 2 backend)
#   FLAVOR=cuda12    nvcc, PyTorch 2.14, Triton (CUDA 12.6) amd64 (driver >= 525, GTX 10 series, Titan V / V100)
#   FLAVOR=l4t-r36   Jetson (JetPack 6)                  arm64
#
# The runner talks only to the board's worker API with its token; the token and the runner's scratch
# live in the /state volume. Nothing runs on the host: the jobs run in this container, as an
# unprivileged user. It grades only its owner's jobs (and those of people the owner shares it with
# through the pool, never here: gymhub/runner/pooled.py).
#
# Build from the repository root, after `python -m gymhub.gymsfetch`:
#   docker build -f deploy/worker/Dockerfile --build-arg FLAVOR=cpu -t worker:cpu .
ARG GRADER_IMAGE=ghcr.io/ykirpichev/gymhub/grader
ARG FLAVOR=cpu
FROM ${GRADER_IMAGE}:${FLAVOR}
ARG FLAVOR
USER root
# The runner itself needs only the standard library (it talks to the board over HTTP);
# rich and numpy are for the graders. Not the board's requirements: those need Python 3.11
# and the L4T base has 3.10.
RUN python3 -m pip install --no-cache-dir rich numpy
WORKDIR /app
COPY gymhub gymhub
COPY gymkit gymkit
COPY gpu_gym gpu_gym
COPY pool pool
# The runner writes into the gyms (gpu solution scaffolds, progress files): the worker owns them.
COPY --chown=10001:10001 gyms gyms
COPY deploy/worker/entrypoint.sh /usr/local/bin/worker
RUN chmod 0755 /usr/local/bin/worker \
 && (getent passwd 10001 > /dev/null || useradd --uid 10001 --home-dir /state --no-create-home worker) \
 && install -d -o 10001 -g 10001 -m 0700 /state && ln -s /state/cache /app/.cache \
 && python3 -c "import gymhub.runner.agent, gymhub.runner.register"
# GYMHUB_EXECUTOR=local: a worker grades here, never through a pool. GYM_SANDBOX from the grader
# image is cleared: that is the pool job's marker, not the runner's.
ENV PYTHONPATH=/app PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/state GYMHUB_EXECUTOR=local GYM_SANDBOX= NO_COLOR= \
    GYMHUB_WORKER_IMAGE=worker:${FLAVOR}
USER 10001
VOLUME /state
ENTRYPOINT ["worker"]
