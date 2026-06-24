# MLOps Platform — 企业级机器学习综合平台

[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green.svg)](https://fastapi.tiangolo.com/)
[![Vue 3](https://img.shields.io/badge/Vue-3.x-brightgreen.svg)](https://vuejs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

面向中国国内企业与研发团队的企业级 MLOps 平台，覆盖机器学习全生命周期：**数据管理 → 特征工程 → 模型训练 → 超参优化 → 实验对比 → 模型注册 → 在线部署 → 监控运维**。

## 项目状态

| 阶段 | 内容 | 状态 |
|------|------|------|
| 一 | 架构设计、目录结构、ER 设计 | ✅ 已完成 |
| 二 | platform-common 基础框架 | ✅ 已完成 |
| 三 | data-service + feature-service | ✅ 已完成 |
| 四 | algorithm-zoo + training-service | ⏳ 待开始 |
| 五 | tuning-service + experiment-service | ⏳ 待开始 |
| 六 | model-registry + inference-service | ⏳ 待开始 |
| 七 | monitor-service | ⏳ 待开始 |
| 八 | admin-service + gateway | ⏳ 待开始 |
| 九 | web-ui 前端平台 | ⏳ 待开始 |
| 十 | 单元测试与集成测试 | ⏳ 待开始 |
| 十一 | Docker / K8s / CI-CD | ⏳ 待开始 |

## 技术栈

| 层次 | 技术 |
|------|------|
| 算法训练 | Python 3.11 · PyTorch 2.x · Lightning · sklearn · XGBoost · Optuna |
| 后端服务 | FastAPI · Celery · SQLAlchemy 2.0 · Pydantic v2 |
| 存储 | PostgreSQL · Redis · MinIO · MLflow |
| 前端 | Vue3 · TypeScript · Element Plus · ECharts · Vite |
| 部署 | Docker Compose · Kubernetes · Helm · GitHub Actions |
| 监控 | Prometheus · Grafana · 结构化日志 |

## Monorepo 结构

```
├── platform-common/      # 通用基础库
├── data-service/         # 数据集管理
├── feature-service/      # 特征工程
├── training-service/     # 训练引擎
├── algorithm-zoo/        # 算法库
├── tuning-service/       # 超参优化
├── experiment-service/   # 实验跟踪 (MLflow)
├── model-registry/       # 模型注册中心
├── inference-service/    # 在线推理
├── monitor-service/      # 模型监控
├── admin-service/        # 管理后台
├── gateway/              # API 网关
├── web-ui/               # 前端可视化平台
├── deploy/               # 部署资产
├── docs/                 # 设计文档
├── scripts/              # 脚本
└── tests/                # 端到端测试
```

## 架构文档

| 文档 | 说明 |
|------|------|
| [整体架构概览](docs/architecture/01-overview.md) | 分层架构、数据流、安全模型 |
| [系统架构详图](docs/architecture/02-system-architecture.md) | Mermaid 架构图、时序图、部署拓扑 |
| [技术选型说明](docs/architecture/03-tech-stack.md) | 各技术选型理由与国内适配 |
| [模块职责说明](docs/architecture/04-modules.md) | 13 个模块详细职责与 API 约定 |
| [数据库 ER 设计](docs/database/01-er-design.md) | 完整表结构、索引、枚举 |
| [第一阶段验证](docs/architecture/05-phase1-verification.md) | 本阶段验收方式 |

## 快速开始

### 环境准备

```bash
# 安装依赖
pip install -e platform-common -e admin-service
pip install pytest pytest-asyncio pytest-cov httpx ruff black

# 启动基础设施（Docker 或本地 PostgreSQL + Redis）
docker compose up -d
# 或: sudo service postgresql start && sudo service redis-server start

# 数据库迁移
cd admin-service && alembic upgrade head && cd ..

# 启动 admin-service
export PYTHONPATH="platform-common/src:admin-service/src"
python3 -m admin_service.main
```

### API 验证

```bash
# 健康检查
curl http://localhost:8009/health

# 登录（默认 admin / Admin@123456）
curl -X POST http://localhost:8009/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@123456"}'
```

### 运行测试

```bash
pytest platform-common/tests admin-service/tests -v --cov=platform_common --cov=admin_service
```

> 完整部署指南将在第十一阶段提供。第二阶段验证详见 [docs/architecture/06-phase2-verification.md](docs/architecture/06-phase2-verification.md)。

## 核心能力（规划）

- **数据管理** — 多格式上传、版本控制、质量检测、统计分析
- **特征工程** — Pipeline DAG 编排、内置变换算子
- **模型训练** — 统一训练接口、Celery 异步、实时指标 SSE、Checkpoint
- **超参优化** — Optuna TPE/Grid/Random、并行试验、早停
- **实验跟踪** — MLflow 集成、多实验对比、混淆矩阵/ROC
- **模型注册** — 版本管理、Staging → Production 流转
- **在线推理** — 一键部署、ONNX 加速、A/B 测试、灰度发布
- **模型监控** — PSI/KS 漂移检测、性能衰减告警
- **可视化管理** — 中文 Web 界面，ECharts 图表

## 许可证

MIT License
