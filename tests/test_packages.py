"""Gym packages: the three gyms are valid packages; the public catalog never carries grader content."""

import json
import shutil
from pathlib import Path

import pytest

from gymhub import packages
from gymhub.kinds import PUBLIC_FIELDS

PUBLIC_PROBLEM_KEYS = {"slug", "title", "difficulty", "summary", "kind", "track", "order", "warmup", "statement", "hints", "editorial", "langs", "starters", "tests_hash"}


@pytest.mark.parametrize("gym_id", ["gpu", "llm", "algo"])
def test_repo_gyms_are_valid_packages(gym_id):
    package = packages.load(gym_id)
    assert packages.validate(package) == []
    assert len(package.slugs()) >= 7  # llm has 7 since bpe_train (pure Python) moved to algo (#61)


def test_problem_json_matches_each_grader():
    from gpu_gym import paths
    from gpu_gym.catalog import get_problem
    from gymkit.gym import load_gym

    for package in packages.discover():
        for slug in package.slugs():
            meta = package.meta(slug)
            if not (package.root / "problems" / slug / "problem.py").exists():
                continue  # a lesson or question has no grader
            if package.runtime == "gpu_gym":
                with paths.use_gym(package.root):
                    declared = get_problem(slug)
            else:
                declared = load_gym(package.id).load(slug)
            assert (meta["title"], meta["difficulty"], meta["summary"]) == (declared.title, declared.difficulty, declared.summary), slug


def test_public_catalog_has_no_grader_content():
    for package in packages.discover():
        catalog = packages.public_catalog(package)
        text = json.dumps(catalog)
        for problem in catalog["problems"]:
            # optional public fields (a lesson's minutes and concepts, a choice's options) may come along
            assert PUBLIC_PROBLEM_KEYS <= set(problem) <= PUBLIC_PROBLEM_KEYS | PUBLIC_FIELDS
            directory = package.problem_dir(problem["slug"])
            for grader in package.grader_files(problem["slug"]):
                # A C++ or Rust reference is the worked solution the editorial shows on purpose.
                if str(grader.relative_to(directory)) in packages.COMPILED_REFERENCES:
                    continue
                if grader.suffix in {".py", ".cpp", ".rs"}:
                    body = grader.read_text()
                    # a distinctive chunk of every grader file must not appear anywhere in what the board gets
                    chunk = max(body.splitlines(), key=len).strip()
                    if len(chunk) > 30:
                        assert chunk not in text, f"{grader} leaked into the public catalog"
        assert all(f.name != "problem.py" for slug in package.slugs() for f in package.public_files(slug))


def test_editorial_compiled_solutions_are_the_checked_references():
    """An editorial's "The same in C++/Rust" block is the reference validation runs, word for word."""
    import re

    labels = {"cpp/reference.cpp": "C++", "rust/reference.rs": "Rust"}
    for package in packages.discover():
        for slug in package.slugs():
            directory = package.problem_dir(slug)
            editorial = directory / "EDITORIAL.md"
            if not editorial.exists():
                continue
            text = editorial.read_text()
            for rel, label in labels.items():
                shown = re.search(rf"<summary>The same in {re.escape(label)}</summary>\n\n```\w+\n(.*?)```", text, re.S)
                reference = directory / rel
                if shown is None:
                    continue
                assert reference.exists(), f"{package.id}/{slug}: the editorial shows {label} but there is no {rel}"
                assert shown.group(1).strip() == reference.read_text().strip(), f"{package.id}/{slug}: the editorial's {label} differs from {rel}"


def test_validator_reports_broken_packages(tmp_path):
    source = packages.load("algo")
    root = tmp_path / "broken"
    shutil.copytree(source.root, root, ignore=shutil.ignore_patterns("solutions", "progress.json", "__pycache__"))
    manifest = json.loads((root / "gym.json").read_text())
    manifest["tracks"][0]["exercises"].append("does_not_exist")
    manifest["schema"] = 2
    (root / "gym.json").write_text(json.dumps(manifest))
    (root / "problems" / "merge_intervals" / "PROBLEM.md").unlink()
    (root / "problems" / "dijkstra" / "problem.py").unlink()
    (root / "problems" / "edit_distance" / "cpp" / "harness.cpp").unlink()
    meta = root / "problems" / "lru_cache" / "problem.json"
    meta.write_text(json.dumps({**json.loads(meta.read_text()), "difficulty": "brutal"}))
    shutil.rmtree(root / "problems" / "union_find" / "starter")
    errors = "\n".join(packages.validate(packages.load(root)))
    for expected in ("schema must be 1", "'does_not_exist'", "merge_intervals: PROBLEM.md", "dijkstra: no grader",
                     "edit_distance: has a C++ starter but no cpp/harness.cpp", "difficulty must be", "union_find: no starter"):
        assert expected in errors, expected


def test_gymkit_leaves_other_runtimes_alone():
    from gymkit.gym import gym_ids, load_gym

    assert "gpu" not in gym_ids()
    with pytest.raises(SystemExit, match="gpu_gym"):
        load_gym("gpu")


def test_a_gpu_gym_holds_no_pure_python_exercise():
    """#61: an exercise that never touches a tensor does not belong in a gym that requires a GPU."""
    for package in packages.discover():
        if not (package.manifest.get("requires") or {}).get("gpu"):
            continue
        for slug in package.slugs():
            if package.meta(slug).get("kind", "code") != "code":
                continue  # lessons and questions have no grader (the Triton gym opens each track with a lesson)
            grader = (package.problem_dir(slug) / "problem.py").read_text()
            assert "torch" in grader or "cuda" in grader, f"{package.id}/{slug} does not use the GPU"


SHARED_TOPICS = [
    ("llm", "causal_attention"), ("llm", "cross_entropy"), ("llm", "kv_cache_decode"), ("llm", "lora_linear"),
    ("llm", "sampling_filter"), ("algo", "bpe_train"), ("ml-coding", "causal_attention_mask"),
    ("ml-coding", "scaled_dot_product_attention"), ("ml-coding", "softmax_cross_entropy"), ("ml-coding", "kv_cache"),
    ("ml-coding", "lora_linear"), ("ml-coding", "top_k_top_p_sampling"), ("ml-coding", "byte_pair_encoding"),
    ("gpu", "cross_entropy"), ("gpu", "causal_attention"), ("gpu", "rms_norm"), ("gpu", "rope"),
]


@pytest.mark.parametrize("gym, slug", SHARED_TOPICS)
def test_each_shared_topic_says_how_its_version_differs(gym, slug):
    statement = (Path(__file__).resolve().parents[1] / "gyms" / gym / "problems" / slug / "PROBLEM.md").read_text()
    others = [f"(#/gym/{g}/{s})" for g, s in SHARED_TOPICS if g != gym]
    assert "## This version and the other one" in statement or any(link in statement for link in others)


def test_every_repo_gym_lists_its_sources_and_the_catalog_carries_them():
    for package in packages.discover():
        assert package.manifest.get("sources"), f"{package.id}: list what the gym is based on in gym.json sources"
        shown = packages.public_catalog(package)["gym"]["sources"]
        assert shown and all(set(item) == {"title", "url", "note"} for item in shown)


@pytest.mark.parametrize("source, message", [
    ({"title": "A", "url": "javascript:alert(1)"}, "url is an http"),
    ({"title": "", "url": "https://example.com"}, "title is 1-120"),
    ({"title": "A", "url": "https://example.com", "colour": "red"}, "unknown keys"),
    ("https://example.com", "each source is"),
])
def test_bad_sources_are_reported(tmp_path, source, message):
    root = tmp_path / "gym"
    shutil.copytree(packages.load("algo").root, root, ignore=shutil.ignore_patterns("solutions", "progress.json", "__pycache__"))
    manifest = json.loads((root / "gym.json").read_text())
    manifest["sources"] = [source]
    (root / "gym.json").write_text(json.dumps(manifest))
    package = packages.load(root)
    assert any(message in error for error in packages.validate(package))
    assert packages.public_catalog(package)["gym"]["sources"] == []


def test_a_warmups_starter_need_not_fail():
    """A warm-up is a solved worked example (gpu's playground): validation does not ask its starter to fail."""
    package = packages.load(Path(__file__).resolve().parents[1] / "gyms" / "gpu")
    checks = packages.required_checks(package)
    assert ("playground", "cuda", "reference passes") in checks or ("playground", "", "grader loads") in checks
    assert not any(slug == "playground" and what == "starter fails" for slug, _lang, what in checks)
    assert ("vector_add", "cuda", "starter fails") in checks


def _every_repo_gym():
    """Machine-published gyms and upload-only courses alike."""
    root = Path(__file__).resolve().parents[1] / "gyms"
    return [packages.load(path.parent) for path in sorted(root.glob("*/gym.json"))]


def test_every_repo_item_has_a_rough_time():
    """Every exercise and lesson says how long it takes (problem.json "minutes"): the board sums them per gym."""
    for package in _every_repo_gym():
        missing = [slug for slug in package.slugs() if not package.meta(slug).get("minutes")]
        assert not missing, f"{package.id}: add \"minutes\" to {missing[:5]}"


def test_repo_gyms_form_one_learning_path():
    """Prerequisites and next name gyms in the repository, and no gym is its own ancestor."""
    gyms = {package.id: package.manifest for package in _every_repo_gym()}
    before = {gym: set(manifest.get("prerequisites", [])) for gym, manifest in gyms.items()}
    for gym, manifest in gyms.items():
        assert set(manifest.get("prerequisites", [])) <= set(gyms), gym
        for later in manifest.get("next", []):
            if later in before:
                before[later].add(gym)
    assert any(before.values())

    def ancestors(gym, seen=()):
        assert gym not in seen, f"learning path loop through {gym}"
        return {gym}.union(*(ancestors(other, (*seen, gym)) for other in before.get(gym, ())))

    for gym in gyms:
        ancestors(gym)


@pytest.mark.parametrize("fields, message", [
    ({"prerequisites": "algo"}, "prerequisites is a list"),
    ({"prerequisites": ["Algo Gym"]}, "is not a gym id"),
    ({"next": ["algo"]}, "cannot list itself"),
    ({"prerequisites": ["cuda"], "next": ["cuda"]}, "both before and after"),
])
def test_bad_learning_path_links_are_reported(tmp_path, fields, message):
    root = tmp_path / "gym"
    shutil.copytree(packages.load("algo").root, root, ignore=shutil.ignore_patterns("solutions", "progress.json", "__pycache__"))
    manifest = {**json.loads((root / "gym.json").read_text()), **fields}
    (root / "gym.json").write_text(json.dumps(manifest))
    assert any(message in error for error in packages.validate(packages.load(root)))


def test_the_catalog_carries_the_learning_path():
    gym = packages.public_catalog(packages.load("ml-coding"))["gym"]
    assert gym["prerequisites"] == ["pytorch-numpy", "ml-fundamentals"] and gym["next"] == []
    assert packages.path_links({"id": "a-gym", "next": ["a-gym", "b-gym", "b-gym", 3, "Bad"]}, "next") == ["b-gym"]
