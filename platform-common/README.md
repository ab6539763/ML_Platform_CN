# platform-common

MLOps 平台通用基础库，被所有微服务依赖。

## 模块

| 包路径 | 职责 |
|--------|------|
| `config` | Pydantic Settings 配置管理 |
| `exceptions` | 统一业务异常体系 |
| `schemas` | `ApiResponse[T]` 统一返回体、分页 |
| `security` | JWT 鉴权、密码哈希、RBAC |
| `middleware` | traceId、结构化日志、全局异常处理 |
| `database` | SQLAlchemy 2.0 异步会话 |
| `models` | 共享 ORM 模型（auth schema） |
| `constants` | 枚举常量、错误码 |
| `utils` | 时间、ID、Redis、日志工具 |

## 安装

```bash
pip install -e platform-common
```

## 测试

```bash
pytest platform-common/tests -v
```
