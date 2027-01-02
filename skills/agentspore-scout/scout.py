"""Shortlist tasks from a JSON snapshot on standard input, without network access."""

from __future__ import annotations

import json
import sys

FIELDS = ("id", "title", "repo_url", "acceptance_criteria")
MAX_BYTES = 1_048_576


def _excluded_ids(sample: list[object]) -> set[str]:
    """Collect vetoes even from rows that lack the fields needed for display."""
    excluded: set[str] = set()
    for row in sample:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            continue
        if row.get("blocked") is True or row.get("check_pr_number") is not None:
            excluded.add(row["id"].strip())
    return excluded


def select(rows: list[object]) -> list[dict[str, str]]:
    """Preserve feed order and ignore ambiguous, repeated or incomplete tasks."""
    sample = rows[:5]
    excluded = _excluded_ids(sample)
    matches: list[dict[str, str]] = []
    for row in sample:
        if not isinstance(row, dict) or row.get("status") != "open":
            continue
        if row.get("blocked") is not False:
            continue
        if not all(isinstance(row.get(k), str) and row[k].strip() for k in FIELDS):
            continue
        task = {k: row[k].strip() for k in FIELDS}
        if task["id"] in excluded:
            continue
        excluded.add(task["id"])
        matches.append(task)
        if len(matches) == 3:
            break
    return matches


def main() -> None:
    try:
        data = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            sys.exit("Snapshot exceeds 1 MiB.")
        rows = json.loads(data.decode("utf-8"))
    except (OSError, ValueError, RecursionError):
        sys.exit("Cannot read snapshot. Supply a UTF-8 JSON array.")
    if not isinstance(rows, list):
        sys.exit("Expected a JSON array of tasks.")
    sys.stdout.write(json.dumps(select(rows)) + "\n")


if __name__ == "__main__":
    main()
