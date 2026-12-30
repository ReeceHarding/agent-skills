"""Check completion claims against explicit observations in two local JSON files."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

STAGES = ("preparation", "attempt", "receipt", "verified")
FIELDS = ("outcome", "target", "revision")


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def triples(rows, label):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{label} must be a nonempty list")
    keys = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(FIELDS) or not all(nonblank(row[k]) for k in FIELDS):
            raise ValueError(f"{label} needs nonempty strings for outcome, target and revision")
        keys.append(tuple(row[k] for k in FIELDS))
    if len(set(keys)) != len(keys):
        raise ValueError(f"duplicate outcome, target and revision in {label}")
    return keys


def check(tasks, observations):
    requested = triples(tasks, "tasks")
    if not isinstance(observations, list):
        raise ValueError("observations must be a list")
    seen = set()
    index = defaultdict(list)
    for record in observations:
        if not isinstance(record, dict) or set(record) != {"id", "stage", "covers"}:
            raise ValueError("each observation needs id, stage and covers")
        name, stage = record["id"], record["stage"]
        if not nonblank(name) or name in seen:
            raise ValueError("invalid or duplicate observation ID")
        seen.add(name)
        if stage not in STAGES:
            raise ValueError(f"unknown stage in {name}")
        for outcome, target, revision in triples(record["covers"], f"{name} covers"):
            index[outcome, target].append((revision, stage, name))

    report = []
    for outcome, target, revision in requested:
        current = defaultdict(list)
        other = []
        for rev, stage, name in index[outcome, target]:
            if rev == revision:
                current[stage].append(name)
            else:
                other.append({"id": name, "stage": stage, "revision": rev})
        status = "revision_mismatch" if other else "missing"
        evidence = []
        # Neither observation order nor a result on another version establishes success.
        for stage in reversed(STAGES):
            if current[stage]:
                evidence = current[stage]
                status = stage if stage == "verified" else stage + "_only"
                break
        report.append(dict(outcome=outcome, target=target, revision=revision,
                           status=status, evidence=evidence, other_revisions=other))
    return report


def unique_fields(pairs):
    # A second "stage" must not silently overwrite the first.
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path)
    parser.add_argument("observations", type=Path)
    args = parser.parse_args()
    try:
        report = check(*(json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
                         for p in (args.tasks, args.observations)))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return 0 if all(row["status"] == "verified" for row in report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
