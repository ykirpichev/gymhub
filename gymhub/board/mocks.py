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
            8,
            (
                "escaped_exponent", "outer_sum", "mixture_spread", "at_least_one_cat",
                "default_list", "reversed_block", "mask_write",
                "macro_f1", "lasso_corner", "majority_vote", "coin_flip_leak",
                "first_loss", "ratio_gradient", "pick_per_image", "init_scale",
                "sum_of_relus", "tied_weights", "flatten_size",
                "smallest_input", "causal_padding",
            ),
            (
                "remove_direction", "rolling_zscore", "median_fill", "threshold_hits", "bilinear_scores", "swish_backward",
                "batch_shift", "edge_strength",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
        "c": Mock(
            9,
            (
                "stale_cells", "second_flag", "retry_budget", "onto_a_plane",
                "pairwise_memory", "find_the_pixel", "keepdims_gap",
                "unsupervised_scale", "gini_cut", "kmeans_stuck", "logistic_odds",
                "small_view", "straight_through", "view_or_transpose", "dead_gate",
                "double_dropout", "active_interval", "count_products",
                "slide_the_network", "doubling_dilation",
            ),
            (
                "update_beliefs", "average_ranks", "hinge_step", "kmeans_round", "segment_softmax",
                "residual_backward", "momentum_path", "max_unpool",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
        "d": Mock(
            10,
            (
                "rerun_growth", "eigen_product", "tanh_chain", "direction_variance",
                "inflated_total", "halving_loop", "order_or_rank", "scaled_neighbor",
                "singular_share", "nested_fits", "auc_squash",
                "micro_batches", "masked_loss_gap", "one_shared_bias", "skip_rescue",
                "temperature_odds", "simultaneous_step", "pool_order",
                "move_the_cat", "two_filters_one",
            ),
            (
                "correlation_matrix", "latest_reading", "auc_ties", "tree_cut", "masked_prefix_mean", "weight_grad",
                "stable_cross_entropy", "channel_conv",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
    },
    "usaaio-round-2": {
        "b": Mock(
            8,
            (
                "reward_loophole", "hidden_site", "review_band", "data_step_limit", "two_tests",
                "squeeze_matrix", "view_stride", "gate_grad", "centered_gradient", "attend_order",
                "reorder_product", "cache_ratio", "bpe_symbols", "top_p", "prompt_loss",
                "uneven_overlap", "nms_order", "chain_box", "critic", "small_image_noise",
            ),
            (
                "group_folds", "ridge_vector", "norm_rows", "key_weights", "gcn_layer", "bpe_train",
                "mask_dice", "latent_kl",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
        "c": Mock(
            9,
            (
                "private_aggregate", "dig_deeper", "auc_count", "kernel_closure", "mixture_share",
                "adaboost_weight", "clip_then_coast", "ema_lag", "silent_detach",
                "pad_attention", "dilated_window", "star_echo", "averaged_models", "stutter_bleu",
                "preference_chain", "focal_ratio", "average_precision_small", "resize_labels",
                "vae_path", "combine_beliefs",
            ),
            (
                "calibration_gap", "pca_energy", "global_clip", "linear_attention", "patch_grid",
                "token_perplexity", "average_precision", "ddpm_posterior",
            ),
            (60, 75), 7.5, 1.5, False,
        ),
        "d": Mock(
            10,
            (
                "group_policy", "fair_coin_models", "peeking", "deep_2", "still_running", "tree_invariance",
                "deep_3", "relu_shrink", "accumulate_match", "kv_cache", "summed_heads",
                "tree_leaf", "fair_perplexity", "too_good", "lora_first_step", "drifting_mask",
                "shift_equivariance", "stride_first", "diff_train", "useful_noise",
            ),
            (
                "group_thresholds", "kernel_ridge", "softmax_vjp", "relative_mask", "multihead",
                "adapter_update", "nms", "guided_noise",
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
