#!/usr/bin/env bash
# 运行全部测试
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

export PYTHONPATH="platform-common/src:admin-service/src"
export APP_ENV=test

echo "==> 运行单元测试..."
pytest platform-common/tests admin-service/tests -v -m "not integration" "$@"

echo ""
echo "==> 运行集成测试 (需要 Docker 基础设施)..."
if docker compose ps --status running 2>/dev/null | grep -q postgres; then
  cd admin-service && alembic upgrade head && cd "$ROOT_DIR"
  pytest admin-service/tests -v -m integration "$@"
else
  echo "  跳过集成测试：请先运行 docker compose up -d"
fi
