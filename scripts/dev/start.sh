#!/usr/bin/env bash
# MLOps 平台开发环境启动脚本
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "==> 启动基础设施 (PostgreSQL + Redis)..."
docker compose up -d

echo "==> 等待服务就绪..."
for i in $(seq 1 30); do
  if docker compose exec -T postgres pg_isready -U mlops -d mlops > /dev/null 2>&1; then
  echo "  PostgreSQL 就绪"
    break
  fi
  sleep 1
done

for i in $(seq 1 30); do
  if docker compose exec -T redis redis-cli ping 2>/dev/null | grep -q PONG; then
    echo "  Redis 就绪"
    break
  fi
  sleep 1
done

echo "==> 运行数据库迁移..."
cd admin-service
alembic upgrade head

echo "==> 启动 admin-service..."
cd "$ROOT_DIR"
export PYTHONPATH="platform-common/src:admin-service/src"
python -m admin_service.main
