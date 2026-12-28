# Grading Sheet (Revision `r1`)

> **Practice example only.** Record observed vs. expected output without copying the builder's reasoning.

## Faulty candidate example (passes public example, fails withheld tie test)

```python
def sort_by_priority(records):
    # Bug: sorting by (priority, -index) orders keys correctly but reverses ties.
    indexed = list(enumerate(records))
    indexed.sort(key=lambda pair: (pair[1]["priority"], -pair[0]))
    return [row for _, row in indexed]
```

## Recorded results

| Case | Expected | Observed | Pass? |
| --- | --- | --- | --- |
| Public example | `["y", "x"]` | `["y", "x"]` | Yes |
| Withheld Case 1 (ties) | `["solo", "first", "second", "third"]` | `["solo", "third", "second", "first"]` | **No** |
| Withheld Case 2 (immutability) | Input unchanged | Input unchanged | Yes |

The faulty implementation passes the public example because it contains no ties, yet fails the withheld tie case by reversing equal-priority items.
