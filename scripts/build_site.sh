#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="${REPO_ROOT}/.quartz-build"

python3 -m veriwiki --root "${REPO_ROOT}" compile
python3 -m veriwiki --root "${REPO_ROOT}" verify --strict-catalog

if [[ ! -d "${BUILD_DIR}" ]]; then
  git clone --depth 1 https://github.com/jackyzha0/quartz.git "${BUILD_DIR}"
  (cd "${BUILD_DIR}" && npm ci)
fi

node "${REPO_ROOT}/site/sync-content.mjs" "${BUILD_DIR}/content"
cp "${REPO_ROOT}/site/quartz.config.ts" "${BUILD_DIR}/quartz.config.ts"
cp "${REPO_ROOT}/site/quartz.layout.ts" "${BUILD_DIR}/quartz.layout.ts"
cp "${REPO_ROOT}/site/custom.scss" "${BUILD_DIR}/quartz/styles/custom.scss"

(cd "${BUILD_DIR}" && npx quartz build -d content -o public)
PYTHONPATH="${REPO_ROOT}/src" python3 -m veriwiki --root "${REPO_ROOT}" studio --export "${BUILD_DIR}/public/studio"
echo "Built VeriWiki Quartz site + Compiler Studio at ${BUILD_DIR}/public"
