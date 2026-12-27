# Exercise: a green check after a push

## Timeline

This fictional PR has a single required test check in the exercise. Revision A
and revision B are stand-ins for full commit SHA values. All times use UTC.

| Time | Record |
| --- | --- |
| 10:00 | The PR head is A. Test run 21 starts for A. |
| 10:03 | Run 21 completes successfully for A. |
| 10:04 | A reviewer records a handoff: "Tests passed." |
| 10:05 | A new commit changes the PR head to B. |
| 10:08 | A delayed notification arrives: run 21, revision A, success, completed at 10:03. |
| 10:09 | You read the PR: its head is B. The check history contains run 21 for A, but no result for B. |

## Question

At 10:09, what can you say about the current test check? What would you need
to see before reporting the current revision as passing?

**Control:** change just the 10:05 and 10:09 records: no commit was pushed,
and the PR head at 10:09 is still A. The same delayed notification and check
history are present. How does your answer change?

## Answer

| Evidence | Revision | What it establishes |
| --- | --- | --- |
| Run 21, completed at 10:03 | A | The test check succeeded for A. |
| Handoff, written at 10:04 | Not stated in the note; run 21 identifies A | A historical claim, not a check of B. |
| Notification, delivered at 10:08 | A | The same result; delivery time does not change its revision. |
| PR read at 10:09 | B | B is the current head. There is no matching test result in the supplied history. |

For the main timeline: "At 10:09 UTC, the PR head is B. Run 21 passed for A
at 10:03; the result for B is unverified." Do not call B passed, failed or
pending based on A's result. Read the authoritative check records for B,
matching their full head SHA, and recheck the head before a consequential
action. If a result for B cannot be obtained, report that gap rather than
retrying or merging to find out.

For the control: the current head is still A, so run 21's successful result
does belong to the current revision. Report that check as passed for A rather
than unknown merely because the notification was delayed. This establishes
the status of that check, not approvals, other requirements or permission
to merge. Confirm those separately if they matter to the requested action.
