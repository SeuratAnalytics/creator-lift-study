#!/bin/bash
# One-time setup. Run from inside the creator-lift folder:  bash setup.sh
set -e

echo "==> creating .env and .gitignore from templates"
[ -f .env ] || cp env-example.txt .env
[ -f .gitignore ] || cp gitignore.txt .gitignore

echo "==> creating virtualenv"
python3 -m venv .venv
./.venv/bin/pip install --quiet --upgrade pip
./.venv/bin/pip install --quiet -r requirements.txt

echo "==> running offline tests"
for t in tests/test_offline.py tests/test_sponsorship.py tests/test_snapshot.py; do
  echo "  $t"; ./.venv/bin/python "$t" | tail -1
done

cat <<'MSG'

Setup done.

Next:
  1. Open .env and fill in your DataForSEO credential and YouTube API key.
       open -e .env
  2. Run the smoke test:
       source .venv/bin/activate
       python smoke.py

MSG
