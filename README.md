# 三文鱼智能投喂管理系统

基于 AI 协作的三文鱼养殖智能投喂管理系统。提供环境监测、智能投喂计算、告警与企业微信集成、FCR/生长分析等能力。

## 当前状态

| 里程碑 | 内容 | 状态 |
|--------|------|------|
| M1 基础框架 | 工程骨架、配置、异步数据库、中间件、Alembic 迁移、JWT 双 Token 认证、前端登录链路 | ✅ 已完成 |
| M2 核心投喂 | 养殖池 CRUD、环境数据接入、投喂计算引擎、实时看板 | 🚧 进行中 |
| M3 告警集成 | 告警规则引擎、企业微信推送 | ⏳ 计划中 |
| M4 数据分析 | FCR、生长曲线、RAG 知识问答 | ⏳ 计划中 |
| M5 生产部署 | 多阶段构建、性能优化、上线 | ⏳ 计划中 |

详见 `研发任务拆解与进度管理.md` 和 `PRD-三文鱼智能投喂管理系统.md`。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | FastAPI 0.115+ · SQLAlchemy 2.0 async · Alembic · PyJWT + bcrypt · structlog |
| 数据库 | PostgreSQL 16 + TimescaleDB 2.16 |
| 前端 | React 18 · Vite 6 · Tailwind CSS 4 · React Router 7 · TanStack React Query 5 |
| 容器 | Docker + Docker Compose · Python 3.11 · Node 24 + pnpm 11.10 |

## 项目结构

```
salmon-feeding-system/
├── backend/
│   ├── src/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py            # Pydantic Settings 集中配置（fail-fast）
│   │   ├── database.py          # 异步 engine + session + check_db
│   │   ├── seed.py              # 幂等初始化开发管理员
│   │   ├── auth/                # 认证模块（models/schemas/service/router/dependencies）
│   │   ├── feeding/             # 投喂模块（M2 填充）
│   │   ├── environment/         # 环境模块（M2 填充）
│   │   ├── alert/               # 告警模块（M3 填充）
│   │   └── shared/              # errors / logging / middleware
│   ├── migrations/              # Alembic 迁移
│   ├── tests/
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── lib/api-client.ts    # 类型化 fetch + JWT + 401 自动刷新
│   │   ├── hooks/use-auth.tsx   # AuthProvider + useAuth
│   │   ├── pages/               # Login / Dashboard / Placeholder
│   │   ├── components/          # Layout / ProtectedRoute
│   │   └── types/
│   └── Dockerfile
├── docker-compose.yml           # postgres + backend + frontend
├── .env.example
└── *.md                         # PRD / 评审 / 任务拆解 / M1 文档
```

## 快速开始

### 前置要求

- Docker Desktop 4.82+（含 Docker Engine 29.6+ 与 Compose v2）
- 无需本机安装 PostgreSQL、Python 3.11 或 Node；后端在容器内运行，前端也可在容器内运行

### 启动步骤

```powershell
# 1. 复制环境变量模板并填写
Copy-Item .env.example .env
# 编辑 .env，替换以下值（务必修改，示例值不可直接用于生产）：
#   POSTGRES_PASSWORD        数据库密码
#   JWT_SECRET               至少 32 字符的随机字符串
#   INITIAL_ADMIN_PASSWORD   开发管理员密码（至少 8 字符）
```

生成随机 JWT_SECRET：

```powershell
-join ((48..57)+(65..90)+(97..122) | Get-Random -Count 64 | ForEach-Object {[char]$_})
```

```powershell
# 2. 校验 Compose 配置展开
docker compose config

# 3. 构建并启动三服务
docker compose up --build -d

# 4. 查看服务状态
docker compose ps
```

### 访问入口

| 入口 | 地址 | 说明 |
|------|------|------|
| 前端 | http://localhost:5173 | 登录页 → 输入 `admin` / 你设置的密码 → 跳转仪表盘 |
| 后端 API | http://localhost:8000 | 健康检查 / 鉴权接口 |
| Swagger 文档 | http://localhost:8000/docs | OpenAPI 交互式文档 |

### 健康检查

```powershell
# 存活
curl http://localhost:8000/health
# → {"status":"ok"}

# 就绪（含数据库连接状态）
curl http://localhost:8000/ready
# → {"status":"ok","checks":{"database":{"status":"ok"}}}
```

### 登录验证

```powershell
# 登录获取双 Token
curl -X POST http://localhost:8000/api/auth/login `
  -H "Content-Type: application/json" `
  -d '{"username":"admin","password":"<你设置的密码>"}'

# 带 access_token 访问当前用户
curl http://localhost:8000/api/auth/me `
  -H "Authorization: Bearer <access_token>"
```

## 环境变量

完整清单见 `.env.example`。关键变量：

| 变量 | 必填 | 默认 | 说明 |
|------|------|------|------|
| `POSTGRES_PASSWORD` | ✅ | — | 数据库密码 |
| `JWT_SECRET` | ✅ | — | JWT 签名密钥，至少 32 字符 |
| `INITIAL_ADMIN_PASSWORD` | ✅ | — | 开发管理员初始密码，至少 8 字符 |
| `INITIAL_ADMIN_USERNAME` | — | admin | 开发管理员用户名 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | — | 15 | Access Token 有效期 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | — | 7 | Refresh Token 有效期 |
| `CORS_ORIGINS` | — | http://localhost:5173 | 允许的跨域来源 |

> ⚠️ `.env` 已在 `.gitignore` 中忽略，**切勿**将真实密钥提交到版本库。生产环境必须重新生成所有密钥，不得复用示例值。

## 本地开发

### 后端（容器内）

```powershell
# 进入后端容器执行命令
docker compose exec backend alembic revision --autogenerate -m "描述"
docker compose exec backend alembic upgrade head
docker compose exec backend python -m src.seed

# 运行测试
docker compose exec backend pytest
```

源码通过卷挂载 `./backend/src` 与 `./backend/migrations`，修改即热重载。

### 前端（容器或本机）

容器内已自动热重载。如需本机开发：

```powershell
cd frontend
pnpm install
pnpm dev
```

`vite.config.ts` 默认将 `/api/*` 代理到 `http://localhost:8000`，确保请求转至本机后端容器。

## M1 已实现功能

- **工程骨架**：feature-first 后端结构 + 前端路由骨架
- **集中配置**：Pydantic Settings 启动时 fail-fast 校验
- **异步数据库**：asyncpg + SQLAlchemy 2.0 + Alembic 迁移 + 幂等 seed
- **全局中间件**：请求 ID 注入、structlog JSON 日志、CORS、统一错误处理
- **JWT 双 Token 认证**：access 15min + refresh 7d，bcrypt 密码哈希
- **前端登录链路**：登录页 → Vite 代理 → 401 单次自动刷新 → 路由保护
- **一键部署**：`docker compose up` 启动 postgres + backend + frontend

M1 验收清单 M1-AC-01 ~ M1-AC-10 全部通过，详见 `M1-完成报告.md`。

## 文档导航

| 文档 | 说明 |
|------|------|
| `PRD-三文鱼智能投喂管理系统.md` | 产品需求文档 v1.0 |
| `PRD-v2-智能投喂管理系统-模拟环境版.md` | 模拟环境版 PRD |
| `评审材料-设计与研发评审.md` | 设计与研发评审材料 |
| `研发任务拆解与进度管理.md` | 里程碑与任务拆解 |
| `M1-基础框架开发文档.md` | M1 开发指引 |
| `M1-完成报告.md` | M1 完成报告与验收记录 |
| `M1-测试文档.md` | M1 测试文档 |
| `M2-核心投喂开发文档.md` | M2 开发指引 |

## 许可

私有项目，未授权不得复制或分发。