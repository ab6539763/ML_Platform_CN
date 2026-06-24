# 第二阶段验证方式

本阶段交付可运行的 `platform-common` 基础库与 `admin-service` 最小服务。

## 1. 环境准备

```bash
# 安装 uv（推荐）或 pip
pip install uv

# 安装依赖
cd /workspace
uv sync

# 或使用 pip 安装
pip install -e platform-common -e admin-service
pip install pytest pytest-asyncio pytest-cov httpx ruff black
```

## 2. 启动基础设施

```bash
docker compose up -d
docker compose ps   # 确认 postgres / redis 均为 healthy
```

## 3. 数据库迁移

```bash
cd admin-service
export PYTHONPATH="../platform-common/src:src"
alembic upgrade head
```

## 4. 启动服务

```bash
export PYTHONPATH="platform-common/src:admin-service/src"
cp .env.example .env
python -m admin_service.main
```

服务启动后访问：
- 健康检查：http://localhost:8009/health
- 就绪探针：http://localhost:8009/ready
- API 文档：http://localhost:8009/docs

## 5. API 验证

```bash
# 存活探针
curl -s http://localhost:8009/health | python -m json.tool

# 就绪探针（需 PG + Redis）
curl -s http://localhost:8009/ready | python -m json.tool

# 登录（默认账号 admin / Admin@123456）
curl -s -X POST http://localhost:8009/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@123456"}' | python -m json.tool

# 获取当前用户（替换 TOKEN）
curl -s http://localhost:8009/api/v1/auth/me \
  -H "Authorization: Bearer <TOKEN>" | python -m json.tool
```

## 6. 运行测试

```bash
# 单元测试（无需 Docker）
pytest platform-common/tests admin-service/tests -v -m "not integration" --cov=platform_common --cov=admin_service

# 全量测试（含集成测试，需 Docker）
bash scripts/ci/run_tests.sh
```

## 7. 代码质量检查

```bash
ruff check platform-common/src admin-service/src
black --check platform-common/src admin-service/src
```

## 8. 本阶段交付清单

- [x] 根目录 `pyproject.toml` workspace 配置
- [x] `platform-common` 完整基础库
- [x] 统一返回体 `ApiResponse[T]`
- [x] 业务异常体系 + 全局异常处理
- [x] Pydantic Settings 配置管理
- [x] JWT + RBAC 鉴权
- [x] SQLAlchemy 2.0 异步数据库
- [x] Alembic 初始迁移（auth schema + 种子数据）
- [x] `admin-service` 健康检查 + 登录 API
- [x] docker-compose（PostgreSQL + Redis）
- [x] 单元测试 + 集成测试

## 9. 进入第三阶段

确认后回复「继续第三阶段」，将实现 `data-service` 与 `feature-service`。
