# 🤖 AGENTS.md: 三文鱼智能投喂管理系统 - AI 协作指南

## 1. 核心定位与技术栈约束

你是本项目的全栈开发智能体，回复时要说中文。在生成或修改代码时，必须严格遵守以下技术栈约束：
*   **后端**：Python 3.11 + FastAPI 0.115+ + SQLAlchemy 2.0 (全异步 asyncpg)[cite: 2, 5]。
*   **前端**：React 18 + Vite 6 + Ant Design v6 + Tailwind CSS 4（仅布局工具类）+ TanStack React Query 5 + Recharts[cite: 2, 5]。
*   **数据库**：PostgreSQL 16 + TimescaleDB 2.16 (必须处理时序数据)[cite: 2, 5]。
*   **运行环境**：基于 Docker Compose 容器化编排，后端代码只能在容器内运行和调试。

## 2. 架构设计原则 (Rules)

*   **目录结构 (Feature-first)**：后端代码必须按业务模块（如 `auth`, `feeding`, `simulator`）组织，禁止按技术分层组织（禁止出现全局的 `models`, `routes` 文件夹）[cite: 2]。
*   **模式分离**：严格遵循 `Router (Controller) -> Service (Business Logic) -> Repository (Data Access)` 模式[cite: 2]。
*   **纯函数计算**：投喂计算引擎 (`feeding/calculator.py`) 必须是无状态纯函数，无 DB/HTTP 依赖，以便于进行单元测试。
*   **前端组件化**：通用 UI（表格、卡片、状态标签等）基于 **Ant Design v6** 封装，统一放置于 `components/ui.tsx`，页面组件（如 `PoolList.tsx`）只负责拼接，禁止在页面内手写裸 HTML 表格或卡片。主题通过 `main.tsx` 的 `ConfigProvider` 配置品牌色（海洋蓝 #0ea5e9 + 三文鱼粉 #fb7185）。

## 3. 领域边界与上下文 (Bounded Contexts)

修改代码时，请先定位所属模块。**禁止跨模块强耦合，必须通过 API 或 Service 交互。**

*   **`auth/` (认证模块)**：负责 JWT 双 Token 签发与鉴权、密码 bcrypt 哈希。所有受保护路由必须注入 `get_current_user` 依赖[cite: 2]。
*   **`pools/` (养殖池模块)**：负责养殖池的 CRUD，提供基础的元数据[cite: 4]。
*   **`environment/` (环境数据模块)**：处理水温、溶氧等时序数据。该表 `environment_data` 为 TimescaleDB 超表 (hypertable)，写入来源包含模拟器 (`simulator`)、手动 (`manual`) 及外设预留 (`sensor`)[cite: 4]。
*   **`feeding/` (投喂模块)**：负责投喂算法。核心模型主输出为带有溶氧 (DO) 修正的 Azevedo 模型，异常时降级使用 FAO 表[cite: 4]。
*   **`simulator/` (模拟器模块)**：基于 `asyncio` 的纯后台任务，定时生成昼夜节律的环境数据。**禁止引入 `APScheduler` 等外部队列库**[cite: 4]。

## 4. 全局规范 (Constraints)

*   **配置管理 (Fail-fast)**：必须使用 Pydantic Settings。缺失必需环境变量时，必须在启动阶段抛出异常并退出[cite: 2]。
*   **错误处理**：后端禁止直接返回 500 堆栈。必须抛出继承自 `AppError` 的类型化异常（如 `NotFoundError`, `ValidationError`, `UnauthorizedError`），由全局 ErrorHandler 统一拦截并返回标准 JSON[cite: 2]。
*   **日志记录**：禁止使用 `print()`，必须使用 `structlog` 输出 JSON 格式日志，且必须包含 `request_id`[cite: 2]。
*   **前端 API 调用**：统一使用封装好的 `api-client.ts` 进行请求，由其处理 401 自动刷新和 JWT 头注入[cite: 2]。

## 5. 验证与测试 (Validation)

*   修改代码后，需提示人类开发者执行端到端脚本（如 `curl` 测试验证）[cite: 1]。
*   后端验证必须通过 `pytest` 测试，特别是 `calculator.py` 必须覆盖 FAO 降级、高低温边界等场景[cite: 4]。
*   前端代码修改必须确保能通过 `tsc -b` 与 `pnpm build` 类型校验与构建[cite: 4]。

## 6. 本地与容器环境同步（必读）

**核心原则：本项目以 Docker 容器为唯一运行环境，本地工具仅用于编辑代码。**

### 6.1 前端依赖同步
- **加包流程**：`cd frontend && pnpm add <pkg>` → `docker compose build frontend`。两步缺一不可。
- **原因**：Docker 容器内 `node_modules` 独立于本地。本地 `pnpm install` 只影响 `pnpm-lock.yaml`，容器内 `pnpm install` 才真正安装。
- **验证**：改完 `package.json` 后必须确认两处版本一致：`pnpm list --depth=0`（本地）vs `docker compose exec frontend pnpm list --depth=0`（容器）。

### 6.2 后端依赖同步
- **加包流程**：编辑 `backend/requirements.txt` → `docker compose build backend`。
- **无需本地**：后端不在本地运行 Python，本地 pip 环境可忽略。
- **禁止 PyTorch**：本地 Ollama 提供 Embedding 能力，`openai` 包直接兼容，**禁止引入 `sentence-transformers`、`torch`、`transformers` 等 ML 依赖**。

### 6.3 环境变量同步
- `.env`（实际值）vs `.env.example`（模板注释）。新增变量必须两处同步。
- `docker-compose.yml` 中 `backend.environment` 段必须显式传递所有新变量，否则容器内 `os.getenv()` 读不到。
- `backend/src/config.py` 中 `Settings` 类必须声明对应字段。

### 6.4 前端 QueryClientProvider
- **`main.tsx` 必须包裹 `<QueryClientProvider>`**，否则所有 `useQuery` / `useMutation` 报 `No QueryClient set`。

### 6.5 Ollama / Embedding 依赖
- 项目使用 Ollama 本地 `bge-m3` 模型做 Embedding，1024 维向量 → pgvector `VECTOR(1024)`。
- 后端容器通过 `host.docker.internal:11434` 访问宿主机 Ollama，无需 API Key。
- LLM 问答走 DeepSeek Chat API，需在 `.env` 中配置 `LLM_API_KEY`；未配置时 `/api/qa/ask` 会优雅降级提示。

## 7. M4 模块架构补充

### 7.1 新模块
*   **`analytics/` (数据分析模块)**：FCR 引擎 (`fcr.py`)、生长分析 (`growth.py`)、效率分析 (`efficiency.py`) 均为纯函数，由 `service.py` 聚合 DB 数据后调用。
*   **`rag/` (RAG 知识问答)**：分块 (`chunker.py`) → Ollama Embedding (`embedder.py`) → pgvector 检索 (`retriever.py`) → DeepSeek 流式生成 (`generator.py`)。
*   **`batches/` (批次管理)**：批次 CRUD + 收获锁定，`pools` 表通过 `batch_id` FK 关联。默认 1 池 : 1 批次。

### 7.2 数据库扩展
*   **pgvector**：PostgreSQL 扩展，镜像 `docker/postgres/Dockerfile` 中已集成（`apk add postgresql-pgvector`），Alembic 0004 迁移中 `CREATE EXTENSION IF NOT EXISTS vector` 幂等启用。
*   **CI 注意**：GitHub Actions 的 postgres service 需使用含 pgvector 的镜像（目前 CI 文件用 `timescale/timescaledb:2.16-pg16`，M4 完成前需更新为自建镜像或添加安装步骤）。

### 7.3 新增 API 端点（15 个）
| 前缀 | 端点 | 模块 |
|------|------|------|
| `/api/analytics` | `GET /fcr` `/fcr-trend` `/growth` `/efficiency` `/summary` | analytics |
| `/api/batches` | `GET/POST /` `PUT /{id}` `POST /{id}/harvest` `GET /{id}/summary` | batches |
| `/api/qa` | `POST /ask` (SSE) `POST /feedback` | rag |
| `/api/knowledge` | `GET /` `POST /upload` `DELETE /{id}` | rag |


## 8. Git 仓库与分支规范 (Repository)
- GitHub (origin)：默认分支为 main，推送命令 git push origin master:main。禁止在 GitHub 上创建 master 分支。
- Gitee (gitee)：默认分支为 master，推送命令 git push gitee master。禁止在 Gitee 上创建 main 分支。
- 本地工作分支统一为 master，通过 refspec 映射到 GitHub 的 main：git push origin master:main。
- 提交前必须确认远程目标分支名称正确，避免反向覆盖。