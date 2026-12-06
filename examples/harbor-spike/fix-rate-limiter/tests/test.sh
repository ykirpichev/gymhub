#!/bin/bash
# Runs in a fresh verifier container (environment_mode = "separate"): the participant's /app arrives
# as an artifact, these private tests in /tests. Participant code runs only in driver.py, as uid 65534,
# which can read neither /tests nor write /logs/verifier (docs/design/stateful-tasks/threat-model.md, T3).
set -u
mkdir -p /logs/verifier && chmod 0755 /logs /logs/verifier
chmod -R go-rwx /tests
install -m 0644 /tests/driver.py /tmp/driver.py
python3 -I /tests/harness.py
