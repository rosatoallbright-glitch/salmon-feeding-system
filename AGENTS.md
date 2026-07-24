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
  

 ## 6. Git 仓库与分支规范 (Repository)
- GitHub (origin)：默认分支为 main，推送命令 git push origin master:main。禁止在 GitHub 上创建 master 分支。
- Gitee (gitee)：默认分支为 master，推送命令 git push gitee master。禁止在 Gitee 上创建 main 分支。
- 本地工作分支统一为 master，通过 refspec 映射到 GitHub 的 main：git push origin master:main。
- 提交前必须确认远程目标分支名称正确，避免反向覆盖。