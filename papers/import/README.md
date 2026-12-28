# Paper import

`QUEUE`: arXiv or Hugging Face links (a digest is fine). A `claude/**` push that changes it runs
`.github/workflows/paper-import.yml`, which commits each paper's page text to `pages/` (not merged to main:
it is the papers' own text) and, when a model key is set in Actions, a checked draft to `out/`.

Without model keys, an agent writes the draft itself from `pages/<id>.txt` following
`python -m gymhub.paperpaths spec`, saves it in `drafts/<id>.json`, and checks it:

    python -m gymhub.paperpaths check <id> papers/import/drafts/<id>.json --pages papers/import/pages/<id>.txt --out gymhub/board/paper_paths

Every claim must quote its cited page word for word. Reviewed paths in `gymhub/board/paper_paths/` ship
with the board and are published on every board; `reports/` keeps what each check kept and dropped.

## Precompute a digest with OpenAI Batch

Run from the repository root with the board dependencies installed. Use a fresh directory
under the ignored `.cache/` for each run. Only submit and collect need `OPENAI_API_KEY`.

```sh
python -m gymhub.paperbatch .cache/digest prepare --date 2026-12-15 --count 14
python -m gymhub.paperbatch .cache/digest submit --max-usd 4
python -m gymhub.paperbatch .cache/digest collect
# After review, pass only the approved IDs from this run
python -m gymhub.paperbatch .cache/digest export --reviewed 2612.20507 2612.21487
```

* **Prepare** sorts the Hugging Face daily feed by submission date, or accepts
  `--queue papers/import/QUEUE` in file order. It skips FlashAttention, bundled paths
  and live public paths. It fetches up to 40 new papers, saves extracted pages locally,
  and fingerprints the source and request JSONL. Check the selected IDs in `manifest.json`.
  A failed live catalog lookup stops preparation to avoid duplicate spend.
* **Submit** uploads only the paper prompts. The estimate uses one input token per
  UTF-8 byte plus framing, $1.25 per million input tokens including headroom,
  and $5 per million for the maximum output, before discounts. Check current
  [Terra pricing](https://developers.openai.com/api/docs/models/gpt-6.1-terra)
  before a large run. The limit rejects oversized submissions. Actual billing depends
  on provider usage. One run can submit once. After a network interruption, reconcile
  the input file ID and manifest hash with the [batch](https://developers.openai.com/api/docs/guides/batch)
  and restore its response in `submission.json` before collecting. Never blindly resubmit.
* **Collect** exits 2 while processing. Repeat it until terminal. It joins results by ID,
  preserves partial successes, and writes errors to `issues.json` with exit 1. Exit 0
  indicates all drafts passed. Repeating collection regenerates review files, so finish
  collecting before editing. PDF text, raw responses and request files stay out of Git.
* **Review** the draft's predictions, control conditions, numbers, explanations, distractors
  and transfer question against the cited pages. Text matches alone cannot establish that
  a result follows. Edit `review/<id>.draft.json` if needed. Export reruns the checks
  against the frozen source and refuses collisions. Inspect the diff before release.
  Only the reviewed path, its source draft and check report ship. No database write,
  per-reader model request or recurring job is required.

The December 15 pilot used arXiv citation metadata and locally cached page text for
14 papers from December 12–14. The production catalog was unavailable during selection,
so the shipped paths and stored arXiv IDs were checked separately. All 14 batch requests
completed. After review the paths contain 98 checked claims and 122 reading links.

After exporting reviewed paths, run `node learning/prepare.mjs` to include them in
Home search and the prediction deck. Review the [catalog checks](../../learning/README.md)
and commit the regenerated index with the paths.

## Shared chapter summaries

### Automatic publication

The [six-hour publisher](../../learning/README.md#six-hour-publishing) checks published papers,
including bundled imports, and member imports marked `fresh`. Hidden paths and unpublished
admin drafts stay outside the queue. Reader visits never trigger inference.

The job pins the guide revision or resolves the current arXiv revision. It extracts the same
nested PDF.js outline as the reader, falling back to pages when no headings are available.
Each readable section gets a standard OpenAI API draft and a separate verification call.
New papers use Luna for both calls. The pinned priority list uses Astra and Sol.
A reviewer must approve the exact draft and identify supporting passages in that section.
If the longer version fails, the job can use an independently approved short version.

Only approved summaries, the outline, model names and source fingerprint go into the shared
`paper_chapters` document keyed by arXiv ID. The reader checks access to the paper first.
The private job saves progress after groups of four and retries gaps twice per run.
The next eligible cycle resumes from the matching PDF and outline. Repeated stalls
back off to at most four days. Unreadable sections remain in the outline. The job logs
counts and errors without excerpts. A changed PDF hash or outline blocks reuse.
Existing static summaries remain authoritative for their papers.

For a catch-up without publishing new paths or rotating practice, run the pinned job with
`--args=-m,gymhub.board.paper_budget,--chapters-only`. It uses the same shared monthly
allowance and overlap protection as scheduled runs.

### Manual Batch export

For an offline catalog backfill, the following manual job creates a static JSON file per
exact arXiv revision. It uses two OpenAI Batch jobs per model pair and has separate costs.

Use a fresh run directory and Node 22.13+ with the board's PDF.js version. Put the original pinned
PDFs in `.cache/pdfs/` with filenames such as `2205.14135v2.pdf`. Match the revision to
`paper-guides.json`, or the hand-authored version in `paper-reader.js`. For a new import without
a guide revision, download a specific arXiv version. The reader will pin its PDF to the newest
published summary revision. Check the filenames before extraction. The job treats them as revision IDs.

```sh
npm install --prefix .cache/chapters --ignore-scripts pdfjs-dist@5.4.624
python -m pip install tiktoken
run=.cache/chapter-run
NODE_PATH="$PWD/.cache/chapters/node_modules" node papers/import/chapters.cjs "$run/sources" .cache/pdfs/*.pdf
python -m gymhub.paper_summaries "$run" estimate
python -m gymhub.paper_summaries "$run" prepare
```

GPT-6 Luna drafts summaries and checks them in a separate pass by default. The ten arXiv IDs in
`PREMIUM` use GPT-6.3 Astra for drafts and GPT-6.2 Sol for review. The list stays fixed across
revisions until a human changes it. The initial selection ranks successful public paper page
and guest detail requests over 30 days through December 24, 2026 UTC. It excludes known bot
user agents and breaks ties by ascending arXiv ID. Requests can miss cached visits and
client-side routes, especially FlashAttention, whose guide is bundled in JavaScript.

For a later review, supply a JSON object mapping unversioned arXiv IDs to aggregate 30-day
request counts. Run `python -m gymhub.paper_summaries "$run" review counts.json` to see the
ten highest counts in the extracted catalog. The report flags new candidates without
changing tiers or submitting requests. Keep an existing verified revision together with
its model pair. A different pair for the same revision triggers a cache conflict.

Extraction uses PDF bookmarks, then numbered section destinations with printed headings,
and finally page numbers if the PDF has neither. Each section gets up to ten sampled pages and about 11,500 characters. Inspect
`sources/` for misidentified headings or unreadable excerpts. Keep PDFs, excerpts and requests private.
Previously verified sections with matching PDF hashes and outline positions are skipped.

`estimate` uses o200k_base as a proxy for prompt tokens and writes per-paper `estimate.csv`.
At [Batch rates](https://developers.openai.com/api/docs/pricing/), Luna costs $0.05/$0.25,
Astra $4/$20 and Sol $1/$5 per million input/output tokens. Low, typical and high scenarios allow
150/250/450 writing tokens and 100/180/350 verification tokens per section including reasoning.
The estimate assumes two passes, no prompt discounts and 145 visible draft tokens per section.
Retries cost extra. The estimate is separate from the much larger submission reservation, which
counts every input byte as a token plus framing and the full output allowance.

Only `submit` and `collect` require `OPENAI_API_KEY`. Each submission requires a separate approved
USD cap covering its printed reservation. These manual jobs are billed separately from scheduled
publishing. Use smaller groups of PDFs to reduce the per-job reservation.

`prepare` creates a subdirectory for each tier with pending work. Run the following steps
separately for `$run/luna` and `$run/premium` when present. Collect completed drafts before
submitting their verification batch. Each batch uses a 24-hour completion window.

```sh
job="$run/luna"
python -m gymhub.paper_summaries "$job" submit write --max-usd "$WRITE_CAP"
python -m gymhub.paper_summaries "$job" collect write
python -m gymhub.paper_summaries "$job" submit verify --max-usd "$VERIFY_CAP"
python -m gymhub.paper_summaries "$job" collect verify
```

Repeat collection only while pending (exit 2). A completed write collection freezes the successful
drafts into verification requests. A completed verification collection exports only approved drafts with a
matching evidence quote. Exit 1 can mean partial success. Inspect the stage's `issues.json` and
retry missing sections in a fresh run. Each stage keeps an exclusive submission marker. Reconcile
ambiguous submissions with the provider before retrying. Review and ship the generated
`gymhub/board/static/paper-summary-*.json` files and `paper-summary-index.js` together.
