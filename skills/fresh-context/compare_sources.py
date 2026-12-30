import argparse
import json
from pathlib import Path


def index(rows):
    if not isinstance(rows, list):
        raise ValueError("expected a list of source records")
    indexed = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("expected a source object")
        source = row.get("source")
        revision = row.get("revision")
        decisions = row.get("decisions", [])
        if not isinstance(source, str) or not source.strip() or source in indexed:
            raise ValueError("invalid or repeated source ID")
        if revision is not None and (not isinstance(revision, str) or not revision.strip()):
            raise ValueError("revision must be a nonempty string or null")
        if not isinstance(decisions, list) or any(not isinstance(d, str) or not d.strip() for d in decisions):
            raise ValueError("decisions must be a list of nonempty IDs")
        indexed[source] = (revision, set(decisions))
    return indexed


def compare(reviewed, observed):
    before, after = index(reviewed), index(observed)
    result = {"changed": [], "missing": [], "new": [], "unknown": [], "affected_decisions": []}
    affected = set()
    for source in sorted(before.keys() | after.keys()):
        if source not in before:
            result["new"].append(source)
            continue
        revision, decisions = before[source]
        if source not in after:
            kind = "missing"
        elif revision is None or after[source][0] is None:
            kind = "unknown"
        elif revision != after[source][0]:
            kind = "changed"
        else:
            continue
        result[kind].append(source)
        affected.update(decisions)
    result["affected_decisions"] = sorted(affected)
    return result


def main():
    parser = argparse.ArgumentParser(description="Compare local source revisions without fetching sources.")
    parser.add_argument("reviewed", type=Path)
    parser.add_argument("observed", type=Path)
    args = parser.parse_args()
    try:
        result = compare(*(json.loads(p.read_text(encoding="utf-8"))
                           for p in (args.reviewed, args.observed)))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
