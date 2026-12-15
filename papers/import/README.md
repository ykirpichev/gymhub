# Paper import

`QUEUE`: arXiv or Hugging Face links (a digest is fine). A `claude/**` push that changes it runs
`.github/workflows/paper-import.yml`, which commits each paper's page text to `pages/` (not merged to main:
it is the papers' own text) and, when a model key is set in Actions, a checked draft to `out/`.

Without model keys, an agent writes the draft itself from `pages/<id>.txt` following
`python -m gymhub.paperpaths spec`, saves it in `drafts/<id>.json`, and checks it:

    python -m gymhub.paperpaths check <id> papers/import/drafts/<id>.json --pages papers/import/pages/<id>.txt --out gymhub/board/paper_paths

Every claim must quote its cited page word for word. Reviewed paths in `gymhub/board/paper_paths/` ship
with the board and are published on every board; `reports/` keeps what each check kept and dropped.
