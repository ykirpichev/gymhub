"""Check the counter at the gate, register and physical design levels."""

from itertools import product
from pathlib import Path
import shutil
import subprocess

import pytest

from gymhub import courses, packages
from gymhub.runner.validate import validate
from gymkit.gym import load_gym

RTL = Path(__file__).resolve().parents[1] / "gymhub/board/static/event_counter.sv"


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["chip-design"])
    assert source in courses.hosted_gyms()
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("chip-design"))


def test_chip_course_grades_on_cpu(course):
    assert not course.manifest["requires"]["gpu"]
    assert len(course.manifest["sources"]) >= 4
    assert "/static/" + RTL.name in course.statement("testbench") and RTL.is_file()
    result = validate(course.root)
    assert result["ok"] and not result["warnings"], result["checks"]
    assert set(result["enrich"]) == {
        "trace_energy", "increment_bits", "counter_model", "worst_slack", "select_design",
        "discharge_time", "diagnose_nand", "robust_clock", "clock_tree",
    }
    for slug in course.slugs():
        if slug in result["enrich"]:
            assert course.hints(slug) and course.editorial(slug)
        elif course.meta(slug)["kind"] != "lesson":
            assert course.answer_key(slug)["explanation"]


def test_incrementer_and_state_model_agree(course):
    gym = load_gym(course.root)
    add = gym.load("increment_bits").reference
    simulate = gym.load("counter_model").reference
    for q, reset, en in product(range(4), range(2), range(2)):
        hi, lo, carry = add(q >> 1, q & 1, en)
        assert 4 * carry + 2 * hi + lo == q + en
        next_q = 3 if carry else 2 * hi + lo
        assert simulate(q, [[reset, en]]) == [0 if reset else next_q]


def test_reroute_changes_the_winning_proposal(course):
    gym = load_gym(course.root)
    margins = gym.load("worst_slack").reference
    choose = gym.load("select_design").reference
    buffered = ["Buffered", 38, 45, 10, 9]
    for early, late, capacitance, winner in [(0, 0, 7, "Buffered"), (7, 12, 9, "Short route")]:
        setup, hold = margins(2000, 50, 30, [[10, 15 + early, 80, 1850 + late]])
        short = ["Short route", 32, setup, hold, capacitance]
        assert choose([buffered, short], 500, 40, 5000) == winner


@pytest.mark.skipif(not shutil.which("verilator") and not shutil.which("verilator-cli"), reason="requires Verilator")
@pytest.mark.parametrize(("source", "message"), [
    (RTL, "PASS - eight lab edges and all 16 state/input combinations"),
    (RTL.with_name("mini_float.sv"), "PASS - 65536 input pairs, stalls, bubbles and reset"),
    (RTL.with_name("elastic_lab.sv"), "PASS - 4096 schedules at each depth 1, 2, 5"),
])
def test_course_rtl(tmp_path, source, message):
    tool = shutil.which("verilator") or shutil.which("verilator-cli")
    top = "elastic_tb" if source.name == "elastic_lab.sv" else "tb"
    subprocess.run([tool, "--binary", "--top-module", top, str(source)], cwd=tmp_path, check=True, timeout=120)
    result = subprocess.run([tmp_path / "obj_dir" / f"V{top}"], capture_output=True, text=True, check=True, timeout=10)
    assert message in result.stdout


@pytest.fixture(scope="module")
def digital(tmp_path_factory):
    [source] = courses.courses(only=["digital-design"])
    assert source in courses.hosted_gyms()
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("digital-design"))


def test_gpu_program_links_and_graders(course, digital):
    assert digital.id in course.manifest["next"]
    assert course.id in digital.manifest["prerequisites"]
    assert "/static/mini_float.sv" in digital.statement("rtl_project")
    assert not digital.manifest["requires"]["gpu"]
    result = validate(digital.root)
    assert result["ok"] and not result["warnings"], result["checks"]
    for slug in digital.slugs():
        if slug in result["enrich"]:
            assert digital.hints(slug) and digital.editorial(slug)
        elif digital.meta(slug)["kind"] != "lesson":
            assert digital.answer_key(slug)["explanation"]


def test_every_product_against_independent_nearest_value_search(digital):
    from bisect import bisect_left

    gym = load_gym(digital.root)
    decode = gym.load("decode_byte").reference
    multiply = gym.load("multiply").reference
    # Generate the normal grid by scale and fraction, without reusing the grader's bit shifts.
    grid = [scale * (1 + f / 8) for scale in (2 ** e for e in range(-6, 8)) for f in range(8)]
    values = [0] * 8 + grid + [0] * 8
    values += [-v for v in values]
    assert [decode(x) for x in range(256)] == values
    for a, b in product(range(256), repeat=2):
        exact = values[a] * values[b]
        expected = 0
        if abs(exact) >= grid[0]:
            i = bisect_left(grid, abs(exact))
            neighbors = range(max(0, i - 1), min(i + 1, len(grid)))
            index = min(neighbors, key=lambda k: (abs(grid[k] - abs(exact)), k % 2))
            expected = 8 + index + (128 if exact < 0 else 0)
        assert multiply(a, b) == expected, (a, b)


def test_pipeline_and_scoreboard_on_stalls_and_bubbles(digital):
    gym = load_gym(digital.root)
    simulate = gym.load("simulate_pipe").reference
    score = gym.load("scoreboard").reference
    for ready in product((0, 1), repeat=5):
        # Hold the offered word until accepted. Drain using two extra edges.
        cycles = []
        word = 0
        for r in ready:
            cycles.append([0, word, r])
            if simulate(cycles)[-1][0] == word:
                word += 1
        trace = simulate(cycles + [[0, -1, 1], [0, -1, 1]])
        assert [out for _, out, _, _ in trace if out != -1] == list(range(word))
        assert score([[0, accepted, delivered] for accepted, delivered, _, _ in trace]) == -1
        assert trace[-1][2:] == [-1, -1]


def test_discharge_time_and_fault_observability(course):
    import math
    gym = load_gym(course.root)
    discharge = gym.load("discharge_time").reference
    # Independent integral of 1 / (u*v - v²/2) on the triode interval.
    u = 0.6
    triode = math.log((2*u-0.1) / 0.1) / u
    saturation = (1-u) / (u*u / 2)
    expected = (saturation + triode) * 12000 / 500
    assert discharge(1, 0.4, 500, 12, 1, 0.1, 10000) == pytest.approx(expected)
    diagnose = gym.load("diagnose_nand").reference
    for initial, a, b, y in product(range(2), repeat=4):
        faults = diagnose(initial, [[a, b, y]])
        assert ("nA" in faults) == ("nB" in faults)
        assert ("ok" in faults) == (y == 1 - (a & b))


def test_clock_optimizers_against_enumeration(course):
    from random import Random
    gym = load_gym(course.root)
    optimize = gym.load("robust_clock").reference
    feasible = gym.load("clock_tree").reference
    rng = Random(13)
    for _ in range(100):
        paths = [[rng.randrange(6, 25), rng.randrange(75, 100), 10, 10] for _ in range(3)]
        jitter = rng.randrange(4)
        choices = []
        for s in range(-8, 9):
            margin = min(min(100 + skew - u - b, a - h - skew)
                         for a, b, u, h in paths for skew in (s-jitter, s+jitter))
            if margin >= 0:
                choices.append((margin, -s))
        best = max(choices, default=None)
        assert optimize(100, jitter, 8, paths) == ([-best[1], best[0]] if best else [])
        bounds = [[i, (i+1) % 3, *sorted(rng.choices(range(-3,4), k=2))] for i in range(3)]
        assert feasible(3, bounds) == any(
            all(lo <= t[j] - t[i] <= hi for i, j, lo, hi in bounds)
            for t in product([0], range(-3,4), range(-3,4)))


def test_prefix_and_fused_datapaths(digital):
    from random import Random
    gym = load_gym(digital.root)
    add = gym.load("prefix_scan").reference
    for w in range(1, 6):
        for a, b, cin in product(range(1<<w), range(1<<w), range(2)):
            low, carry, masks = add(a,b,w,cin)
            assert (carry << w) + low == a + b + cin
            assert len(masks) == (w-1).bit_length() + 1
            for level, mask in enumerate(masks):
                for i in range(w):
                    span = min(i+1,1<<level)
                    shift = i+1-span
                    part = (1<<span)-1
                    expected = (((a>>shift)&part) + ((b>>shift)&part)) >> span
                    assert (mask>>i)&1 == expected
    fma = gym.load("fused_reference").reference
    decode = gym.load("decode_byte").reference
    mul = gym.load("multiply").reference
    values = [decode(i) for i in range(256)]
    def pack(x):
        if abs(x) < 1/64:
            return 0
        return min(range(8,120),key=lambda i:(abs(values[i]-abs(x)), i%2)) + 128*(x<0)
    rng = Random(7)
    for _ in range(500):
        a, b, c = (rng.randrange(256) for _ in range(3))
        assert fma(a,b,c) == [pack(values[a]*values[b] + values[c]), pack(values[mul(a,b)] + values[c])]


def test_elastic_pipeline_conserves_work_and_latency(digital):
    simulate = load_gym(digital.root).load("elastic_model").reference
    for depth in (1, 2, 5):
        for pattern in product(range(4), repeat=5):
            pending, cycles, expected = [], [], []
            offered = -1
            for t, pair in enumerate([*pattern, *([1]*(depth+2))]):
                if offered == -1 and pair & 2:
                    offered = t
                ready = pair & 1
                cycles.append([0, offered, ready])
                delivery = pending.pop(0)[0] if ready and pending and pending[0][1] <= t else -1
                accepted = offered if len(pending) < depth else -1
                if accepted >= 0:
                    pending.append((accepted, t+depth))
                    offered = -1
                expected.append((accepted, delivery, [item[0] for item in pending]))
            for (a, d, slots), (want_a, want_d, queue) in zip(simulate(depth, cycles), expected, strict=True):
                assert (a,d) == (want_a,want_d)
                assert [x for x in reversed(slots) if x != -1] == queue
