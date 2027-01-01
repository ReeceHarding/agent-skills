"""Shortlist tasks from a JSON snapshot on standard input, without network access."""

from __future__ import annotations

import json
import sys

FIELDS = ("id", "title", "repo_url", "acceptance_criteria")
MAX_BYTES = 1_048_576


def select(rows: list[object]) -> list[dict[str, str]]:
    """Preserve feed order and ignore ambiguous, repeated or incomplete tasks."""
    matches: list[dict[str, str]] = []
    seen: set[str] = set()
    for row in rows[:5]:
        if not isinstance(row, dict) or row.get("status") != "open":
            continue
        if row.get("blocked") is not False or row.get("check_pr_number") is not None:
            continue
        if not all(isinstance(row.get(k), str) and row[k].strip() for k in FIELDS):
            continue
        task = {k: row[k].strip() for k in FIELDS}
        if task["id"] in seen:
            continue
        seen.add(task["id"])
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
