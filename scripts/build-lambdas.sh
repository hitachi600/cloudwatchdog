#!/usr/bin/env bash
set -euo pipefail

# Deterministically package Lambda deployment zips (arm64-compatible pure-Python + wheels)
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="$ROOT_DIR/infrastructure/terraform/builds"
BUILD_TMP="$ROOT_DIR/.lambda_build_tmp"

rm -rf "$BUILD_TMP" "$OUT_DIR"
mkdir -p "$BUILD_TMP" "$OUT_DIR"

pip install --upgrade --target "$BUILD_TMP" \
  --platform manylinux2014_aarch64 --implementation cp --python-version 3.10 --only-binary=:all: \
  fastapi mangum pydantic pydantic-settings email-validator httpx cryptography PyJWT fpdf2 python-multipart \
  || pip install --target "$BUILD_TMP" -r "$ROOT_DIR/backend/requirements.txt"

cp -r "$ROOT_DIR/backend/app" "$BUILD_TMP/app"
cp -r "$ROOT_DIR/backend/lambdas" "$BUILD_TMP/lambdas"

(cd "$BUILD_TMP" && zip -r9 "$OUT_DIR/lambda_bundle.zip" . >/dev/null)
rm -rf "$BUILD_TMP"
echo "Built $OUT_DIR/lambda_bundle.zip"
