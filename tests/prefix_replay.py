"""Offline regression only. Compare the pinned team's reference patches to its private scenarios.

No caller-provided source is accepted. This does not replace a sandboxed verifier for real attempts.
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

PROBLEM = Path(__file__).resolve().parents[1] / "gyms/teams/problems/prefix_cache_serving"
PARTS = ("blocks", "prefix", "spec", "stream", "scheduler")


def fixture(part):
    assert part in PARTS
    text = (PROBLEM / "parts" / (part + ".sh")).read_text()
    return (text.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0] + "\n").encode()


def replay_approved(tree, base):
    """Only launch the fixed local replay when the whole snapshot matches the known fixture."""
    expected = {**base, **{"serve/" + p + ".py": fixture(p) for p in PARTS}}
    assert tree == expected
    result = subprocess.run([sys.executable, "-IB", str(Path(__file__).resolve())], capture_output=True,
                            text=True, timeout=120, check=True)
    return json.loads(result.stdout)


def main():
    import tempfile
    tests = PROBLEM / "task/tests"
    sys.path[:0] = [str(tests), str(tests / "ref")]
    import checks

    cases = json.loads((tests / "cases.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        modules = {}
        for name in PARTS:
            path = Path(tmp) / (name + ".py")
            path.write_bytes(fixture(name))
            spec = importlib.util.spec_from_file_location("candidate_" + name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            modules[name] = module

        def passes(case):
            name, args = case["check"], case["args"]
            scenario = getattr(checks, "scenario_" + name)
            want = json.loads(json.dumps(scenario(checks.Loader(), *args)))
            got = json.loads(json.dumps(scenario(modules.__getitem__, *args)))
            judge = getattr(checks, "judge_" + name, None)
            return json.dumps(got, sort_keys=True) == json.dumps(want, sort_keys=True) and not (judge and judge(got, *args))

        results = {"part_" + part: int(all([passes(c) for c in cases["parts"][part]])) for part in checks.PART_WEIGHTS}
        results["system"] = int(all(results.values()) and all([passes(c) for c in cases["system"]]))
        reward = sum(w * results["part_" + p] for p, w in checks.PART_WEIGHTS.items())
        reward += checks.SYSTEM_WEIGHT * results["system"]
        # Negative control: the same comparisons must reject the original faulty block pool.
        path = PROBLEM / "task/environment/app/serve/blocks.py"
        spec = importlib.util.spec_from_file_location("starter_blocks", path)
        modules["blocks"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modules["blocks"])
        rejected = not all(map(passes, cases["parts"]["blocks"]))
        print(json.dumps({"components": results, "starter_rejected": rejected,
                          "reward": round(reward, 4), "system_cases": len(cases["system"]),
                          "module_cases": sum(map(len, cases["parts"].values()))}))


if __name__ == "__main__":
    main()
