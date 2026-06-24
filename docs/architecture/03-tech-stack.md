# MLOps 平台 — 技术选型说明

## 1. 选型总览

| 层次 | 技术 | 版本 | 选型理由 |
|------|------|------|----------|
| 语言 | Python | 3.11 | ML 生态最成熟，国内团队主力语言 |
| 深度学习 | PyTorch + Lightning | 2.x | 学术界/工业界主流，Lightning 规范训练循环 |
| 经典 ML | sklearn / XGBoost / LightGBM | 最新稳定版 | 表格数据黄金组合，国内金融/风控广泛使用 |
| Web 框架 | FastAPI | 0.110+ | 异步高性能、自动 OpenAPI、Pydantic v2 原生支持 |
| ORM | SQLAlchemy 2.0 | 2.0+ | 成熟稳定，异步支持，国内大量生产案例 |
| 迁移 | Alembic | 1.13+ | SQLAlchemy 官方迁移工具 |
| 任务队列 | Celery + Redis | 5.x | 国内最流行的异步任务方案，社区资源丰富 |
| 数据库 | PostgreSQL | 15+ | 开源企业级 RDBMS，JSONB 适合元数据存储 |
| 缓存/队列 | Redis | 7.x | 高性能，同时作 Broker 与缓存 |
| 对象存储 | MinIO | 最新 | S3 兼容，可私有化部署，国内政企首选 |
| 实验跟踪 | MLflow | 2.x | 开源标准，Model Registry 成熟 |
| 超参优化 | Optuna | 3.x | TPE/剪枝/分布式试验，API 简洁 |
| 推理加速 | ONNX Runtime | 1.17+ | 跨框架、CPU/GPU 高效推理 |
| 前端 | Vue3 + TS + Element Plus | 3.x | 国内后台管理系统事实标准 |
| 构建 | Vite | 5.x | 极速 HMR，国内社区活跃 |
| 状态管理 | Pinia | 2.x | Vue3 官方推荐 |
| 图表 | ECharts | 5.x | 功能全面，中文文档完善 |
| 监控 | Prometheus + Grafana | 最新 | 云原生监控事实标准 |
| 容器 | Docker + Compose | 24+ | 本地开发一键启动 |
| 编排 | Kubernetes + Helm | 1.28+ | 生产级容器编排，GPU 调度成熟 |
| CI/CD | GitHub Actions | - | 与代码仓库一体化 |
| 代码质量 | Ruff + Black + mypy | 最新 | 极速 Lint + 格式化 + 类型检查 |

## 2. 算法与训练层

### 2.1 PyTorch 2.x + PyTorch Lightning

**选择理由**：
- PyTorch 在国内 AI 研发岗位占比最高，人才储备充足
- PyTorch 2.x `torch.compile` 编译加速，推理性能显著提升
- Lightning 将训练循环（training_step、optimizer、DDP）标准化，避免样板代码
- 原生支持多 GPU DDP，与 Celery GPU Worker 配合良好

**不选 TensorFlow 的原因**：国内新项目 PyTorch 占主导；TF Serving 部署链路较重。

### 2.2 scikit-learn + XGBoost + LightGBM

**选择理由**：
- 表格类数据（金融风控、推荐特征）国内 80% 场景仍用树模型
- sklearn Pipeline 与 Feature Service 天然契合
- XGBoost/LightGBM 在结构化数据竞赛和工业界表现稳定

### 2.3 Polars（辅助 Pandas）

**选择理由**：
- 大规模数据集 EDA 比 Pandas 快 5-10 倍
- 用于 data-service 统计分析，不改变团队 Pandas 习惯（双轨支持）

### 2.4 Optuna

**选择理由**：
- 支持 TPE（贝叶斯）、Grid、Random 采样
- 原生 Pruner（Median/ASHA）实现早停
- 支持 Celery/Ray 分布式并行试验
- 相比 Hyperopt 文档更友好，国内社区案例多

### 2.5 Ray（可选）

**选择理由**：
- 超大规模分布式超参搜索时使用
- 初期 Celery 足够，Ray 作为可选扩展，避免过早引入复杂度

## 3. 后端服务层

### 3.1 FastAPI

**选择理由**：
- 全异步 ASGI，适合 IO 密集（数据库、MinIO、Redis）
- 自动生成 Swagger/ReDoc，前后端联调效率高
- Pydantic v2 校验性能提升 5-50 倍
- 国内互联网大厂 ML 平台后端广泛采用

### 3.2 Celery + Redis

**选择理由**：
- 训练任务动辄数小时，必须异步化
- Celery 支持任务重试、优先级队列、GPU 专用 Queue
- Redis 同时作为 Broker、Result Backend、限流计数器，减少中间件种类
- 国内文档、踩坑经验丰富

**不选 Kafka 的原因**：训练任务量级通常不需要 Kafka 级别吞吐；Redis 足够且运维更轻。

### 3.3 自研 DAG 引擎（初期）vs Prefect

**选择理由**：
- 特征 Pipeline 节点类型有限（清洗→变换→选择），自研 DAG 引擎约 300 行核心代码
- 避免额外部署 Prefect Server
- 预留 Adapter 接口，后期可切换 Prefect

### 3.4 SQLAlchemy 2.0 + Alembic

**选择理由**：
- 2.0 异步 API（`asyncpg`）与 FastAPI 配合
- 国内 Python 后端最成熟的 ORM
- Alembic 自动生成迁移脚本，支持多环境

## 4. 存储与中间件

### 4.1 PostgreSQL

**选择理由**：
- JSONB 存储超参、DAG 定义、统计报告，避免 Schema 僵化
- 国内政企私有化部署首选开源数据库
- 分区表支持 inference_log 海量日志

**不选 MySQL 的原因**：JSONB 查询能力、分区表成熟度 PostgreSQL 更优。

### 4.2 MinIO

**选择理由**：
- S3 兼容 API，代码可无缝切换阿里云 OSS/腾讯云 COS
- 私有化部署简单，单节点开发、分布式生产
- 国内大量 MLOps 项目采用

### 4.3 Feast（可选）

**选择理由**：
- 特征商店概念先进，但引入成本高
- 初期 feature-service 自研 Pipeline + MinIO 存储
- 预留 Feast 适配层，满足金融级特征一致性需求时再启用

## 5. 安全与鉴权

### 5.1 JWT + RBAC

**选择理由**：
- 无状态 Token 适合微服务架构
- RBAC 是国内企业权限管理标准模型
- Refresh Token + Redis 黑名单实现安全登出

### 5.2 API 限流

- 网关层基于 Redis 令牌桶
- 按 `tenant_id` + `user_id` 双维度限流
- 与 `resource_quota` 表联动

## 6. 可观测性

### 6.1 Prometheus + Grafana

**选择理由**：
- Kubernetes 原生集成
- 丰富的 GPU 监控 Exporter（DCGM）
- 国内运维团队熟悉度高

### 6.2 结构化日志

- 使用 `structlog` 输出 JSON 格式
- 每条日志携带 `trace_id`、`user_id`、`tenant_id`
- 便于 ELK/Loki 采集（本阶段先本地文件，生产对接日志平台）

## 7. 前端技术栈

### 7.1 Vue3 + TypeScript + Element Plus

**选择理由**：
- Element Plus 是国内后台管理系统组件库事实标准
- 中文文档完善，表格/表单/对话框等后台场景覆盖全面
- Vue3 Composition API + TypeScript 类型安全

### 7.2 ECharts

**选择理由**：
- 训练曲线、混淆矩阵、ROC、平行坐标图（超参可视化）全覆盖
- 百度开源，国内文档和社区极好
- 比 D3.js 上手成本低，适合快速交付

### 7.3 Vite + Pinia

- Vite 开发体验远优于 Webpack
- Pinia 替代 Vuex，API 更简洁

## 8. 部署方案

### 8.1 Docker Compose（开发）

- 一键启动 PG + Redis + MinIO + MLflow + 全部微服务
- 开发环境与生产环境配置结构一致

### 8.2 Kubernetes + Helm（生产）

**选择理由**：
- GPU 节点调度（`nvidia.com/gpu` resource limit）
- HPA 按 CPU/QPS 自动扩缩
- ConfigMap/Secret 管理多环境配置
- 国内主流云厂商（阿里云 ACK、腾讯云 TKE）均支持

### 8.3 GitHub Actions CI/CD

- Lint → Test → Build → Push → Deploy 流水线
- 多阶段 Dockerfile 区分 CPU/GPU 镜像

## 9. 代码质量工具链

| 工具 | 用途 | 配置 |
|------|------|------|
| Ruff | Lint + Import 排序 | `pyproject.toml` |
| Black | 代码格式化 | line-length=100 |
| mypy | 静态类型检查 | strict 模式 |
| pytest | 单元/集成测试 | coverage ≥ 70% |
| Testcontainers | 集成测试真实依赖 | PG/Redis/MinIO |

## 10. 版本锁定策略

- 根目录 `pyproject.toml` 使用 Poetry/uv workspace 管理 Monorepo
- 生产镜像 `requirements-lock.txt` 锁定精确版本
- 每月安全补丁升级，主版本升级需回归测试

## 11. 国内部署适配考虑

| 考量 | 方案 |
|------|------|
| 镜像加速 | Dockerfile 使用国内镜像源（清华/阿里） |
| 时区 | 统一 `Asia/Shanghai` |
| 文档 | 中英文双语 docstring，界面中文优先 |
| 合规 | 审计日志保留 180 天，数据不出境可私有化部署 |
| 短信/告警 | 预留阿里云 SMS / 钉钉 Webhook 接口 |
