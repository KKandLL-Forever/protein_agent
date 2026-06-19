# Protein Agent MVP — 设计文档

- **日期**：2026-05-19
- **范围**：对话式蛋白质工程平台 MVP — 对话编排层 + 蛋白性质预测工具
- **后续阶段（不在本 spec）**：账户/积分、其余蛋白工具（发现/改造/对接/生成）、湿实验、专家服务

---

## 1. 目标与非目标

### 1.1 目标
- 跑通"用户对话 → LLM 决策 → 调用蛋白工具 → 返回结构化结果 → 流式渲染"完整闭环
- 验证 LangGraph 编排框架是否合适后续多工具扩展
- 在零 GPU、低 API 成本下完成端到端验证
- 保留切换到本地 GPU 推理的清晰接口

### 1.2 非目标（MVP 不做）
- 用户注册/登录/鉴权（无登录态，按 `session_id` 区分对话）
- 计费、积分、钱包
- 文件上传（FASTA/PDB）
- 3D 结构可视化（组件占位但不接数据）
- 多用户协作
- Docker / 容器化部署
- 蛋白发现/改造/对接/生成（仅做"性质预测"一个工具 + UniProt 查询辅助工具）

### 1.3 部署目标
- **公开 SaaS 原型**：单机部署、外部可访问、无鉴权
- 用户场景：科研用户输入序列或 UniProt ID，对话式获取蛋白性质

---

## 2. 技术栈

| 层 | 选择 | 理由 |
|---|---|---|
| 前端框架 | Vite + React 18 + TypeScript | 用户熟悉栈 |
| 前端状态 | Zustand | 轻量、避免过度渲染 |
| 前端 UI | shadcn/ui + Tailwind | 源码可复制、零运行时依赖 |
| 流式协议 | SSE | 单向流足够 |
| 后端框架 | FastAPI (Python 3.11+) | Python 蛋白生态首选 |
| 编排框架 | LangGraph + LangChain Tool/Message | 用户学习目标；多工具未来扩展 |
| LLM Provider | DeepSeek（开发期）/ 可切换 | 启动期低成本；运行时不切换 |
| ORM | SQLAlchemy 2.x async | 通用 |
| 迁移 | Alembic | 平滑迁移到 Postgres |
| 推理后端 | HuggingFace Inference API（默认） | 零 GPU 起步 |
| 数据库 | SQLite（MVP）→ Postgres（Phase 2） | 零运维起步 |
| 蛋白计算 | Biopython | MVP 第一周仅靠 Biopython 即可输出 |

### 2.1 降本三原则
1. 默认用最便宜的 LLM Provider（DeepSeek-V3 或 Qwen-Plus）
2. HF Inference 用 free tier 起步
3. 单测 / 前端联调用 `PROTEIN_BACKEND=mock`，完全不调外部 API

---

## 3. 系统架构

```
┌──────────────────────────────────────────────────────────┐
│  Browser                                                  │
│  ┌──────────────────────────────────────────────────┐    │
│  │  Vite + React + TS                                │    │
│  │  ├─ ChatPanel       (消息流, SSE 接收)            │    │
│  │  ├─ ToolResultCard  (蛋白性质结果展示)            │    │
│  │  └─ StructureViewer (占位，MVP 不渲染数据)        │    │
│  └──────────────────────────────────────────────────┘    │
└─────────────────────────┬────────────────────────────────┘
                          │  HTTP + SSE (/api/chat/stream)
┌─────────────────────────▼────────────────────────────────┐
│  FastAPI (Python 3.11+)                                  │
│  ├─ api/        REST 路由 + SSE                          │
│  ├─ agent/      LangGraph 编排（StateGraph）             │
│  ├─ tools/      LangChain @tool 适配层（薄）             │
│  ├─ services/   领域逻辑（蛋白校验/结果归一化）          │
│  ├─ backends/   推理后端 (Mock / HF / Local 留口)        │
│  ├─ storage/    SQLite + Checkpointer + ORM              │
│  └─ config/     env / backend 工厂                       │
└─────┬──────────────────┬──────────────────┬──────────────┘
      │                  │                  │
   LLM API           HuggingFace        UniProt REST
   (DeepSeek)        Inference API      (公开免费)
                     (ESM-2, 第二迭代)
```

### 3.1 调用链（一次"预测这个蛋白的性质"请求）

```
POST /api/chat/stream {session_id, message}
   ↓
api/chat.py → 取/新建 session → agent.astream_events(...)
   ↓
LangGraph:
   ├─ node: llm          → LLM 决定 tool_call
   ├─ node: tools        → 调 tools.predict_protein_properties(seq=...)
   │                          → services.protein_service.predict_properties()
   │                              → backends.get_backend().embed(seq)（mock/hf）
   │                              → Biopython 计算 MW/pI/GRAVY
   ├─ node: llm          → 综合结果生成自然语言回复
   └─ END
   ↓ (流式通过 SSE 推前端)
{type:"token", ...} {type:"tool_call", ...} {type:"tool_result", ...} {type:"done"}
```

---

## 4. 目录结构

```
protein_agent/
├── backend/
│   ├── app/
│   │   ├── api/             # FastAPI 路由 (chat, sessions, health)
│   │   ├── agent/           # LangGraph 图定义、节点函数、路由
│   │   ├── tools/           # LangChain @tool 适配层
│   │   ├── services/        # 蛋白领域逻辑
│   │   ├── backends/        # 推理后端（mock/hf/local）
│   │   ├── storage/         # ORM 模型 + Checkpointer
│   │   ├── config/          # env / 工厂
│   │   └── main.py
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── e2e/
│   ├── alembic/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/             # fetch + SSE 客户端
│   │   ├── components/
│   │   │   ├── chat/
│   │   │   ├── input/
│   │   │   └── layout/
│   │   ├── stores/          # zustand
│   │   ├── types/
│   │   ├── pages/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── docs/superpowers/specs/
├── data/                    # SQLite db 文件
└── README.md
```

---

## 5. 后端模块设计

### 5.1 模块职责

| 模块 | 职责 | 不做什么 |
|---|---|---|
| `api/` | HTTP 路由、SSE 编码、请求校验 | 不含业务逻辑 |
| `agent/` | LangGraph StateGraph、节点函数、条件路由 | 不直接调外部 API |
| `tools/` | LangChain `@tool` 装饰的适配函数 | 不含领域逻辑 |
| `services/` | 蛋白领域逻辑（校验/计算/结果归一化） | 不感知 LangChain |
| `backends/` | 推理后端实现，共用 Protocol | 不感知业务 |
| `storage/` | SQLite 连接、Checkpointer、ORM 模型 | 不含业务查询 |
| `config/` | 环境变量、工厂函数 | — |

### 5.2 配置（`.env`）

```
LLM_PROVIDER=deepseek            # deepseek | openai | anthropic
LLM_MODEL=deepseek-chat
LLM_API_KEY=sk-...

PROTEIN_BACKEND=mock             # mock | hf | local
HF_API_TOKEN=hf_...              # backend=hf 时必填

SQLITE_PATH=./data/agent.db
LOG_LEVEL=INFO
```

**LLM Provider 启动时固定**（不支持运行时切换）。

### 5.3 LangGraph 图结构

```python
def build_graph(checkpointer) -> CompiledGraph:
    g = StateGraph(AgentState)
    g.add_node("llm", llm_node)
    g.add_node("tools", ToolNode(TOOLS))
    g.add_conditional_edges("llm", route_tools, {"tools": "tools", END: END})
    g.add_edge("tools", "llm")
    g.set_entry_point("llm")
    return g.compile(checkpointer=checkpointer)
```

---

## 6. 工具与领域模型

### 6.1 工具清单（MVP）

| Tool | 输入 | 输出 |
|---|---|---|
| `predict_protein_properties` | `sequence: str` | 性质字典（合并工具，一次给全部信息） |
| `fetch_uniprot_entry` | `uniprot_id: str` | UniProt 条目摘要（无缓存） |

### 6.2 数据模型

```python
class PropertyResult(BaseModel):
    sequence: str
    length: int
    molecular_weight: float        # Biopython
    isoelectric_point: float       # Biopython
    hydrophobicity: float          # GRAVY, Biopython
    embedding_dim: int             # ESM 维度（第二迭代）
    embedding_mean: list[float]    # 截断的低维向量
    secondary_structure: str | None  # 第二迭代
    confidence: float              # 0-1
    warnings: list[str] = []

class UniProtEntry(BaseModel):
    uniprot_id: str
    name: str
    organism: str
    sequence: str
    length: int
    function: str | None
    keywords: list[str]
```

### 6.3 第一周实现范围
- 仅 Biopython 基础属性：`length / molecular_weight / isoelectric_point / hydrophobicity`
- ESM embedding 留 backend 接口，`embedding_*` 字段在 mock 模式返回零向量
- `secondary_structure` 留字段，第二迭代实现

### 6.4 Backend 抽象

```python
class InferenceBackend(Protocol):
    async def embed(self, sequence: str) -> np.ndarray: ...
    async def secondary_structure(self, sequence: str) -> str: ...

# backends/__init__.py
def get_backend() -> InferenceBackend:
    name = settings.PROTEIN_BACKEND
    return {"mock": MockBackend, "hf": HuggingFaceBackend, "local": LocalEsmBackend}[name]()
```

切换 backend **只改 env，业务代码不动**。

### 6.5 Service 层关键约束

```python
MAX_SEQUENCE_LENGTH = 1024
VALID_AA = set("ACDEFGHIKLMNPQRSTVWY")

async def predict_properties(sequence: str) -> PropertyResult:
    seq, warnings = _validate_and_normalize(sequence)  # 非法字母抛 DomainError；超长截断 + warning
    pa = ProteinAnalysis(seq)
    backend = get_backend()
    emb = await backend.embed(seq)
    return PropertyResult(...)
```

### 6.6 错误传递
工具内部异常 → LangGraph `ToolNode` 自动捕获 → 转 `ToolMessage(status="error")` → LLM 决定如何回应用户。**不在 tool 函数内 try/except 吞错**。

---

## 7. 前端模块设计

### 7.1 目录结构

```
frontend/src/
├── api/
│   ├── client.ts
│   └── chatStream.ts        # SSE 客户端（async generator）
├── components/
│   ├── chat/
│   │   ├── ChatPanel.tsx
│   │   ├── MessageList.tsx
│   │   ├── MessageBubble.tsx
│   │   ├── ToolCallCard.tsx
│   │   └── ToolResultCard.tsx
│   ├── input/ChatInput.tsx
│   └── layout/AppShell.tsx
├── stores/chatStore.ts
├── types/events.ts
├── pages/ChatPage.tsx
├── App.tsx
└── main.tsx
```

### 7.2 SSE 事件协议（前后端契约）

```typescript
type ServerEvent =
  | { type: "token"; content: string }
  | { type: "tool_call"; id: string; name: string; args: object }
  | { type: "tool_result"; id: string; result: object; error?: string }
  | { type: "message_done" }
  | { type: "error"; message: string }
  | { type: "done" };
```

### 7.3 状态模型

```typescript
type Message = {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  toolCalls?: ToolCall[];
  toolResult?: object;
};

type ChatState = {
  sessionId: string;
  messages: Message[];
  isStreaming: boolean;
  send: (text: string) => Promise<void>;
  loadHistory: () => Promise<void>;
};
```

### 7.4 关键组件渲染策略
- **MessageBubble**：根据 `role` 三种样式
- **ToolCallCard**：显示"正在调用 X(...)" 进行中态
- **ToolResultCard**：识别 `PropertyResult` schema 渲染表格卡片（不裸 JSON）
- **流式渲染**：token 事件 append 到当前消息 content；按 `id` 做 React key

### 7.5 MVP 页面范围
- ✅ 单一对话页 `/`：左栏（会话列表 + 新建）+ 主对话区
- ✅ 历史会话切换（从 `GET /api/sessions/:id/messages` 加载）
- ❌ 登录注册、3D 结构、文件上传

### 7.6 开发体验
- Vite dev server proxy `/api` → `http://localhost:8000`
- 后端 `PROTEIN_BACKEND=mock` 时前端体验完全一致

---

## 8. 数据模型（SQLite）

### 8.1 业务表

```sql
CREATE TABLE sessions (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL DEFAULT '新对话',
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE messages (
    id           TEXT PRIMARY KEY,
    session_id   TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role         TEXT NOT NULL,            -- user | assistant | tool
    content      TEXT NOT NULL,
    tool_calls   TEXT,                     -- JSON 数组，role=assistant 时填
    tool_call_id TEXT,                     -- role=tool 时指向 assistant 的 tool_calls[i].id
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_messages_session ON messages(session_id, created_at);
```

### 8.2 LangGraph Checkpointer
- 使用 `SqliteSaver`，自动建 `checkpoints / checkpoint_writes / checkpoint_blobs`
- 与业务表分离

### 8.3 双轨持久化的同步
**单一写入路径**：在 LangGraph 图末尾增加一个 `sink` 节点，每次图运行结束统一把对外可见的消息追加到 `messages` 表。**业务表只由该 sink 节点写**，避免不一致。

### 8.4 迁移
- Alembic 管理 schema 变更
- MVP → Phase 2：仅改 `DATABASE_URL` + Alembic 重放，业务代码不动

### 8.5 不存
- LLM 原始 request/response
- backend 中间张量
- 用户表、文件 blob

---

## 9. 错误处理

### 9.1 错误分层

| 层 | 错误类型 | 处理 |
|---|---|---|
| api | 请求格式 | Pydantic 422 |
| agent | LangGraph 异常、LLM API | SSE 推 `{type:"error"}`，不污染 messages |
| services | 序列非法、UniProt 404 | 抛 `DomainError(code, message, user_safe=True)` |
| backends | HF 超时/限速/500 | 指数退避重试 2 次，仍失败抛 `BackendError` |
| storage | DB 写入失败 | 不重试，向上抛，api 兜底 500 |

### 9.2 原则
1. 领域错误暴露给用户；基础设施错误对用户模糊化、详情进日志
2. 工具内部错误不要 try/except 吞，让 ToolNode 转 ToolMessage，LLM 自决策

### 9.3 重试
仅在 `backends/` 层用 `tenacity` 指数退避，避免多层重试雪崩。

### 9.4 日志
- `structlog` 输出 JSON
- 字段：`session_id / request_id / tool_name / backend / latency_ms`
- 不打印完整序列（隐私 + 体积），仅前 20 字符 + 长度

---

## 10. 测试策略

### 10.1 测试金字塔

```
       E2E (2 用例)              ← Playwright，本地按需跑
    ─────────────────
    Integration (10-15)          ← agent + tools + mock backend + FakeListChatModel
    ─────────────────────────
    Unit (30-50)                 ← services 纯函数、解析器、validator
```

### 10.2 单元测试 `tests/unit/`
- `services/protein_service.py`：序列校验、截断、Biopython 计算
- `api/` 参数解析、SSE 编码器
- 纯本地、毫秒级，不依赖外部

### 10.3 集成测试 `tests/integration/`
- `PROTEIN_BACKEND=mock` + LangChain `FakeListChatModel` 预设 LLM 响应序列
- 验证：用户输入 → tool_call → tool_result → 文本回复 → 消息入库

### 10.4 E2E `tests/e2e/`
- 2 个用例：① 首次对话端到端 ② 加载历史会话继续对话
- 启真实后端（mock backend）+ 前端 dev server，Playwright 驱动
- 不调真实 LLM、不调真实 HF API

### 10.5 CI
- 后端 `pytest`（单测 + 集测，禁外网）
- 前端 `npm run test / typecheck / build`
- Lint：ruff + black + mypy（后端）、eslint + tsc（前端）
- E2E 不在 CI 跑，本地按需

### 10.6 TDD 工作流
每个 services / tool 函数：RED → GREEN → REFACTOR。LangGraph 图通过集测覆盖，不单测每个节点。

---

## 11. 实施阶段（不在本 spec，下一步 writing-plans 细化）

- **Phase 1 / Week 1**：纯 Biopython 跑通端到端（mock backend）
- **Phase 2**：接入 HF Inference API 输出 ESM embedding + 二级结构
- **Phase 3**：本地 GPU backend 实现 + 切换验证
- **Phase 4（不在本 MVP）**：用户系统 / 积分 / 其它蛋白工具

---

## 12. 风险与权衡（已识别）

| 风险 | 应对 |
|---|---|
| HF Inference free tier 限速 / 冷启动慢 | 默认 mock；HF 仅作"功能验证"用 |
| LangGraph 版本变化快 | 锁版本，跟踪 changelog；图层薄，迁移成本可控 |
| SQLite 并发写有限 | MVP 单用户对话无并发问题；Phase 2 切 Postgres |
| 双轨持久化不一致 | sink 节点单一写入路径 |
| 蛋白序列隐私 | MVP 公开数据 OK；后续可加"本地 backend"开关 |
