import argparse
import json
from pathlib import Path


def index(rows):
    if not isinstance(rows, list):
        raise ValueError("observations must be a list")
    indexed = {}
    for row in rows:
        if not isinstance(row, dict) or "result" not in row:
            raise ValueError("each observation must contain case and result")
        case = row.get("case")
        if not isinstance(case, str) or not case.strip() or case in indexed:
            raise ValueError("invalid or duplicate case ID")
        indexed[case] = row["result"]
    return indexed


def compare(required, left, right):
    if not isinstance(required, list) or any(not isinstance(c, str) or not c.strip() for c in required):
        raise ValueError("required cases must be a list of IDs")
    if len(set(required)) != len(required):
        raise ValueError("duplicate required case ID")
    a, b = index(left), index(right)
    cases = set(required)
    shared = cases & a.keys() & b.keys()
    # Canonical JSON distinguishes booleans from numbers, and ignores key order.
    mismatches = [case for case in sorted(shared)
                  if json.dumps(a[case], sort_keys=True) != json.dumps(b[case], sort_keys=True)]
    missing_left, missing_right = sorted(cases - a.keys()), sorted(cases - b.keys())
    return {"missing_left": missing_left, "missing_right": missing_right,
            "mismatches": mismatches, "extra_left": sorted(a.keys() - cases),
            "extra_right": sorted(b.keys() - cases),
            "complete_tie": bool(cases) and not (missing_left or missing_right or mismatches)}


def main():
    parser = argparse.ArgumentParser(description="Compare recorded results; never execute candidates.")
    for name in ("required", "left", "right"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        result = compare(*(json.loads(p.read_text(encoding="utf-8"))
                           for p in (args.required, args.left, args.right)))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
