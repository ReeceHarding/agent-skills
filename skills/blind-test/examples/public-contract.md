# Builder Brief: Public Contract (Stable Sort)

> **Practice example only.** Replace these published examples and withheld cases before running a real blind evaluation.

Implement `sort_by_priority(records)` returning a new list ordered by ascending integer `priority`.

## Rules

- Input: list of dicts, each with `"id"` (string) and `"priority"` (integer).
- Output: a new list sorted by `"priority"` ascending (do not mutate the input list).
- **Tie rule (stability):** when two records have the same `"priority"`, keep them in their **original input order**.

## Public example

```python
sort_by_priority([
    {"id": "x", "priority": 2},
    {"id": "y", "priority": 1},
])
# Expected:
[{"id": "y", "priority": 1}, {"id": "x", "priority": 2}]
```

Do not include withheld test inputs or expected tie-case rows in this brief.
