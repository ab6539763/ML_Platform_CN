# 第一阶段验证方式

本阶段交付物为**架构设计文档**与**项目目录结构**，不涉及可运行代码。验证重点为完整性与一致性审查。

## 1. 目录结构完整性检查

在项目根目录执行：

```bash
# 检查所有模块目录是否存在
for dir in platform-common data-service feature-service training-service \
  algorithm-zoo tuning-service experiment-service model-registry \
  inference-service monitor-service admin-service gateway web-ui \
  deploy docs scripts tests; do
  if [ -d "$dir" ]; then
    echo "✅ $dir"
  else
    echo "❌ $dir 缺失"
  fi
done
```

**预期结果**：13 个模块目录 + deploy/docs/scripts/tests 全部 ✅

## 2. 文档完整性检查

```bash
# 检查核心设计文档
docs=(
  "docs/architecture/01-overview.md"
  "docs/architecture/02-system-architecture.md"
  "docs/architecture/03-tech-stack.md"
  "docs/architecture/04-modules.md"
  "docs/database/01-er-design.md"
)

for doc in "${docs[@]}"; do
  if [ -f "$doc" ] && [ -s "$doc" ]; then
    lines=$(wc -l < "$doc")
    echo "✅ $doc ($lines 行)"
  else
    echo "❌ $doc 缺失或为空"
  fi
done
```

**预期结果**：5 份核心文档均存在且非空。

## 3. 架构一致性审查清单

请逐项确认（人工评审）：

- [ ] Monorepo 目录结构覆盖用户要求的 13 个模块
- [ ] 技术栈与约束条件完全一致（Python 3.11、FastAPI、PyTorch Lightning 等）
- [ ] 数据库 ER 设计覆盖：用户权限、数据集、训练、实验、模型、部署、监控
- [ ] 各模块 API 前缀与网关路由表一致
- [ ] 服务端口规划无冲突
- [ ] 分阶段交付路线图与用户需求 11 个阶段对齐
- [ ] 安全模型（JWT + RBAC + 限流 + 审计）已描述
- [ ] 国内部署适配（时区、镜像源、中文界面）已考虑

## 4. Mermaid 图表渲染检查

将以下文档中的 Mermaid 代码块粘贴到 [Mermaid Live Editor](https://mermaid.live) 验证渲染：

- `docs/architecture/02-system-architecture.md` — 6 张架构图
- `docs/database/01-er-design.md` — ER 关系图
- `docs/architecture/04-modules.md` — 模块依赖图

## 5. 本阶段不包含的内容（下一阶段预告）

| 内容 | 阶段 |
|------|------|
| `pyproject.toml` / 依赖管理 | 第二阶段 |
| 可运行 FastAPI 服务 | 第二阶段起 |
| Docker Compose 一键启动 | 第十一阶段 |
| 单元测试 | 第十阶段 |

## 6. 进入第二阶段的条件

确认以下事项后，回复「继续第二阶段」：

1. 目录结构与模块划分是否满足预期
2. 架构设计是否有需要调整的地方
3. 数据库 ER 设计是否覆盖业务场景
4. 技术选型是否有异议

---

**第二阶段预览**：搭建 `platform-common` 基础框架，包括统一返回体、异常处理、配置管理、JWT 鉴权、SQLAlchemy 数据库连接、Alembic 初始迁移、根目录 `pyproject.toml` 依赖管理，并提供可运行的健康检查 API。
