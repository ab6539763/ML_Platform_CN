# MLOps 平台 — 整体架构概览

## 1. 项目定位

本平台是一套**企业级机器学习与神经网络算法综合平台（MLOps Platform）**，面向中国国内企业与研发团队，覆盖机器学习全生命周期：

```
数据接入 → 特征工程 → 模型训练 → 超参优化 → 实验对比 → 模型注册 → 在线部署 → 监控运维
```

设计目标：

| 维度 | 目标 |
|------|------|
| 可扩展 | Monorepo 微服务化，模块可独立部署与水平扩展 |
| 可观测 | 训练指标实时回传、Prometheus 指标、结构化审计日志 |
| 可治理 | RBAC 权限、资源配额、模型阶段流转（Staging → Production） |
| 可复现 | 数据集版本、实验跟踪（MLflow）、Checkpoint 断点续训 |
| 易上手 | 中文界面、表单/向导式任务配置、开箱即用算法库 |

## 2. Monorepo 目录结构

```
mlops-platform/
├── platform-common/          # 通用基础库（配置、异常、鉴权、统一返回体）
├── data-service/             # 数据集管理服务
├── feature-service/          # 特征工程服务
├── training-service/         # 训练引擎服务（Celery 异步任务）
├── algorithm-zoo/            # 可插拔算法库（sklearn + PyTorch Lightning）
├── tuning-service/           # 超参优化服务（Optuna）
├── experiment-service/       # 实验跟踪服务（MLflow 适配）
├── model-registry/           # 模型注册中心
├── inference-service/        # 在线推理服务（FastAPI / ONNX）
├── monitor-service/          # 模型监控与告警服务
├── admin-service/            # 管理后台服务（用户/角色/审计）
├── gateway/                  # API 网关（鉴权、限流、路由）
├── web-ui/                   # Vue3 可视化管理前端
├── deploy/                   # Docker / K8s / CI-CD 部署资产
├── docs/                     # 架构、API、数据库设计文档
├── scripts/                  # 开发/部署脚本
└── tests/                    # 端到端与压测
```

## 3. 逻辑分层架构

```
┌─────────────────────────────────────────────────────────────────┐
│                     表现层 (Presentation)                        │
│   web-ui (Vue3 + Element Plus + ECharts)                        │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTPS / WebSocket / SSE
┌────────────────────────────▼────────────────────────────────────┐
│                     网关层 (Gateway)                              │
│   JWT 鉴权 │ RBAC │ 限流 │ 路由 │ 审计 traceId                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                   业务服务层 (Business Services)                   │
│  data │ feature │ training │ tuning │ experiment │ registry     │
│  inference │ monitor │ admin                                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                   算法与执行层 (Algorithm & Execution)             │
│  algorithm-zoo │ Celery Workers │ PyTorch DDP │ Optuna Trials   │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                   基础设施层 (Infrastructure)                        │
│  PostgreSQL │ Redis │ MinIO │ MLflow │ Prometheus │ Grafana       │
└───────────────────────────────────────────────────────────────────┘
```

## 4. 核心数据流

### 4.1 训练流水线

```
用户上传数据集 (data-service)
    → 写入 MinIO + 元数据入库 PostgreSQL
    → 特征工程 Pipeline (feature-service)
    → 创建训练任务 (training-service)
    → Celery Worker 拉取任务
    → algorithm-zoo 加载算法 + 数据集
    → 训练过程指标写入 Redis Stream / WebSocket 推送
    → MLflow 记录实验 (experiment-service)
    → 模型 Artifact 上传 MinIO + 注册 (model-registry)
```

### 4.2 部署与推理

```
选择已注册模型 (model-registry)
    → 创建部署实例 (inference-service)
    → 加载权重（PyTorch / ONNX Runtime）
    → 暴露 REST 推理 API
    → 可选 A/B 测试 / 灰度流量分配
    → 推理日志与指标上报 (monitor-service)
```

### 4.3 监控闭环

```
推理请求日志
    → 输入特征分布统计
    → PSI / KS 漂移检测
    → 预测分布与延迟/QPS 监控
    → 超阈值触发告警（邮件/Webhook）
```

## 5. 服务间通信约定

| 场景 | 协议 | 说明 |
|------|------|------|
| 前端 ↔ 网关 | HTTPS + WSS | 统一入口，JWT Bearer Token |
| 网关 ↔ 微服务 | HTTP/REST | 内网服务发现（K8s Service DNS） |
| 异步训练任务 | Celery + Redis Broker | 任务幂等键 `task_id` |
| 实时训练指标 | SSE / WebSocket | Redis Pub/Sub 或 Stream |
| 对象存储 | S3 API (MinIO) | 数据集、模型权重、报告 |
| 实验跟踪 | MLflow REST / SDK | 与 experiment-service 解耦 |

## 6. 安全模型

- **认证**：JWT Access Token（短期）+ Refresh Token（长期，Redis 黑名单）
- **授权**：RBAC（角色 → 权限 → API 资源），支持项目级数据隔离
- **限流**：网关层令牌桶（Redis），按用户/租户配额
- **审计**：所有写操作记录 `audit_log`（操作人、资源、IP、traceId）

## 7. 多环境配置策略

| 环境 | 数据库 | 对象存储 | GPU | 说明 |
|------|--------|----------|-----|------|
| dev | Docker Compose 本地 PG | MinIO 本地 | 可选 | 热重载、DEBUG 日志 |
| test | Testcontainers | MinIO 容器 | CPU | CI 集成测试 |
| prod | K8s 托管 PG | S3/MinIO 集群 | GPU 节点池 | Helm 部署、HPA |

配置外置化：环境变量 + `ConfigMap`（K8s）/ `.env`（本地），敏感信息走 `Secret`。

## 8. 分阶段交付路线图

| 阶段 | 内容 | 可验证闭环 |
|------|------|-----------|
| 一 | 架构设计、目录结构、ER 设计 | 文档评审 |
| 二 | platform-common、鉴权、DB 迁移 | 健康检查 API |
| 三 | data-service + feature-service | 上传数据集 + 特征 Pipeline |
| 四 | algorithm-zoo + training-service | 端到端训练冒烟 |
| 五 | tuning-service + experiment-service | 超参搜索 + MLflow 实验 |
| 六 | model-registry + inference-service | 注册模型 + 在线推理 |
| 七 | monitor-service | 漂移检测 + 告警 |
| 八 | admin-service + gateway | 完整 REST API |
| 九 | web-ui | 可视化管理全功能 |
| 十 | 单元/集成测试 | 覆盖率 ≥ 70% |
| 十一 | Docker/K8s/CI-CD | 一键部署 |

## 9. 相关文档索引

- [系统架构详图](./02-system-architecture.md)
- [技术选型说明](./03-tech-stack.md)
- [模块职责说明](./04-modules.md)
- [数据库 ER 设计](../database/01-er-design.md)
- [第一阶段验证方式](./05-phase1-verification.md)
