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
