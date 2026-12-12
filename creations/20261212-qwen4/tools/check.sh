#!/usr/bin/env bash
# check.sh — run everything this project claims to do.
#
#   tools/check.sh          unit tests + render smoke test
#   tools/check.sh --quick  unit tests only
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(dirname "$here")"
cd "$root"

quick=0
if [[ "${1:-}" == "--quick" ]]; then quick=1; fi

echo "== unit tests =="
python3 -m unittest discover -s tests -v 2>&1 | tail -n 5

if [[ "$quick" == "1" ]]; then
  echo "OK (quick)"
  exit 0
fi

echo
echo "== render smoke test =="
python3 tools/smoke.py

echo
echo "== docstring examples =="
python3 tools/doctests.py

echo
echo "== determinism =="
python3 tools/determinism.py

echo
echo "ALL CHECKS PASSED"
