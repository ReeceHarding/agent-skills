# Tester Brief: Withheld Cases (Revision `r1`)

> **Keep out of the builder's context.** Practice example only — replace these rows for any real blind evaluation.

## Case 1 — Equal-priority tie preservation

Input:

```python
[
    {"id": "first", "priority": 2},
    {"id": "solo", "priority": 1},
    {"id": "second", "priority": 2},
    {"id": "third", "priority": 2},
]
```

Expected output:

```python
[
    {"id": "solo", "priority": 1},
    {"id": "first", "priority": 2},
    {"id": "second", "priority": 2},
    {"id": "third", "priority": 2},
]
```

## Case 2 — Input immutability

Verify the input list passed to `sort_by_priority` still has its original order after the call returns.
