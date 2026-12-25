#!/bin/sh
# Check every skill's shape, then run whatever Python tests exist. CI runs the same two steps.
cd "$(dirname "$0")/.." || exit 1
"${PYTHON:-python3}" scripts/check_skills.py || exit 1
for folder in scripts skills/*; do
  ls "$folder"/tests/test_*.py >/dev/null 2>&1 || continue
  echo "== $folder"
  (cd "$folder" && PYTHONDONTWRITEBYTECODE=1 "${PYTHON:-python3}" -m unittest discover -s tests -t .) || exit 1
done
