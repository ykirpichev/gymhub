# Harbor spike

`fix-rate-limiter/` is a task in Harbor 0.28.0's layout; `spike.py` runs it through GymHub's own
session lifecycle with Docker (no Harbor needed). Notes and results: `docs/design/stateful-tasks/harbor-spike.md`.

    python examples/harbor-spike/spike.py                      # GymHub lifecycle, 6 scenarios
    pip install harbor==0.28.0                                 # Python >= 3.12, in its own venv
    harbor run -p examples/harbor-spike/fix-rate-limiter -a oracle   # reward 1
    harbor run -p examples/harbor-spike/fix-rate-limiter -a nop      # reward 0
