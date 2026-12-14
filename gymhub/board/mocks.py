"""Versioned practice forms. The timed set stays fixed when the surrounding bank grows."""
import re
from dataclasses import dataclass

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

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
    gpu: bool


FORMS = {
    "usaaio-round-2": Mock(
        1,
        ("speed_1_1", "speed_1_2",
         "speed_2_1", "speed_2_2", "speed_2_3",
         "speed_3_1", "speed_3_2", "speed_3_3",
         "speed_4_1", "speed_4_2", "speed_4_3",
         "speed_5_1", "speed_5_2", "speed_5_3",
         "speed_6_1", "speed_6_2", "speed_6_3",
         "speed_7_1", "speed_7_2", "speed_7_3"),
        ("group_hits", "center_gram", "broadcast_grad", "masked_mean", "pool_tokens",
         "box_overlap", "vae_draw", "recover_clean"),
        (60, 75), 7.5, 1.5, False,
    ),
    "usaaio-round-1": Mock(
        1,
        ("colab_loss", "eigen_direction", "posterior", "concentration", "partial_derivative",
         "ridge_minimum", "boolean_axes", "grouped_split", "f1_score", "cluster_update", "pca_variance",
         "pooled_folds", "accumulated_grad", "batch_broadcast", "eval_mode", "shared_gradient",
         "dropout_variance", "conv_size", "conv_weights", "receptive_field"),
        ("line_step", "standardize", "center_mask", "nearest_vote", "true_class_probability",
         "batch_autograd", "manual_backprop", "pooled_filter"),
        (60, 75), 7.5, 1.5, False,
    ),
}


# Each form owns an immutable version and task list. Paper A keeps its original version.
VARIANTS = {
    "usaaio-round-1": {
        "b": Mock(
            2,
            (
                "align_math", "extra_2_chain_matrix_shapes", "extra_2_weighted_spread",
                "extra_2_without_replacement", "extra_3_share_a_list", "extra_3_find_a_reversed_stride",
                "extra_3_wrap_around", "tune_cut", "extra_4_calculate_specificity",
                "extra_4_balance_two_classes", "extra_4_reverse_an_f1_score", "extra_5_softmax_symmetry",
                "extra_5_mean_gradient", "extra_5_gather_one_per_row", "norm_switch",
                "extra_6_collapse_two_linear_layers", "extra_6_count_a_small_mlp",
                "extra_7_count_padded_values", "extra_7_set_the_stride", "extra_7_preserve_spatial_size",
            ),
            (
                "project_onto", "stride_windows", "median_fill", "threshold_hits", "torch_outer", "leaky_grad",
                "batch_shift", "edge_map",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
        "c": Mock(
            3,
            (
                "literal_tick", "extra_2_invert_a_test", "extra_2_two_independent_retries",
                "extra_2_project_a_vector", "extra_3_broadcast_a_batch", "extra_3_unravel_an_index",
                "extra_3_reduce_two_axes", "unsupervised_scale", "extra_4_split_by_group",
                "extra_4_update_two_centers", "extra_4_score_a_tree_leaf", "extra_5_expand_a_singleton",
                "extra_5_detach_a_factor", "extra_5_transpose_before_multiplication", "dead_gate",
                "extra_6_train_with_dropout", "extra_6_an_inactive_path", "extra_7_count_a_pointwise_layer",
                "extra_7_track_two_filters", "extra_7_dilate_a_filter",
            ),
            (
                "bayes_weights", "stable_ranks", "hinge_mean", "nearest_centers", "torch_scatter",
                "residual_stack", "momentum_path", "maxpool_grid",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
        "d": Mock(
            4,
            (
                "render_formula", "extra_2_scale_a_determinant", "extra_2_trace_a_quadratic",
                "extra_2_solve_two_constraints", "extra_3_sort_by_two_keys", "extra_3_count_a_join",
                "extra_3_read_an_accumulator", "knn_split", "extra_4_scale_an_outlier",
                "extra_4_choose_a_component_count", "extra_4_avoid_a_learning_leak",
                "extra_5_a_short_last_batch", "extra_5_normalize_over_time", "extra_5_broadcast_a_bias",
                "skip_flow", "extra_6_a_softmax_ratio", "extra_6_propagate_a_residual",
                "extra_7_pool_an_odd_edge", "extra_7_global_average_pooling", "extra_7_reverse_a_kernel",
            ),
            (
                "cov_pair", "merge_streams", "pr_curve", "tree_cut", "torch_cumsum", "weight_grad",
                "stable_logsum", "dilated_corr",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
    },
    "usaaio-round-2": {
        "b": Mock(
            2,
            (
                "reward_loophole", "speed_1_3", "drill_1_6", "drill_2_6", "drill_2_7", "drill_2_8",
                "drill_3_6", "drill_3_7", "drill_3_8", "attend_order", "drill_4_6", "drill_4_7", "drill_5_6",
                "drill_5_7", "drill_5_8", "drill_6_6", "drill_6_7", "critic", "drill_7_6", "drill_7_7",
            ),
            (
                "group_split", "ridge_vector", "norm_rows", "key_weights", "graph_mean", "merge_pair",
                "mask_dice", "latent_kl",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
        "c": Mock(
            3,
            (
                "private_aggregate", "drill_1_7", "drill_1_8", "drill_2_9", "drill_2_10", "drill_2_11",
                "drill_3_9", "drill_3_10", "drill_3_11", "pad_attention", "drill_4_8", "drill_4_9",
                "drill_5_9", "drill_5_10", "drill_5_11", "drill_6_8", "drill_6_9", "vae_path", "drill_7_8",
                "drill_7_9",
            ),
            (
                "calibration_gap", "pca_energy", "global_clip", "local_attention", "patch_grid",
                "token_perplexity", "match_boxes", "noise_schedule",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
        "d": Mock(
            4,
            (
                "group_policy", "drill_1_9", "drill_1_10", "drill_2_12", "drill_2_13", "deep_2", "drill_3_12",
                "drill_3_13", "deep_3", "kv_cache", "drill_4_10", "drill_4_11", "drill_5_12", "drill_5_13",
                "deep_5", "drill_6_10", "drill_6_11", "diff_train", "drill_7_10", "drill_7_11",
            ),
            (
                "equal_error", "kernel_predict", "softmax_vjp", "relative_mask", "concat_heads",
                "adapter_update", "upsample_mask", "guided_noise",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
    },
}


def papers(gym):
    if gym not in FORMS:
        return {}
    return {"a": FORMS[gym], **VARIANTS.get(gym, {})}


def form(store, gym, paper="a"):
    spec = papers(gym).get(paper)
    if not spec:
        raise HTTPException(404, "No mock available.")
    doc = store.get("gyms", gym) or {}
    if bool((doc.get("requires") or {}).get("gpu")) != spec.gpu:
        raise HTTPException(409, "This mock requires a different grading machine.")
    items = {p["slug"]: p for _, p in catalog.problems(store, gym)}
    for slug in spec.questions + spec.coding:
        p = items.get(slug, {})
        valid = (p.get("kind") == "code" and p.get("starters", {}).get("python")
                 if slug in spec.coding else p.get("kind") in ("choice", "answer") and not p.get("multiple"))
        if not valid:
            raise HTTPException(409, "This mock is missing a compatible activity.")
    return spec, items


def prompts(store, gym, paper="a"):
    spec, items = form(store, gym, paper)
    def prompt(slug):
        return _public_question(items[slug])

    return {"paper": paper, "papers": {k: v.version for k, v in papers(gym).items()},
            "version": spec.version, "minutes": spec.minutes, "correct": spec.correct, "blank": spec.blank,
            "gpu": spec.gpu, "questions": [prompt(s) for s in spec.questions],
            "coding": [{**prompt(s), "starter": items[s]["starters"]["python"]} for s in spec.coding]}


def grade(store, gym, attempt, paper="a"):
    spec, items = form(store, gym, paper)
    if spec.version != attempt.version or attempt.answers.keys() - set(spec.questions):
        raise HTTPException(409, "This attempt does not match the current mock.")
    marks, explanations = _check(store, gym, items, attempt.answers)
    blanks = len(spec.questions) - len(marks)
    return {"marks": marks, "explanations": explanations,
            "points": spec.correct * sum(marks.values()) + spec.blank * blanks}


def _public_question(item):
    fields = ("slug", "title", "statement", "track", "kind", "choices", "placeholder")
    shown = {k: item.get(k) for k in fields}
    # Keep optional walkthroughs out of both types of timed practice.
    shown["statement"] = re.sub(r"(?is)<details\b[^>]*>.*?</details>", "", shown["statement"]).strip()
    return shown


def _check(store, gym, items, answers):
    marks, explanations = {}, {}
    for slug, response in answers.items():
        item = items[slug]
        if item["kind"] == "answer" and not re.fullmatch("[0-9]{3}", response):
            marks[slug] = False
            continue
        row = store.get("answer_keys", problem_id(gym, slug)) or {}
        if not row.get("key") or row.get("version") != item.get("version"):
            raise HTTPException(503, "A question is updating. Try grading again shortly.")
        try:
            marks[slug] = kinds.grade(item["kind"], item, row["key"], response, ai=False)["ok"]
            if marks[slug] and row["key"].get("explanation"):
                explanations[slug] = row["key"]["explanation"]
        except kinds.BadResponse as exc:
            raise HTTPException(400, str(exc)) from exc
    return marks, explanations


class Quiz(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    version: int = Field(ge=1)
    slugs: list[str] = Field(min_length=3, max_length=3)
    answers: dict[str, str] | None = Field(default=None, max_length=3)


def quiz(store, gym, doc, body):
    forms = papers(gym)
    if not forms:
        raise HTTPException(404, "No quiz available.")
    reserved = {s for spec in forms.values() for s in spec.questions + spec.coding}
    chosen = set(body.slugs)
    if (len(chosen) != 3 or chosen & reserved or (body.answers or {}).keys() - chosen
            or body.version != doc.get("version", 1)):
        raise HTTPException(409, "Start a new quiz for this course version.")
    items = {p["slug"]: p for _, p in catalog.problems(store, gym) if p["slug"] in chosen}
    if len(items) != 3 or any(p.get("kind") not in ("answer", "choice") or p.get("multiple")
                              or p.get("version", 1) != body.version for p in items.values()):
        raise HTTPException(409, "These quiz questions are unavailable. Start a new quiz.")
    if body.answers is None:
        return {"questions": [_public_question(items[s]) for s in body.slugs]}
    marks, explanations = _check(store, gym, items, body.answers)
    return {"marks": marks, "explanations": explanations}
