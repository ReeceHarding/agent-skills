"""Compare two small CSV parsers against one fictional, known-answer fixture."""

import csv
import io
from pathlib import Path

FIXTURE = Path(__file__).with_name("quoted-cells.csv")
# The contract is three logical rows including the header, each with three fields.
EXPECTED = [
    ["item", "note", "status"],
    ["paper", "blue, green", "ready"],
    ["lamp", "top\nshelf", ""],
]


def compare(path):
    # Read the same file once, preserving newline characters inside fields.
    with path.open(encoding="utf-8", newline="") as source:
        text = source.read()
    shortcut = [line.split(",") for line in text.splitlines()]
    standard = list(csv.reader(io.StringIO(text, newline="")))
    return shortcut, standard


def main(path=FIXTURE):
    shortcut, standard = compare(path)
    for name, rows in (("comma split", shortcut), ("csv.reader", standard)):
        print("{}: {} rows (including header); matches expected: {}".format(
            name, len(rows), rows == EXPECTED))
        print(repr(rows))
    # Success requires the good route to pass and the negative control to fail.
    return 0 if standard == EXPECTED and shortcut != EXPECTED else 1


if __name__ == "__main__":
    raise SystemExit(main())
