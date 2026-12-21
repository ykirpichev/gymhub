"""The FlashAttention lab works on CPU and hands off to the existing GPU graders."""

import json
import re
from pathlib import Path

import pytest

from gymhub import courses, packages
from gymkit.gym import load_gym

STARTER = Path(__file__).resolve().parents[1] / "gymhub/board/static/flash_attention.py"


@pytest.fixture(scope="module")
def lab(tmp_path_factory):
    [course] = courses.courses(only=["flash-attention"])
    assert course in courses.hosted_gyms()
    return packages.unpack(courses._pack(course), tmp_path_factory.mktemp("flash-attention"))


def test_course_grades_and_offers_browser_examples(lab):
    pytest.importorskip("numpy")
    from gymhub.runner.validate import validate

    assert not lab.manifest["requires"]["gpu"]
    result = validate(lab.root)
    assert result["ok"] and not result["warnings"], result["checks"]
    assert set(result["enrich"]) == {"normalized_row", "shard_merge", "query_tile", "overlap_tiles", "conditional_rescale",
                                      "kv_shard_cost", "prefill_chunking"}
    for slug, item in result["enrich"].items():
        assert lab.hints(slug) and lab.editorial(slug)
        assert len(json.loads(item["examples"])["cases"]) >= 4


def test_shard_merge_matches_dense_attention_on_any_partition(lab):
    """The merge exercise's reference agrees with dense attention for uneven, empty and late-peak shards,
    and merging merged results (a tree of devices) gives the same answer. Averaging does not."""
    np = pytest.importorskip("numpy")
    merge = load_gym(lab.root).load("shard_merge").reference
    rng = np.random.default_rng(7)
    for trial in range(40):
        n = int(rng.integers(1, 30))
        scores = rng.normal(scale=4, size=n) + (1000 if trial % 5 == 0 else 0)
        values = rng.normal(size=(n, 3))
        lse = np.logaddexp.reduce(scores)
        dense = np.exp(scores - lse) @ values
        cuts = sorted(rng.integers(0, n + 1, size=int(rng.integers(0, 5))).tolist())
        shards = []
        for lo, hi in zip([0] + cuts, cuts + [n]):
            if lo == hi:
                shards.append([None, 0, None])
                continue
            m = float(scores[lo:hi].max())
            w = np.exp(scores[lo:hi] - m)
            shards.append([m, float(w.sum()), (w @ values[lo:hi] / w.sum()).tolist()])
        m, l, out = merge(shards)
        np.testing.assert_allclose(out, dense, rtol=1e-9, atol=1e-12)
        np.testing.assert_allclose(m + np.log(l), lse)
        half = len(shards) // 2
        if half:
            tree = merge([merge(shards[:half]), merge(shards[half:])])
            np.testing.assert_allclose(tree[2], dense, rtol=1e-9, atol=1e-12)
    # The hidden counterexample: equal-weight averaging is wrong when masses differ.
    assert merge([[0, 2, [4]], [0, 1, [10]]])[2] == [6]


def test_serving_lab_reproduces_the_regression_and_the_fix(lab):
    """#357: one long prompt freezes a streaming chat without chunked prefill; chunking bounds the gap
    at the cost of the long prompt's first token. Sharded KV traffic does not grow with the context."""
    gym = load_gym(lab.root)
    schedule = gym.load("prefill_chunking").reference
    traffic = [[0, 4, 6], [10, 400, 2]]
    (_, doc_ttft), (chat_gap, _) = schedule(traffic, 0)
    assert chat_gap > 400
    for chunk in (16, 64, 128):
        (_, chunked_ttft), (gap, _) = schedule(traffic, chunk)
        assert gap <= chunk + 4 + 2 and chunked_ttft > doc_ttft
    size = gym.load("kv_shard_cost").reference
    short, long = size(128000, 4, 32, 32, 8, 128, 2), size(256000, 4, 32, 32, 8, 128, 2)
    assert long[0] == 2 * short[0] and long[1] == short[1]


def test_tiled_references_match_dense_attention(lab):
    np = pytest.importorskip("numpy")
    gym = load_gym(lab.root)
    row = gym.load("normalized_row").reference
    query_tile = gym.load("query_tile").reference
    conditional = gym.load("conditional_rescale").reference
    rng = np.random.default_rng(123)
    q, k = rng.normal(size=(2, 13, 5))
    v = rng.normal(size=(13, 3))
    scores = q @ k.T / np.sqrt(q.shape[1])
    scores[np.triu_indices(len(q), 1)] = -np.inf
    lse = np.logaddexp.reduce(scores, axis=1)
    dense = np.exp(scores - lse[:, None]) @ v

    for block in (1, 4, 16):
        for start in range(0, len(q), 5):
            out, logz, visits = query_tile(q.tolist(), k.tolist(), v.tolist(), start, 5, block)
            np.testing.assert_allclose(out, dense[start:start+5])
            np.testing.assert_allclose(logz, lse[start:start+5])
            assert visits == (min(start+5, len(q)) + block - 1) // block

        # A shift of 1000 overflows a naive exp. Prefixes expose stale denominators.
        s = scores[-1] + 1000
        trace = row(s.tolist(), v[:, 0].tolist(), block)
        assert len(trace) == (len(s) + block - 1) // block
        for i, state in enumerate(trace, 1):
            prefix = s[:i*block]
            w = np.exp(prefix - prefix.max())
            np.testing.assert_allclose(state, [prefix.max(), w.sum(), w @ v[:len(w), 0] / w.sum()])

        for tau in (0, 0.5, 5):
            out, logz, changed = conditional(s.tolist(), v.tolist(), block, tau)
            np.testing.assert_allclose(out, dense[-1])
            np.testing.assert_allclose(logz, lse[-1] + 1000)
            peaks = np.maximum.reduceat(s, np.arange(0, len(s), block))
            shift, expected = peaks[0], []
            for i, peak in enumerate(peaks):
                if peak > shift + tau:
                    expected.append(i)
                    shift = peak
            assert changed == expected


def test_pipeline_only_hides_independent_work(lab):
    schedule = load_gym(lab.root).load("overlap_tiles").reference
    for n in range(1, 9):
        qk, softmax, pv = list(range(1, n+1)), list(range(n, 0, -1)), [2]*n
        serial, ticks, starts = schedule(qk, softmax, pv)
        saved = sum(min(a, b) for a, b in zip(softmax, qk[1:]))
        assert ticks == serial - saved == starts[-1] + pv[-1]


def test_kernel_lab_links_to_real_exercises(lab, tmp_path):
    [course] = courses.courses(only=["flash-kernels"])
    kernels = packages.unpack(courses._pack(course), tmp_path)
    builtins = {lab.id: lab, kernels.id: kernels}
    targets = set()
    for slug in lab.slugs():
        targets.update(re.findall(r"#/gym/([\w-]+)/(\w+)", lab.statement(slug)))
    assert {("triton", "causal_attention"), ("gpu", "causal_attention")} <= targets
    assert {("flash-kernels", "forward"), ("flash-kernels", "backward")} <= targets
    assert {("flash-kernels", stage) for stage in ("fa1", "fa2", "fa3", "fa4", "fp16_tiles", "hopper", "blackwell")} <= targets
    for gym, slug in targets:
        package = builtins.get(gym) or packages.load(gym)
        assert slug in package.slugs()
    assert "/static/" + STARTER.name in lab.statement("kernel_lab")
    compile(STARTER.read_text(), str(STARTER), "exec")


def test_triton_starter_first_fails_when_the_maximum_moves_across_tiles():
    torch = pytest.importorskip("torch")
    if not torch.cuda.is_available():
        pytest.skip("Triton kernel needs CUDA")
    pytest.importorskip("triton")
    from gpu_gym.runner import _load_python

    solve = _load_python(STARTER)
    q = torch.ones((1, 33, 16), device="cuda")
    k, v, out = torch.zeros_like(q), torch.zeros_like(q), torch.empty_like(q)
    k[:, -1] = 1
    v[:, -1] = 1
    solve(q, k, v, out, *q.shape)
    expected = torch.nn.functional.scaled_dot_product_attention(q, k, v, is_causal=True)
    torch.testing.assert_close(out[:, :32], expected[:, :32])
    torch.testing.assert_close(out[:, -1], torch.full_like(out[:, -1], 1 / 33))
    assert not torch.allclose(out[:, -1], expected[:, -1])


def test_rescale_demo_matches_the_python_grader(lab):
    solve = load_gym(lab.root).load("conditional_rescale").reference
    for tau, changes in [(0, [1, 2, 3, 4, 5]), (2, [2, 5]), (5, [5])]:
        output, lse, moved = solve([6, 8, 9, 9.5, 10, 12], [[2], [6], [10], [4], [-1], [3]], 1, tau)
        assert moved == changes
        assert round(output[0], 4) == 2.9548
        assert round(lse, 4) == 12.2531
