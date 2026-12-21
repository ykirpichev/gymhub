# syntax=docker/dockerfile:1
# Use the pinned third-party image only as a file source. Never run its
# entrypoint or trust its cache. Recheck upstream's libraries with Bazel.
FROM ghcr.io/martinshane/rattle-toolchain@sha256:31c9d8ccd5b2340cdeeaab08a767a8aa426a063632bd0c123c2c7d358234e137 AS prebuilt
FROM debian:bookworm AS checked
RUN test "$(uname -m)" = x86_64 && grep -qw avx2 /proc/cpuinfo \
 && apt-get update && apt-get install -y --no-install-recommends build-essential ca-certificates git python3 unzip zip
WORKDIR /opt/upstream
ADD --checksum=sha256:4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0 https://codeload.github.com/anthropics/rattle/tar.gz/3237c1496bb7566637d2bacf51c67d8c984d4e56 /tmp/rattle.tar.gz
RUN tar xzf /tmp/rattle.tar.gz --strip-components=1
WORKDIR /opt/upstream/rattle
COPY --from=prebuilt /opt/rattle/rattle/build/rattle build/rattle
RUN echo 'f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  build/rattle' | sha256sum -c -
# The pinned revision's .bazelversion is 9.3.1.
ADD --checksum=sha256:7f775b54bbec487efaf0f49ccda1d2ed02cd34f582edfdd6aeeec76e39ef585c --chmod=755 https://releases.bazel.build/9.3.1/release/bazel-9.3.1-linux-x86_64 /usr/local/bin/bazel
COPY deploy/rattle/lab/ lab/
RUN bazel --batch build //lab:dock && test "$(bazel-bin/lab/dock)" = 255
COPY deploy/rattle/export.py /tmp/export.py
RUN bazel --batch aquery --output=jsonproto 'mnemonic("Rattle(Theorem|Verdict)", //lab:dock)' > /tmp/dock.json \
 && mkdir /opt/rattle \
 && python3 /tmp/export.py "$(bazel --batch info execution_root)" /opt/rattle < /tmp/dock.json \
 && chmod -R a+rX /opt/rattle

# Pool jobs run without network or a writable image. The self-hosted Rattle
# compiler, checked dependencies and Python grader are the entire runtime.
FROM python:3.12-slim-bookworm AS runtime
RUN python3 -m pip install --no-cache-dir rich numpy
COPY --from=checked /opt/rattle /opt/gym/rattle
COPY --from=prebuilt /opt/rattle/rattle/build/notices/ /opt/gym/rattle/notices/
ENV PYTHONPATH=/opt/gym PYTHONDONTWRITEBYTECODE=1 HOME=/tmp GYM_SANDBOX=1 NO_COLOR=1 GYMHUB_VALIDATE_JOBS=1
COPY gymkit /opt/gym/gymkit
RUN chmod -R a+rX /opt/gym
WORKDIR /work

FROM runtime AS smoke
COPY gymhub /opt/gym/gymhub
COPY deploy/rattle/verify.sh /tmp/verify.sh
WORKDIR /opt/gym
USER 10001:10001
RUN --network=none sh /tmp/verify.sh && touch /tmp/native-validated

FROM runtime
COPY --from=smoke /tmp/native-validated /opt/gym/rattle/validated
USER 10001:10001
