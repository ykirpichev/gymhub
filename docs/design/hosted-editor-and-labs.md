# Hosted OpenCode and visual practice

## Plan

1. Connect the browser editor to the active OpenCode seat. Show the model and run status. Keep the same conversation when opening the editor in a new tab. Keep drafts separate by run during polling and discard them when leaving the page.
2. Build a windshield AR replay and an underwater robot environment. Give each a broken starter, a simulated agent’s proposed changes, a visual replay and repeatable tests. Let learners edit the code and try their own ideas.
3. Rewrite the library descriptions around the problem, the decision and the visible result. Keep the published repository requirements and graders intact.
4. Test real board messages and run controls with a stand-in worker. Play both labs on desktop and mobile, including incorrect fixes and retrying. Check guest access, progress and existing task flows.

## Boundaries

The editor remains offline. The board owns the conversation next to VS Code, using the existing team inbox, role checks, deadline and budget. Only the sponsor can send editor instructions to their hosted run. The model works on its own copy of team main. Unsaved files stay in the editor.

The labs run locally. Their scores are personal practice. Running checks never launches a hosted worker, sends a paid prompt or enters the weekly leaderboard. On accounts with the optional study tutor, sending a question uses the same paid inference as other readings. Each test run uses a fresh sandbox with no board credentials.

## Verification

All four steps are complete locally. The focused test runs passed 184 backend tests and 13 browser tests. Chromium exercised both editors, separate tabs, switching models, guest access, the two labs and existing practice flows. Hosted tests used a stand-in worker. Live inference and production deployment remain untested.
