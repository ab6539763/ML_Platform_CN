# MLOps 平台 — 数据库 ER 设计

## 1. 设计原则

- **数据库**：PostgreSQL 15+，字符集 `UTF8`，时区 `Asia/Shanghai`
- **主键**：统一使用 `UUID`（`gen_random_uuid()`），便于分布式生成
- **软删除**：核心业务表使用 `deleted_at` 字段，保留审计追溯能力
- **多租户**：所有业务表含 `tenant_id`，支持企业多项目隔离
- **审计字段**：`created_at`、`updated_at`、`created_by`、`updated_by`
- **命名规范**：表名小写蛇形，外键 `{表名单数}_id`

## 2. 实体关系总览

```mermaid
erDiagram
    TENANT ||--o{ USER : has
    TENANT ||--o{ PROJECT : owns
    PROJECT ||--o{ DATASET : contains
    DATASET ||--o{ DATASET_VERSION : versions
    DATASET_VERSION ||--o{ DATA_QUALITY_REPORT : reports
    PROJECT ||--o{ FEATURE_PIPELINE : has
    FEATURE_PIPELINE ||--o{ FEATURE_SET : produces
    PROJECT ||--o{ TRAINING_JOB : runs
    TRAINING_JOB ||--o{ TRAINING_METRIC : logs
    TRAINING_JOB ||--o{ CHECKPOINT : saves
  TRAINING_JOB }o--|| ALGORITHM : uses
    TRAINING_JOB }o--|| DATASET_VERSION : trains_on
    PROJECT ||--o{ TUNING_STUDY : optimizes
    TUNING_STUDY ||--o{ TUNING_TRIAL : contains
    PROJECT ||--o{ EXPERIMENT : tracks
    EXPERIMENT ||--o{ EXPERIMENT_RUN : runs
    PROJECT ||--o{ MODEL : registers
    MODEL ||--o{ MODEL_VERSION : versions
    MODEL_VERSION ||--o{ MODEL_STAGE_HISTORY : stages
    MODEL_VERSION ||--o{ DEPLOYMENT : deploys
    DEPLOYMENT ||--o{ AB_TEST : tests
    DEPLOYMENT ||--o{ INFERENCE_LOG : logs
    DEPLOYMENT ||--o{ MONITOR_ALERT : alerts
    USER }o--o{ ROLE : assigned
    ROLE }o--o{ PERMISSION : grants
    USER ||--o{ AUDIT_LOG : performs
    TENANT ||--o{ RESOURCE_QUOTA : limits
```

## 3. 核心表结构

### 3.1 租户与项目管理

#### `tenant` — 租户表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 租户 ID |
| name | VARCHAR(128) | NOT NULL, UNIQUE | 租户名称 |
| code | VARCHAR(64) | NOT NULL, UNIQUE | 租户编码 |
| status | VARCHAR(32) | NOT NULL, DEFAULT 'active' | active/suspended |
| config | JSONB | DEFAULT '{}' | 租户级配置 |
| created_at | TIMESTAMPTZ | NOT NULL | 创建时间 |
| updated_at | TIMESTAMPTZ | NOT NULL | 更新时间 |
| deleted_at | TIMESTAMPTZ | NULL | 软删除 |

#### `project` — 项目表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 项目 ID |
| tenant_id | UUID | FK → tenant.id | 所属租户 |
| name | VARCHAR(128) | NOT NULL | 项目名称 |
| description | TEXT | | 项目描述 |
| owner_id | UUID | FK → user.id | 项目负责人 |
| status | VARCHAR(32) | DEFAULT 'active' | 项目状态 |
| created_at / updated_at / deleted_at | TIMESTAMPTZ | | 审计字段 |

**索引**：`idx_project_tenant_id (tenant_id)`

---

### 3.2 用户权限（RBAC）

#### `user` — 用户表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 用户 ID |
| tenant_id | UUID | FK → tenant.id | 所属租户 |
| username | VARCHAR(64) | NOT NULL | 登录名 |
| email | VARCHAR(256) | NOT NULL | 邮箱 |
| password_hash | VARCHAR(256) | NOT NULL | bcrypt 哈希 |
| display_name | VARCHAR(128) | | 显示名称 |
| status | VARCHAR(32) | DEFAULT 'active' | active/locked |
| last_login_at | TIMESTAMPTZ | | 最后登录 |
| created_at / updated_at / deleted_at | TIMESTAMPTZ | | 审计字段 |

**唯一约束**：`UNIQUE (tenant_id, username)`，`UNIQUE (tenant_id, email)`

#### `role` — 角色表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 角色 ID |
| tenant_id | UUID | FK | 租户（系统角色 tenant_id 可为 NULL） |
| name | VARCHAR(64) | NOT NULL | 角色名：admin/scientist/viewer |
| description | TEXT | | 描述 |
| is_system | BOOLEAN | DEFAULT false | 是否系统内置角色 |

#### `permission` — 权限表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 权限 ID |
| code | VARCHAR(128) | NOT NULL, UNIQUE | 如 `dataset:write` |
| name | VARCHAR(128) | NOT NULL | 权限名称 |
| resource | VARCHAR(64) | NOT NULL | 资源类型 |
| action | VARCHAR(32) | NOT NULL | create/read/update/delete |

#### `user_role` — 用户角色关联

| 字段 | 类型 | 约束 |
|------|------|------|
| user_id | UUID | PK, FK → user.id |
| role_id | UUID | PK, FK → role.id |

#### `role_permission` — 角色权限关联

| 字段 | 类型 | 约束 |
|------|------|------|
| role_id | UUID | PK, FK → role.id |
| permission_id | UUID | PK, FK → permission.id |

#### `audit_log` — 审计日志

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| tenant_id | UUID | FK | |
| user_id | UUID | FK, NULL | 操作人 |
| action | VARCHAR(64) | NOT NULL | 操作类型 |
| resource_type | VARCHAR(64) | NOT NULL | 资源类型 |
| resource_id | UUID | | 资源 ID |
| detail | JSONB | DEFAULT '{}' | 请求详情 |
| ip_address | INET | | 客户端 IP |
| trace_id | VARCHAR(64) | | 链路追踪 ID |
| created_at | TIMESTAMPTZ | NOT NULL | |

**索引**：`idx_audit_tenant_created (tenant_id, created_at DESC)`

---

### 3.3 数据集管理

#### `dataset` — 数据集表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| tenant_id | UUID | FK | |
| project_id | UUID | FK → project.id | |
| name | VARCHAR(256) | NOT NULL | 数据集名称 |
| description | TEXT | | |
| data_type | VARCHAR(32) | NOT NULL | tabular/image/json/text |
| tags | JSONB | DEFAULT '[]' | 标签 |
| created_by | UUID | FK → user.id | |
| created_at / updated_at / deleted_at | TIMESTAMPTZ | | |

**唯一约束**：`UNIQUE (project_id, name)` WHERE deleted_at IS NULL

#### `dataset_version` — 数据集版本

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| dataset_id | UUID | FK → dataset.id | |
| version | VARCHAR(32) | NOT NULL | 语义化版本 v1.0.0 |
| parent_version_id | UUID | FK → dataset_version.id, NULL | 血缘父版本 |
| storage_path | VARCHAR(512) | NOT NULL | MinIO 对象路径 |
| file_format | VARCHAR(32) | NOT NULL | csv/parquet/json/folder |
| file_size_bytes | BIGINT | | 文件大小 |
| row_count | BIGINT | | 行数（表格数据） |
| column_count | INT | | 列数 |
| schema_json | JSONB | | 列 schema |
| checksum | VARCHAR(128) | | SHA256 |
| status | VARCHAR(32) | DEFAULT 'ready' | uploading/processing/ready/failed |
| created_by | UUID | FK | |
| created_at | TIMESTAMPTZ | NOT NULL | |

**唯一约束**：`UNIQUE (dataset_id, version)`

#### `data_quality_report` — 数据质量报告

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| dataset_version_id | UUID | FK | |
| report_type | VARCHAR(32) | | auto/manual |
| summary | JSONB | | 缺失率、重复率等摘要 |
| statistics | JSONB | | 各列统计分布 |
| correlation_matrix | JSONB | | 相关性矩阵 |
| issues | JSONB | | 质量问题列表 |
| report_path | VARCHAR(512) | | MinIO 完整报告路径 |
| created_at | TIMESTAMPTZ | NOT NULL | |

---

### 3.4 特征工程

#### `feature_pipeline` — 特征 Pipeline

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| tenant_id | UUID | FK | |
| project_id | UUID | FK | |
| name | VARCHAR(256) | NOT NULL | |
| description | TEXT | | |
| dag_definition | JSONB | NOT NULL | DAG 节点与边定义 |
| status | VARCHAR(32) | DEFAULT 'draft' | draft/active/archived |
| created_by | UUID | FK | |
| created_at / updated_at | TIMESTAMPTZ | | |

#### `feature_set` — 特征集产出

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| pipeline_id | UUID | FK → feature_pipeline.id | |
| dataset_version_id | UUID | FK | 输入数据集版本 |
| storage_path | VARCHAR(512) | NOT NULL | 输出 MinIO 路径 |
| feature_names | JSONB | | 特征列名列表 |
| row_count | BIGINT | | |
| status | VARCHAR(32) | | |
| created_at | TIMESTAMPTZ | | |

---

### 3.5 算法与训练

#### `algorithm` — 算法元数据（同步自 algorithm-zoo）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| name | VARCHAR(128) | NOT NULL, UNIQUE | 算法标识符 |
| display_name | VARCHAR(256) | NOT NULL | 显示名称 |
| category | VARCHAR(64) | NOT NULL | classification/regression/cnn/rnn/transformer |
| framework | VARCHAR(32) | NOT NULL | sklearn/pytorch |
| description | TEXT | | 中文说明 |
| hyperparameter_schema | JSONB | NOT NULL | 超参 JSON Schema |
| default_hyperparameters | JSONB | | 默认超参 |
| supports_gpu | BOOLEAN | DEFAULT false | |
| supports_onnx | BOOLEAN | DEFAULT false | |
| is_active | BOOLEAN | DEFAULT true | |
| created_at / updated_at | TIMESTAMPTZ | | |

#### `training_job` — 训练任务

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| tenant_id | UUID | FK | |
| project_id | UUID | FK | |
| name | VARCHAR(256) | NOT NULL | 任务名称 |
| algorithm_id | UUID | FK → algorithm.id | |
| dataset_version_id | UUID | FK | |
| feature_set_id | UUID | FK, NULL | 可选特征集 |
| hyperparameters | JSONB | NOT NULL | 超参配置 |
| resource_config | JSONB | | GPU 数、内存限制等 |
| status | VARCHAR(32) | NOT NULL | pending/queued/running/success/failed/cancelled |
| celery_task_id | VARCHAR(128) | | Celery 任务 ID |
| mlflow_run_id | VARCHAR(128) | | MLflow Run ID |
| error_message | TEXT | | 失败原因 |
| started_at | TIMESTAMPTZ | | |
| finished_at | TIMESTAMPTZ | | |
| created_by | UUID | FK | |
| created_at / updated_at | TIMESTAMPTZ | | |

**索引**：`idx_training_job_status (tenant_id, status)`，`idx_training_job_project (project_id, created_at DESC)`

#### `training_metric` — 训练指标时序

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGSERIAL | PK | |
| training_job_id | UUID | FK → training_job.id | |
| epoch | INT | NOT NULL | |
| step | INT | DEFAULT 0 | |
| metric_name | VARCHAR(64) | NOT NULL | loss/accuracy/f1 等 |
| metric_value | DOUBLE PRECISION | NOT NULL | |
| recorded_at | TIMESTAMPTZ | NOT NULL | |

**索引**：`idx_training_metric_job_epoch (training_job_id, epoch, metric_name)`

#### `checkpoint` — 训练检查点

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| training_job_id | UUID | FK | |
| epoch | INT | NOT NULL | |
| storage_path | VARCHAR(512) | NOT NULL | MinIO 路径 |
| metrics_snapshot | JSONB | | 该 checkpoint 指标 |
| is_best | BOOLEAN | DEFAULT false | |
| created_at | TIMESTAMPTZ | NOT NULL | |

---

### 3.6 超参优化

#### `tuning_study` — 调优研究

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| tenant_id / project_id | UUID | FK | |
| name | VARCHAR(256) | NOT NULL | |
| algorithm_id | UUID | FK | |
| dataset_version_id | UUID | FK | |
| search_space | JSONB | NOT NULL | Optuna 搜索空间 |
| sampler | VARCHAR(32) | DEFAULT 'tpe' | tpe/random/grid |
| direction | VARCHAR(16) | DEFAULT 'maximize' | maximize/minimize |
| n_trials | INT | DEFAULT 20 | |
| status | VARCHAR(32) | | |
| best_params | JSONB | | 最优参数 |
| best_value | DOUBLE PRECISION | | 最优指标值 |
| created_by | UUID | FK | |
| created_at / updated_at | TIMESTAMPTZ | | |

#### `tuning_trial` — 单次试验

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| study_id | UUID | FK → tuning_study.id | |
| trial_number | INT | NOT NULL | |
| params | JSONB | NOT NULL | 本次参数 |
| value | DOUBLE PRECISION | | 目标值 |
| status | VARCHAR(32) | | running/complete/pruned/fail |
| training_job_id | UUID | FK, NULL | 关联训练任务 |
| duration_seconds | INT | | |
| created_at | TIMESTAMPTZ | | |

---

### 3.7 实验跟踪

#### `experiment` — 实验组

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| tenant_id / project_id | UUID | FK | |
| name | VARCHAR(256) | NOT NULL | |
| description | TEXT | | |
| mlflow_experiment_id | VARCHAR(128) | | MLflow 实验 ID |
| tags | JSONB | DEFAULT '{}' | |
| created_by | UUID | FK | |
| created_at / updated_at | TIMESTAMPTZ | | |

#### `experiment_run` — 实验运行（与 MLflow Run 映射）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| experiment_id | UUID | FK | |
| mlflow_run_id | VARCHAR(128) | NOT NULL, UNIQUE | |
| training_job_id | UUID | FK, NULL | |
| run_name | VARCHAR(256) | | |
| status | VARCHAR(32) | | |
| metrics_summary | JSONB | | 最终指标摘要 |
| params | JSONB | | 参数快照 |
| artifact_uri | VARCHAR(512) | | |
| started_at / ended_at | TIMESTAMPTZ | | |

---

### 3.8 模型注册中心

#### `model` — 模型

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| tenant_id / project_id | UUID | FK | |
| name | VARCHAR(256) | NOT NULL | 模型名称 |
| description | TEXT | | |
| algorithm_id | UUID | FK | |
| tags | JSONB | DEFAULT '[]' | |
| created_by | UUID | FK | |
| created_at / updated_at / deleted_at | TIMESTAMPTZ | | |

#### `model_version` — 模型版本

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| model_id | UUID | FK → model.id | |
| version | VARCHAR(32) | NOT NULL | 版本号 |
| stage | VARCHAR(32) | DEFAULT 'none' | none/staging/production/archived |
| storage_path | VARCHAR(512) | NOT NULL | 权重 MinIO 路径 |
| onnx_path | VARCHAR(512) | NULL | ONNX 路径 |
| metrics | JSONB | | 评估指标 |
| signature | JSONB | | 输入输出 schema |
| mlflow_model_version | VARCHAR(128) | | MLflow 版本 |
| training_job_id | UUID | FK, NULL | 来源训练任务 |
| description | TEXT | | |
| created_by | UUID | FK | |
| created_at | TIMESTAMPTZ | NOT NULL | |

**唯一约束**：`UNIQUE (model_id, version)`

#### `model_stage_history` — 阶段流转历史

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| model_version_id | UUID | FK | |
| from_stage | VARCHAR(32) | | |
| to_stage | VARCHAR(32) | NOT NULL | |
| comment | TEXT | | |
| operated_by | UUID | FK → user.id | |
| created_at | TIMESTAMPTZ | NOT NULL | |

---

### 3.9 推理部署

#### `deployment` — 部署实例

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| tenant_id / project_id | UUID | FK | |
| name | VARCHAR(256) | NOT NULL | 服务名称 |
| model_version_id | UUID | FK | 主模型版本 |
| runtime | VARCHAR(32) | DEFAULT 'pytorch' | pytorch/onnx |
| replicas | INT | DEFAULT 1 | 副本数 |
| status | VARCHAR(32) | | pending/running/stopped/failed |
| endpoint_url | VARCHAR(512) | | 推理端点 |
| config | JSONB | DEFAULT '{}' | 批大小、超时等 |
| created_by | UUID | FK | |
| created_at / updated_at | TIMESTAMPTZ | | |

#### `ab_test` — A/B 测试配置

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| deployment_id | UUID | FK → deployment.id | |
| name | VARCHAR(256) | NOT NULL | |
| control_version_id | UUID | FK → model_version.id | 对照组 |
| treatment_version_id | UUID | FK → model_version.id | 实验组 |
| traffic_split | JSONB | NOT NULL | {"control": 90, "treatment": 10} |
| status | VARCHAR(32) | DEFAULT 'active' | |
| metrics | JSONB | | A/B 对比指标 |
| started_at / ended_at | TIMESTAMPTZ | | |
| created_by | UUID | FK | |
| created_at | TIMESTAMPTZ | | |

#### `inference_log` — 推理日志（采样存储）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGSERIAL | PK | |
| deployment_id | UUID | FK | |
| model_version_id | UUID | FK | 实际路由版本 |
| request_id | VARCHAR(64) | | traceId |
| input_features | JSONB | | 输入（可脱敏） |
| prediction | JSONB | | 预测结果 |
| latency_ms | INT | | 延迟 |
| status_code | INT | | HTTP 状态 |
| created_at | TIMESTAMPTZ | NOT NULL | |

**分区策略**：按月分区 `PARTITION BY RANGE (created_at)`，保留 90 天

---

### 3.10 模型监控

#### `monitor_config` — 监控配置

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| deployment_id | UUID | FK | |
| drift_method | VARCHAR(32) | DEFAULT 'psi' | psi/ks |
| drift_threshold | DOUBLE PRECISION | DEFAULT 0.2 | PSI 阈值 |
| performance_metrics | JSONB | | 监控的性能指标 |
| alert_channels | JSONB | | 告警渠道配置 |
| is_enabled | BOOLEAN | DEFAULT true | |
| created_at / updated_at | TIMESTAMPTZ | | |

#### `drift_report` — 漂移检测报告

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| deployment_id | UUID | FK | |
| feature_name | VARCHAR(128) | | 特征名 |
| method | VARCHAR(32) | | psi/ks |
| score | DOUBLE PRECISION | | 漂移分数 |
| is_drifted | BOOLEAN | | 是否漂移 |
| reference_period | TSRANGE | | 参考窗口 |
| current_period | TSRANGE | | 当前窗口 |
| detail | JSONB | | 分布对比详情 |
| created_at | TIMESTAMPTZ | NOT NULL | |

#### `monitor_alert` — 告警记录

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| deployment_id | UUID | FK | |
| alert_type | VARCHAR(64) | NOT NULL | data_drift/performance/latency |
| severity | VARCHAR(16) | DEFAULT 'warning' | info/warning/critical |
| message | TEXT | NOT NULL | |
| detail | JSONB | | |
| status | VARCHAR(32) | DEFAULT 'open' | open/acknowledged/resolved |
| acknowledged_by | UUID | FK, NULL | |
| created_at / resolved_at | TIMESTAMPTZ | | |

---

### 3.11 资源配额

#### `resource_quota` — 租户资源配额

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | |
| tenant_id | UUID | FK, UNIQUE | |
| max_gpu_hours | INT | DEFAULT 1000 | 月度 GPU 小时 |
| max_storage_gb | INT | DEFAULT 500 | 存储上限 GB |
| max_concurrent_jobs | INT | DEFAULT 5 | 并发训练任务 |
| max_deployments | INT | DEFAULT 10 | 部署实例上限 |
| used_gpu_hours | DOUBLE PRECISION | DEFAULT 0 | 已用 GPU 小时 |
| used_storage_gb | DOUBLE PRECISION | DEFAULT 0 | 已用存储 |
| updated_at | TIMESTAMPTZ | | |

---

## 4. 枚举值定义

```sql
-- 训练任务状态
CREATE TYPE training_job_status AS ENUM (
    'pending', 'queued', 'running', 'success', 'failed', 'cancelled', 'paused'
);

-- 模型阶段
CREATE TYPE model_stage AS ENUM (
    'none', 'staging', 'production', 'archived'
);

-- 部署状态
CREATE TYPE deployment_status AS ENUM (
    'pending', 'running', 'stopped', 'failed', 'scaling'
);
```

## 5. 索引策略汇总

| 表 | 索引 | 用途 |
|----|------|------|
| training_job | (tenant_id, status) | 任务列表筛选 |
| training_metric | (training_job_id, epoch) | 训练曲线查询 |
| inference_log | (deployment_id, created_at DESC) | 推理日志分页 |
| audit_log | (tenant_id, created_at DESC) | 审计查询 |
| dataset_version | (dataset_id, version) | 版本查找 |
| model_version | (model_id, stage) | 按阶段查模型 |

## 6. 数据迁移策略

- 每个微服务独立 Alembic 迁移目录，共享 `platform-common` 的 Base Model
- 初期采用**单库多 Schema** 方案（`data`、`training`、`registry` 等 schema），降低运维复杂度
- 生产规模化后可拆分为独立数据库实例

```sql
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS data;
CREATE SCHEMA IF NOT EXISTS feature;
CREATE SCHEMA IF NOT EXISTS training;
CREATE SCHEMA IF NOT EXISTS experiment;
CREATE SCHEMA IF NOT EXISTS registry;
CREATE SCHEMA IF NOT EXISTS inference;
CREATE SCHEMA IF NOT EXISTS monitor;
```

## 7. MLflow 与平台库表关系

| 平台表 | MLflow 实体 | 同步策略 |
|--------|-------------|----------|
| experiment | Experiment | 创建时双向注册 |
| experiment_run | Run | Worker 训练时写入 |
| model_version | Registered Model Version | 注册时同步 stage |
| training_metric | Metric (时序) | 双写：PG 供实时查询，MLflow 供长期存储 |
