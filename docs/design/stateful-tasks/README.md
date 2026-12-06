# Stateful environment tasks (RFC 001)

Terminal and repository tasks in Harbor's layout: start an environment, work, submit a snapshot, get an
objective score; humans, agents and teams on the same tasks and standings. Off unless `GYMHUB_ENV_TASKS=1`.

- [audit.md](audit.md): what exists on `main` (367f5e9) and what the RFC reuses
- [adr.md](adr.md): decisions (where sessions run, Harbor, contracts, lifecycle, API) and the M1 sequence
- [threat-model.md](threat-model.md): assets, actors, threats T1-T17, gates
- [harbor-spike.md](harbor-spike.md): Harbor 0.28.0 pinned; one CPU task end to end

Code: `gymhub/envtasks/` (contracts, states, adapter, snapshot, harbor), `examples/harbor-spike/`,
`tests/test_envtasks.py`.
