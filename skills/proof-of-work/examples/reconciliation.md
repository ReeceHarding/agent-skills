# Reconciliation Exercise: Matching Row Counts

All data in this folder is fictional.

## Files

- `source.csv` — expected 4 data rows (`ORD-01` through `ORD-04`).
- `export.csv` — export returned exit code `0` and 4 data rows, matching the expected row count.
- `exact-match.csv` — control export that matches `source.csv` row for row.

## Worked reconciliation (`source.csv` vs `export.csv`)

Checking row count alone reports `4 == 4` and hides three defects. Diffing by primary key (`id`) and full row value finds:

| Row / ID | Status | Detail |
| --- | --- | --- |
| `ORD-01` | Verified | Exact match (`widget,2`). |
| `ORD-02` | Duplicate | Appears twice in `export.csv`. |
| `ORD-03` | Missing | Present in `source.csv` (`cable,5`), absent from `export.csv`. |
| `ORD-04` | Changed | `qty` is `3` in `source.csv` and `9` in `export.csv`. |

### What can be marked complete

- **Verified complete:** only `ORD-01` (exact value match, single occurrence).
- **Still open:** `ORD-02` (deduplicate), `ORD-03` (missing record), and `ORD-04` (value mismatch).
- **Control check:** comparing `source.csv` against `exact-match.csv` yields zero missing IDs, zero duplicates, and zero changed values, confirming the full-row diff passes on clean data.

*(Re-delivery and retry logic are intentionally outside this exercise.)*
