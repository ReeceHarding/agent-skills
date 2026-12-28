#!/bin/sh
# Check every skill's shape, then run whatever Python tests exist. CI runs the same two steps.
# All directory changes must stay relative to this checkout, not the caller's CDPATH.
unset CDPATH
PY="${PYTHON:-python3}"
case "$PY" in
  /*) ;;
  */*) PY="$(pwd)/$PY" ;;
esac
cd "$(dirname "$0")/.." || exit 1
"$PY" scripts/check_skills.py || exit 1
for folder in scripts skills/*; do
  [ -d "$folder/tests" ] || continue
  # unittest only descends into packages. Reject missing markers before
  # discovery, even when other tests would otherwise make the suite pass.
  test_files=$(
    find -L "$folder/tests" \( -type f -o -type l \) -name 'test_*.py' -exec sh -c '
      root=$1
      shift
      for file do
        dir=${file%/*}
        while :; do
          if [ ! -f "$dir/__init__.py" ]; then
            printf "%s\n" "test discovery: missing package marker $dir/__init__.py" >&2
            exit 1
          fi
          [ "$dir" = "$root" ] && break
          dir=${dir%/*}
        done
      done
    ' sh "$folder/tests" {} + -print
  ) || exit 1
  [ -n "$test_files" ] || continue
  echo "== $folder"
  (cd "$folder" && PYTHONDONTWRITEBYTECODE=1 "$PY" -m unittest discover -s tests -t .) || exit 1
done
