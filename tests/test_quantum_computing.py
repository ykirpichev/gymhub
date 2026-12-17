"""Cross-check the built-in course's simulations against independent predictions."""

import math
import re

import pytest

from gymhub import courses, kinds, packages
from gymhub.runner.validate import validate
from gymkit.gym import load_gym


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["quantum-computing"])
    assert source in courses.hosted_gyms()
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("quantum"))


def test_guided_foundations(course):
    intro, first_unit, *_ = course.manifest["tracks"]
    lessons = intro["exercises"]
    assert lessons == [
        "quantum_start", "physical_qubit", "reading_amplitudes", "wave_signs",
        "circuit_trace", "joint_states", "fair_comparison", "energy_lab",
    ]
    assert 45 <= sum(course.meta(slug)["minutes"] for slug in lessons) <= 60
    for slug, following in zip(lessons, lessons[1:] + first_unit["exercises"][:1], strict=True):
        assert course.meta(slug)["kind"] == "lesson"
        text = course.statement(slug)
        assert "<details" in text
        assert f"#/gym/quantum-computing/{following}" in text
    assert "quantum mode=gates step=2" in course.statement("wave_signs")
    assert "quantum mode=sites" in course.statement("energy_lab")
    assert "#/gym/quantum-computing/energy_lab" in course.statement("two_level_model")


def test_opening_experiment_and_course_links(course):
    first_unit = course.manifest["tracks"][1]
    first = first_unit["exercises"]
    assert first[:5] == ["quantum_intro", "bell_counts", "same_counts", "bell_matrix", "certify_bell"]
    assert "#/gym/quantum-computing/same_counts" in course.answer_key("bell_counts")["explanation"]
    # Guests skip the graded problem. Both paths should reach the same worked examples before the proof.
    for slug, following in (("quantum_intro", "same_counts"), ("same_counts", "bell_matrix"),
                            ("bell_matrix", "certify_bell")):
        assert course.meta(slug)["kind"] == "lesson"
        assert f"#/gym/quantum-computing/{following}" in course.statement(slug)
        assert "<details" in course.statement(slug)
    assert "quantum mode=bell step=3" in course.statement("same_counts")
    assert "quantum mode=bell step=3" in course.statement(first[0])
    slugs = set(course.slugs())
    for slug in slugs:
        links = re.findall(r"#/gym/quantum-computing/([\w-]+)", course.statement(slug))
        assert set(links) <= slugs, slug


def test_core_units_pair_examples_with_practice(course):
    for number, track in enumerate(course.manifest["tracks"][1:6], start=1):
        lecture, practice, *rest = track["exercises"]
        text = course.statement(lecture)
        assert f"Worked example {number:02}" in text and "<details>" in text
        assert f"#/gym/quantum-computing/{practice}" in text
        assert f"#/gym/quantum-computing/{lecture}" in course.statement(practice)
        assert course.hints(practice) and course.answer_key(practice)["explanation"]
        assert any(course.meta(slug)["kind"] == "code" for slug in rest)


def test_advanced_unit_transitions(course):
    units = [track["exercises"] for track in course.manifest["tracks"][1:6]]
    bridges = ["parity_probe", "logical_phase", "phase_to_energy", "price_a_call"]
    for unit, bridge, following in zip(units[:-1], bridges, units[1:], strict=True):
        assert unit[-1] == bridge
        assert course.meta(bridge)["kind"] == "lesson"
        assert f"#/gym/quantum-computing/{following[0]}" in course.statement(bridge)
        assert f"#/gym/quantum-computing/{bridge}" in course.statement(following[0])

    for slug in bridges + [
        "schmidt_spectrum", "channel_identification", "logical_cosets", "controlled_powers",
        "fourier_readout", "energy_spectrum", "overlap_budget", "walk_spectrum", "chemistry_resources",
    ]:
        text = course.statement(slug)
        assert '<section class="qc-example">' in text and "<details><summary>" in text, slug


def test_advanced_examples_match_lab_solutions(course):
    gym = load_gym(course.root)
    reduced = gym.load("reduced_qubit").reference
    assert reduced([[[0.5, 0], [0.5, 0]], [[0.5, 0], [-0.5, 0]]]) == pytest.approx([0.5, 0, 0, 0.5, 1])
    assert reduced([[[0.5, 0], [0.5, 0]], [[0.5, 0], [0, 0.5]]])[1:3] == pytest.approx([0.25, -0.25])

    readout = gym.load("qpe_distribution").reference
    assert readout(3, 20/64)[2:4] == pytest.approx([0.41053, 0.41053], abs=0.000005)
    for bits, bins in [(3, [7, 5]), (4, [14, 10])]:
        for energy, peak in zip([1, 3], bins, strict=True):
            phase = (-energy/8) % 1
            assert readout(bits, phase)[peak] == pytest.approx(1)

    price = gym.load("price_experiment").reference
    assert price([[0, 50]], 6, 200, 95) == [0, 5, 63000]
    assert price([[0, 50]], 5, 500, 95) == [0, 5, 77500]
    apply_filter = gym.load("spectral_filter").reference
    assert apply_filter([[0.5, 0], [0, 0]], [2, 3], [0, 0, 1]) == pytest.approx([-1, -3])


def test_lab_notebook_uses_only_x_measurements(course):
    slug = "bell_counts"
    key = course.answer_key(slug)
    mismatch = (29 + 31) / (121 + 29 + 31 + 119)
    values = [mismatch, 1 - 2*mismatch, 500*mismatch]
    response = dict(zip(key["blanks"], map(str, values), strict=True))
    assert kinds.grade("fill", course.meta(slug), key, response)["ok"]
    response[next(iter(response))] = str(mismatch / 2)
    assert not kinds.grade("fill", course.meta(slug), key, response)["ok"]


def test_quantum_course_grades_on_cpu(course):
    assert not course.manifest["requires"]["gpu"]
    result = validate(course.root)
    assert result["ok"] and not result["warnings"], result["checks"]
    for slug in course.slugs():
        kind = course.meta(slug)["kind"]
        if kind == "code":
            assert course.hints(slug) and course.editorial(slug)
        elif kind != "lesson":
            assert course.answer_key(slug)["explanation"]


def test_bell_diagnosis_from_measurement_counts(course):
    gym = load_gym(course.root)
    histogram = gym.load("histogram").reference
    rotate = gym.load("both_h").reference
    diagnose = gym.load("classify_bell").reference

    def counts(state):
        return [round(n) for n in histogram([[a, 0] for a in state], 100)]

    s = math.sqrt(0.5)
    for fault, state in {"I": [s, 0, 0, s], "X": [0, s, s, 0],
                         "Z": [s, 0, 0, -s], "XZ": [0, s, -s, 0]}.items():
        assert rotate(rotate(state)) == pytest.approx(state)
        assert diagnose(counts(state), counts(rotate(state))) == fault


def test_amplification_matches_rotation_formula(course):
    amplify = load_gym(course.root).load("amplify").reference
    for n, marked in [(4, [1]), (8, [1, 4, 5]), (64, [0, 63]), (1024, [25])]:
        theta = math.asin(math.sqrt(len(marked) / n))
        for rounds in (0, 1, 2, 5, 12, 50):
            expected = math.sin((2 * rounds + 1) * theta) ** 2
            assert amplify(n, marked, rounds) == pytest.approx(expected)


def test_break_even_matches_the_search_simulator(course):
    gym = load_gym(course.root)
    amplify = gym.load("amplify").reference
    choose = gym.load("choose_rounds").reference
    weights = [16, 100, 121]
    assert [128 * amplify(8, [2], k) for k in range(3)] == pytest.approx(weights)
    fixed = int(course.answer_key("search_crossover")["answers"][0])
    assert (fixed + 21) * weights[2] == (fixed + 42) * weights[1]
    assert [choose(weights, cost, 21) for cost in (fixed - 1, fixed, fixed + 1)] == [1, 1, 2]


def test_research_seminars_are_in_the_main_path(course):
    guide = course.statement("quantum_start")
    units = course.manifest["tracks"][1:6]
    seminars = ["atom_correlations", "logical_hardware", "noisy_phase", "hybrid_subspace", "moving_benchmark"]
    for unit, slug in zip(units, seminars, strict=True):
        assert slug in unit["exercises"]
        assert course.meta(slug)["kind"] == "lesson"
        assert f"#/gym/quantum-computing/{slug}" in guide
        text = course.statement(slug)
        assert re.search(r"\]\(https://[^)]+\)", text), slug
        assert 'class="qc-example"' in text and 'class="qc-prep"' in text, slug
    assert units[-1]["exercises"][-3:] == ["moving_benchmark", "research_decision", "referee_report"]


def test_research_decision_requires_both_controls(course):
    slug = "research_decision"
    meta, key = course.meta(slug), course.answer_key(slug)
    assert meta["multiple"]
    assert kinds.grade("choice", meta, key, ["a", "c"])["ok"]
    for picks in [["a"], ["c"], ["a", "b", "c"], ["b", "e"]]:
        assert not kinds.grade("choice", meta, key, picks)["ok"]


def test_research_challenge_grading(course):
    key = course.answer_key("thousand_cycles")
    assert float(key["answers"][0]) == pytest.approx(1 - (1 - 0.000772) ** 1000, abs=key["tolerance"])
    assert course.meta("review_headline")["multiple"]
    assert len(course.answer_key("review_headline")["correct"]) == 2


def test_phase_readout_matches_geometric_sum(course):
    readout = load_gym(course.root).load("qpe_distribution").reference
    for bits in range(1, 7):
        m = 2**bits
        for phase in (0, 1/3, 5/16, 63/64, 1):
            probabilities = readout(bits, phase)
            assert len(probabilities) == m
            assert sum(probabilities) == pytest.approx(1)
            for y, prob in enumerate(probabilities):
                delta = phase - y/m
                expected = 1 if delta.is_integer() else (
                    math.sin(math.pi*m*delta) / (m*math.sin(math.pi*delta)))**2
                assert prob == pytest.approx(expected)


def test_experiment_budget_meets_confidence_with_minimum_runs(course):
    price = load_gym(course.root).load("price_experiment").reference
    for weight in (1, 10, 20, 25, 50, 75, 99, 100):
        for confidence in (1, 19, 75, 95, 99):
            index, runs, cost = price([[0, 0], [3, weight]], 4, 2, confidence)
            assert index == 1 and cost == runs * 33
            miss = (100 - weight) / 100
            assert miss**runs <= (100 - confidence)/100 + 1e-12
            assert miss**(runs - 1) > (100 - confidence)/100


def test_finite_sample_bound(course):
    key = course.answer_key("finite_certificate")
    bound = 1 - (36 + 56) / 800 - 2 * math.sqrt(-math.log(0.05 / 2) / 1600)
    assert float(key["answers"][0]) == pytest.approx(bound, abs=key["tolerance"])
    assert bound > 0.5


def test_reduced_state_matches_explicit_partial_trace(course):
    np = pytest.importorskip("numpy")
    reduce_qubit = load_gym(course.root).load("reduced_qubit").reference
    rng = np.random.default_rng(42)
    for d in (1, 2, 7, 32):
        psi = rng.normal(size=(2, d)) + 1j * rng.normal(size=(2, d))
        psi /= np.linalg.norm(psi)
        joint = np.outer(psi, psi.conj()).reshape(2, d, 2, d)
        rho = np.trace(joint, axis1=1, axis2=3)
        entropy = -sum(p * math.log2(p) for p in np.linalg.eigvalsh(rho) if p > 0)
        rows = np.stack((psi.real, psi.imag), axis=-1).tolist()
        assert reduce_qubit(rows) == pytest.approx([
            rho[0, 0].real, rho[0, 1].real, rho[0, 1].imag, np.trace(rho @ rho).real, entropy
        ])


def test_decoder_matches_explicit_stabilizer_cosets(course):
    # Build each correctable set by multiplying a recovery by every stabilizer.
    # This bypasses the solution's logical commutation labels.
    from itertools import product

    gym = load_gym(course.root)
    decode = gym.load("optimal_recovery").reference
    checks = ["XZZXI", "IXZZX", "XIXZZ", "ZXIXZ"]
    assert gym.load("audit_code").reference(checks) == [1, 3]

    def multiply(a, b):
        table = dict(zip("IXYZ", ("IXYZ", "XIZY", "YZIX", "ZYXI")))
        return "".join(table[x]["IXYZ".index(y)] for x, y in zip(a, b))

    group = {"IIIII"}
    for check in checks:
        group |= {multiply(word, check) for word in group}
    assert len(group) == 16
    remaining = {"".join(e) for e in product("IXYZ", repeat=5)}
    classes = {}
    while remaining:
        word = min(remaining)
        coset = {multiply(word, g) for g in group}
        remaining -= coset
        syndrome = tuple(sum(a != b and "I" not in (a, b) for a, b in zip(word, g)) % 2
                         for g in checks)
        classes.setdefault(syndrome, []).append(coset)
    assert len(classes) == 16 and all(len(c) == 4 for c in classes.values())
    for rates, burst in [([0.97, 0.01, 0.01, 0.01], 0), ([0.61, 0.14, 0.2, 0.05], 0.33),
                         ([0.9, 0.1, 0, 0], 0.8)]:
        prior = dict(zip("IXYZ", rates))

        def mass(coset):
            iid = sum(math.prod(prior[x] for x in word) for word in coset)
            return (1-burst) * iid + burst * ("XXXXX" in coset)

        restored = sum(max(map(mass, choices)) for choices in classes.values())
        assert decode(rates, burst) == pytest.approx(1-restored)


def test_spectral_filter_against_diagonalization(course):
    np = pytest.importorskip("numpy")
    apply_filter = load_gym(course.root).load("spectral_filter").reference
    rng = np.random.default_rng(17)
    matrix = rng.normal(size=(8, 8))
    matrix = matrix + matrix.T
    matrix /= 1.01 * np.linalg.norm(matrix, 2)
    values, basis = np.linalg.eigh(matrix)
    vector = rng.normal(size=8)
    for degree in (0, 1, 8, 100):
        weights = rng.normal(size=degree+1)
        gains = weights @ np.cos(np.outer(np.arange(degree+1), np.arccos(values)))
        expected = basis @ (gains * (basis.T @ vector))
        assert apply_filter(matrix.tolist(), vector.tolist(), weights.tolist()) == pytest.approx(expected)
