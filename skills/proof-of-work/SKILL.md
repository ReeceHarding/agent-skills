---
name: proof-of-work
description: Checks a completion claim against the original request and observable results. Use before closing an issue or handing work to another agent after a partial run.
why: A successful command can leave the requested outcome unfinished.
---

# Proof of Work

Recover the original request and any changes to it. Split distinct outcomes into rows. For each row identify the target, acceptance condition, observation and remaining gap.

Distinguish preparation, attempt, receipt and verified effect. Match evidence to this target and version. A command log can prove an attempt. A fresh read of the resulting artifact can show whether the intended change survived. Use authorized observations only.

If the outcome is ambiguous, reconcile it before repeating an action. If an outcome is no longer needed, cite the instruction that changed the request. Keep the other rows open until each has evidence.

Return a concise handoff with completed results and their evidence, unresolved rows and the next safe check. Leave issue state unchanged unless the user authorized changing it.

## Example

The request covers a CSV and a chart. The file contains all expected IDs, but the chart still names yesterday’s export. Report the CSV as verified and the chart as pending. Inspect its input reference before regenerating anything.

For a worked row-count vs. full-row reconciliation using fictional CSVs, see [examples/reconciliation.md](examples/reconciliation.md).

## Optional local check

From this folder, run `python3 check_handoff.py examples/tasks.json examples/observations.json` with Python 3.9 or newer. The [fictional tasks](examples/tasks.json) claim five outcomes. The [observations](examples/observations.json) verify two. The chart has an attempt for its labels, a receipt for a different revision of its source and no evidence for its legend.

- Enter each claim as an object with exactly three nonblank strings, `outcome`, `target` and `revision`. Put the objects in a nonempty JSON array without duplicate triples.
- In a separate JSON array, give each observation a unique string `id`, a `stage` and a nonempty `covers` array. List the exact triples it supports. A shared read-back can cover several outcomes only if each one is listed.
- Read the report in task order. The strongest matching stage wins, from `preparation` through `attempt` and `receipt` to `verified`. Only the last counts as complete. `evidence` lists the IDs for that stage. Revisions are exact labels with no assumed order. Check `other_revisions` separately.

The example exits 1 for open claims. Exit 0 means every claim has matching verification. Exit 2 means invalid input. The checker trusts the supplied stages. It reads only the two files, prints JSON on valid input and never opens targets or updates issues. Inspect the observations before relying on their labels.
