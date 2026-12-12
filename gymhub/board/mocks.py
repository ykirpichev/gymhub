"""Versioned practice forms. The timed set stays fixed when the surrounding bank grows."""
import re
from dataclasses import dataclass

from fastapi import HTTPException

from gymhub import catalog, kinds
from gymhub.store import problem_id


@dataclass(frozen=True)
class Mock:
    version: int
    questions: tuple[str, ...]
    coding: tuple[str, ...]
    minutes: tuple[int, int]
    correct: float
    blank: float


FORMS = {
    "usaaio-round-1": Mock(
        1,
        ("colab_loss", "eigen_direction", "posterior", "concentration", "partial_derivative",
         "ridge_minimum", "boolean_axes", "grouped_split", "f1_score", "cluster_update", "pca_variance",
         "pooled_folds", "accumulated_grad", "batch_broadcast", "eval_mode", "shared_gradient",
         "dropout_variance", "conv_size", "conv_weights", "receptive_field"),
        ("line_step", "standardize", "center_mask", "nearest_vote", "true_class_probability",
         "batch_autograd", "manual_backprop", "pooled_filter"),
        (60, 75), 7.5, 1.5,
    ),
}


def form(store, gym):
    spec = FORMS.get(gym)
    if not spec:
        raise HTTPException(404, "No mock available.")
    items = {p["slug"]: p for _, p in catalog.problems(store, gym)}
    for slug in spec.questions + spec.coding:
        p = items.get(slug, {})
        valid = (p.get("kind") == "code" and p.get("starters", {}).get("python")
                 if slug in spec.coding else p.get("kind") in ("choice", "answer") and not p.get("multiple"))
        if not valid:
            raise HTTPException(409, "This mock is missing a compatible activity.")
    return spec, items


def prompts(store, gym):
    spec, items = form(store, gym)
    fields = ("slug", "title", "statement", "track", "kind", "choices", "placeholder")
    return {"version": spec.version, "minutes": spec.minutes, "correct": spec.correct, "blank": spec.blank,
            "questions": [{k: items[s].get(k) for k in fields} for s in spec.questions],
            "coding": [{**{k: items[s].get(k) for k in fields}, "starter": items[s]["starters"]["python"]}
                       for s in spec.coding]}


def grade(store, gym, attempt):
    spec, items = form(store, gym)
    if spec.version != attempt.version or attempt.answers.keys() - set(spec.questions):
        raise HTTPException(409, "This attempt does not match the current mock.")
    marks = {}
    for slug, response in attempt.answers.items():
        item = items[slug]
        if item["kind"] == "answer" and not re.fullmatch("[0-9]{3}", response):
            marks[slug] = False
            continue
        row = store.get("answer_keys", problem_id(gym, slug)) or {}
        if not row.get("key") or row.get("version") != item.get("version"):
            raise HTTPException(503, "A question is updating. Try grading again shortly.")
        try:
            marks[slug] = kinds.grade(item["kind"], item, row["key"], response, ai=False)["ok"]
        except kinds.BadResponse as exc:
            raise HTTPException(400, str(exc)) from exc
    blanks = len(spec.questions) - len(marks)
    return {"marks": marks, "points": spec.correct * sum(marks.values()) + spec.blank * blanks}
