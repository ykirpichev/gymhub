# From a learning request to the next prediction

On Home, search for **recursive self improvement** or **reduce agent token costs**. Make a prediction, compare the reported measurements and follow the source pages. A miss links to the method, a hit to the evidence. In Papers, **Another paper** selects an unseen case. After 24 hours Home and Papers offer the paper's transfer question.

The browser stores first predictions and review dates separately for guests and each signed-in account. A due success extends the interval to 3, 7 and 14 days. A due miss restarts it at one day. Reopening a paper early leaves the schedule alone. The first prediction is ungraded. This is local practice history, independent of graded course progress. Returning learners can see the same transfer question again.

The selector prioritizes overdue cases. For new cases it estimates each topic's miss rate with one prior hit and one prior miss, using the latest outcome per paper. Older results lose weight and successful delayed recall counts twice. A paper inherits the largest estimated need of its topics. This is a recommendation heuristic. We have no measured learning gains.

## Prepare and check

From the repository root with Node 22 or newer, run

```sh
node learning/prepare.mjs
node learning/prepare.mjs --check
node --test learning/test.mjs
python -m pytest -q tests/test_ui.py -k research_recommendations
```

After [reviewing a batch](../papers/import/README.md), regenerate and commit `gymhub/board/static/discovery.json`. The build reads shipped paper paths and the repository guest activity index. Only reviewed aliases for courses go to the browser, where they must match an accessible step. Unpublished drafts and private work stay outside the build. The index includes the public, ungraded questions and explanations. New prediction pairs work without a measurement panel. To add one, review the numbers, units, comparison and PDF pages, then add a row to `evidence.json`. The text check catches stale values but cannot establish that the comparison is fair.

Home warms the index on idle unless data saving is enabled. Existing course search still works on a failed or slow fetch. No model key, polling job or database migration is needed.

## Improve coverage

Run **Prepare learning catalog** in Actions on demand. It reads open GitHub issues with the learning form title prefix and explicit checkbox, groups requests by approved destination or normalized wording and format, and uploads a seven-day `review.json` artifact. Each run takes a fresh snapshot. No comments, publication, model calls or scheduled runs. To replay locally, use `node learning/prepare.mjs --issues /path/to/issues.json` with an array of issue objects containing number, state, user.type and body. Keep the resulting review file out of Git.

- **verify-link** means the title, arXiv ID or an approved phrase matched. Verify live guest access and coverage before replying.
- **review-match** gives the closest candidates. If a reviewer finds a good destination, add a short, generic phrase to `routes.json` and a distinct paraphrase and near miss to `test.mjs`. Never copy personal request text. Rebuild and review the diff. A stale destination or conflicting phrase fails the build.
- **investigate-gap** means no candidate surfaced in this snapshot. Check other catalogs and outstanding drafts before proposing new material.

The review queue counts issues. One learner may have several requests. It does not infer consent from searches, learner submissions or private study plans.
