---
name: blind-test
description: Prepares an evaluation where a builder sees the contract and a separate grader checks withheld cases. Use when an example answer could influence the result.
why: A builder with the answer key can fit the examples while missing the underlying requirement.
---

# Blind Test

Separate the public contract, the withheld cases and the grading record. Use synthetic inputs. Keep the expected behavior public and the particular evaluation inputs private.

1. Agree on observable pass conditions and allowed variation. An independent tester prepares cases and expected observations before seeing the candidate. Record the test revision.
2. Give the builder the contract and public examples only. Keep withheld cases, answer keys and prior scores out of the builder’s context.
3. Give a separate grader the candidate, contract, frozen cases and expected observations without the builder’s reasoning. Record observed versus expected behavior and environment for each case.
4. If a case is wrong, preserve its original result. Document the defect, issue a new test revision and rerun all affected candidates on the same revision.

Report any prior exposure. If roles shared a context, call this an open test. Never claim an independent run that did not happen.

## Example

A deduplicator should keep the first record for each ID. Give the builder a simple duplicate. Withhold a separated duplicate whose payload changes. A solution that keeps the last value will return the right count and the wrong record.

For separate sample briefs (public contract, withheld cases, and grading sheet) using a stable sort, see [examples/public-contract.md](examples/public-contract.md), [examples/tester-cases.md](examples/tester-cases.md), and [examples/grading-sheet.md](examples/grading-sheet.md).

## Optional grading history report

Keep fictional result rows as a JSON list, e.g. `[{"candidate":"A","revision":"v1","case":"duplicate","outcome":"fail"}]`. Run `python3 compare_runs.py results.json --revision v2 --case duplicate` from this skill folder (repeat `--case` for each required case).

Comparisons are comparable only if both candidates used the same revision and exact case set. The report also lists candidates lacking the complete requested revision and case set. It retains all original rows and rejects repeated candidate/revision/case combinations instead of overwriting a result; keep repeated runs as distinct records outside this simple one-run-per-revision format. Equal coverage is not proof of successful or independent grading. The tool never changes the history or runs candidates.
