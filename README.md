# 询盘雷达 Inquiry Radar

> 外贸询盘智能分级与回复助手 —— 把业务员每天 90 分钟的初筛，压缩到 8 分钟人审。

工厂（Brand Horizon · LED 户外照明）每天收到来自阿里国际站、官网、WhatsApp、微信的询盘，混杂着真实项目、小单、求职、SEO 推销和钓鱼邮件。本项目用一套**可解释的规则引擎**完成结构化抽取、六维评分、A/B/C/D 分级、回复草稿生成与人工审核留痕，并以**企业级分层架构**交付：领域层纯函数、应用层用例、基础设施层可替换、API 层统一信封。

![数据看板](shot-dashboard.png)

## 核心能力

| 能力 | 说明 |
| --- | --- |
| 询盘接入 | 邮件/阿里/官网/WhatsApp/微信五渠道统一入库，支持 API 接入与模拟询盘演示 |
| 结构化抽取 | 产品、数量、认证（UL/CE/TUV/ENEC）、国家、价格条款、付款方式、语言（中英西俄法德意葡） |
| 六维评分 | 需求匹配 30 + 采购角色 20 + 数量规模 15 + 认证 15 + 公司可信 10 + 意向紧急 10 |
| 分级与路由 | A ≥75 / B ≥50 / C ≥25 / D；风险询盘（钓鱼/求职/推销/一次性邮箱/非目标产品）自动归档 |
| 草稿生成 | 多语言模板草稿；可选 LLM 润色；**硬护栏**：不报价、不承诺交期、不编造认证 |
| 人工审核 | 改稿 / 通过 / 拒绝 / 转工程，全量审计事件，杜绝自动发送 |
| 效果评估 | 与销售人工标注逐条对比，输出一致率、混淆矩阵、各等级 P/R |
| 运营看板 | 总量、待处理、A 级占比、预估节省人时、渠道/等级分布、今日优先队列 |

## 架构

```
api/            组合根：FastAPI 应用、路由、Schema、中间件、异常处理、鉴权
application/    用例层：InquiryService 编排用例；端口（Protocol）定义仓储与样本源
domain/         领域层：纯函数（抽取/评分/草稿/评估）+ 数据模型，不依赖框架与数据库
infrastructure/ 基础设施：SQLAlchemy 仓储、Alembic 迁移、JSON 样本、LLM 适配器
bootstrap.py    依赖装配容器（显式注入，无全局单例）
```

依赖方向单向向内：`api → application → domain`，`infrastructure` 只被 `bootstrap` 装配。领域层零 IO，可直接单元测试；仓储有 Protocol 接口，SQLite/PostgreSQL 或内存实现可替换。

```
inquiry-radar/
├─ src/inquiry_radar/
│  ├─ api/            app.py(create_app) · routers/ · schemas.py · responses.py · middleware.py · handlers.py · deps.py
│  ├─ application/    services.py · ports.py
│  ├─ domain/         extraction.py · scoring.py · drafting.py · evaluation.py · models.py · constants.py
│  ├─ infrastructure/ models.py(ORM) · repository.py · db.py · seed.py · llm.py
│  ├─ config.py       pydantic-settings，全部 INQUIRY_* 环境变量
│  ├─ errors.py       领域错误 + 稳定错误码
│  ├─ logging_conf.py 结构化 JSON 日志 + request_id 贯穿
│  └─ __main__.py     serve / seed / evaluate 三个命令
├─ migrations/        Alembic 版本化迁移
├─ web/               原生前端（无构建），由 API 挂载
├─ data/              28 条标注样例（inquiries.json）与运行时 SQLite
├─ tests/             30 个用例：领域/仓储/服务/API/鉴权
├─ Dockerfile · docker-compose.yml · .github/workflows/ci.yml
└─ 方案-询盘智能分级与自动回复.md
```

## 快速开始

```powershell
cd D:\c_\inquiry-agent
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"          # 已安装可跳过

python run.py seed --force       # 重建演示库（28 条样例）
python run.py                    # 启动 http://127.0.0.1:8765
```

打开页面按 `空格` 生成一条模拟询盘，按 `A` 通过当前草稿。

Docker 一键部署：

```powershell
docker compose up --build       # http://127.0.0.1:8000，数据卷持久化 SQLite
```

## 配置（环境变量 / .env）

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `INQUIRY_ENVIRONMENT` | development | 环境标识 |
| `INQUIRY_HOST` / `INQUIRY_PORT` | 127.0.0.1 / 8765 | 监听地址 |
| `INQUIRY_DATABASE_URL` | 空（data/inquiry_radar.db） | 支持 PostgreSQL：`postgresql+psycopg://...` |
| `INQUIRY_AUTO_MIGRATE` | true | 启动时执行 Alembic 迁移；生产可关闭改为发布流水线执行 |
| `INQUIRY_SEED_ON_STARTUP` | true | 空库自动灌样例；生产建议 false |
| `INQUIRY_API_KEY` | 空 | 非空即启用 `X-API-Key` 鉴权（健康检查除外） |
| `INQUIRY_LLM_BASE_URL` / `_API_KEY` / `_MODEL` | 空 / 空 / deepseek-chat | OpenAI 兼容接口，用于草稿润色；失败自动回退模板 |
| `INQUIRY_LOG_LEVEL` / `INQUIRY_LOG_JSON` | INFO / false | 日志级别与 JSON 格式 |

## 命令

```powershell
python run.py serve --host 0.0.0.0 --port 8000 --environment production
python run.py seed [--force]      # 首次灌库；--force 清空重建
python run.py evaluate            # 打印分级一致率与混淆矩阵
python -m inquiry_radar ...       # 等价入口
```

## API（统一信封 `{code, message, data, request_id}`）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v1/health` | 健康检查（公开，供探针） |
| GET | `/api/v1/system` | 运行信息（受鉴权） |
| GET | `/api/v1/dashboard` | 看板聚合 |
| GET | `/api/v1/inquiries?grade=A&status=pending&q=&page=1&page_size=20` | 列表 |
| POST | `/api/v1/inquiries` | 接入询盘，自动分级 + 草稿（201） |
| GET | `/api/v1/inquiries/{id}` | 详情 + 审计事件 |
| PUT | `/api/v1/inquiries/{id}/draft` | 改稿 |
| POST | `/api/v1/inquiries/{id}/approve` | 通过（不真实发送） |
| POST | `/api/v1/inquiries/{id}/reject` | 拒绝归档 |
| POST | `/api/v1/inquiries/{id}/escalate` | 转工程 |
| POST | `/api/v1/inquiries/{id}/regenerate` | 重算分级与草稿（已处置返回 409） |
| POST | `/api/v1/inquiries/actions/simulate` | 生成模拟询盘 |
| GET | `/api/v1/events` | 审计日志 |
| GET | `/api/v1/evaluation` | 分级一致率评估 |

错误码稳定可编程：`NOT_FOUND / CONFLICT / INVALID_ARGUMENT / UNAUTHORIZED / INTERNAL_ERROR`；每个响应与日志都带 `X-Request-ID`。

## 测试与质量

```powershell
pytest                    # 30 个用例
pytest --cov              # 覆盖率
ruff check .              # lint
alembic check             # 确认模型与迁移无漂移
```

- 28 条标注样例分级一致率 **100%**（28/28），混淆矩阵全部落在对角线。
- 覆盖：抽取（多语言、数量优先级、国家推断）、评分阈值与护栏（小单封顶 C、一次性邮箱 D）、草稿安全（无价格承诺、注入不泄漏）、服务状态机、API 信封/分页/鉴权/错误、仓储筛选与统计。

## 设计决策与边界

1. **规则引擎优先，LLM 只做润色**：分级可解释、可回归、零幻觉；LLM 输出必须过护栏，失败回退模板。
2. **人在环，不自动发送**：系统只生成草稿并留痕，回复由业务员确认；合规与客户关系风险可控。
3. **演示即配好**：默认 SQLite + 自动迁移 + 自动灌样例，克隆即跑；生产切换 PostgreSQL、关闭自动灌库、配置 API Key。
4. **可观测**：结构化日志、request_id、健康检查、审计事件四件套，满足运维与追责需要。
5. **不做 CRM 全量重写**：通过 `labels/crm` 字段保留人工标注与 CRM 线索号，后续可对接现有系统。

## 路线图

- [ ] 接入真实邮箱 / 阿里国际站 OpenAPI，替换模拟渠道
- [ ] 销售改稿偏好学习（few-shot），逐步提升草稿采纳率
- [ ] PostgreSQL 行级审计与多租户
- [ ] 前端工程化（React/Vite）与角色权限（销售/主管/管理员）
- [ ] 报价单结构化校验与 ERP 库存联动（仍需人审）