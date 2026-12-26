#!/usr/bin/env bash
set -euo pipefail

BACKEND_URL="${1:-http://127.0.0.1:8000}"
FRONTEND_URL="${2:-http://127.0.0.1:5173}"

echo "Checking backend root /health..."
curl -fsS "${BACKEND_URL}/health" && echo ""

echo "Checking backend /api/v1/health/live..."
curl -fsS "${BACKEND_URL}/api/v1/health/live" && echo ""

echo "Checking frontend root..."
curl -fsSI "${FRONTEND_URL}/" | head -n 5

echo "Health checks passed."
