#!/bin/sh
# Run every skill's tests (or one: scripts/test.sh reread-gate). CI runs this same script.
cd "$(dirname "$0")/.." || exit 1
for skill in skills/${1:-*}; do
  [ -f "$skill/README.md" ] || { echo "$skill: missing README.md" >&2; exit 1; }
  [ -d "$skill/tests" ] || { echo "$skill: missing tests/" >&2; exit 1; }
  echo "== $skill"
  (cd "$skill" && PYTHONDONTWRITEBYTECODE=1 "${PYTHON:-python3}" -m unittest discover) || exit 1
done
