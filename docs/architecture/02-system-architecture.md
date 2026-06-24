# MLOps 平台 — 系统架构详图

## 1. 总体部署架构（生产环境）

```mermaid
flowchart TB
    subgraph Client["客户端"]
        Browser["浏览器 (web-ui)"]
        SDK["Python/REST SDK"]
    end

    subgraph Ingress["入口层"]
        Nginx["Ingress / Nginx"]
        GW["gateway 服务"]
    end

    subgraph Services["业务微服务集群"]
        DS["data-service"]
        FS["feature-service"]
        TS["training-service"]
        TUS["tuning-service"]
        ES["experiment-service"]
        MR["model-registry"]
        IS["inference-service"]
        MS["monitor-service"]
        AS["admin-service"]
    end

    subgraph Workers["异步计算"]
        CW["Celery Workers<br/>(CPU/GPU)"]
        AZ["algorithm-zoo"]
    end

    subgraph Infra["基础设施"]
        PG[("PostgreSQL")]
        RD[("Redis")]
        MN[("MinIO")]
        MLF["MLflow Server"]
        PR["Prometheus"]
        GF["Grafana"]
    end

    Browser --> Nginx
    SDK --> Nginx
    Nginx --> GW
    GW --> DS & FS & TS & TUS & ES & MR & IS & MS & AS
    TS --> CW
    TUS --> CW
    CW --> AZ
    DS & FS & TS & TUS & ES & MR & IS & MS & AS --> PG
    GW & TS & IS --> RD
    DS & MR & IS & CW --> MN
    ES --> MLF
    GW & TS & IS & MS --> PR
    PR --> GF
```

## 2. 请求处理时序（训练任务创建）

```mermaid
sequenceDiagram
    participant U as 用户 (web-ui)
    participant G as gateway
    participant T as training-service
    participant D as data-service
    participant Q as Redis/Celery
    participant W as Celery Worker
    participant M as MLflow
    participant R as model-registry

    U->>G: POST /api/v1/training/jobs (JWT)
    G->>G: 鉴权 + 限流 + traceId
    G->>T: 转发创建训练任务
    T->>D: 校验数据集版本存在
    D-->>T: 数据集元数据 + MinIO 路径
    T->>T: 写入 training_job 表 (PENDING)
    T->>Q: 投递 Celery 任务
    T-->>U: 返回 job_id (202 Accepted)

    Q->>W: 消费训练任务
    W->>W: 加载 algorithm-zoo 算法
    W->>W: 训练循环 + Checkpoint
  loop 每个 epoch
        W->>Q: 发布 metrics (Redis Stream)
        Q-->>U: SSE 推送 loss/accuracy
    end
    W->>M: log_metrics / log_artifact
    W->>R: 注册模型版本
    W->>T: 更新 job 状态 (SUCCESS)
```

## 3. 推理与 A/B 测试架构

```mermaid
flowchart LR
    Client["推理客户端"] --> GW["gateway"]
    GW --> IS["inference-service"]

    subgraph Routing["流量路由"]
        IS --> Router{"A/B Router"}
        Router -->|90%| ModelA["Model v1.2<br/>(Production)"]
        Router -->|10%| ModelB["Model v1.3<br/>(Canary)"]
    end

    ModelA --> RuntimeA["ONNX Runtime / PyTorch"]
    ModelB --> RuntimeB["ONNX Runtime / PyTorch"]

    IS --> MS["monitor-service"]
    MS --> Alert["告警中心"]
    IS --> PR["Prometheus<br/>latency/qps/error"]
```

## 4. 数据存储分层

```mermaid
flowchart TB
    subgraph Meta["元数据层 (PostgreSQL)"]
        Users["用户/角色/权限"]
        Datasets["数据集版本/血缘"]
        Jobs["训练/调优任务"]
        Models["模型版本/阶段"]
        Deploys["部署实例/A/B配置"]
        Audits["审计日志"]
    end

    subgraph Blob["对象存储层 (MinIO)"]
        RawData["原始数据集文件"]
        Processed["处理后特征集"]
        Weights["模型权重 .pt/.onnx"]
        Reports["质量报告/图表"]
    end

    subgraph Cache["缓存/队列层 (Redis)"]
        Sessions["Token 黑名单"]
        Queue["Celery Broker"]
        Metrics["实时训练指标 Stream"]
        RateLimit["API 限流计数器"]
    end

    subgraph Experiment["实验层 (MLflow)"]
        Runs["Experiment Runs"]
        Registry["Model Registry (MLflow)"]
    end
```

## 5. 算法抽象层设计

```mermaid
classDiagram
    class BaseAlgorithm {
        <<abstract>>
        +name: str
        +algorithm_type: str
        +hyperparameters: dict
        +fit(X, y, **kwargs)
        +predict(X)
        +save(path)
        +load(path)
        +export_onnx(path)
    }

    class SklearnAlgorithm {
        +fit()
        +predict()
        +predict_proba()
    }

    class LightningAlgorithm {
        +training_step()
        +validation_step()
        +configure_optimizers()
    }

    class AlgorithmRegistry {
        +register(name, cls)
        +get(name) BaseAlgorithm
        +list() list
    }

    BaseAlgorithm <|-- SklearnAlgorithm
    BaseAlgorithm <|-- LightningAlgorithm
    AlgorithmRegistry --> BaseAlgorithm
```

**设计要点**：

- `algorithm-zoo` 提供统一 `BaseAlgorithm` 接口，屏蔽 sklearn 与 PyTorch Lightning 差异
- `training-service` 通过 Registry 按名称动态实例化算法
- 超参搜索空间由 `tuning-service` 根据算法元数据自动生成

## 6. 工作流编排（Pipeline DAG）

```mermaid
flowchart LR
    A["数据加载节点"] --> B["数据清洗节点"]
    B --> C["特征变换节点"]
    C --> D["训练节点"]
    D --> E["评估节点"]
    E --> F["模型注册节点"]

    subgraph Engine["自研 DAG Engine"]
        Scheduler["拓扑排序调度器"]
        Executor["节点执行器"]
        State["状态持久化 (PostgreSQL)"]
    end

    Scheduler --> Executor
    Executor --> State
```

- 初期采用**自研轻量 DAG 引擎**（基于拓扑排序 + 状态机），避免 Prefect 额外运维成本
- 后续可通过 Adapter 切换为 Prefect 后端

## 7. 可观测性架构

```mermaid
flowchart TB
    subgraph Apps["应用服务"]
        S1["各微服务 FastAPI"]
    end

    subgraph Logs["日志"]
        StructLog["结构化 JSON 日志<br/>traceId / userId / requestId"]
        Filebeat["日志采集 (可选)"]
    end

    subgraph Metrics["指标"]
        Prom["Prometheus"]
        Exporters["/metrics 端点"]
        GPU["NVIDIA DCGM (GPU)"]
    end

    subgraph Dashboards["可视化"]
        Grafana["Grafana 仪表盘"]
        WebUI["web-ui 内置图表 ECharts"]
    end

  S1 --> StructLog
  S1 --> Exporters
  Exporters --> Prom
  GPU --> Prom
  Prom --> Grafana
  Prom --> WebUI
```

**关键指标**：

| 类别 | 指标示例 |
|------|----------|
| 系统 | CPU/内存/GPU 利用率、磁盘 IO |
| API | QPS、P99 延迟、4xx/5xx 错误率 |
| 训练 | epoch、loss、learning_rate、GPU 显存 |
| 推理 | 推理延迟、批量大小、模型加载时间 |
| 业务 | 活跃任务数、模型部署数、漂移告警数 |

## 8. Kubernetes 部署拓扑（生产）

```mermaid
flowchart TB
    subgraph K8s["Kubernetes 集群"]
        subgraph CPUNodes["CPU 节点池"]
            GW_P["gateway"]
            SVC_P["业务微服务 Pods"]
            CW_CPU["Celery CPU Workers"]
        end

        subgraph GPUNodes["GPU 节点池 (nvidia.com/gpu)"]
            CW_GPU["Celery GPU Workers<br/>nodeAffinity + tolerations"]
            INF_GPU["inference-service<br/>(高吞吐部署)"]
        end

        subgraph Stateful["有状态服务"]
            PG_STS["PostgreSQL (或外部 RDS)"]
            RD_STS["Redis Cluster"]
            MN_STS["MinIO Distributed"]
        end

        HPA["HPA 自动扩缩容"]
        CM["ConfigMap / Secret"]
    end

    Ingress["Ingress Controller"] --> GW_P
    HPA --> SVC_P & CW_GPU & INF_GPU
    CM --> GW_P & SVC_P
```

## 9. 网络与安全边界

```
Internet
   │
   ▼
[Ingress TLS 终止]
   │
   ▼
[gateway] ── 仅 gateway 对外暴露
   │
   ├── 内网 Service Mesh (可选 Istio)
   │
   └── 微服务仅 ClusterIP，禁止公网直连

PostgreSQL / Redis / MinIO：私有子网，安全组白名单
```

## 10. 高可用与容灾考虑

| 组件 | 策略 |
|------|------|
| gateway | 多副本 + HPA |
| 无状态微服务 | 多副本，滚动更新 |
| PostgreSQL | 主从复制 / 云 RDS 多可用区 |
| Redis | Sentinel 或 Cluster 模式 |
| MinIO | 分布式纠删码 |
| Celery Worker | GPU 队列与 CPU 队列分离，独立扩缩 |
| 训练任务 | Checkpoint 断点续训，任务幂等 |
