import argparse
import json


def fails(steps):
    # Fictional state: a configured and opened resource fails on read.
    configured = opened = False
    for step in steps:
        if step == "configure":
            configured = True
        elif step == "open":
            opened = configured
        elif step == "reset":
            configured = opened = False
        elif step == "read" and opened:
            return True
    return False


def reduce_sequence(steps):
    remaining = list(steps)
    if not fails(remaining):
        return None
    index = 0
    while index < len(remaining):
        trial = remaining[:index] + remaining[index + 1:]
        if fails(trial):
            remaining = trial
            # A later removal can make an earlier removal possible.
            index = 0
        else:
            index += 1
    return remaining


def main():
    parser = argparse.ArgumentParser(description="Reduce a fictional ordered failure sequence.")
    parser.add_argument("steps", nargs="+",
                        choices=("configure", "open", "reset", "read", "noise"))
    args = parser.parse_args()
    reduced = reduce_sequence(args.steps)
    print(json.dumps({"reproduces": reduced is not None, "steps": reduced}, indent=2))


if __name__ == "__main__":
    main()
