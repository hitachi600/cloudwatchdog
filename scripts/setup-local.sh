#!/usr/bin/env bash
set -euo pipefail

echo "==> Creating Python virtual environment (.venv)..."
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

echo "==> Installing backend dependencies..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r backend/requirements.txt

echo "==> Installing frontend dependencies..."
(cd frontend && npm install)

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "==> Created .env from .env.example"
fi

echo "==> Local setup complete!"
