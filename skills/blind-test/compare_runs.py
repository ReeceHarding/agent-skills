import argparse
from itertools import combinations
import json
from pathlib import Path


def report(rows, revision, required):
    if not isinstance(rows, list):
        raise ValueError("expected a list of result rows")
    if not isinstance(revision, str) or not revision.strip():
        raise ValueError("target revision must be nonempty")
    if not isinstance(required, list) or any(not isinstance(c, str) or not c.strip() for c in required):
        raise ValueError("required case IDs must be nonempty strings")
    if not required or len(required) != len(set(required)):
        raise ValueError("required case IDs must be unique and nonempty")
    runs = {}
    for row in rows:
        fields = ("candidate", "revision", "case", "outcome")
        if not isinstance(row, dict) or any(not isinstance(row.get(k), str) or not row[k].strip() for k in fields):
            raise ValueError("result rows require " + ", ".join(fields))
        key = row["candidate"], row["revision"]
        cases = runs.setdefault(key, {})
        if row["case"] in cases:
            raise ValueError("duplicate result row; preserve separate runs rather than overwrite")
        cases[row["case"]] = row["outcome"]
    comparisons = []
    for (candidate_a, rev_a), (candidate_b, rev_b) in combinations(sorted(runs), 2):
        if candidate_a != candidate_b:
            comparisons.append({"left": [candidate_a, rev_a], "right": [candidate_b, rev_b],
                                "comparable": rev_a == rev_b and runs[candidate_a, rev_a].keys() == runs[candidate_b, rev_b].keys()})
    candidates = sorted({candidate for candidate, _ in runs})
    needed = [candidate for candidate in candidates
              if not set(required) <= runs.get((candidate, revision), {}).keys()]
    return {"comparisons": comparisons, "needs_rerun": needed, "history": rows}


def main():
    parser = argparse.ArgumentParser(description="Compare fictional grading records without changing history.")
    parser.add_argument("results", type=Path)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--case", action="append", required=True)
    args = parser.parse_args()
    try:
        result = report(json.loads(args.results.read_text(encoding="utf-8")), args.revision, args.case)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
