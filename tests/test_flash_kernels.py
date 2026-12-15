"""Check both FlashAttention graders without a GPU or cloud account."""

import json

import pytest

from gymhub import courses, packages


@pytest.fixture(scope="module")
def kernels(tmp_path_factory):
    [course] = courses.courses(only=["flash-kernels"])
    assert course in courses.hosted_gyms()
    return packages.unpack(courses._pack(course), tmp_path_factory.mktemp("flash-kernels"))


def test_two_passes_in_both_languages(kernels):
    assert kernels.runtime == "gpu_gym" and kernels.manifest["requires"]["gpu"]
    assert not packages.validate_upload(kernels)
    catalog = packages.public_catalog(kernels)
    assert [p["slug"] for p in catalog["problems"]] == [
        "forward", "backward", "fa1", "fa2", "fa3", "fa4", "fp16_tiles", "hopper", "blackwell", "shard_merge_triton"]
    for item in catalog["problems"]:
        triton_only = item["slug"] in ("fp16_tiles", "hopper", "blackwell", "shard_merge_triton")
        assert item["langs"] == (["triton"] if triton_only else ["triton", "cuda"])
        if item["slug"] in ("forward", "backward", "fa1", "fa4"):
            assert "flash-attention" in item["statement"]
        assert item["hints"] and item["editorial"]
        references = kernels.references(item["slug"])
        assert set(references) == set(item["langs"])
        for lang, ref in references.items():
            assert "TODO" in item["starters"][lang]
            assert json.dumps(ref.read_text()) not in json.dumps(catalog)


@pytest.mark.parametrize("slug", ["forward", "backward"])
def test_oracle_and_benchmark_against_autograd(kernels, slug, monkeypatch):
    torch = pytest.importorskip("torch")
    from gpu_gym import inputs
    from gpu_gym.catalog import load_problem

    monkeypatch.setattr(inputs, "DEVICE", "cpu")
    problem = load_problem(kernels.problem_dir(slug))
    cases = problem.functional_cases()
    assert len(cases) == 8 and {case["causal"] for case in cases} == {0, 1}
    assert {case["D"] for case in cases} == {16, 32, 64}
    for case in cases:
        case.pop("_name")
        q, k, v = [case[name].double().requires_grad_() for name in "QKV"]
        out = torch.nn.functional.scaled_dot_product_attention(q, k, v, is_causal=bool(case["causal"]))
        if slug == "forward":
            scores = (q @ k.transpose(-1, -2)) / case["D"]**0.5
            if case["causal"]:
                scores = scores.masked_fill(torch.ones_like(scores, dtype=torch.bool).triu(1), -torch.inf)
            expected = {"O": out, "LSE": scores.logsumexp(-1)}
        else:
            gradients = torch.autograd.grad(out, (q, k, v), case["dO"].double())
            expected = dict(zip(("dQ", "dK", "dV"), gradients))
        for solve in (problem.reference, problem.baseline):
            for name in expected:
                case[name].fill_(torch.nan)
            solve(**case)
            for name, tensor in expected.items():
                torch.testing.assert_close(case[name], tensor.float(), atol=problem.atol, rtol=problem.rtol)


def test_cpu_startup_skips_gpu_validation_but_explicit_seed_still_attempts_it(monkeypatch):
    from gymhub.runner import capabilities

    [course] = courses.courses(only=["flash-kernels"])
    monkeypatch.setattr(courses, "courses", lambda *args: [course])
    monkeypatch.setattr(capabilities, "probe", lambda: {"gpus": []})
    monkeypatch.setattr(courses, "seed_one", lambda *args: "attempted")
    assert courses.seed(None, None) == {"flash-kernels": "skipped"}
    assert courses.seed(None, None, only=[course.id]) == {"flash-kernels": "attempted"}
    monkeypatch.setattr(capabilities, "probe", lambda: {"gpus": [{"name": "T4"}]})
    assert courses.seed(None, None) == {"flash-kernels": "attempted"}


def test_optimization_stages_share_a_workload(kernels, monkeypatch):
    torch = pytest.importorskip("torch")
    from gpu_gym import inputs
    from gpu_gym.catalog import load_problem

    monkeypatch.setattr(inputs, "DEVICE", "cpu")
    stages = ("fa1", "fa2", "fa3", "fa4")
    assert len({kernels.tests_hash(stage) for stage in stages}) == 1
    problems = [load_problem(kernels.problem_dir(stage)) for stage in stages]
    sample = problems[0].performance_case(123)
    assert sample["Q"].shape == (8, 1024, 64)
    for problem in problems:
        bench = problem.performance_case(123)
        assert all(torch.equal(sample[x], bench[x]) for x in "QKV")
        cases = problem.functional_cases()
        assert len(cases) == 8
        for case in cases:
            case.pop("_name")
            expected = torch.nn.functional.scaled_dot_product_attention(case["Q"], case["K"], case["V"])
            for fn in (problem.reference, problem.baseline):
                case["O"].fill_(torch.nan)
                fn(**case)
                torch.testing.assert_close(case["O"], expected, atol=problem.atol, rtol=problem.rtol)


def test_hardware_lab(kernels, monkeypatch):
    from gymhub import flashgpu

    assert len({kernels.tests_hash(stage) for stage in flashgpu.LABS}) == 1
    for slug in flashgpu.LABS:
        code = kernels.references(slug)["triton"].read_text()
        compile(code, slug, "exec")
        compile(kernels.starters(slug)["triton"], slug, "exec")
        assert ("TensorDescriptor" in code) == (slug != "fp16_tiles")
        assert ("ws = major == 10" in code) == (slug == "blackwell")
    torch = pytest.importorskip("torch")
    from gpu_gym import inputs
    from gpu_gym.catalog import load_problem

    monkeypatch.setattr(inputs, "DEVICE", "cpu")
    problem = load_problem(kernels.problem_dir("blackwell"))
    assert problem.performance_case(42)["Q"].shape == (8, 4096, 64)
    for case in problem.functional_cases():
        case.pop("_name")
        assert case["N"] % 128 == 0 and case["Q"].dtype == torch.float16
        problem.reference(**case)
        want = case["O"].clone()
        problem.baseline(**case)
        torch.testing.assert_close(case["O"], want, atol=problem.atol, rtol=problem.rtol)


def _partitioned_attention(torch, sizes, seed):
    """Build the workers from actual keys. The dense target never uses shard summaries."""
    rng = torch.Generator().manual_seed(seed)
    rows, width = 9, 19
    q = torch.randn(rows, width, generator=rng, dtype=torch.float64)
    k = torch.randn(sum(sizes), width, generator=rng, dtype=torch.float64)
    v = torch.randn(sum(sizes), width, generator=rng, dtype=torch.float64)
    scores = (q @ k.T) / width**0.5
    visible = torch.rand(scores.shape, generator=rng) > 0.3
    visible[0] = False
    visible[1] = True
    scores[1, -1] += 1000
    scores[2] -= 1000
    scores.masked_fill_(~visible, -torch.inf)
    expected = scores.softmax(-1).nan_to_num() @ v
    parts, logs = [], []
    for logits, values in zip(scores.split(sizes, dim=1), v.split(sizes)):
        # Deliberately leave finite garbage in the output of a fully masked worker.
        z = logits.logsumexp(-1)
        local = logits.softmax(-1) @ values
        local[z.isneginf()] = 73
        parts.append(local)
        logs.append(z)
    return dict(Local=torch.stack(parts, dim=1).float(), LSE=torch.stack(logs, dim=1).float(),
                O=torch.empty_like(expected, dtype=torch.float32), R=rows, S=len(sizes), D=width), expected.float()


def test_shard_merge_against_dense_attention(kernels, monkeypatch):
    torch = pytest.importorskip("torch")
    from gpu_gym import inputs
    from gpu_gym.catalog import load_problem

    monkeypatch.setattr(inputs, "DEVICE", "cpu")
    problem = load_problem(kernels.problem_dir("shard_merge_triton"))
    compile(kernels.starters(problem.slug)["triton"], "starter", "exec")
    compile(kernels.references(problem.slug)["triton"].read_text(), "solution", "exec")
    for sizes in ([17], [1, 16], [2, 0, 5, 9, 1], [1]*17):
        case, target = _partitioned_attention(torch, sizes, 357)
        for fn in (problem.reference, problem.baseline):
            case["O"].fill_(torch.nan)
            fn(**case)
            torch.testing.assert_close(case["O"], target, atol=problem.atol, rtol=problem.rtol)

    cases = problem.functional_cases()
    assert len(cases) == 8
    for c in [*cases, problem.performance_case(99)]:
        name = c.pop("_name")
        assert all(c[key].is_contiguous() for key in ["Local", "LSE", "O"])
        assert problem.traffic_bytes(c) == sum(c[key].nbytes for key in ["Local", "LSE", "O"])
        problem.reference(**c)
        expected = c["O"].clone()
        assert expected.isfinite().all()
        if name == "unequal weights":
            assert not torch.allclose(expected, c["Local"].mean(dim=1))
            torch.testing.assert_close(expected, torch.full_like(expected, -1))
        if name == "empty and masked":
            assert not expected[0].any()
            torch.testing.assert_close(expected[1], c["Local"][1, -1])
        c["O"].fill_(torch.nan)
        problem.baseline(**c)
        torch.testing.assert_close(c["O"], expected, atol=problem.atol, rtol=problem.rtol)


def test_shard_merge_triton(kernels):
    torch = pytest.importorskip("torch")
    if not torch.cuda.is_available():
        pytest.skip("Triton kernel needs CUDA")
    pytest.importorskip("triton")
    from gpu_gym import runner
    from gpu_gym.catalog import load_problem

    p = load_problem(kernels.problem_dir("shard_merge_triton"))
    solve = runner.load_solution(p, "triton", False, kernels.references(p.slug)["triton"])
    starter = runner.load_solution(p, "triton", False, runner.starter_path(p, "triton"))
    for c in [*p.functional_cases(), p.performance_case(42)]:
        name = c.pop("_name")
        p.reference(**c)
        expected = c["O"].clone()
        if name == "unequal weights":
            starter(c)
            assert not torch.allclose(c["O"], expected)
        c["O"].fill_(torch.nan)
        solve(c)
        torch.testing.assert_close(c["O"], expected, atol=p.atol, rtol=p.rtol)
