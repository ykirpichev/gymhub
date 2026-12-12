# Build from repository root. Publish this image and configure its resulting sha256 digest.
FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
# Release asset hash: https://github.com/anomalyco/opencode/releases/expanded_assets/v2.5.1
RUN curl -fsSL https://github.com/anomalyco/opencode/releases/download/v2.5.1/opencode-linux-x64.tar.gz -o /tmp/opencode.tgz \
    && echo '44fb9fb3de611c98ea42a1f5b5fc016952044f69afafd392b86f867b64291def  /tmp/opencode.tgz' | sha256sum -c - \
    && tar -xzf /tmp/opencode.tgz -C /usr/local/bin opencode \
    && rm /tmp/opencode.tgz \
    && test "$(opencode --version)" = 'opencode v2.5.1'
COPY gymhub/envtasks/hosted_worker.py /opt/gymhub/hosted_worker.py
RUN mkdir -p /etc/opencode /workspace \
    && python /opt/gymhub/hosted_worker.py --config > /etc/opencode/opencode.json \
    && chmod 644 /etc/opencode/opencode.json \
    && useradd --create-home --uid 10001 agent \
    && chown agent:agent /workspace
USER agent
WORKDIR /workspace
CMD ["python", "/opt/gymhub/hosted_worker.py"]
