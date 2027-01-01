# Exploring a paper

Paper links and **Continue reading** open the **Reading companion** for every paper in the catalog, including new imports and guest visits. The last selected chapter is remembered per account and PDF version in this browser. Older links such as `#/papers/flash-attention/understand/problem` also open the companion. Links to notebook entries and later exercises still open their targets.

Choose **Guide** to work through five questions on any of the 103 bundled papers. For imported papers, any opening prediction appears when you choose **Guide**. Each **Next** button records progress. The two checks are optional. **Finish reading** reveals practice or related papers.

The opening describes a concrete problem. The next question works through one example with adjustable inputs. Try `#/papers/superart/understand/method` to rotate a hinge or `#/papers/streamjit/understand/method` to explore duplicate alerts. Follow the calculations one at a time and try the optional question with a changed input. The guide remembers your settings. **Reset** restores the starting example.

The remaining questions connect the example to the method, show the authors’ measurements and explain the limits of the comparison. The chart always shows the published results. **Read the full explanation** opens the longer section when available.

Select a dotted term or highlight text and choose **Explain** for local help. **Ask about this step** opens a conversation with worked examples for the current question. Select a suggestion to draft a question, then edit it before sending. In the guide, a question about a PDF selection includes the open guide step. Page buttons under a reply link to pages the tutor cites from the supplied context. The notebook holds saved discussions, assistant roles and comparison controls. Conversations retain the inputs used when they started. Opening a discussion does not send a question.

## Choosing the next paper

**Up next** on Home and Papers offers a primary read and up to two alternatives. Each suggestion explains the connection and shows the estimated reading time. Saved papers, unfinished guides, recent reading and missed predictions influence the order. The queue uses the public catalog and skips completed papers. It makes no tutor requests.

Choose **Finish reading** at the bottom of the companion or the end of the guide to see a follow-up. Finishing in the companion leaves guide steps and exercises untouched. For example, after FlashAttention the reader suggests StrideKV when it’s available and unread.

**Remind me tomorrow** saves a reminder in this browser. Starting on the next local calendar day, a dot appears on Papers and the paper moves to the front of Up next. Opening the paper or dismissing the reminder clears it. Guests and signed-in readers have separate reminders. Choosing to keep guest work at sign-in also transfers reminders.

For an alert while GymHub is closed, choose **Add to calendar** and import the event. It starts at 9 AM local time and links to the paper. Manage the imported event separately in your calendar.

## Weekly reading goal

On Home, in Papers or after finishing a paper, choose a weekly target of one to seven papers. The default is three. Choose **No goal** to keep your reading history without a target. Your practice-days goal is separate.

The progress bar counts different papers finished since Monday in your local time zone. Complete the guide or select **Finish reading** in the companion. Opening a paper, saving it or making a prediction alone earns no credit. Restarting a guide keeps the previous finish in your history. Reading the same paper twice in one week counts once.

Expand **Reading history** to see titles and dates for this week and the previous three weeks. The target carries over on Monday. Only completions with a recorded date count. Your browser keeps separate progress for guests and members. Choosing to keep guest work combines the histories and keeps any goal you already chose on your account.

## Weekly email reminders

On [boards with email enabled](../self-hosting.md#weekly-reading-emails), sign in with Google and open **Weekly email reminders** under your reading goal. Choose a day and select **Turn on weekly emails**. This is separate from **Remind me tomorrow**. Both start off.

Around 9 AM on your chosen day, GymHub emails a link to your next paper and the number of papers left to reach your goal. With **No goal**, you just get the recommendation. GymHub skips the email if you have met your goal or have no recommendation.

Only the browser you choose updates the recommendation, goal and weekly count when Up next loads or changes. Your reading history stays local. On another device or after clearing storage, choose **Use this browser** to switch. The schedule uses the time zone shown when you save it. To stop, choose **Turn off weekly emails** in Up next or Settings, or follow the stop link in any current reminder and confirm.

## Reading by chapter

Choose **Companion** or open `#/papers/flash-attention/chapters` to read the original PDF beside its outline and AI summaries. Choose a heading to go to its position in the paper.

On desktop, choose **Hide companion** in the PDF toolbar to expand the paper. Toggle **Outline** separately for a full-width page. **Show companion** restores the split and your open discussion. Your browser remembers which panels you left open for each paper. Asking about a PDF selection temporarily opens the companion without changing that preference.

On a phone, choose a chapter from the list and tap its heading to open the PDF. Choose **Guide** to return to the guided questions.

The heading identifies the models used for this PDF revision. Luna writes and checks summaries in two passes by default. For the ten selected papers, Astra writes summaries and Sol checks each draft against the same PDF excerpts. Long sections use sampled text, so check the original for details. Reading summaries needs no tutor access and makes no model request. Follow-up questions still use your chosen tutor and normal limits.

Before the [offline publisher](../../papers/import/README.md#shared-chapter-summaries) runs, FlashAttention v2 and LoopServe v1 retain their earlier bundled summaries. Other chapters show their headings until a summary passes review. When bookmarks are missing, the reader matches named PDF destinations to printed headings before falling back to page numbers.

**Reading companion** keeps answers under the summary that prompted them. Select PDF text and choose **Ask**, or choose **Explain** and then **Ask about this passage**. The question opens under the section containing the selection, with the selected text and the section summary as context. You can edit the question before sending it. Open the suggested question under a main FlashAttention or LoopServe heading for an instant worked explanation. In FlashAttention chapter 3, the two bars show why scaling the weights leaves each token’s share unchanged. **Try in Code** uses the same weights.

With tutor access, choose **Ask** under a chapter, or highlight a phrase in its summary and choose **Ask about selection** to quote it in the draft. **What gets shared** shows the source excerpts, summary and example inputs. Send the question when ready. Close the conversation to leave a draft or reply count beside the summary. Each set of example inputs keeps its own discussion.

**Code** runs the guide's example in an isolated browser worker. Change an input and run again to see the two results together. The toy FlashAttention comparison checks agreement of the outputs. For performance experiments, use the separate claim lab below.

## FlashAttention

The final question in `#/papers/flash-attention` separates attention timing in Figure 2 from the whole-model result in Table 2. Finishing the guide reveals the CPU exercise and other practice links.

Use the arrows under the three-token diagram to compare the two implementations. The next section follows the first row with values 2, 6 and 10. Changing the weight of 10 updates the table, both ways of computing the output, the symbol definitions and the backward pass. Expand the derivation to follow Algorithm 1. The optional challenge uses a separate row.

**Rerun a claim yourself** in the last section tests three claims with `flash_claim.py`, a NumPy program that also runs in a terminal. The browser runs it in the scratchpad's isolated Python worker.

- The program measures, words the verdict and writes the recipe. The page (`claim-lab.js`) only displays the report, so both places agree.
- Every claim is labeled as an algorithm check or an adapted experiment, with a table of differences from the paper. CPU timings never count for or against the paper's GPU numbers.
- A match on the output counts only if the same input exposes the faulty merges. Try averaging tile outputs with equal scores and 1,024 tokens. All eight tiles have the same mass, so the faulty average passes. Change to 300 tokens. The final 44 tokens now get as much influence as either group of 128, exposing the error.
- Run a claim again to compare settings, verdicts and measurements side by side. Each claim keeps its last completed result in memory while the reader is open. Stopped and failed runs leave it intact. Copy either recipe before leaving the reader.
- The timing test first checks that dense and tiled float32 outputs agree within an absolute tolerance of 0.00001. A mismatch or nonfinite result stops the benchmark. The recipe lists all nine CPU measurements per implementation after two warm-up runs. It also includes the baseline, tile size, merge, versions, program hash and rerun command. Keep names, paths and host names out of it.

To add a claim lab to another paper, write a program with the same `run`, `revision` and `as_text` functions and pass its claims and controls to the page.

Run `python -m pytest -q tests/test_flash_claim.py`. To run the program in the browser for real, point `GYMHUB_PYODIDE` at a folder with the pinned Pyodide build and NumPy, then run `node tests/ui/check_claim_lab.cjs gymhub/board/static '{}'`.

## Reading with an agent

`#/papers/read/<arXiv id>` opens any arXiv paper next to an agent that has read all of it. No guide has to exist. The reader picks a goal and says what they know, and gets three to five ideas tied to passages. Each idea has an explanation, then a question to answer from their own head. The agent names one gap and asks a smaller question until they have it. Unfinished ideas stay marked in the plan, and after a day the plan offers to recall a finished one from memory.

- **Questions** can be asked at any point, with or without selected text. They stay with the idea they were asked in.
- **Sources** open the PDF at the quoted words. The board looks up every quote in the page text. One it cannot find goes back to the agent once, then shows with a question mark.
- **Numbers** that are not printed in the paper must come from the `calculate` tool, which evaluates arithmetic only. The calculation is one click away.
- **Evidence** runs three agents that do not see each other's work, then an editor who can only use their verified findings. The result is stored per paper version and shared. It contains nothing a reader wrote.

The session is kept in the browser under `gymhub-paper-agent:<user>:<version>`. Limits: the member's AI budget, `GYMHUB_PAPER_AGENT_PER_DAY` requests (80), three new evidence checks a day, and a cost ceiling per request.

## Source viewer

On desktop the guide opens alongside the original PDF. The PDF scrolls continuously. Open a section to follow its source. The viewer shows the full page width so figures and captions stay together. In panes under 480 pixels wide it magnifies the cited region or text column. Use **Zoom** and **Fit** to override automatic sizing. **Pin** stops automatic jumps while explicit citations and the page field still navigate. The arrows beside the page number retrace PDF locations. **PDF** hides or reopens the source. The reader remembers this choice for each paper.

The bar above the PDF walks through the passages of the open step, in citation order. The right arrow highlights the following passage and marks its citation in the guide. Below 600 pixels the PDF stays closed until the reader taps a citation or **PDF**.

Each pane scrolls separately. Drag the divider or use the arrow keys to resize it. Home restores the default split. Below 800 pixels the PDF sits above the guide and the divider moves vertically. At 1,000 pixels and up, **Ask about this step** replaces the guide beside the PDF. Closing the discussion returns to the same guide step. The PDF keeps its width. On smaller screens the discussion opens over the reader.

The PDF loads directly from arXiv using the pinned PDF.js build. `paper-scroll.js` renders visible pages and adjacent pages, keeping original page margins on reviewed papers to stabilize jumps. Saved positions use a page and a fractional offset so resizing and zooming keep the same passage in view. The guide remains usable if the PDF cannot load.

Pinned discussions appear first in the saved discussion menu. **Branch** creates a child discussion. **Explore this reply** branches from the selected part of an answer or its first 2,000 characters. Only the excerpt shown in the context preview carries over from the parent. Use **Parent** to go back.

## Adding a guide

New imports without reviewed teaching notes keep the existing reading modes, source map and checks. To add a reviewed guide, edit the files under `gymhub/board/static/`.

1. In `paper-guides.json`, pin the reviewed arXiv version. Include the comparison, limitations, takeaway, exact result excerpt and anchors for the linked PDF passages.
2. Add a worked example to `paper-experiments.js`. Define the controls, numerical outputs and equivalent Python. Each calculation row needs one short explanation in `steps`.
3. In `paper-stories.js`, match the path ID and PDF version. Write the opening question, situation, problem, insight and a question about what the method changes. Choose the relevant terms and provide any missing plain-language definitions in `paper-lessons.js`.
4. Choose a picture from `paper-illustrations.js` and write one formula per calculation row. Formulas display substituted inputs and never run as code. Check the starting example and the extremes against the question and diagram.
5. Keep the section IDs stable for progress and notes. The reviewed guide presents `problem`, `method`, `new`, `results` and `recall` in that order. BiSeek and LoopServe have custom diagrams. FlashAttention defines its own steps in `flash-reader.js`.

## Storage and AI

The workspace shares the existing browser-local paper notebook and account scope. Saved branches, drafts, highlights, pinned references, positions and pane widths stay in this browser. The storage warning indicates when changes can only be kept in memory. The guest transfer flow merges distinct branches and keeps conflicting data available to its owner.

The six roles use the reader's existing model choice and access checks. Switching roles and comparing the local examples make no model requests. **Send to both** sends two requests in order through the existing tutor endpoint. Each receives its own role instructions, the shared question and passage context, and up to four of its own recent exchanges. Notebook text stays out of prompts.

## Verification

Run `python -m pytest -q tests/test_ui.py -k 'paper or guest_sign_in'` with the project's gyms, Playwright and Chromium installed. Set `GYMHUB_UI_CHECKS=required` to fail on missing browsers. For a PDF rendering pass, point `GYMHUB_READER_FIXTURES` at a directory containing the pinned PDF.js build and `pdfs/fa.pdf` and `pdfs/loop.pdf` for the two reviewed versions. For the other 68 PDFs, set `GYMHUB_CATALOG_FIXTURES` to a directory with the same PDF.js build and `pdfs/<version>.pdf` for each catalog entry. The catalog test exercises every input combination for the shared illustrations even without PDF fixtures. Tutor responses are simulated.
