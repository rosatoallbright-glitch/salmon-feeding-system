# 三文鱼智能投喂管理系统

基于 AI 协作的三文鱼养殖智能投喂管理系统。提供环境监测、智能投喂计算（Azevedo 模型）、告警规则引擎、企业微信集成等能力。

## 当前状态

| 里程碑 | 内容 | 状态 |
|--------|------|------|
| M1 基础框架 | 工程骨架、配置、异步数据库、中间件、Alembic 迁移、JWT 双 Token 认证 | ✅ 已完成 |
| M2 核心投喂 | 养殖池 CRUD、投喂计算引擎、环境模拟器、实时看板、仪表盘 | ✅ 已完成 |
| M3 告警与企微 | 规则引擎 + 企微 Webhook + WebSocket + 企微 AI 机器人 | ✅ 已完成 |
| M4 数据分析 | FCR、生长曲线、Web 端 RAG 知识问答 | ⏳ 计划中 |
| M5 生产部署 | RBAC、性能优化、上线 | ⏳ 计划中 |

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | FastAPI 0.115+ · SQLAlchemy 2.0 async · Alembic · PyJWT + bcrypt · structlog · httpx |
| 数据库 | PostgreSQL 16 + TimescaleDB 2.16（时序超表） |
| 前端 | React 18 · Vite 6 · Ant Design v6 · Recharts · TanStack React Query 5 |
| 实时 | WebSocket（告警推送） |
| 容器 | Docker + Docker Compose · Python 3.11 · pnpm 11 |

## 项目结构

```
salmon-feeding-system/
├── backend/
│   ├── src/
│   │   ├── main.py              # FastAPI 入口 + lifespan（引擎/模拟器启停）
│   │   ├── config.py            # Pydantic Settings（fail-fast）
│   │   ├── database.py          # 异步 engine + session + get_db
│   │   ├── seed.py              # 幂等初始化管理员
│   │   ├── auth/                # 认证模块（JWT 双 Token + bcrypt）
│   │   ├── pools/               # 养殖池 CRUD
│   │   ├── environment/         # 环境数据（TimescaleDB 超表读写）
│   │   ├── feeding/             # 投喂计算引擎 + 投喂/生长记录
│   │   ├── simulator/           # 环境模拟器（昼夜节律 + 异常注入）
│   │   ├── alert/               # 告警（规则引擎 + 企微 + WebSocket）
│   │   └── shared/              # errors / logging / middleware
│   ├── migrations/              # Alembic 迁移（0001→0003）
│   ├── tests/
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── lib/api-client.ts    # fetch 封装 + JWT + 401 自动刷新
│   │   ├── hooks/               # use-auth / use-pools / use-feeding / use-alerts / use-websocket 等
│   │   ├── components/          # Layout / ProtectedRoute / ui.tsx（antd 封装）/ EnvChart
│   │   ├── pages/               # Dashboard / PoolList / PoolDetail / FeedingCalculator / Alerts / AlertRules 等
│   │   └── types/               # 完整 TypeScript 类型定义
│   └── Dockerfile
├── data/                        # 养殖领域数据集（知识库 + 历史数据）
├── docker-compose.yml           # postgres + backend + frontend
├── .github/workflows/ci.yml     # CI：pytest + pnpm build
├── .env.example
└── *.md                         # PRD / 评审 / 任务拆解 / M1~M3 文档
```

## 快速开始

### 前置要求

- Docker Desktop（含 Docker Engine 与 Compose v2）
- 无需本机安装 PostgreSQL、Python 3.11 或 Node

### 启动步骤

```powershell
# 1. 复制环境变量模板并填写
Copy-Item .env.example .env
# 编辑 .env，替换以下值：
#   POSTGRES_PASSWORD        数据库密码
#   JWT_SECRET               至少 32 字符随机字符串
#   INITIAL_ADMIN_PASSWORD   开发管理员密码（至少 6 字符）

# 2. 构建并启动
docker compose up --build -d

# 3. 查看状态
docker compose ps
```

### 访问入口

| 入口 | 地址 | 说明 |
|------|------|------|
| 前端 | http://localhost:5173 | `admin` / 你设置的密码 |
| 后端 API | http://localhost:8000 | — |
| Swagger | http://localhost:8000/docs | OpenAPI 文档 |

### 模拟器与种子数据

后端启动后通过 API 操作：

```powershell
# 登录
$t = (curl -s -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' | jq -r .access_token)

# 生成 3 池 × 7 天种子数据
curl -s -X POST http://localhost:8000/api/simulator/seed \
  -H "Authorization: Bearer $t"

# 启动模拟器（每 30s 生成环境数据）
curl -s -X POST http://localhost:8000/api/simulator/start \
  -H "Authorization: Bearer $t"
```

### 告警演示

```powershell
# 注入低氧异常 → 引擎 2s 内生成 P0 告警
curl -s -X POST "http://localhost:8000/api/simulator/inject?pool_id=<POOL_ID>&mode=low_oxygen" \
  -H "Authorization: Bearer $t"

# 查看告警
curl -s http://localhost:8000/api/alerts \
  -H "Authorization: Bearer $t"
```

## 核心特性

### 投喂计算引擎
- Azevedo 基础模型：`FI = 0.006 × BW^0.80 × e^(0.287×T − 0.012×T²)`
- Hill 溶氧修正 + FAO 投喂表降级
- 高/低温边界拒绝 + 分餐频率 + 粒径匹配

### 告警规则引擎
- 5 条默认规则：溶氧过低(P0)、水温过高/低(P0/P1)、氨氮超标(P1)、数据中断(P1)
- asyncio 30s 轮询 + 状态机（active→acknowledged→recovered）+ 去重
- 异常注入即刻触发，不等轮询周期

### 企业微信集成
- 群机器人 Webhook 推送（告警/恢复/日报三种模板 + 重试降级）
- 内置 AI 机器人（零代码后台配置，基于 6 份领域文档的知识集问答）
- 推送成功率监控（alert_push_log 表）

### 实时推送
- WebSocket `/ws/alerts`（告警创建/状态变更实时广播）
- 前端自动重连 + 心跳 + Token 鉴权

## 环境变量

完整清单见 `.env.example`。关键变量：

| 变量 | 必填 | 默认 | 说明 |
|------|------|------|------|
| `POSTGRES_PASSWORD` | ✅ | — | 数据库密码 |
| `JWT_SECRET` | ✅ | — | JWT 密钥，至少 32 字符 |
| `INITIAL_ADMIN_PASSWORD` | ✅ | — | 管理员初始密码 |
| `SIMULATOR_AUTOSTART` | — | false | 启动时自动开启模拟 |
| `SEED_ON_STARTUP` | — | false | 启动时自动生成种子 |
| `WECHAT_WEBHOOK_URL` | — | — | 企微群机器人 Webhook |

## 本地开发

### 后端

```powershell
# 迁移
docker compose exec backend alembic upgrade head
docker compose exec backend alembic revision --autogenerate -m "描述"

# 测试
docker compose exec backend python -m pytest -q

# 源码挂载 ./backend/src 和 ./backend/migrations，修改即热重载
```

### 前端

```powershell
cd frontend && pnpm install && pnpm dev
# Vite 代理 /api/* → http://localhost:8000
```

## API 端点汇总（M3 累计 30+）

| 模块 | 端点 |
|------|------|
| auth | `POST /api/auth/login` `/refresh` `GET /me` |
| pools | `GET/POST /api/pools` `GET/PUT/DELETE /api/pools/{id}` |
| environment | `GET /environment/current` `/history` `POST /ingest` |
| feeding | `POST /feeding/calculate` `GET/POST /feeding/records` |
| growth | `GET/POST /growth/records` |
| simulator | `POST /simulator/start` `/stop` `/seed` `/inject` `/inject/clear` `GET /status` |
| alerts | `GET /api/alerts` `/summary` `/{id}` `POST /{id}/ack` `/recover` `/test-wechat` `/daily-report` |
| rules | `GET/POST /api/alert-rules` `PUT /{id}` `POST /{id}/toggle` |
| WS | `/ws/alerts` |

## 文档导航

| 文档 | 说明 |
|------|------|
| `PRD-v2-智能投喂管理系统-模拟环境版.md` | 产品需求文档 |
| `评审材料-设计与研发评审.md` | 设计评审材料 |
| `研发任务拆解与进度管理.md` | 里程碑与任务拆解 |
| `AGENTS.md` | AI 协作指南 |
| `M1-基础框架开发文档.md` / `M1-完成报告.md` / `M1-测试文档.md` | M1 文档 |
| `M2-核心投喂开发文档.md` / `M2-完成报告.md` / `M2-测试文档.md` | M2 文档 |
| `M3-告警与企微开发文档.md` / `M3-完成报告.md` / `M3-测试文档.md` | M3 文档 |

## 许可

私有项目，未授权不得复制或分发。
