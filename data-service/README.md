# data-service

数据集管理服务 — 上传、版本控制、预览、统计分析、数据质量检测。

- **API 前缀**：`/api/v1/datasets`
- **端口**：8001
- **依赖**：PostgreSQL、Redis、MinIO

## 启动

```bash
export PYTHONPATH="platform-common/src:data-service/src"
python3 -m data_service.main
```

## 主要接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/datasets` | 创建数据集 |
| GET | `/api/v1/datasets` | 列表（分页） |
| POST | `/api/v1/datasets/{id}/versions` | 上传版本（multipart） |
| GET | `/api/v1/datasets/{id}/versions/{vid}/preview` | 数据预览 |
| GET | `/api/v1/datasets/{id}/versions/{vid}/statistics` | 统计分析 |
| GET | `/api/v1/datasets/{id}/versions/{vid}/quality-report` | 质量报告 |
