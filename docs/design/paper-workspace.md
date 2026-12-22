# Exploring a paper

All 45 bundled papers start with the source and a short explanation. In most guides, open the question below the passage to explore an interactive example. Try `#/papers/superart/understand` to rotate a hinge or `#/papers/streamjit/understand` to explore duplicate alerts. Predictions are optional. You can read the evidence immediately. Imports without reviewed teaching notes keep the original reading flow. Select a diagram node to read its explanation, jump to the related section, inspect the source page or start a discussion.

## FlashAttention

Open `#/papers/flash-attention` to read five questions in order. Old Skim, Quick, Understand and Master links lead to the same guide. Each **Next** button records reading progress. The two checks are optional. The last question separates the attention timing in Figure 2 from the whole-model result in Table 2. **Finish reading** reveals the CPU exercise and other practice links.

Use the arrows under the three-token diagram to compare the two implementations. The next section follows the first row with values 2, 6 and 10. Changing the weight of 10 updates the table, both ways of computing the output, the symbol definitions and the backward pass. Expand the derivation to follow Algorithm 1. The optional challenge uses a separate row.

Select a dotted term or highlight text and choose **Explain** for local help. **Discuss** opens a conversation. The notebook holds saved discussions, assistant roles and comparison controls. Conversations retain the weights used when they started. Only sending a question contacts the tutor.

The PDF automatically fits the cited region until you choose a manual zoom. FlashAttention keeps the original page margins so the position remains stable when jumping between the main text and the appendix.

## Source viewer

On desktop the guide opens alongside the original PDF. The PDF scrolls continuously. Select a diagram node or open a section to follow its source. **Pin** stops automatic jumps while explicit citations and the page field still navigate. The curved arrows retrace PDF locations. **PDF** hides or reopens the source. The reader remembers this choice for each paper and puts the source away during recall.

The bar above the PDF walks through the passages of the open step, first the sections to read and then the quoted claims. **Next** highlights the following passage and marks its citation in the guide. Below 600 pixels the PDF stays closed until the reader taps a citation or **PDF**.

Each pane scrolls separately. Drag the divider or use the arrow keys to resize it. Home restores the default split. Below 800 pixels the PDF sits above the guide and the divider moves vertically. At 1,000 pixels and up, **Discuss** opens a third pane. On smaller screens the discussion opens over the reader.

The PDF loads directly from arXiv using the pinned PDF.js build. `paper-scroll.js` renders visible pages and adjacent pages, trimming blank print margins while retaining original coordinates. Saved positions use a page and a fractional offset so resizing and zooming keep the same passage in view. The guide remains usable if the PDF cannot load.

**Pin figure** and **Pin beside guide** open a reference in the companion. Pinned discussions appear first in the saved discussion menu. **Branch** creates a child discussion. **Explore this reply** branches from the selected part of an answer or its first 2,000 characters. Only the excerpt shown in the context preview carries over from the parent. Use **Parent** to go back.

## Reading support

Select a dotted term to see its intuition, technical definition or math. **I’m lost** prioritizes a term marked for review, then an unfamiliar term. Ratings are shared across papers in the current browser and account. **Terms and questions** offers definitions, calculations and a way to check the evidence on the cited page. Selecting text and choosing **Ask** keeps the selected passage in focus. Readers with tutor access can edit and send the accompanying question.

In Understand and Master, choose **Explain it back** from the section menu or finish the recall step. The checklist is a self-assessment. Each point links back to the guide. **Prepare tutor feedback** places the draft in a discussion for review before sending. The examples, ratings and self-assessment work without a model.

`paper-lessons.js` matches the paper ID and PDF version. Keep the worked example in sync with the path, interactive lab, discussion and check. Label changes to the example inputs explicitly and keep them separate from the measured results.

## Adding a guide

The workspace is enabled for paths that receive a guide in `paperReader.prepare`. In Skim, the default reading map uses the paper's own non-recall sections, reading aids and page references. Section IDs should be stable. Use `method` for the main technique. The existing reader also recognizes a step with a merge lab and otherwise links to the second reading step.

For a custom graphical abstract, edit the following files under `gymhub/board/static/`.

1. In `paper-reader.js` or `paper-guides.json`, pin the reviewed arXiv version and provide the summary, limitations, result and source anchors.
2. In `paper-workspace.js`, add a `diagrams` entry keyed by that exact version. Each node lists a short label, step ID, PDF page, drawing key and plain-language explanation. Use a concrete worked example and keep its invented inputs separate from reported measurements. Set `diagramRegions` on the guide when two nodes use different passages on the same page. Add trusted static SVG markup to `drawings` for a new icon. Never use markup from an imported paper. If the version or steps no longer match, the reader uses the generic map.
3. For an interactive calculation, add an illustration to `paper-experiments.js`. Keep invented inputs separate from the authors' measurements. The companion captures the current controls when opening a discussion.
4. For a path with problem, method, results and new steps, add a `paper-stories.js` entry with the path ID and reviewed version. Use one of the first two glossary terms in the opening prose. Add any missing definitions at all three levels in `paper-lessons.js`. Write a prediction hint that leaves the answer open.
5. Choose a picture from `paper-illustrations.js` and write one formula per experiment row. The introduction and method share the same controls and calculated rows. Formulas display the substituted inputs and never run as code. Check both the default example and the extremes against the quiz.

## Storage and AI

The workspace shares the existing browser-local paper notebook and account scope. Saved branches, drafts, highlights, pinned references, positions and pane widths stay in this browser. The storage warning indicates when changes can only be kept in memory. The guest transfer flow merges distinct branches and keeps conflicting data available to its owner.

The six roles use the reader's existing model choice and access checks. Switching roles and comparing the local examples make no model requests. **Send to both** sends two requests in order through the existing tutor endpoint. Each receives its own role instructions, the shared question and passage context, and up to four of its own recent exchanges. Notebook text stays out of prompts.

## Verification

Run `python -m pytest -q tests/test_ui.py -k 'paper or guest_sign_in'` with the project's gyms, Playwright and Chromium installed. Set `GYMHUB_UI_CHECKS=required` to fail on missing browsers. For a PDF rendering pass, point `GYMHUB_READER_FIXTURES` at a directory containing the pinned PDF.js build and `pdfs/fa.pdf` and `pdfs/loop.pdf` for the two reviewed versions. For the other 43 PDFs, set `GYMHUB_CATALOG_FIXTURES` to a directory with the same PDF.js build and `pdfs/<version>.pdf` for each catalog entry. The catalog test exercises every input combination for the shared illustrations even without PDF fixtures. Tutor responses are simulated.
