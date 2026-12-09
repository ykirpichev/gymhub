"""The cloud GPU fallback's host side on a real Modal T4 (gymhub/envtasks/modalgpu.py), without a board.

Grades three submissions of gyms/gpu vector_add exactly as the Modal task host would (the gym as a bundle,
the answer-free /work, the grader image, a fresh T4 sandbox each): the editorial's solution must pass, the
untouched starter and a file that does not compile must fail. Prints what each took and cost. About $0.01.

    python -m gymhub.gymsfetch && GYMHUB_GPU_FALLBACK_IMAGE=ghcr.io/ykirpichev/gymhub/grader@sha256:... \\
        python examples/modal-t4/fallback_check.py
"""

import json
import os
import re
import sys
import time
from pathlib import Path

from gymhub import packages
from gymhub.envtasks import modalgpu, spend

os.environ.setdefault("GYMHUB_MODAL_APP", "gymhub-t4-measure")
GYM = Path("gyms/gpu")
SLUG = "vector_add"


class Backend:
    def __init__(self, data: bytes):
        self.data, self.updates = data, 0

    def fetch_bundle(self, job):
        return self.data

    def update(self, job_id, output):
        self.updates += 1
        return False


def main() -> int:
    data = packages.pack(GYM)
    bundle = {"sha": packages.bundle_hash(data), "key": "local"}
    editorial = (GYM / "problems" / SLUG / "EDITORIAL.md").read_text()
    solution = "#include <cuda_runtime.h>\n" + re.search(r"^```cuda\n(.*?)^```", editorial, re.S | re.M).group(1)
    starter = (GYM / "problems" / SLUG / "starter" / "solution.cu").read_text()
    cases = [("editorial solution", solution, True), ("untouched starter", starter, False),
             ("does not compile", 'extern "C" void solve( {\n', False)]
    rows, ok = [], True
    for name, code, should_pass in cases:
        backend = Backend(data)
        job = {"id": f"check-{int(time.time())}", "action": "test", "gym": "gpu", "slug": SLUG, "lang": "cuda", "code": code,
               "bundle": bundle, "user_progress": {"version": 1, "exercises": {}}}
        started = time.monotonic()
        final = modalgpu.grade(job, backend, log=print)
        wall = time.monotonic() - started
        passed = final.get("ok") is True
        good = passed == should_pass and final.get("status") == "done"
        ok &= good
        rows.append({"case": name, "expected_pass": should_pass, "passed": passed, "status": final.get("status"),
                     "wall_s": round(wall, 1), "usd": round(spend.price(final["usage"]) or 0, 5) if final.get("usage") else None,
                     "hardware": final.get("hardware"), "progress_back": "user_progress" in final,
                     "streamed_updates": backend.updates, "ok": good, "tail": final.get("output", "")[-600:]})
        print(json.dumps(rows[-1], indent=1))
    print(json.dumps({"ok": ok, "image": modalgpu.image(), "gpu": modalgpu.gpu()}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
