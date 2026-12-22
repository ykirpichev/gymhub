"""Short placement checks kept separate from graded course work and timed sets."""

import re
from dataclasses import dataclass

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field


@dataclass(frozen=True)
class Question:
    id: str
    title: str
    statement: str
    answer: str  # Choice letter or a three-digit integer
    why: str
    options: tuple[str, ...] = ()
    review: str | None = None

    def public(self):
        return {
            "id": self.id, "title": self.title, "statement": self.statement,
            "kind": "choice" if self.options else "answer",
            "choices": [{"id": letter, "text": opt} for letter, opt in zip("ABCDE", self.options)],
            "review": self.review,
        }


@dataclass(frozen=True)
class Topic:
    title: str
    lesson: str
    drill: str
    challenge: str
    questions: tuple[Question, ...]


ROUND_ONE = (
    Topic("Colab Markdown", "start_here", "explain_prediction", "audit_derivation", (
        Question("inline", "Explain a function",
                 "In a Colab text cell, which source displays the function name as inline code in a sentence?",
                 "B", "Single backticks keep the function name in the sentence and format it as code.",
                 ("Use *mean()* here.", "Use `mean()` here.",
                  "Use **mean()** here.", "Use [mean()] here.", "Use # mean() here.")),
        Question("fraction", "Write a fraction",
                 "Which LaTeX expression puts the entire sum of a and b above the fraction bar, with c below it?",
                 "D", "The first brace group is the numerator. Put both terms inside that group.",
                 (r"\frac{a}{c}+b", r"a+\frac{b}{c}", r"\frac{c}{a+b}", r"\frac{a+b}{c}", r"\frac{a}{b+c}")),
    )),
    Topic("Math for AI", "math_lesson", "bill", "projection_error", (
        Question("dot", "Combine two features",
                 "A linear model uses weights (4, −2) and bias 3. For input (5, 6), what does it predict?",
                 "011", "Multiply matching entries, add them, then add the bias. 4 × 5 − 2 × 6 + 3 = 11."),
        Question("step", "Follow the slope",
                 "The loss is the square of (w − 4). Start at w = 10. What is w after one gradient descent step with learning rate 0.25?",
                 "007", "The slope is 2(w − 4) = 12. Subtract 0.25 × 12 from 10 to get 7.", review="loss_slope"),
    )),
    Topic("Basic coding", "coding_lesson", "broadcast_size", "repeat_indices", (
        Question("slice", "Trace a slice",
                 "For x = [3, 5, 7, 9, 11, 13], what does sum(x[1:5:2]) return?",
                 "014", "Start at index 1 and step by 2. Index 5 is excluded. The selected values are 5 and 9."),
        Question("rows", "Keep one mean per row",
                 "The NumPy array X has shape (8, 3). Which expression subtracts each row’s own mean from that row?",
                 "C", "A mean of shape (8, 1) broadcasts across the three columns of each row.",
                 ("X - X.mean()", "X - X.mean(axis=0)", "X - X.mean(axis=1, keepdims=True)",
                  "X - X.mean(axis=1)", "X - X.sum(axis=1, keepdims=True)")),
    )),
    Topic("Machine learning", "ml_lesson", "recall_check", "split_scores", (
        Question("precision", "Check a detector",
                 "A detector flags 20 photos as containing a cat. Four flags are false alarms. There are 25 cat photos in total. What is precision as a whole percentage?",
                 "080", "Precision asks how many flags were right. Divide 16 correct flags by 20 flags to get 80%."),
        Question("leakage", "Avoid a misleading score",
                 "A camera records 50 nearly identical frames per bird. You need to recognize species on new birds. How should you split the data?",
                 "E", "Keep every bird in one split so a near duplicate of a test frame cannot appear in training.",
                 ("Shuffle individual frames.", "Reserve every fifth frame.", "Split each bird’s frames in half.",
                  "Copy rare frames into both splits.", "Assign whole birds to one split each.")),
    )),
    Topic("PyTorch", "torch_lesson", "row_predictions", "shared_index_grad", (
        Question("gather", "Select one score per row",
                 "For the PyTorch tensor x = torch.tensor([[7, 1, 3], [2, 4, 8]]), what is the sum of x[[0, 1], [2, 0]]?",
                 "005", "The two lists pair up. Row 0, column 2 gives 3 and row 1, column 0 gives 2."),
        Question("grad", "Accumulate two gradients",
                 "A scalar tensor x starts at 3 with requires_grad=True and no gradient. Run (x*x).backward() and then (4*x).backward() without clearing x.grad. What is x.grad?",
                 "010", "The first call contributes 2x = 6. The second adds 4. The two expressions build separate graphs.",
                 review="torch_training"),
    )),
    Topic("Deep learning", "network_lesson", "mlp_size", "shared_weight", (
        Question("activation", "Use a hidden unit",
                 "A hidden unit computes h = max(0, 2x − 5). The output is 3h + 4. What is the output for x = 1?",
                 "004", "The input to ReLU is −3, so h is zero. Only the output bias of 4 remains."),
        Question("chain", "Trace the effect of a weight",
                 "Let h = max(0, 3w − 1) and y = 4h. At w = 2, what is the derivative of y with respect to w?",
                 "012", "The hidden unit is active since 3 × 2 − 1 = 5. Multiply the two slopes, 4 × 3 = 12.", review="backward_paths"),
    )),
    Topic("Convolutional networks", "cnn_lesson", "pool_check", "border_field", (
        Question("window", "Slide a filter",
                 "A 3 × 3 filter moves across a 9 × 9 image with stride 2 and no padding. How many values are in one output map?",
                 "016", "Valid starts are 0, 2, 4 and 6 along each axis. Four rows times four columns gives 16."),
        Question("filters", "Count shared parameters",
                 "A convolution has four 3 × 3 filters. Each spans three input channels and has one bias. How many trainable numbers does the layer use?",
                 "112", "Each filter has 3 × 3 × 3 weights and one bias. Four filters use 4 × 28 = 112 numbers, shared across positions.",
                 review="cnn_context"),
    )),
)

ROUND_TWO = (
    Topic("Responsible experiments", "audit", "check_1", "fair_budget", (
        Question("split", "Keep a fair test",
                 "A student contributes multiple recordings. What should determine train and test membership for a study on new students?",
                 "C", "Keep all recordings from each student together. This prevents a familiar voice from revealing the label.",
                 ("Recording length", "File order", "Student ID", "File format", "Model confidence"), "repeat"),
        Question("recall", "Find the missing cases",
                 "Out of 25 actual positives, 5 were missed. Give recall as a percentage.",
                 "080", "There were 20 hits among 25 actual positives. Divide 20 by 25 and multiply by 100."),
    )),
    Topic("Math and machine learning", "ridge", "check_2", "deep_2", (
        Question("fit", "Fit a slope",
                 "Fit a line through zero by least squares to (1, 1) and (2, 7). What is its slope?",
                 "003", "Divide the sum of xy, which is 15, by the sum of squared inputs, which is 5."),
        Question("gram", "Test a similarity",
                 "Which property must hold for every real Gram matrix G?",
                 "B", "For a feature matrix F, the quadratic form equals the squared length of F transpose times v.",
                 ("Every entry is positive", "vᵀGv ≥ 0 for every real vector v", "The diagonal is zero",
                  "Every eigenvalue is 1", "All rows are distinct"), "kernel"),
    )),
    Topic("PyTorch and optimization", "backward", "check_3", "deep_3", (
        Question("path", "Reuse a weight",
                 "Let f(w) = 2w² + w. Find its derivative at w = 4.",
                 "017", "The derivative is 4w + 1. Substitute 4."),
        Question("mode", "Evaluate a classifier",
                 "Which operation switches a standard PyTorch dropout layer to evaluation behavior?",
                 "D", "Evaluation mode disables dropout. Turning off gradient recording alone leaves dropout active.",
                 ("optimizer.step()", "model.train()", "loss.backward()", "model.eval()", "torch.no_grad()"), "batch"),
    )),
    Topic("Transformers and graphs", "attention", "check_4", "deep_4", (
        Question("head", "Scale a score",
                 "One head has key width 9 and a query-key dot product of 21. What is its scaled dot product?",
                 "007", "Divide 21 by the square root of 9."),
        Question("patch", "Tokenize an image",
                 "How many nonoverlapping 4 by 4 patches fit in a 24 by 24 image? Exclude special tokens.",
                 "036", "Each axis fits 6 patches, giving 36 in total.", review="blocks"),
    )),
    Topic("Language models", "tokens", "check_5", "fair_perplexity", (
        Question("rows", "Look up a word",
                 "A token table stores 40 vectors of length 6. How many scalar entries are there?",
                 "240", "Each of the 40 rows contains 6 numbers."),
        Question("frozen", "Train a new classifier",
                 "A frozen encoder outputs a vector of width 10. How many trainable values are in a new three-class linear head with a bias?",
                 "033", "Each class needs 10 weights and one bias. Multiply 11 by 3.", review="adapt"),
    )),
    Topic("Vision and detection", "boxes", "check_6", "deep_6", (
        Question("overlap", "Measure a match",
                 "Two boxes have areas 10 and 14 and intersection 4. Give IoU as a percentage.",
                 "020", "The union is 10 + 14 − 4 = 20, so the intersection is 20% of it."),
        Question("skip", "Combine two grids",
                 "Two equally sized grids have 12 and 20 channels. How many channels follow channel-wise concatenation?",
                 "032", "Concatenation preserves both sets of channels. Add 12 and 20.", review="unet"),
    )),
    Topic("Generative AI", "latent", "check_7", "deep_7", (
        Question("sample", "Sample a code",
                 "For mean 4, variance 9 and standard normal draw 2, compute the reparameterized sample.",
                 "010", "Multiply the standard deviation 3 by the draw 2, then add the mean 4."),
        Question("estimate", "Recover a clean value",
                 "A noisy value is 0.6 times the clean value plus 0.8 times noise. The noisy value is 10 and noise is 5. Recover the clean value.",
                 "010", "Subtract 4 from 10 and divide by 0.6.", review="noise"),
    )),
)


# Bump the version when changing an item so stale reports and retries stay separate.
FORMS = {"usaaio-round-1": (1, ROUND_ONE), "usaaio-round-2": (1, ROUND_TWO)}


class Attempt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(strict=True)
    answers: dict[str, str] = Field(max_length=64)


def form(gym):
    if gym not in FORMS:
        raise HTTPException(404, "This course has no diagnostic.")
    return FORMS[gym]


def summary(gym):
    from gymhub.board import family

    version, topics = form(gym)
    return {"version": version, "count": sum(len(t.questions) for t in topics),
            "labs": gym in {"usaaio-round-1", "usaaio-round-2"}, "sharing": gym in family.COURSES}


def prompts(gym):
    from gymhub.board import mocks

    version, topics = form(gym)
    papers = {
        name: {"version": spec.version, "questions": spec.questions, "coding": spec.coding,
               "max": spec.correct * len(spec.questions)}
        for name, spec in mocks.papers(gym).items()
    }
    return {"version": version, "papers": papers, "topics": [
        {"title": t.title, "lesson": t.lesson, "drill": t.drill, "challenge": t.challenge,
         "questions": [q.public() for q in t.questions]}
        for t in topics
    ]}


def grade(gym, attempt):
    """Grade only submitted items. Omitted items have no evidence and yield no feedback."""
    version, topics = form(gym)
    if attempt.version != version:
        raise HTTPException(409, "This diagnostic has changed. Reload it to start again.")
    items = {q.id: q for t in topics for q in t.questions}
    if not attempt.answers or attempt.answers.keys() - items.keys():
        raise HTTPException(400, "Answer at least one question from this diagnostic.")
    results = {}
    for item_id, value in attempt.answers.items():
        question = items[item_id]
        if question.options:
            if len(value) != 1 or value not in "ABCDE"[:len(question.options)]:
                raise HTTPException(400, "Choose one of the listed options.")
        elif not re.fullmatch("[0-9]{3}", value):
            raise HTTPException(400, "Enter exactly three digits.")
        results[item_id] = {"ok": value == question.answer, "answer": question.answer, "why": question.why}
    return results
