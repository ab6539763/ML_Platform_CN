# MLOps 平台 — 模块职责说明

## 模块依赖关系

```mermaid
flowchart BT
    COMMON["platform-common"]
    AZ["algorithm-zoo"]

    COMMON --> DS["data-service"]
    COMMON --> FS["feature-service"]
    COMMON --> TS["training-service"]
    COMMON --> TUS["tuning-service"]
    COMMON --> ES["experiment-service"]
    COMMON --> MR["model-registry"]
    COMMON --> IS["inference-service"]
    COMMON --> MS["monitor-service"]
    COMMON --> AS["admin-service"]
    COMMON --> GW["gateway"]

    AZ --> TS
    AZ --> TUS
    AZ --> IS

    DS --> FS
    DS --> TS
    FS --> TS
    TS --> ES
    TS --> MR
    TUS --> TS
    MR --> IS
    IS --> MS
    AS --> GW
```

---

## 1. platform-common（通用基础库）

**职责**：所有微服务共享的基础设施代码，以 Python Package 形式被各服务依赖。

| 子模块 | 职责 |
|--------|------|
| `config` | 基于 Pydantic Settings 的配置管理，支持 `.env` 与环境变量 |
| `exceptions` | 统一业务异常体系（`BizException`、`NotFoundError` 等） |
| `schemas` | 统一 API 返回体 `ApiResponse[T]`、分页 `PageResult` |
| `security` | JWT 生成/校验、密码哈希、RBAC 装饰器 |
| `middleware` | traceId 注入、请求日志、全局异常处理中间件 |
| `utils` | 时间工具、UUID 工具、MinIO 客户端封装 |
| `constants` | 枚举常量（任务状态、模型阶段等） |

**对外接口**：Python Package `platform_common`，无独立 HTTP 服务。

**关键设计**：
```python
# 统一返回体示例
class ApiResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = "success"
    data: T | None = None
    trace_id: str
    timestamp: datetime
```

---

## 2. data-service（数据集管理服务）

**职责**：数据集全生命周期管理，平台数据入口。

| 功能 | 说明 |
|------|------|
| 数据集 CRUD | 创建、查询、删除数据集 |
| 多格式上传 | CSV、Parquet、JSON、图像文件夹（ZIP） |
| 版本管理 | 语义化版本，父子血缘追踪 |
| 数据预览 | 分页预览表格数据 / 图像缩略图 |
| 统计分析 | 缺失值、分布直方图、相关性矩阵（Pandas/Polars） |
| 质量检测 | 自动生成质量报告，写入 `data_quality_report` |
| 存储 | 文件上传 MinIO，元数据写入 PostgreSQL |

**API 前缀**：`/api/v1/datasets`

**核心依赖**：MinIO、PostgreSQL、Celery（大文件异步解析）

**目录结构**：
```
data-service/
├── src/data_service/
│   ├── api/          # FastAPI 路由
│   ├── core/         # 业务配置
│   ├── models/       # SQLAlchemy ORM
│   ├── schemas/      # Pydantic 请求/响应
│   ├── services/     # 业务逻辑
│   └── repositories/ # 数据访问层
├── alembic/          # 数据库迁移
└── tests/
```

---

## 3. feature-service（特征工程服务）

**职责**：特征变换、特征选择、Pipeline DAG 编排与执行。

| 功能 | 说明 |
|------|------|
| Pipeline 定义 | JSON DAG 描述特征处理节点 |
| 内置算子 | 标准化、编码、缺失值填充、特征选择、PCA 等 |
| Pipeline 执行 | 自研 DAG 引擎拓扑调度 |
| 特征集产出 | 处理后特征集存储 MinIO，元数据入库 |
| 与训练集成 | training-service 可引用 `feature_set_id` |

**API 前缀**：`/api/v1/features`

**DAG 节点示例**：
```json
{
  "nodes": [
    {"id": "impute", "type": "SimpleImputer", "params": {"strategy": "mean"}},
    {"id": "scale", "type": "StandardScaler", "params": {}},
    {"id": "select", "type": "SelectKBest", "params": {"k": 10}}
  ],
  "edges": [
    {"from": "impute", "to": "scale"},
    {"from": "scale", "to": "select"}
  ]
}
```

---

## 4. algorithm-zoo（算法库）

**职责**：可插拔算法注册中心，统一 sklearn 与 PyTorch Lightning 训练接口。

| 分类 | 内置算法 |
|------|----------|
| 经典 ML | LinearRegression、LogisticRegression、RandomForest、XGBoost、LightGBM、SVM |
| 深度学习 | MLP、CNN（LeNet/ResNet18）、LSTM、Transformer Encoder、AutoEncoder |

| 子模块 | 职责 |
|--------|------|
| `base` | `BaseAlgorithm` 抽象基类 |
| `classic` | sklearn / XGBoost / LightGBM 封装 |
| `neural` | PyTorch Lightning 模块封装 |
| `registry` | 算法注册与发现机制 |

**注册机制**：
```python
@register_algorithm("xgboost_classifier")
class XGBoostClassifier(SklearnAlgorithm):
    name = "xgboost_classifier"
    category = "classification"
    hyperparameter_schema = {...}
```

**对外接口**：Python Package，由 training-service / tuning-service 调用。

---

## 5. training-service（训练引擎服务）

**职责**：统一训练任务调度、异步执行、实时指标回传、Checkpoint 管理。

| 功能 | 说明 |
|------|------|
| 任务创建 | 表单配置：算法 + 数据集 + 超参 + 资源 |
| 异步执行 | Celery Worker 拉取任务，支持 CPU/GPU 队列 |
| 实时指标 | 训练 loss/metric 写入 Redis Stream，SSE 推送前端 |
| Checkpoint | 定期保存，支持断点续训 |
| 任务控制 | 取消、暂停、恢复 |
| GPU 调度 | 资源配额检查，GPU 任务排队 |
| MLflow 集成 | 训练过程自动记录到 experiment-service |

**API 前缀**：`/api/v1/training`

**Celery 队列设计**：
| 队列名 | 用途 |
|--------|------|
| `training.cpu` | sklearn / 轻量模型 |
| `training.gpu` | PyTorch GPU 训练 |
| `training.priority` | 高优先级任务 |

---

## 6. tuning-service（超参优化服务）

**职责**：基于 Optuna 的超参数搜索与可视化。

| 功能 | 说明 |
|------|------|
| 搜索空间配置 | 声明式 JSON 定义参数范围 |
| 采样策略 | Grid / Random / TPE（贝叶斯） |
| 并行试验 | 多 Celery Worker 并行执行 Trial |
| 早停剪枝 | Median Pruner / ASHA |
| 结果回填 | 最优参数自动创建正式训练任务 |
| 可视化数据 | 提供平行坐标图、参数重要性、收敛曲线数据 |

**API 前缀**：`/api/v1/tuning`

---

## 7. experiment-service（实验跟踪服务）

**职责**：MLflow 适配层，实验记录与多实验对比。

| 功能 | 说明 |
|------|------|
| 实验管理 | 创建/查询实验组 |
| Run 记录 | 与 MLflow Run 双向同步 |
| 指标对比 | 多实验横向指标表格与图表 |
| 可视化数据 | 混淆矩阵、ROC、PR 曲线数据接口 |
| Artifact | 模型文件、图表等制品管理 |

**API 前缀**：`/api/v1/experiments`

**MLflow 部署**：独立 MLflow Server（Tracking + Registry），PostgreSQL 后端存储。

---

## 8. model-registry（模型注册中心）

**职责**：模型版本管理、阶段流转、元数据治理。

| 功能 | 说明 |
|------|------|
| 模型注册 | 训练完成后自动/手动注册 |
| 版本管理 | 语义化版本，版本对比 |
| 阶段流转 | None → Staging → Production → Archived |
| 阶段历史 | 完整流转审计记录 |
| 模型元数据 | 输入输出签名、评估指标、来源训练任务 |
| 一键回滚 | Production 版本回退到历史版本 |
| ONNX 管理 | 记录 ONNX 导出路径 |

**API 前缀**：`/api/v1/models`

---

## 9. inference-service（在线推理服务）

**职责**：模型部署、实时/批量推理、A/B 测试、灰度发布。

| 功能 | 说明 |
|------|------|
| 一键部署 | 从 model-registry 选择版本部署为 API |
| 运行时 | PyTorch 原生 / ONNX Runtime 加速 |
| 实时推理 | 单条 REST API |
| 批量推理 | 异步批量任务 |
| A/B 测试 | 流量分配、指标对比 |
| 灰度发布 | Canary 流量百分比配置 |
| 自动扩缩 | K8s HPA 集成 |

**API 前缀**：`/api/v1/inference`

**推理 API 示例**：
```
POST /api/v1/inference/{deployment_id}/predict
Content-Type: application/json
{"features": [1.0, 2.0, 3.0]}
```

---

## 10. monitor-service（模型监控服务）

**职责**：数据漂移检测、性能监控、告警管理。

| 功能 | 说明 |
|------|------|
| 数据漂移 | PSI（群体稳定性指标）、KS 检验 |
| 预测分布 | 监控预测值分布变化 |
| 性能衰减 | 对比在线指标与离线基线 |
| 推理监控 | 延迟 P99、QPS、错误率 |
| 告警管理 | 告警规则、确认、关闭 |
| 定时检测 | Celery Beat 定时跑漂移检测 |

**API 前缀**：`/api/v1/monitor`

**PSI 阈值参考**：
| PSI 值 | 漂移程度 |
|--------|----------|
| < 0.1 | 无显著漂移 |
| 0.1 - 0.2 | 轻微漂移 |
| > 0.2 | 显著漂移，触发告警 |

---

## 11. admin-service（管理后台服务）

**职责**：用户/角色/权限、资源配额、系统监控、审计日志。

| 功能 | 说明 |
|------|------|
| 用户管理 | CRUD、密码重置、锁定 |
| 角色权限 | RBAC 角色与权限分配 |
| 租户管理 | 多租户 CRUD |
| 资源配额 | GPU 小时、存储、并发任务限制 |
| 系统监控 | 聚合 Prometheus 指标供前端展示 |
| 审计日志 | 查询、导出 |
| 任务调度 | 全局任务队列状态 |

**API 前缀**：`/api/v1/admin`

---

## 12. gateway（API 网关）

**职责**：统一入口、鉴权、限流、路由、审计。

| 功能 | 说明 |
|------|------|
| 路由转发 | 按路径前缀转发到各微服务 |
| JWT 鉴权 | 校验 Token，注入 user/tenant 上下文 |
| RBAC 检查 | 基于权限码拦截未授权请求 |
| 限流 | Redis 令牌桶，按用户/租户 |
| traceId | 生成并透传链路 ID |
| CORS | 跨域配置 |
| 健康检查 | 聚合各服务健康状态 |

**路由表**：
| 路径前缀 | 目标服务 |
|----------|----------|
| `/api/v1/datasets` | data-service |
| `/api/v1/features` | feature-service |
| `/api/v1/training` | training-service |
| `/api/v1/tuning` | tuning-service |
| `/api/v1/experiments` | experiment-service |
| `/api/v1/models` | model-registry |
| `/api/v1/inference` | inference-service |
| `/api/v1/monitor` | monitor-service |
| `/api/v1/admin` | admin-service |
| `/api/v1/auth` | admin-service（登录/刷新） |

---

## 13. web-ui（前端可视化管理平台）

**职责**：全功能可视化管理界面，中文优先。

| 页面模块 | 功能 |
|----------|------|
| 总览仪表盘 | 资源统计、任务数、GPU 使用率、实时图表 |
| 数据集管理 | 列表、上传、预览、统计图、版本树 |
| 训练中心 | 任务向导、列表、实时曲线、日志流 |
| 算法库 | 浏览算法、参数说明 |
| 超参优化 | 试验列表、平行坐标图、重要性图 |
| 实验对比 | 多实验指标表、混淆矩阵、ROC |
| 模型仓库 | 版本管理、阶段流转、指标详情 |
| 部署管理 | 发布、灰度、A/B、在线测试面板 |
| 模型监控 | 漂移趋势、性能图、告警中心 |
| 系统管理 | 用户、角色、权限、配额、审计 |

**技术栈**：Vue3 + TypeScript + Element Plus + Vite + Pinia + ECharts

---

## 14. 跨模块通用约定

### 14.1 API 版本

- 统一前缀 `/api/v1`
- 向后兼容，破坏性变更升 `v2`

### 14.2 认证头

```
Authorization: Bearer <access_token>
X-Tenant-Id: <tenant_id>        # 网关注入，前端不直接传
X-Trace-Id: <trace_id>          # 网关生成
```

### 14.3 分页参数

```
GET /api/v1/datasets?page=1&page_size=20&sort=-created_at
```

### 14.4 错误码规范

| code | 含义 |
|------|------|
| 0 | 成功 |
| 40001 | 参数校验失败 |
| 40100 | 未认证 |
| 40300 | 无权限 |
| 40400 | 资源不存在 |
| 42900 | 限流 |
| 50000 | 服务器内部错误 |

### 14.5 服务端口规划（开发环境）

| 服务 | 端口 |
|------|------|
| gateway | 8000 |
| data-service | 8001 |
| feature-service | 8002 |
| training-service | 8003 |
| tuning-service | 8004 |
| experiment-service | 8005 |
| model-registry | 8006 |
| inference-service | 8007 |
| monitor-service | 8008 |
| admin-service | 8009 |
| web-ui (Vite dev) | 5173 |
| MLflow | 5000 |
| PostgreSQL | 5432 |
| Redis | 6379 |
| MinIO | 9000 / 9001 (console) |
| Prometheus | 9090 |
| Grafana | 3000 |
