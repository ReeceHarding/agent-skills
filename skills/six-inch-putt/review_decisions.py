import argparse
from datetime import date
import json
from pathlib import Path


def parse_date(value):
    if not isinstance(value, str):
        raise ValueError("date must be YYYY-MM-DD")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("date must be YYYY-MM-DD")
    return parsed


def due_decisions(records, as_of):
    if not isinstance(records, list):
        raise ValueError("expected a list of decision records")
    due = []
    seen = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("expected a decision object")
        fields = ("id", "choice", "evidence", "trigger", "review_on")
        if any(not isinstance(record.get(k), str) or not record[k].strip() for k in fields):
            raise ValueError("decision requires " + ", ".join(fields))
        if record["id"] in seen:
            raise ValueError("duplicate decision ID: " + record["id"])
        seen.add(record["id"])
        status = record.get("status", "active")
        if status not in ("active", "superseded"):
            raise ValueError("unknown decision status")
        review_on = parse_date(record["review_on"])
        if status == "active" and review_on <= as_of:
            due.append({k: record[k] for k in fields})
    return sorted(due, key=lambda r: (r["review_on"], r["id"]))


def main():
    parser = argparse.ArgumentParser(description="List decisions due for review; never edit records.")
    parser.add_argument("records", type=Path)
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args()
    try:
        records = json.loads(args.records.read_text(encoding="utf-8"))
        result = due_decisions(records, parse_date(args.as_of))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
