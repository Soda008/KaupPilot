#!/usr/bin/env bash
# Runs once when a codespace is created: installs everything KaupPilot needs.
set -o errexit
cd "$(dirname "$0")/.."

echo "== Backend: Python packages =="
pip install --upgrade pip
pip install -r backend/requirements.txt

# backend/.env holds secrets and is not in git, so make a dev one if missing.
if [ ! -f backend/.env ]; then
  echo "== Creating backend/.env with a new dev secret key =="
  KEY=$(python -c "from django.core.management.utils import get_random_secret_key as g; print(g())")
  printf 'DJANGO_SECRET_KEY=%s\nDJANGO_DEBUG=true\n# DATABASE_URL=\n' "$KEY" > backend/.env
fi

echo "== Frontend: Expo packages =="
(cd frontend && npm ci --no-fund --no-audit)

echo "== Setup done. Run: python LaunchBase.py =="
