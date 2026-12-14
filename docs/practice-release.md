# Practice release plan

1. Integrate main through 8af71ce, the study and review changes in PR 293, and the additional board features from hosted-staging. Preserve the public Arena and pilot-only challenge controls. Verify a clean build and record rollback details.
2. Keep the editor and terminal mounted during agent conversations, testing and patch review. Check keyboard, narrow layouts, draft isolation, reconnects and stop controls.
3. Exercise each hosted model separately on Prefix Cache Serving in Practice. Check availability and limits before launch. Record provider and simulated evidence separately, including spend, reservations and teardown.
4. On Home, fit due review, unfinished work and a fresh application into an editable time budget. Give a reason and a way to change each choice.
5. Offer a goal, deadline, constraints and optional placement questions without requiring a model. Preview the session and let learners override recommendations.
6. Reuse stable skill and exercise IDs across plans and courses. Separate first checks, retries, help, unknowns and self-review. Keep history bounded, account-scoped and deletable.

Validate with targeted tests, browser journeys, a fresh checkout and a zero-traffic Cloud Run revision before promotion. Preserve deployed account settings, existing data, grading, worker access and unrelated courses. Verify public routes and compare serving revisions after promotion.

## Evidence and rollout

Use Practice on the pinned Prefix Cache Serving task. The operator asked about UTF-8 streaming and assigned only the stream card. Each separate staging session had a ten-minute runtime, a $3 inference ceiling and a $4 attempt ceiling. The staging service, provider, worker and verifier were live. This trial used the operator interface. Browser interaction and the two-agent correction and approval journey use controlled fixtures.

| Model | Provider calls | Inference | Estimated total including compute | Observed duration |
| --- | ---: | ---: | ---: | ---: |
| DeepSeek V4.1 Flash 1017 | 25 | $0.02196 | $0.05675 | 141 s |
| Kimi K3.1 Pro | 15 | $0.12931 | $0.15573 | 108 s |

Each agent replied, changed only `serve/stream.py`, passed the streaming component and waited for human review. Both attempts were stopped without merging or submitting. Cleanup completed and outstanding reservations returned to zero. This is one scoped trial per model. It does not establish full-task correctness, comparative model quality or an invoice amount.

Goals, placement and first-check history live in the current browser profile, scoped to a member or guest. Removing a goal leaves check history intact. Clear that history under the skill map’s “How levels work”. Server-side independent checks and delayed mastery are separate from the checklist. No model call is needed to create a session.

Build the board and worker surface from the same release, retaining the production course bundles and runtime settings. Confirm the pinned previous images, keep existing tags, check candidates at zero traffic, then switch the worker surface followed by the board. Verify the public guest journey, study page, asset hashes and access restrictions again. To roll back, route the board to its captured prior revision, then restore the worker revision. Preserve existing secrets, pilot lists and stored attempts throughout.
