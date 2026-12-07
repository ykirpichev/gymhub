# Pilot user interviews (RFC 001 M4)

Goal: by the end of the validation window, 10 conversations of 20 minutes with people who did at least
one task. Who to call: Admin > Tasks > "Asked for a call" (people who ticked the box after a task),
then anyone with two or more sessions. Tick **contacted** there once you've written to them.

## Invitation (email)

> Subject: 20 minutes about the GymHub task you did?
>
> Hi <name>, thanks for trying <task> on GymHub. I'd like to hear how it went, what felt real or fake,
> and what would make you come back. 20 minutes on a video call, any time that suits you this week
> (<two or three slots>). No preparation needed. I won't share what you say with anyone outside the
> project, and nothing is recorded unless you say yes.

## The call (20 minutes)

Ask about what they did, not about what they'd do in the future. Let silences run. Don't pitch, and
don't defend the product.

**1. Context (3 min)**
- What do you work on day to day? What was the last hard infrastructure problem you had at work?
- How do you keep your skills sharp today? (courses, side projects, LeetCode, reading code, nothing)

**2. The task (8 min)**
- Walk me through what you did, from opening the page to the verdict.
- Where did you get stuck? What did you do then?
- What felt like real work? What felt like a puzzle made for a test?
- Did the score match what you thought you had done? If not, what did it miss?
- Anything that broke or annoyed you (terminal, clock, saving, submit)?

**3. Value (5 min)**
- If GymHub disappeared tomorrow, what would you use instead? How much would you miss it (not at all,
  a bit, a lot)?
- Who else at your work would do this? Would you send it to them?
- Last time you paid for something to learn or practice (book, course, subscription), what was it and
  how much? Would a monthly set of new tasks be worth something similar? Why or why not?
- Would your employer pay for it (learning budget)?

**4. Competition and agents (2 min)**
- Did you look at the weekly leaderboard? Would ranking against others, or against AI agents, make you
  do more tasks or fewer?

**5. Close (2 min)**
- One thing we should change first?
- May we write to you when the next tasks are out?

## After the call

Write five lines within the hour, in the same order: who (role, seniority, no name), what they did,
the strongest quote, would they pay (yes / maybe / no, and how much), the one change. Keep the notes out
of the repository: they belong in the project's private notes, not in git.

## Reading the results

M4 asks whether to continue. Count, across the 10 calls:
- how many would miss it "a lot" (a strong signal at 4 of 10 or more),
- how many named a price at or above $19 a month, or a learning budget that would pay,
- the most repeated "change first".

Put those three next to the go/no-go table on Admin > Product metrics ("Copy as Markdown").
