# 第三阶段验证方式

## 1. 环境准备

```bash
pip install -e platform-common -e admin-service -e data-service -e feature-service
pip install pytest pytest-asyncio pytest-cov httpx ruff black

# 启动基础设施（PostgreSQL + Redis + MinIO）
docker compose up -d
```

## 2. 数据库迁移

```bash
cd admin-service && alembic upgrade head
```

## 3. 启动服务

```bash
export PYTHONPATH="platform-common/src:admin-service/src:data-service/src:feature-service/src"

# 终端 1: admin-service (鉴权)
python3 -m admin_service.main

# 终端 2: data-service
python3 -m data_service.main

# 终端 3: feature-service
python3 -m feature_service.main
```

## 4. 全链路 API 验证

```bash
# 登录获取 Token
TOKEN=$(curl -s -X POST http://localhost:8009/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@123456"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])")

# 创建数据集
DATASET_ID=$(curl -s -X POST http://localhost:8001/api/v1/datasets \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"iris","data_type":"tabular"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

# 上传 CSV 版本
curl -s -X POST "http://localhost:8001/api/v1/datasets/$DATASET_ID/versions" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@test_data/iris.csv"

# 创建并执行特征 Pipeline
# ...（参见集成测试）
```

## 5. 运行测试

```bash
# 单元测试
pytest data-service/tests/test_analysis.py feature-service/tests/test_dag_engine.py -v

# 集成测试（需 PG + Redis + MinIO）
pytest data-service/tests feature-service/tests -v -m integration
```

## 6. 本阶段交付清单

- [x] data-service：数据集 CRUD、版本上传、预览、统计、质量报告
- [x] feature-service：Pipeline CRUD、DAG 引擎、6 种内置算子、特征集产出
- [x] MinIO 对象存储集成
- [x] 数据库迁移 002（data + feature schema）
- [x] docker-compose 增加 MinIO
- [x] 端到端集成测试（上传 → 特征工程）

## 7. 下一步

确认后回复「继续第四阶段」，将实现 algorithm-zoo + training-service。
