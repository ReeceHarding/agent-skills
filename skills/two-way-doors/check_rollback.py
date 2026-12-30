import argparse
import json
from pathlib import Path

MISSING = object()


def same(left, right):
    # JSON booleans and numbers must not compare equal accidentally.
    return type(left) is type(right) and left == right


def compare(start, applied, current):
    for snapshot in (start, applied, current):
        if not isinstance(snapshot, dict) or any(isinstance(v, (dict, list)) for v in snapshot.values()):
            raise ValueError("each snapshot must be a flat JSON object")
    result = {"restorable": [], "conflicts": [], "already_restored": []}
    for key in sorted(start.keys() | applied.keys()):
        before, after, now = (snapshot.get(key, MISSING) for snapshot in (start, applied, current))
        if same(before, after):
            continue
        if same(now, before):
            result["already_restored"].append(key)
        elif same(now, after):
            result["restorable"].append(key)
        else:
            result["conflicts"].append(key)
    return result


def main():
    parser = argparse.ArgumentParser(description="Compare snapshots without applying a rollback.")
    for name in ("start", "applied", "current"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        snapshots = [json.loads(p.read_text(encoding="utf-8"))
                     for p in (args.start, args.applied, args.current)]
        result = compare(*snapshots)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
