"""Freeze the declared inputs and compiler argv of //lab:dock for read-only workers.

Built against the pinned Bazel and Rattle revisions in Dockerfile. Bazel is
needed only when building the image. Never ship a cached learner theorem.
"""

import json
import shutil
import sys
from pathlib import Path


def export(graph, execroot: Path, dest: Path):
    artifacts = {str(a["id"]): a["pathFragmentId"] for a in graph["artifacts"]}
    fragments = {str(f["id"]): f for f in graph["pathFragments"]}
    sets = {str(s["id"]): s for s in graph["depSetOfFiles"]}

    def path(key):
        frag = fragments[str(key)]
        if frag.get("parentId"):
            return path(frag["parentId"]) / frag["label"]
        return Path(frag["label"])

    seen = set()
    inputs = set()

    def visit(key):
        if key in seen:
            return
        seen.add(key)
        group = sets[str(key)]
        inputs.update(path(artifacts[str(i)]) for i in group.get("directArtifactIds", []))
        for child in group.get("transitiveDepSetIds", []):
            visit(child)

    actions = {}
    for action in graph["actions"]:
        exe, step, *args = action["arguments"]
        if step not in ("theorem", "verdict") or step in actions or "--checked-logic" not in args:
            raise ValueError(f"unexpected Rattle action: {step}")
        if any(a.startswith("--unproved") or a in ("--axiom", "--bodies") for a in args):
            raise ValueError("expected a proved baseline binary without extra axioms")
        if args[args.index("--crate-name") + 1] != "dock":
            raise ValueError("unexpected crate")
        if step == "theorem":
            shutil.copy2(execroot / exe, dest / "rattle")
        for group in action["inputDepSetIds"]:
            visit(group)
        actions[step] = [step, *args]

    theorem = actions["theorem"]
    original = theorem[theorem.index("--output") + 1]
    verdict = actions["verdict"]
    verdict[verdict.index(original)] = "dock.theorem"
    theorem[theorem.index("--output") + 1] = "dock.theorem"
    verdict[verdict.index("--output") + 1] = "dock.verdict"
    for rel in sorted(inputs):
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError(f"unexpected input path: {rel}")
        if rel.parts[0] == "lab" or str(rel) == original:
            continue
        target = dest / "inputs" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        src = execroot / rel
        if src.is_dir():
            shutil.copytree(src, target, dirs_exist_ok=True)
        else:
            shutil.copy2(src, target)
    shutil.copytree(execroot / "lab/proofs", dest / "proofs")
    (dest / "actions.json").write_text(json.dumps(actions, indent=2))


if __name__ == "__main__":
    export(json.load(sys.stdin), Path(sys.argv[1]), Path(sys.argv[2]))
