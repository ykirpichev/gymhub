# From a learning request to the next prediction

On Home, search for **recursive self improvement** or **reduce agent token costs**. Make a prediction, compare the reported measurements and follow the source pages. A miss links to the method, a hit to the evidence. In Papers, **Another paper** selects an unseen case. After 24 hours Home and Papers offer the paper's transfer question.

The browser stores first predictions and review dates separately for guests and each signed-in account. A due success extends the interval to 3, 7 and 14 days. A due miss restarts it at one day. Reopening a paper early leaves the schedule alone. The first prediction is ungraded. This is local practice history, independent of graded course progress. Returning learners can see the same transfer question again.

The selector prioritizes overdue cases. For new cases it estimates each topic's miss rate with one prior hit and one prior miss, using the latest outcome per paper. Older results lose weight and successful delayed recall counts twice. A paper inherits the largest estimated need of its topics. This is a recommendation heuristic. We have no measured learning gains.

## Prepare and check

From the repository root with Node 22 or newer, run

```sh
node learning/prepare.mjs
node learning/prepare.mjs --check
node --test learning/test.mjs learning/refresh.test.mjs
python -m pytest -q tests/test_ui.py -k research_recommendations
```

After [reviewing a batch](../papers/import/README.md), regenerate and commit `gymhub/board/static/discovery.json`. The build reads shipped paper paths and the repository guest activity index. Only reviewed aliases for courses go to the browser, where they must match an accessible step. Unpublished drafts and private work stay outside the build. The index includes the public, ungraded questions and explanations. New prediction pairs work without a measurement panel. To add one, review the numbers, units, comparison and PDF pages, then add a row to `evidence.json`. The text check catches stale values but cannot establish that the comparison is fair.

Home warms the index on idle unless data saving is enabled. Existing course search still works on a failed or slow fetch. The browser needs no model key or database migration.

## Six-hour publishing

[Prepare learning catalog](https://github.com/ykirpichev/gymhub/actions/workflows/learning.yml) runs on GitHub Actions at 00:17, 06:17, 12:17 and 18:17 UTC on main, independently of site traffic. Actions may delay a run. Use **Run workflow** for an extra pass. Manual runs prepare a preview unless you select the publish option. Pull requests only run offline checks.

The run summary shows the shortlist, estimated PDF section links and practice questions with collapsible solutions. Download **learning-review** within 14 days.

- `papers.json` and `QUEUE` contain up to four selections from the last four UTC days of Hugging Face Daily Papers. The scan considers submissions from the past 30 days and skips bundled, live, queued and drafted IDs. Unresolved requests and topics without practice take priority. Recurring keywords can surface topics outside the eight practice families. The PDF scan uses the first 32 pages and skips files over 32 MiB. Verify headings and claims in the original. Only page numbers are saved.
- `gaps.json` counts title, primary term and alias matches by topic. Practice includes paper transfer checks and guest exercises. It lists recurring unmatched phrases and flags missing predictions, recall and hints by one-based step number. Counts are heuristics. Check other names and catalogs before deciding a topic is absent.
- `exercises.json` contains three hypothetical transfer problems from a bank of 96 tested variants. Review each prompt, hint, numeric answer and explanation in context. A related paper supplies the topic only. The synthetic numbers do not describe its findings.
- `state.json` carries seven days of selected IDs and exercise keys forward from the last successful main run. The same inputs in a six-hour window reproduce the selection. An expired or unavailable snapshot starts a fresh rotation.
- `review.json` groups open learning requests with explicit permission. Unresolved groups may include related paper IDs. No issue text, learner activity, identities or PDF text go into the artifact. Requests are matched locally and reread on each run.

A missing feed day or unavailable PDF produces a warning. If all feeds or the live catalog fail, the job reports failure and still uploads the exercise and coverage review. The preparation job uses no inference and makes no repository writes. A separate main-only job publishes when the repository variable `PAPER_PUBLISH_ENABLED` is `1`. To pause all publication, set it to `0` and pause the fallback with `gcloud scheduler jobs pause gymhub-paper-fallback --location us-central1`. Discovery continues.

Cloud Scheduler starts the same private job at 00:47, 06:47, 12:47 and 18:47 UTC. The timer uses a dedicated invoker with no argument overrides. Without a supplied batch, the job checks whether the practice set already shipped in this UTC window. If so, it skips practice and path drafting. The chapter check can still pick up late imports. After a missed window it rotates three tested exercises and samples recent AI research using the public feed. The fallback skips issue triage. Both paths use the same review checks, stored reservations, moderation rules and spending limits. Use `gcloud scheduler jobs resume gymhub-paper-fallback --location us-central1` to restart the timer.

### Publication and review

Every production cycle publishes three ungraded **Quick practice** questions on Papers, even if no paper qualifies. The job selects only distinct keys from the versioned `gymhub/board/practice.json` bank. The catalog build regenerates this bank from the eight templates, and the tests independently solve all 96 variants. The board supplies the trusted prompts, hints and solutions. A later run in the same window cannot replace the set. The workflow verifies the public feed after publishing.

The private Cloud Run job receives only public arXiv IDs and related exercise examples. Transient source failures retry twice before consuming a model slot. It rechecks stored and bundled papers and reserves at most one new candidate per UTC day across both triggers and reruns. The board's daily draft cap also applies. The job uses the existing OpenAI integration for up to three calls per pass, with bounded input and output. A specific quote defect or actionable feedback from a complete, safe review can trigger one revision and a fresh set of checks, up to six calls per paper. When a heading cannot be located, the engine can link directly to a verified source passage from the same step. If the writer includes extra links, the engine selects a single primary reading only when every target checks out and exactly one points to the quoted page. It never invents evidence for a missing quote. Isolated transfer issues change only the final exercise. Prediction and experimental condition issues target the results step. The writer sees the affected step, source page and unsupported numbers, including digits embedded in model names. A reordered answer list alone never counts as a correction. These calls incur provider charges. No learner data, issue text or credentials are sent in prompts.

After each publication cycle the same job checks for [missing chapter summaries](../papers/import/README.md#automatic-publication).
It uses standard API calls within the shared allowance. It also covers published admin imports and
member paths readable by link. Each summary is shared across readers and appears without a deployment.

### Monthly background budget

The $15 monthly budget reserves $5 for Google Cloud infrastructure, $5 for the two scheduled Modal pollers and $5 for paper models. These amounts include the paper allowance. Keep the project billing budget at $5. Its alerts and existing guard cover the whole project, including shared storage and services. Billing data can lag and stopping ingress does not halt all charges.

The publisher reads `paper_paths_meta/background-budget` before each paid call. Deployments leave that Firestore document and monthly spend untouched. The checked-in policy sets the ceiling even if a deployment loses the configuration. The board image and both Modal deployments check the 31-day polling estimate at build or deploy time. That estimate includes the full function timeout, the scale-down window and ten seconds of startup per invocation at the configured resource rates. Check the providers' bills for actual usage. Retries, startup and rate variations can change charges. Interactive agents, user-initiated compute and manual member imports are outside this scheduling budget.

**The private job has a $5 model allowance per UTC calendar month.** New paths, chapter drafts and checks, reviews, revisions and operator repairs of automatic drafts share the same Firestore counter, `paper_paths_meta/automatic-cost-YYYY-MM`, in millionths of a dollar. Before each call the publisher reserves the full output limit plus a conservative input estimate at the configured model rates. It settles to the estimated charge from the returned token counts. Uncertain charges stay reserved. A `budget_reached` event identifies the limit that stopped work. Discovery and Quick practice continue. This allowance excludes interactive member imports and infrastructure.

Each public path must have five steps including prediction and transfer. Every reading step must retain its source link and quote. A different model solves the five exercises and the prediction without seeing their keys, then evaluates the full lesson against the source in a separate call. A missing vote, unsupported claim, ambiguous question or disagreement blocks automatic publication. The job never retries an unsafe verdict, an incomplete review or a blind answer mismatch. Any revised draft has to pass the same checks without exposing the first verdict to the new reviewer. These checks can miss errors. They do not reproduce experiments.

Open **Papers** as an admin. Drafts marked **Needs review** appear first with the reasons. Edit, publish or hide them there. To retract a release use **Hide**. An existing entry in any state prevents automatic replacement. Input, infrastructure and malformed-output failures fail the run without publishing the affected item. Check the Cloud Run execution logs for the affected IDs. Successful runs check guest access after allowing for the board cache. Published paths feed the live practice deck and the next coverage pass.

#### Repair an existing machine draft

The scheduled job only creates new paths. An operator can explicitly select a held paper for a one-time repair with the private job. Use its numeric arXiv ID in the production project.

```sh
gcloud run jobs execute gymhub-paper-publish --region us-central1 --wait \
  --args="-m,gymhub.board.paper_repair,$ARXIV_ID"
```

The job requires an untouched automatic draft and an actionable source or editorial defect. It reads the PDF again, diagnoses the prior critique, and drafts a replacement. Neither the repair plan nor the previous verdict reaches the new blind solver or editorial reviewer. It checks the same evidence, questions, prediction and transfer requirements as the six-hour job. One diagnostic call and up to two writing and validation passes cost at most seven model calls. Each repair consumes a daily draft slot, separately from scheduled discovery.

The transaction checks the original snapshot before writing. It saves the previous path and report privately and publishes only if the new review has no concerns. A held replacement stays in Papers with its reasons. An edit, status change or previous completed repair prevents repeating that command. The guest API can take five minutes to refresh.

For an otherwise untouched replacement still held for a specific prediction, conditions or transfer issue, a single lost link or an inconclusive reviewer note, append `,focus` to the job arguments. An optional execution-only `GYMHUB_EDITOR_NOTE` (up to 2200 characters of public source guidance) goes only to the author. The job checks the source hash, reconstructs reading targets from the original passages, and limits the initial edit to the affected exercise or results step. A lost link also requires a substantive application exercise improvement. It spends one more draft slot and at most six model calls, including at most one revision for new actionable defects. It keeps both previous versions private and cannot repeat. Every replacement still needs a complete source check, independent solutions and an unconditional editorial pass.

An operator can supply a precise results correction with `,correct` and execution-only `GYMHUB_RESULT_EDIT` JSON containing the path `id`, current machine timestamp `at` and a `results` object with the new aid and any corrected results fields. Use only public teaching material. This is limited to a conditions critique or surplus readings with four intact citations. It verifies the source hash, requires a substantive change, uses a draft slot, preserves private history, and runs the same checks without an author rewrite or a second verdict attempt. A concern or wrong answer keeps the lesson private. A completed correction cannot be repeated.

New automatic lessons open with the prediction before any lesson steps, figures, quotes or PDF links. The learner can predict or explicitly reveal the evidence. The reviewer sees the preview fields and the entire draft. Protecting the order of reading does not exempt the title, blurb, prompt or choices from spoiler checks. Deploy the reader before enabling the new publisher.

A safe review flagging only prediction, exercises or transfer triggers targeted repair within the scheduled revision budget. A repaired transfer question must also work with one decisive input changed. The author supplies both solutions. The engine constructs the second question with unchanged options, requires a different correct answer and adds it to the blind solve. The reviewer checks the underlying reasoning for both. Only the original exercise is served to learners.

For an untouched held draft with these specific flags, append `,teach` to the private repair command. This is a one-time repair using the PDF and stored critique alone. It accepts no operator edits and requires an unchanged source hash and machine timestamp. It can address a teaching issue found after a previous source correction. It uses one slot and up to six calls, retains the old version privately, and rechecks the entire lesson before publication. No uncertain verdict or incorrect solution can be published by this command.

A title-related prediction failure triggers a new comparison. The author holds fixed the factors named or implied by the title, including proxies, and compares peer systems. For tables that repeat accuracy, common-knowledge vote share and token use, the engine looks for a row where the best accuracy and lowest error share belong to different systems. It checks column order, figures and direction against the PDF. The full original title remains visible to the reviewer.

For lessons on message filtering, the engine simulates two recipients with separate inventories. It changes one inventory and the relay history independently, keeping the total number of IDs fixed. All three correct answers must differ. The blind solver answers eight questions and the reviewer checks every variant. Only the main exercise reaches the reader. An operator may run the private `,simulate` command once for an untouched teaching draft after the previous blind checks passed. A legacy single-recipient simulation is eligible only for a new title and exercise critique. It retains private history and cannot repeat the two-recipient simulation.

Keep the job entry point pinned to `gymhub.board.paper_budget`. An image missing that module cannot start scheduled publishing. The board image build checks that the publisher and repair module share the $5 limit. For image-only updates, preserve the command and arguments. Never reset the monthly counter during rollout.

The job uses a pinned board image. After changing the publisher, provision it from the newly tested production image with the following command in the production project. Use the board service account and versioned image digest, with no end-user HTTP endpoint.

```sh
gcloud run jobs deploy gymhub-paper-publish --region us-central1 \
  --image "$IMAGE_DIGEST" --service-account "$BOARD_ACCOUNT" \
  --command python --args=-m,gymhub.board.paper_budget \
  --set-env-vars "GYMHUB_STORE=firestore:$PROJECT_ID,GYMHUB_OPENAI_DISCOVER=0,GYMHUB_PAPER_TIMER=1" \
  --set-secrets OPENAI_API_KEY=gymhub-openai-key:latest \
  --tasks 1 --max-retries 0 --task-timeout 900s --memory 2Gi --cpu 1
```

Run `python -m pytest -q tests/test_paper_budget.py tests/test_paper_release.py tests/test_paper_repair.py tests/test_paperpaths.py` to check publication, privacy, moderation and rerun behavior.

For a local pass, install Node 22+, curl and pdftotext (Poppler), then run

```sh
mkdir -p .cache/learning
echo '[]' > .cache/learning/issues.json
node learning/prepare.mjs --refresh .cache/learning/issues.json .cache/learning/review
```

Optionally pass the previous state.json as the last argument. For offline request triage alone, use `node learning/prepare.mjs --issues /path/to/issues.json` with issue objects containing number, state, user.type and body. Keep the resulting review file out of Git.

## Review request groups

- **verify-link** means the title, arXiv ID or an approved phrase matched. Verify live guest access and coverage before replying.
- **review-match** gives the closest candidates. If a reviewer finds a good destination, add a short, generic phrase to `routes.json` and a distinct paraphrase and near miss to `test.mjs`. Never copy personal request text. Rebuild and review the diff. A stale destination or conflicting phrase fails the build.
- **investigate-gap** means no candidate surfaced in this snapshot. Check other catalogs and outstanding drafts before proposing new material.

The review queue counts issues. One learner may have several requests. It does not infer consent from searches, learner submissions or private study plans.
