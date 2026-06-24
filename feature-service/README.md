# feature-service

特征工程服务 — Pipeline DAG 编排与执行。

- **API 前缀**：`/api/v1/features`
- **端口**：8002
- **依赖**：PostgreSQL、Redis、MinIO

## 内置算子

SimpleImputer、StandardScaler、MinMaxScaler、LabelEncoder、SelectKBest、PCA

## 启动

```bash
export PYTHONPATH="platform-common/src:feature-service/src"
python3 -m feature_service.main
```

## 主要接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/features/operators` | 可用算子列表 |
| POST | `/api/v1/features/pipelines` | 创建 Pipeline |
| POST | `/api/v1/features/pipelines/{id}/execute` | 执行 Pipeline |
| GET | `/api/v1/features/feature-sets` | 特征集列表 |
