# Stateful environment tasks (RFC 001)

Terminal and repository tasks in Harbor's layout: start an environment, work, submit a snapshot, get an
objective score; humans, agents and teams on the same tasks and standings. Off unless `GYMHUB_ENV_TASKS=1`.

- [audit.md](audit.md): what exists on `main` (367f5e9) and what the RFC reuses
- [adr.md](adr.md): decisions (where sessions run, Harbor, contracts, lifecycle, API) and the M1 sequence
- [threat-model.md](threat-model.md): assets, actors, threats T1-T17, gates
- [harbor-spike.md](harbor-spike.md): Harbor 0.28.0 pinned; one CPU task end to end

Code: `gymhub/envtasks/` (contracts, states, adapter, snapshot, harbor), `examples/harbor-spike/`,
`tests/test_envtasks.py`.

## Writing an environment task (M1)

A gym of environment tasks is a package with `"runtime": "harbor"` whose exercises are `"kind": "env"`.
Each exercise keeps a Harbor task (layout: [harbor-spike.md](harbor-spike.md)) under `task/`:

```bash
python -m gymhub.envtasks import path/to/harbor-task gyms/<gym> <slug> --title "..." --difficulty easy --minutes 20
python -m gymhub.packages validate gyms/<gym>          # static checks (GymHub's Harbor subset, image pinned)
python -m gymhub.envtasks check gyms/<gym>/problems/<slug>   # Docker: starter fails, reference passes,
                                                              # every wrong/*.sh fails
```

`problem.json` gets a public `env` block (requirements, limits, workdir, image, source). `task/` is
private, like any grader. Add at least one plausible wrong answer as `wrong/<name>.sh`, a script that
runs in the workspace. Such gyms validate, but `packages.discover()` leaves them out unless asked
(`include_env=True`), so runners, courses and hosted boards don't see them until verification and the
board routes ship.
