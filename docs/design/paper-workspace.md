# Exploring a paper

Open `#/papers/flash-attention/skim` or `#/papers/loopserve/skim`. For papers with a prediction, pick an answer or go straight to the evidence. Select a diagram node to read its explanation, jump to the related section, inspect the source page or start a discussion.

On a desktop at least 1,000 pixels wide, open **PDF** and **Discuss** together. Drag a divider or focus it and use Left or Right to resize. Home restores its default width. Each pane scrolls separately. **Pin** in the PDF toolbar stops automatic page changes when switching sections. Explicit citation links still navigate, and the curved arrows retrace PDF locations. On smaller screens, close the source or companion to return to the guide. Reopening **Discuss** resumes the active thread.

**Pin figure** and **Pin beside guide** open a reference in the companion. Pinned discussions appear first in the saved discussion menu. **Branch** creates a child discussion. **Explore this reply** branches from the selected part of an answer or its first 2,000 characters. Only the excerpt shown in the context preview carries over from the parent. Use **Parent** to go back.

## Adding a guide

The workspace is enabled for paths that receive a guide in `paperReader.prepare`. The default reading map uses the paper's own non-recall sections, reading aids and page references. Section IDs should be stable. Use `method` for the main technique. The existing reader also recognizes a step with a merge lab and otherwise links to the second reading step.

For a custom graphical abstract, edit the following files under `gymhub/board/static/`.

1. In `paper-reader.js` or `paper-guides.json`, pin the reviewed arXiv version and provide the summary, limitations, result and source anchors.
2. In `paper-workspace.js`, add a `diagrams` entry keyed by that exact version. Each node lists a short label, step ID, PDF page, drawing key and plain-language explanation. Keep the source page and step relevant to the same idea. Add trusted static SVG markup to `drawings` for a new icon. Never use markup from an imported paper. If the version or steps no longer match, the reader uses the generic map.
3. For an interactive calculation, add an illustration to `paper-experiments.js`. Keep invented inputs separate from the authors' measurements. The companion captures the current controls when opening a discussion.

## Storage and AI

The workspace shares the existing browser-local paper notebook and account scope. Saved branches, drafts, highlights, pinned references, positions and pane widths stay in this browser. The storage warning indicates when changes can only be kept in memory. The guest transfer flow merges distinct branches and keeps conflicting data available to its owner.

The six roles use the reader's existing model choice and access checks. Switching roles and comparing the local examples make no model requests. **Send to both** sends two requests in order through the existing tutor endpoint. Each receives its own role instructions, the shared question and passage context, and up to four of its own recent exchanges. Notebook text stays out of prompts.

## Verification

Run `python -m pytest -q tests/test_ui.py -k 'paper or guest_sign_in'` with the project's gyms, Playwright and Chromium installed. Set `GYMHUB_UI_CHECKS=required` to fail on missing browsers. For a PDF rendering pass, point `GYMHUB_READER_FIXTURES` at a directory containing the pinned PDF.js build and `pdfs/fa.pdf` and `pdfs/loop.pdf` for the two reviewed versions. Tutor responses are simulated.
