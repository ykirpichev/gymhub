# Trying the reading partner on real papers

`run.py` runs the agent behind `#/papers/read/<arXiv id>` (`gymhub/paperagent.py`) from a terminal, with a real model.

```bash
python examples/paper-agent/run.py ask 2612.15490v1 "Is the lead bigger than chance?"
python examples/paper-agent/run.py audit 2612.15490v1
python examples/paper-agent/run.py eval
```

`eval` asks the questions in `cases.json`. Each has facts the answer must state, as regular expressions, and an answer passes only if it states all of them and has a source that is really in the paper. The checks are coarse: they catch a missing or wrong fact, not a clumsy explanation, so read the answers too.

By default it asks the installed `claude` command, which needs no key. Use `--model claude-haiku` (or any provider id from `gymhub/llm.py`, with its key set) to try what members get.
