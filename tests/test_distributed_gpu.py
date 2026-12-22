"""Check the browser exercises and the rank-local PyTorch versions in their editorials."""

import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys

import pytest

from gymhub import courses, kinds, packages
from gymhub.runner.validate import validate
from gymkit.gym import load_gym
from gymkit.runner import load_module, run_functional


STARTER = Path(__file__).resolve().parents[1] / "gymhub/board/static/distributed_gpu.py"


@pytest.fixture(scope="module")
def lab(tmp_path_factory):
    course, = courses.courses(only=["distributed-gpu"])
    assert course in courses.hosted_gyms()
    return packages.unpack(courses._pack(course), tmp_path_factory.mktemp("distributed-gpu"))


SIMULATIONS = {"rank_groups", "collective_mismatch", "weighted_gradient", "sharded_sgd",
               "row_parallel", "vocab_softmax", "expert_exchange", "dist_link", "dist_algorithm",
               "dist_topology", "dist_bucket", "dist_scale", "dist_memory", "dist_pipeline_schedule",
               "dist_recompute", "dist_deadlock"}
DISTRIBUTED = {"dist_gradient", "dist_linear", "dist_softmax", "dist_ring", "dist_ddp",
               "dist_fsdp", "dist_mlp", "dist_moe", "dist_overlap", "dist_cross_entropy",
               "dist_adamw", "dist_accumulate", "dist_mesh", "dist_pipeline", "dist_attention",
               "dist_attention_backward", "dist_ring_attention", "dist_ulysses", "dist_measure",
               "dist_transformer_forward", "dist_transformer_backward", "dist_transformer_train",
               "dist_transformer_text", "dist_transformer_resume", "dist_transformer_profile", "dist_transformer_recover"}

QUIZZES = {
    "rank_groups": "dist_groups_quiz",
    "weighted_gradient": "gradient_quiz",
    "row_parallel": "model_quiz",
    "dist_gradient": "dist_process_quiz",
    "dist_ring": "dist_post_quiz",
    "dist_mlp": "dist_mlp_quiz",
    "dist_moe": "dist_moe_quiz",
    "dist_overlap": "dist_overlap_quiz",
    "dist_adamw": "dist_adam_quiz",
    "dist_accumulate": "dist_accumulate_quiz",
    "dist_recompute": "dist_recompute_quiz",
    "dist_ulysses": "dist_ulysses_quiz",
    "dist_measure": "dist_nccl_quiz",
    "dist_mesh": "dist_mesh_quiz",
    "dist_pipeline_schedule": "dist_pipeline_quiz",
    "dist_link": "dist_link_quiz",
    "dist_algorithm": "dist_algorithm_quiz",
    "dist_topology": "dist_topology_quiz",
    "dist_bucket": "dist_bucket_quiz",
    "dist_scale": "dist_scale_quiz",
    "dist_memory": "dist_memory_quiz",
    "dist_ddp": "dist_ddp_quiz",
    "dist_fsdp": "dist_training_quiz",
    "dist_cross_entropy": "dist_layout_quiz",
    "dist_attention": "dist_attention_quiz",
    "dist_attention_backward": "dist_backward_quiz",
    "dist_ring_attention": "dist_ring_quiz",
    "dist_transformer_forward": "dist_transformer_quiz",
    "dist_transformer_backward": "dist_transformer_grad_quiz",
    "dist_transformer_train": "dist_transformer_step_quiz",
    "dist_transformer_text": "dist_transformer_text_quiz",
    "dist_transformer_resume": "dist_transformer_resume_quiz",
    "dist_transformer_profile": "dist_transformer_profile_quiz",
    "dist_transformer_recover": "dist_transformer_recover_quiz",
}
# This reviews earlier chapters instead of opening a coding exercise.
REVIEWS = {"dist_choose_quiz"}


def test_path_teaches_each_layout_before_its_exercises(lab):
    items = packages.public_catalog(lab)["problems"]
    assert [item["slug"] for item in items[:3]] == ["dist_intro", "dist_collectives", "rank_basics"]
    assert all(item["kind"] == "lesson" for item in items[:3])
    assert [p["slug"] for p in items if p["kind"] == "code"] == [
        "rank_groups", "collective_mismatch", "weighted_gradient", "sharded_sgd",
        "row_parallel", "vocab_softmax", "expert_exchange", "dist_gradient", "dist_linear",
        "dist_softmax", "dist_ring", "dist_ddp", "dist_fsdp", "dist_mlp", "dist_moe",
        "dist_overlap", "dist_cross_entropy", "dist_adamw", "dist_accumulate",
        "dist_mesh", "dist_deadlock", "dist_pipeline_schedule", "dist_pipeline",
        "dist_link", "dist_algorithm",
        "dist_topology", "dist_bucket", "dist_scale", "dist_memory", "dist_recompute", "dist_attention",
        "dist_attention_backward", "dist_ring_attention", "dist_ulysses",
        "dist_transformer_forward", "dist_transformer_backward", "dist_transformer_train",
        "dist_transformer_text", "dist_transformer_resume", "dist_transformer_profile", "dist_transformer_recover",
        "dist_measure",
    ]
    assert {p["slug"] for p in items if p["kind"] not in ("lesson", "code")} == {*QUIZZES.values(), *REVIEWS, "dist_design"}
    for i, item in enumerate(items):
        if item["slug"] in REVIEWS:
            assert items[i - 1]["kind"] == "lesson"
        elif item["slug"] in QUIZZES:
            assert items[i - 2]["kind"] == "lesson"
            assert items[i - 1]["slug"] == QUIZZES[item["slug"]]
        elif item["kind"] == "code":
            assert items[i - 1]["kind"] == "code"


def test_quizzes_grade_answers_and_keep_explanations_for_feedback(lab):
    keys = packages.answer_keys(lab)
    # Resolve shuffled choices by their meaning, independently of the stored answers.
    answers = {
        "dist_groups_quiz": [0, 3, 12],
        "gradient_quiz": [12, 0, 5],
        "model_quiz": ["Sum the partial", "Find a shared", "Send the token"],
        "dist_process_quiz": ["`[0, 0]`", "`[5, 8]`", "`None`"],
        "dist_post_quiz": ["Post the send of chunk 0"],
        "dist_mlp_quiz": [6, 12, 0],
        "dist_moe_quiz": [0, 5, 2],
        "dist_overlap_quiz": ["Both launch A with zeros"],
        "dist_adam_quiz": ["The new raw m is 0.054"],
        "dist_accumulate_quiz": [2, 0, 256],
        "dist_recompute_quiz": [100, 250, 24],
        "dist_ulysses_quiz": [2, 1024, 75],
        "dist_mesh_quiz": [5, 1, 2, 5],
        "dist_pipeline_quiz": [64, 37.5, 18.75],
        "dist_link_quiz": [21, 15, 6],
        "dist_algorithm_quiz": [14, 42, 60],
        "dist_topology_quiz": [40, 60],
        "dist_bucket_quiz": [8, 12, 3],
        "dist_scale_quiz": [100, 3200, 80],
        "dist_memory_quiz": [400, 1100, 1250],
        "dist_ddp_quiz": ["Remove `g.div_", "Keep the first division"],
        "dist_training_quiz": ["All-gather", "Run the local", "Reduce-scatter", "Divide"],
        "dist_layout_quiz": [12, 36, 5],
        "dist_attention_quiz": [3, 6, 4],
        "dist_backward_quiz": ["Sum the partial dQ"],
        "dist_ring_quiz": ["Keep its running maximum", "Send tile 3"],
        "dist_transformer_quiz": [5, 6, 120],
        "dist_transformer_grad_quiz": ["SUM the MLP input contributions"],
        "dist_transformer_step_quiz": [152, 1824, 106],
        "dist_transformer_text_quiz": [22, 2, 4],
        "dist_transformer_resume_quiz": [8, 4, 7],
        "dist_transformer_profile_quiz": [3000, 25, 75],
        "dist_transformer_recover_quiz": [9, 3, 8],
        "dist_choose_quiz": ["Broadcast the weights", "Reduce-scatter", "All-reduce the output with SUM",
                             "All-reduce a MAX", "Exchange counts", "Send them to a single neighbor"],
        "dist_nccl_quiz": ["`wait()` made the GPU stream wait", "Calling `torch.cuda.synchronize()`"],
    }
    assert set(answers) == set(QUIZZES.values()) | REVIEWS
    for slug, expected in answers.items():
        meta, key = lab.meta(slug), keys[slug]
        kind = meta["kind"]
        assert lab.hints(slug) and key["explanation"] and meta["minutes"] <= (3 if slug == "dist_choose_quiz" else 2)
        if kind == "fill":
            ids = kinds.BLANK.findall(meta["text"])
            response = dict(zip(ids, map(str, expected), strict=True))
            mistake = {**response, ids[0]: "999"}
        elif kind == "choice":
            choices = meta["choices"]
            response = [next(c["id"] for c in choices if c["text"].startswith(prefix)) for prefix in expected]
            assert bool(meta.get("multiple")) == (len(response) > 1)
            distractor = next(c["id"] for c in choices if c["id"] not in response)
            mistake = [distractor]
            if len(response) > 1:
                assert not kinds.grade(kind, meta, key, response[:-1])["ok"]
                assert not kinds.grade(kind, meta, key, response + mistake)["ok"]
        else:
            options = meta["options" if kind == "match" else "items"]
            values = [next(x["id"] for x in options if x["text"].startswith(prefix)) for prefix in expected]
            if kind == "match":
                prompts = [p["id"] for p in meta["prompts"]]
                response = dict(zip(prompts, values, strict=True))
                mistake = {**response, prompts[0]: values[1]}
            else:
                response, mistake = values, values[::-1]
        wrong = kinds.grade(kind, meta, key, mistake)
        assert not wrong["ok"] and key["explanation"] not in wrong["feedback"], slug
        right = kinds.grade(kind, meta, key, response)
        assert right["ok"] and key["explanation"] in right["feedback"], slug


def test_course_grades_simulations_and_real_processes(lab):
    assert not lab.manifest["requires"]["gpu"]
    result = validate(lab.root)
    assert result["ok"] and not result["warnings"], result["checks"]
    assert set(result["enrich"]) == SIMULATIONS | DISTRIBUTED
    for slug, item in result["enrich"].items():
        assert lab.hints(slug) and lab.editorial(slug)
        if slug in SIMULATIONS:
            assert len(json.loads(item["examples"])["cases"]) >= 5
        else:
            assert not item.get("examples")  # Pyodide has no torch.distributed
            assert item["case_template"] == {"world_size": 2}
    assert "/static/" + STARTER.name in lab.statement("torchrun_lab")
    for slug in lab.slugs():
        for gym, target in re.findall(r"#/gym/([\w-]+)/(\w+)", lab.statement(slug)):
            assert target in (lab if gym == lab.id else packages.load(gym)).slugs()


def test_sharded_results_match_dense_calculations(lab):
    np = pytest.importorskip("numpy")
    gym = load_gym(lab.root)
    rng = np.random.default_rng(21)
    for size in (1, 2, 3, 5):
        means = rng.normal(size=(size, 4))
        counts = np.arange(1, size + 1)
        _, mean = gym.load("weighted_gradient").reference(means.tolist(), counts.tolist())
        np.testing.assert_allclose(mean, np.repeat(means, counts, axis=0).mean(axis=0))

        w = rng.normal(size=4)
        sums, chunks, model = gym.load("sharded_sgd").reference(w.tolist(), means.tolist(), 0.2)
        np.testing.assert_allclose(np.ravel(sums)[:4], means.sum(axis=0))
        np.testing.assert_allclose(model, w - 0.2 * means.mean(axis=0))
        np.testing.assert_allclose(np.ravel(chunks)[4:], 0)

        cuts = np.arange(1, size)
        x, weight, bias = rng.normal(size=9), rng.normal(size=(9, 4)), rng.normal(size=4)
        xs, ws = [[a.tolist() for a in np.split(t, cuts)] for t in (x, weight)]
        _, y = gym.load("row_parallel").reference(xs, ws, bias.tolist())
        np.testing.assert_allclose(y, x @ weight + bias)

        scores = x + 1000
        _, _, probs = gym.load("vocab_softmax").reference([a.tolist() for a in np.split(scores, cuts)])
        np.testing.assert_allclose(np.concatenate(probs), np.exp(scores - np.logaddexp.reduce(scores)))


@pytest.mark.parametrize("size", [2, 3])
def test_torchrun_editorials(lab, tmp_path, size):
    dist = pytest.importorskip("torch.distributed")
    if not dist.is_gloo_available():
        pytest.skip("the PyTorch build needs Gloo")
    # Apply the worked answers to a copy of the downloaded starter.
    source = STARTER.read_text()
    # torchrun ignores --master-addr without a port, then hangs on machines that cannot resolve their own name.
    assert "torchrun --master-addr" not in source + "".join(map(lab.statement, lab.slugs()))
    for slug in ("weighted_gradient", "row_parallel", "vocab_softmax"):
        assert "PyTorch lab solution" not in lab.editorial(slug)
        assert "dist.all_reduce(" not in lab.editorial(slug)
    for slug in ("dist_gradient", "dist_linear", "dist_softmax", "dist_measure"):
        solution, = re.findall(r"```python\n(def .*?)\n```", lab.editorial(slug), re.S)
        signature = solution.splitlines()[0]
        start = source.index(signature)
        source = source[:start] + solution + source[source.index("\n\n", start):]
    script = tmp_path / STARTER.name
    script.write_text(source)
    env = os.environ.copy()
    if sys.platform == "darwin":
        env["GLOO_SOCKET_IFNAME"] = "lo0"
    run = subprocess.run(
        [sys.executable, "-m", "torch.distributed.run", "--local-addr=127.0.0.1",
         f"--nproc-per-node={size}", str(script), "all"],
        env=env, capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    for task in ("gradient", "linear", "softmax", "measure"):
        assert f"PASS {task} on {size} ranks (gloo)" in run.stdout
    assert "GB/s" in run.stdout and len(re.findall(r"^ +\d+ +[\d.]+ +\d+% +[\d.]+$", run.stdout, re.M)) == 5


def test_exported_project_restarts_with_the_same_training_state(lab, tmp_path):
    torch = pytest.importorskip("torch")
    if not torch.distributed.is_gloo_available():
        pytest.skip("the PyTorch build needs Gloo")
    script = tmp_path / "transformer.py"
    source = lab.references("dist_transformer_resume")["python"].read_text()
    launcher = STARTER.with_name("transformer_run.py").read_text()
    script.write_text(source + "\n\n_MILESTONE = 5\n" + launcher)

    def train(ranks, steps, destination, *options):
        result = subprocess.run(
            [sys.executable, "-m", "torch.distributed.run", "--local-addr=127.0.0.1",
             f"--nproc-per-node={ranks}", str(script),
             "--steps", str(steps), "--save", destination, *options],
            cwd=tmp_path, capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert "Sample: the " in result.stdout
        return [float(x) for x in re.search(r"Training loss: (.*)", result.stdout)[1].split()]

    start = train(2, 16, "first")
    assert start[-1] < start[0]
    rest = train(3, 4, "restored", "--resume", "first")
    whole = train(3, 20, "whole")
    assert start + rest == pytest.approx(whole, abs=0.0002)
    for i in range(3):
        states = [torch.load(tmp_path / name / f"rank-{i}.pt", map_location="cpu", weights_only=True)
                  for name in ("restored", "whole")]
        torch.testing.assert_close(*states, atol=0.00015, rtol=0.0002)


def test_grader_uses_download_launcher(lab):
    bundled = lab.problem_dir("dist_transformer_profile") / "transformer_run.py"
    assert bundled.read_bytes() == STARTER.with_name("transformer_run.py").read_bytes()


def test_direct_import_collective_profile(lab, tmp_path, capsys):
    pytest.importorskip("torch")
    slug = "dist_transformer_profile"
    src = lab.references(slug)["python"].read_text()
    file = tmp_path / "direct.py"
    file.write_text("from torch.distributed import all_reduce\n" + src.replace("dist.all_reduce(", "all_reduce("))
    problem = load_gym(lab.root).load(slug)
    for size in (2, 3):
        problem.call(load_module(file), [size])
    rows = [json.loads(line.split("BENCHMARK ")[1]) for line in capsys.readouterr().out.splitlines()
            if "BENCHMARK " in line]
    assert [r["ranks"] for r in rows] == [1, 2, 3]
    assert all(0 < r["share"] <= 100 and len(r["rates"]) == 3 and min(r["rates"]) > 0 for r in rows)
    assert [r["memory"] for r in rows] == [15552, 7776, 5184]


def test_recovery_export_replays_minibatches(lab, tmp_path):
    torch = pytest.importorskip("torch")
    if not torch.distributed.is_gloo_available():
        pytest.skip("requires Gloo")
    script = tmp_path / "transformer.py"
    script.write_text(lab.references("dist_transformer_recover")["python"].read_text()
                      + "\n_MILESTONE = 7\n" + STARTER.with_name("transformer_run.py").read_text())

    def launch(size, steps, *options, expected_error=None):
        run = subprocess.run(
            [sys.executable, "-m", "torch.distributed.run", "--local-addr=127.0.0.1",
             f"--nproc-per-node={size}", str(script), "--steps", str(steps),
             "--window", "12", "--batch", "2", "--accumulate", "2", "--warmup", "3", *options],
            cwd=tmp_path, capture_output=True, text=True, timeout=90)
        if expected_error:
            assert run.returncode and expected_error in run.stderr
        elif "--fail-at" in options:
            assert run.returncode and "Simulated worker loss" in run.stderr
        else:
            assert run.returncode == 0, run.stderr
        return run.stdout

    launch(2, 6, "--checkpoints", "runs", "--every", "2", "--fail-at", "6")
    assert not (tmp_path/"runs/step-6/manifest.json").exists()
    launch(1, 3, "--checkpoints", "short", "--every", "2", "--fail-at", "4",
           expected_error="within this run")
    manifest = tmp_path / "runs/step-4/manifest.json"
    original = json.loads(manifest.read_text())
    for field, bad in [("cursor", 0), ("best_loss", None), ("seed", 90), ("stale", -2),
                       ("config", {}), ("training_sha256", "damaged")]:
        damaged = json.loads(json.dumps(original))
        if bad is None:
            del damaged["meta"][field]
        else:
            damaged["meta"][field] = bad
        manifest.write_text(json.dumps(damaged))
        out = launch(1, 1, "--recover", "runs")
        assert "Skipping step-4" in out and "Restored step 2 on 1 ranks, next window 8" in out
    manifest.write_text(json.dumps(original))
    assert "Restored step 4" in launch(1, 1, "--recover", "runs")
    (tmp_path/"runs/step-4/rank-0.pt").write_bytes(b"broken")
    output = launch(3, 4, "--recover", "runs", "--save", "replay")
    assert "Restored step 2 on 3 ranks, next window 8" in output
    assert "tokens/s" in launch(3, 6, "--save", "whole", "--profile")
    for i in range(3):
        states = [torch.load(tmp_path/name/f"rank-{i}.pt", weights_only=True, map_location="cpu")
                  for name in ("replay", "whole")]
        torch.testing.assert_close(*states, atol=0.00015, rtol=0.0002)


def test_pool_grading_without_reference_files(lab, tmp_path, monkeypatch):
    from gymhub.runner import slices

    monkeypatch.setattr(slices, "SLICES", tmp_path / "slices")
    gym = load_gym(slices.gym_slice(lab.root))
    for slug in sorted(SIMULATIONS | {"dist_softmax", "dist_attention_backward", "dist_ring_attention",
                                      "dist_transformer_backward", "dist_transformer_train",
                                      "dist_transformer_text", "dist_transformer_resume", "dist_transformer_profile", "dist_transformer_recover"}):
        assert not (gym.root / "problems" / slug / "solution").exists()
        assert run_functional(gym, gym.load(slug), "python", record=False, path=lab.references(slug)["python"])


def test_mismatch_cases_require_all_ranks_and_earliest_step(lab):
    from itertools import zip_longest

    problem = load_gym(lab.root).load("collective_mismatch")
    missed_middle = returned_last = False
    for case in problem.functional_cases():
        traces = case["traces"]
        steps = list(zip_longest(*traces))
        errors = [i for i, calls in enumerate(steps) if any(c != calls[0] for c in calls)]
        assert problem.reference(traces) == (errors[0] if errors else -1)
        missed_middle |= bool(errors) and all(calls[0] == calls[-1] for calls in steps)
        returned_last |= len(errors) > 1
    assert missed_middle and returned_last


def test_distributed_softmax_rejects_gathering_the_vocabulary(lab, tmp_path):
    # This produces the correct probabilities by replicating every logit.
    file = tmp_path / "solution.py"
    file.write_text("""
import torch
import torch.distributed as dist

def solve(logits):
    shards = [None] * dist.get_world_size()
    dist.all_gather_object(shards, logits)
    rank = dist.get_rank()
    start = sum(len(x) for x in shards[:rank])
    return torch.cat(shards).softmax(0)[start:start + len(logits)]
""")
    problem = load_gym(lab.root).load("dist_softmax")
    with pytest.raises(AssertionError, match="expected .*MAX.*SUM"):
        problem.call(load_module(file), [2])


def test_gloo_ranks_finish_without_blocking_group_destruction(lab, tmp_path, capsys):
    # Fail immediately at the point where a real Jetson rank hung after a successful check.
    folder = lab.root / "problems" / "dist_gradient"
    grader = tmp_path / "grader.py"
    grader.write_text((folder / "problem.py").read_text() + """
import torch.distributed as dist

def stuck_teardown():
    raise AssertionError("entered blocking Gloo teardown")

dist.destroy_process_group = stuck_teardown
print("checked rank", dist.get_rank())
""")
    launch = runpy.run_path(str(folder / "workers.py"))["launch"]
    launch(str(grader), str(lab.references("dist_gradient")["python"]), 2)
    output = capsys.readouterr().out
    for rank in range(2):
        assert f"checked rank {rank}" in output


def test_rank_failure_survives_slower_teardown(lab, tmp_path):
    # Keep the failing process alive after its peers observe the disconnect.
    file = tmp_path / "solution.py"
    file.write_text("""
import atexit
import time
import torch.distributed as dist

def solve(mean, count):
    if dist.get_rank() == 1:
        atexit.register(time.sleep, 2)
        raise AssertionError("rank one diagnostic")
    dist.barrier()
""")
    problem = load_gym(lab.root).load("dist_gradient")
    with pytest.raises(AssertionError, match="rank one diagnostic"):
        problem.call(load_module(file), [2])


def test_overlap_rejects_wait_before_compute(lab, tmp_path):
    file = tmp_path / "solution.py"
    source = lab.references("dist_overlap")["python"].read_text()
    file.write_text(source.replace("second = compute_next()\n    work.wait()", "work.wait()\n    second = compute_next()"))
    problem = load_gym(lab.root).load("dist_overlap")
    with pytest.raises(AssertionError, match="expected .*async.*compute.*wait"):
        problem.call(load_module(file), [2])


@pytest.mark.parametrize(("slug", "original", "mistake", "message"), [
    ("dist_cross_entropy", "dist.all_reduce(stats)",
     "dist.all_reduce(stats)\n    dist.all_reduce(torch.zeros(1))", "three packed sums"),
    ("dist_adamw", "local *= (limit", "local *= (1000 * limit", "not close"),
    ("dist_attention", "keys > pos[:, None]", "keys > pos[:, None] + 1", "not close"),
    ("dist_attention_backward", "(dy @ v.T - delta)", "(dy @ v.T)", "not close"),
    ("dist_ring_attention", "mass * correction +", "mass +", "not close"),
    ("dist_transformer_forward", "triu(1)", "triu(2)", "Attention residual"),
    ("dist_transformer_forward", "u = x + branch", "u = 2 * x + branch", "Attention residual"),
    ("dist_transformer_backward", "shifted = logits - peak.unsqueeze(-1)", "shifted = logits", "Mean token loss"),
    ("dist_transformer_backward", "u, z, logits = block(x, w)",
     "x = x.masked_fill((targets == -100).unsqueeze(-1), 0.)\n    u, z, logits = block(x, w)", "Mean token loss"),
    ("dist_transformer_train", "shifted = logits - peak.unsqueeze(-1)", "shifted = logits", "loss before update"),
    ("dist_transformer_train", "u, z, logits = block(x, w)",
     "x = x.masked_fill((targets == -100).unsqueeze(-1), 0.)\n    u, z, logits = block(x, w)", "loss before update"),
    ("dist_transformer_text", "sequence = prompt.clone()", "sequence = prompt[:12].clone()", "greedy generation"),
    ("dist_transformer_text", "def fit(ids,", "def train_only(ids,", "top-level fit"),
    ("dist_transformer_text", "return (stats[0].log()", "return (1 + stats[0].log()", "held-out loss"),
    ("dist_transformer_resume", 'a["rank"] != i', "False", "inconsistent rank"),
    ("dist_transformer_resume", 'torch.save(payload, tmp)\n        tmp.replace(path)', "torch.save(payload, path)", "atomic rename"),
    ("dist_transformer_resume", "for _ in range(length):", "for _ in range(0):", "greedy generation"),
    ("dist_transformer_profile", "dtype=torch.float64", "dtype=torch.float32", "float64"),
    ("dist_transformer_profile", "elapsed_ms, collective_ms, peak_bytes], dtype",
     "round(elapsed_ms), round(collective_ms), peak_bytes], dtype", "without rounding"),
    ("dist_transformer_profile", "def checkpoint(folder, state, ids):",
     "def checkpoint(folder, state, ids):\n    return None", "Missing checkpoint shard"),
    ("dist_transformer_recover", 'tmp.replace(folder / "manifest.json")',
     '(folder / "manifest.json").write_bytes(tmp.read_bytes())', "atomic rename"),
    ("dist_transformer_recover", 'folder.name != f"step-{step}" or ', "", "invalid step"),
    ("dist_transformer_recover", ' or names != {f.name for f in folder.glob("rank-*.pt")}', "", "extra shards"),
    ("dist_transformer_recover", 'type(meta["seed"]) is not int', "False", "invalid seed"),
    ("dist_transformer_recover", 'type(meta["cursor"]) is not int or type(meta["seed"]) is not int or meta["cursor"] < 0', "False", "invalid cursor"),
    ("dist_transformer_recover", "if accept is not None and not accept(folder, meta):", "if False:", "Apply accept"),
    ("dist_transformer_profile", "1000 * tokens / duration", "1000 * tokens * len(rows) / duration", "slowest rank"),
    ("dist_transformer_recover", "if best else 0, -step", "if best else 0, step", "later numeric step"),
    ("dist_transformer_recover", "if any(hashlib.sha256", "if False and any(hashlib.sha256", "Skip damaged"),
    ("dist_transformer_text", "torch.cat(shards).argmax()", "torch.cat(shards).argmin()", "greedy generation"),
    ("dist_transformer_text", "ids[1:].unsqueeze(0)", "ids[:-1].unsqueeze(0)", "shifted labels"),
    ("dist_transformer_resume", 'a["step"] != parts[0]["step"]', 'False', "mixed checkpoint steps"),
    ("dist_transformer_resume", 'restored[group][name] = local.clone()', 'restored[group][name] = (local * (group != "m"))', "Restored m"),
    ("dist_transformer_backward", "count = valid.sum()", "count = targets.numel()", "Mean token loss"),
    ("dist_transformer_backward", "du = du + dz", "du = du + 2 * dz", "Gradient"),
    ("dist_transformer_train", "dist.all_reduce(squared)", "dist.all_reduce(squared)\n    squared /= dist.get_world_size()", "norm before clipping"),
    ("dist_transformer_train", "0.9 * m[name]", "0.0 * m[name]", "Step 2 m"),
    ("dist_transformer_train", "updated[name] = (1 - lr * 0.01)", "updated[name] = (1 - lr * 0.1)", "weights"),
])
def test_advanced_graders_reject_plausible_errors(lab, tmp_path, slug, original, mistake, message):
    source = lab.references(slug)["python"].read_text()
    assert source.count(original) == 1
    file = tmp_path / "solution.py"
    file.write_text(source.replace(original, mistake))
    problem = load_gym(lab.root).load(slug)
    with pytest.raises(AssertionError, match=message):
        problem.call(load_module(file), [3])


@pytest.mark.parametrize(("slug", "size", "original", "mistake", "message"), [
    ("dist_mesh", 2, "dist.broadcast(w, src=col, group=cols[col])", "pass", "expected .*broadcast"),
    ("dist_mesh", 4, "dist.all_reduce(pred, group=rows[row])", "dist.all_reduce(pred)", "expected .*members"),
    ("dist_mesh", 4, "dist.all_reduce(grad, group=cols[col])", "dist.all_reduce(grad, group=rows[row])", "expected .*members"),
    ("dist_mesh", 4, "/ (size // width)", "/ size", "not close"),
    ("dist_pipeline", 3, ".mean() / micro", ".mean()", "not close"),
    ("dist_pipeline", 3, "dist.send(inputs.grad, rank - 1)", "dist.send(torch.zeros_like(inputs), rank - 1)", "not close"),
    ("dist_pipeline", 2, "(total if last else None)", "total", "Only the last rank knows the loss"),
    ("dist_accumulate", 2, "if flags:", "if bad:", "skipped should be True on every rank"),
    ("dist_accumulate", 3, "total += grad.float()", "total = (total.half() + grad).float()", "not close"),
    ("dist_accumulate", 2, "(scale * count)", "(scale * len(counts))", "not close|division by zero"),
    ("dist_measure", 2, "        sync()\n        start", "        start", "median with"),
    ("dist_measure", 2, "        sync()\n        times", "        times", "median with"),
    ("dist_measure", 3, "op=dist.ReduceOp.MAX", "op=dist.ReduceOp.SUM", "one MAX"),
    ("dist_measure", 3, "times.append(clock() - start)",
     "times.append(clock() - start)\n        dist.all_reduce(torch.zeros(1))", "after the last measurement"),
    ("dist_ulysses", 2, "view(3, B, p, H // p, D).permute(2, 0, 3, 1, 4)", "view(3, p, H // p, B, D).permute(1, 0, 2, 3, 4)", "not close"),
    ("dist_ulysses", 3, "out.view(H // p, p, B, D).transpose(0, 1)", "out.view(p, H // p, B, D)", "not close"),
])
def test_combined_layouts_reject_plausible_errors(lab, tmp_path, slug, size, original, mistake, message):
    source = lab.references(slug)["python"].read_text()
    assert source.count(original) == 1
    file = tmp_path / "solution.py"
    file.write_text(source.replace(original, mistake))
    with pytest.raises(AssertionError, match=message):
        load_gym(lab.root).load(slug).call(load_module(file), [size])


def test_design_model_answer_can_be_submitted(lab):
    meta, key = lab.meta("dist_design"), packages.answer_keys(lab)["dist_design"]
    criteria = re.findall(r"^\d+\. ", key["rubric"], re.M)
    prompt = []

    def grader(statement, rubric, answer):
        prompt.append((statement, rubric, answer))
        return {"score": met / len(criteria), "criteria": [], "feedback": ""}

    # One missed criterion still passes. Two do not.
    for met, ok in [(7, True), (6, True), (5, False)]:
        result = kinds.grade("essay", meta, key, key["explanation"], statement=lab.statement("dist_design"),
                             essay_grader=grader)
        assert result["ok"] is ok and result["score"] == met / 7
    assert "40 billion" in prompt[0][0] and "480 GB" in prompt[0][1]


def test_planning_solutions_match_exhaustive_search(lab):
    from itertools import product
    import random

    gym = load_gym(lab.root)
    place, cut, keep = (gym.load(f"dist_{name}").reference for name in ("topology", "bucket", "recompute"))
    rng = random.Random(17)
    for _ in range(60):
        slots = rng.choice([[2, 2], [1, 3], [2, 1, 2], [3, 3]])
        n = sum(slots)
        edges = [[rng.randrange(n), rng.randrange(n), rng.randint(0, 6), rng.randint(0, 3)] for _ in range(8)]
        layouts = [hosts for hosts in product(range(len(slots)), repeat=n)
                   if [hosts.count(h) for h in range(len(slots))] == slots]
        costs = [(sum(m * k for a, b, m, k in edges if hosts[a] != hosts[b]), list(hosts)) for hosts in layouts]
        assert place(slots, edges) == list(min(costs))

        n = rng.randint(1, 7)
        ready = sorted(rng.randint(0, 20) for _ in range(n))
        sizes, times = ([rng.randint(1, 6) for _ in range(n)] for _ in range(2))
        startup, budget = rng.randint(0, 5), rng.randint(1, sum(sizes))
        tails, choices = [], []
        for ends in product([False, True], repeat=n - 1):
            finish = start = kept = group = largest = extra = 0
            for i, end in enumerate((*ends, True)):
                if end:
                    finish = max(finish, ready[i]) + startup + sum(sizes[start:i + 1])
                    start, group, kept = i + 1, 0, kept + sizes[i]
                else:
                    group, extra = group + sizes[i], extra + times[i]
                    largest = max(largest, group)
            tails.append(finish - ready[-1])
            if kept + largest <= budget:
                choices.append([extra, kept + largest])
        assert cut(ready, sizes, startup, [1])[2] == min(tails)
        assert keep(sizes, times, budget) == min(choices, default=[-1, -1])


def test_mesh_grader_accepts_device_mesh(lab, tmp_path):
    source = lab.references("dist_mesh")["python"].read_text()
    start, end = source.index("    rows ="), source.index("    w = w.clone()")
    source = source[:start] + """
    from torch.distributed.device_mesh import init_device_mesh
    mesh = init_device_mesh("cpu", (size // width, width), mesh_dim_names=("replica", "shard"))
""" + source[end:].replace("cols[col]", 'mesh.get_group("replica")').replace("rows[row]", 'mesh.get_group("shard")')
    file = tmp_path / "solution.py"
    file.write_text(source)
    load_gym(lab.root).load("dist_mesh").call(load_module(file), [4])


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node for the reader")
def test_every_activity_has_a_refresher_card_and_chapter_opening(lab):
    script = (STARTER.parent / "course-stories.js").read_text() + """
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const library = (await import("./refresher-distributed-gpu.js")).default;
const items = JSON.parse(readFileSync(0, "utf8"));
const story = courseStory({id: "distributed-gpu"}, items);
const cards = library.sections.flatMap(s => Object.values(s.cards).flatMap(c =>
  c.aliases.split(" ").map(slug => ({slug, track: s.title}))));
const order = (a, b) => a.slug < b.slug ? -1 : 1;
assert.deepEqual(cards.sort(order), items.toSorted(order));
for (const {track} of items) assert.ok(story.chapters.get(track), track);
"""
    items = [{"slug": p["slug"], "track": p["track"]} for p in packages.public_catalog(lab)["problems"]]
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=STARTER.parent,
                   input=json.dumps(items), text=True, check=True)


@pytest.mark.parametrize("size", [2, 3])
@pytest.mark.parametrize("slug", ["dist_ring", "dist_ring_attention", "dist_ddp", "cache", "history"])
def test_distributed_contracts(lab, tmp_path, slug, size):
    """Numerically correct submissions can still break the resource or scheduling contract."""
    task = "dist_ring_attention" if slug in {"cache", "history"} else slug
    src = lab.references(task)["python"].read_text()
    if slug == "dist_ddp":
        src = src[:src.index("        with torch.no_grad()")] + """
        w = w - lr * grad / dist.get_world_size()
        history.append(w)
    return history
"""
        message = "detached copy"
    elif slug == "cache":
        src = src[:src.index("    maximum =")] + """
    tiles = [None] * p
    tiles[r] = tile
    for step in range(1, p):
        buf = torch.empty_like(tile)
        recv = dist.irecv(buf, (r-1)%p)
        send = dist.isend(tile, (r+1)%p)
        recv.wait()
        send.wait()
        tiles[(r-step)%p] = tile = buf
    kv = torch.cat(tiles)
    logits = (q @ kv[:, :d].T) / d**0.5
    logits.masked_fill_(torch.arange(b*p) > (r*b+torch.arange(b))[:, None], -torch.inf)
    return logits.softmax(1) @ kv[:, d:], logits.logsumexp(1)
"""
        message = "Streaming check"
    elif slug == "history":
        src = src.replace("    for hop in range(p):", "    history = []\n    for hop in range(p):\n        history.append(tile)")
        message = "Streaming check"
    else:
        send = "chunks[send]" if slug == "dist_ring" else "tile"
        first = src.index("            # NCCL needs one side to receive first.")
        last = src.index("            " + ("if phase == 0:" if slug == "dist_ring" else "tile = buf"), first)
        src = src[:first] + f"""            if r == 0:
                dist.isend({send}, (r + 1) % p).wait()
                dist.irecv(buf, (r - 1) % p).wait()
            else:
                dist.irecv(buf, (r - 1) % p).wait()
                dist.isend({send}, (r + 1) % p).wait()
""" + src[last:]
        message = "Post both"
    file = tmp_path / "solution.py"
    file.write_text(src)
    problem = load_gym(lab.root).load(task)
    with pytest.raises(AssertionError, match=message):
        problem.call(load_module(file), [size])
