"""ML fundamentals (gymhub-gyms): lessons that run, labs right after them, graders that catch wrong methods."""

import copy
import json
import re
import subprocess
import sys
import types

import pytest

from gymhub import packages
from gymkit.compare import default_compare
from gymkit.gym import load_gym

COURSE = packages.load("ml-fundamentals")
SLUGS = COURSE.slugs()
KINDS = {slug: COURSE.meta(slug).get("kind", "code") for slug in SLUGS}
LESSONS = [slug for slug in SLUGS if KINDS[slug] == "lesson"]


def _statement(slug):
    return (COURSE.root / "problems" / slug / "PROBLEM.md").read_text(encoding="utf-8")


def test_chapters_open_with_a_lesson_and_labs_follow_one():
    tracks = [track["exercises"] for track in COURSE.manifest["tracks"]]
    assert all(KINDS[track[0]] == "lesson" for track in tracks)
    assert sum(kind == "code" for kind in KINDS.values()) >= 30
    for track in tracks:
        for i, slug in enumerate(track):
            if KINDS[slug] == "code":
                # At most two short questions may sit between a lesson and its lab.
                assert "lesson" in [KINDS[s] for s in track[max(0, i - 4):i]], slug
                assert COURSE.hints(slug) and COURSE.editorial(slug), slug


@pytest.mark.parametrize("slug", [s for s in LESSONS if "```python" in _statement(s)])
def test_lesson_program_prints_what_the_text_says(slug):
    text = _statement(slug)
    [program] = re.findall(r"```python\n(.*?)```", text, re.S)
    shown = re.search(r"prints:\n\n```text\n(.*?)```|prints `([^`\n]+)`", text, re.S)
    assert shown, "say what the program prints"
    result = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, timeout=60, check=True)
    lines = lambda s: [line.rstrip() for line in s.strip("\n").splitlines()]
    assert lines(result.stdout) == lines(shown[1] or shown[2])


# A common wrong method for each lab, as an edit of the reference solution.
WRONG = {
    "kfold_one_se": ("fold_of[d] for d in device", "i % k for i, d in enumerate(device)"),  # splits rows, not devices
    "ridge_leave_one_out": ("+ 1 / n", "+ 0"),  # forgets the intercept's leverage
    "huber_fit": ("range(5000)", "range(20)"),  # stops before it converges
    "logistic_newton": ("while t > 1e-12 and loss(theta - t * step) > current:", "while False:"),  # full steps only
    "lasso_path": ("rho = X[:, j] @ r / n + a[j] * w[j]", "rho = X[:, j] @ r / n"),  # drops the column's own part
    "alert_threshold": ("not tied and", ""),  # separates equal scores
    "asof_features": ("t - delay", "t"),  # uses payments that had not arrived
    "out_of_fold_encoding": ("(all_sum - fold[f][0]) / (all_count - fold[f][1])", "all_sum / all_count"),  # leaky prior
    "oob_error": ("free[drawn] = False", "pass"),  # lets a tree score its own rows
    "split_with_missing": ("(False, True)", "(False,)"),  # tries one default direction
    "gmm_em": ("top = log_joint.max(axis=1, keepdims=True)", "top = 0"),  # underflows
    "viterbi_decode": ("options.argmax(axis=0)", "np.full(len(score), score.argmax())"),  # best state per step
    "dbscan_labels": ("len(n) >= min_points", "len(n) > min_points"),  # a point counts itself
    "isotonic_fit": ("while stack", "if stack"),  # merges only once
    "ratio_metric_se": ("users[arm][user][0]", "users[arm][(user, clicks, views)][0]"),  # rows instead of users
    "cuped_estimate": ("fill if v is None", "0.0 if v is None"),  # new users get zero spend
    "repair_training_loop": ("/ len(yb) + decay", "/ batch + decay"),  # the last batch is smaller
    "gradient_noise_scale": ("- trace / (len(G) * per_worker)", ""),  # counts noise as signal
    "lsuv_init": ("z = z * factor", "pass"),  # the next layer sees the old scale
    "batchnorm_modes": ("* n / (n - 1)", ""),  # biased running variance
    "interpolation_curve": ("/ np.sqrt(k)", "/ 1.0"),
    "decision_report": ("cost_fp / (cost_fp + cost_fn)", "0.5"),
}


@pytest.mark.parametrize("slug", WRONG)
def test_grader_rejects_the_wrong_method(slug):
    folder = COURSE.root / "problems" / slug
    source = (folder / "solution" / "solution.py").read_text(encoding="utf-8")
    right, wrong = WRONG[slug]
    assert right in source
    solution = types.ModuleType("solution")
    exec(compile(source.replace(right, wrong), slug, "exec"), solution.__dict__)
    problem = load_gym(COURSE.root).load(slug)
    for case in problem.functional_cases():
        expected = problem.reference(*[copy.deepcopy(case[k]) for k in problem.params])
        args = [copy.deepcopy(case[k]) for k in problem.params]
        try:
            got = problem.call(solution, args) if problem.call else solution.solve(*args)
            if problem.compare:
                problem.compare(got, expected, case)
            else:
                default_compare(got, expected, problem.atol, problem.rtol)
        except Exception:
            return
    pytest.fail(f"{slug}: every case accepts {json.dumps(wrong)}")
