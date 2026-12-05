import importlib.util
import json
from pathlib import Path

from gpu_gym import paths
from gpu_gym.spec import Problem

LANGS = ("cuda", "pytorch", "triton")
LANG_FILES = {
    "cuda": "solution.cu",
    "pytorch": "solution.py",
    "triton": "triton_solution.py",
}
# Starters used to begin with this line. It is no longer needed: a file is "not started" when it matches its
# starter. Files saved from older starters still carry it, so comparisons ignore it.
STARTER_MARK = b"GPU_GYM_STARTER"
# Already solved examples. Listed, but not counted in progress totals or offered by `next`.
WARMUP = {"playground"}


def same_code(a: bytes, b: bytes) -> bool:
    """Whether two files hold the same code, ignoring an old `GPU_GYM_STARTER` line and surrounding whitespace."""

    def strip(text: bytes) -> bytes:
        return b"".join(line for line in text.splitlines(keepends=True) if STARTER_MARK not in line).strip()

    return strip(a) == strip(b)


def gym_langs() -> tuple[str, ...]:
    """The languages this gym offers, in gym.json order (a gym may offer only some of LANGS)."""
    try:
        listed = [lang.get("id") for lang in json.loads((paths.GYM / "gym.json").read_text()).get("langs") or []]
    except (OSError, ValueError, AttributeError):
        listed = []
    return tuple(lang for lang in listed if lang in LANGS) or LANGS


def iter_problem_dirs() -> list[Path]:
    if not paths.PROBLEMS.is_dir():
        return []
    dirs = []
    for path in paths.PROBLEMS.iterdir():
        if path.name.startswith("_") or not path.is_dir():
            continue
        if (path / "problem.py").is_file():
            dirs.append(path)
    return sorted(dirs, key=lambda path: path.name)


def load_problem(directory: Path) -> Problem:
    module_path = directory / "problem.py"
    spec = importlib.util.spec_from_file_location(f"gpu_gym_problem_{directory.name}", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    problem = module.build()
    if not isinstance(problem, Problem):
        raise TypeError(f"{module_path} build() must return a Problem")
    if problem.slug != directory.name:
        raise ValueError(
            f"{module_path} slug is {problem.slug!r}, but the directory is {directory.name!r}"
        )
    problem.directory = directory
    return problem


def learning_order() -> tuple[str, ...]:
    """Suggested order: the exercises of gym.json's tracks, in order. Others (`gpu-gym new`) come after them."""
    try:
        tracks = json.loads((paths.GYM / "gym.json").read_text()).get("tracks") or []
    except (OSError, ValueError, AttributeError):
        tracks = []
    return tuple(slug for track in tracks for slug in track.get("exercises") or [])


def all_problems() -> list[Problem]:
    problems = [load_problem(directory) for directory in iter_problem_dirs()]
    order = learning_order()
    rank = {slug: index for index, slug in enumerate(order)}

    def sort_key(problem: Problem) -> tuple:
        return (rank.get(problem.slug, len(order)), problem.slug)

    return sorted(problems, key=sort_key)


def get_problem(slug: str) -> Problem:
    directory = paths.PROBLEMS / slug
    if not (directory / "problem.py").is_file():
        known = ", ".join(problem.slug for problem in all_problems()) or "(none)"
        raise SystemExit(f"Unknown exercise {slug!r}. Known exercises: {known}")
    return load_problem(directory)
