# Protein Agent

对话式蛋白质工程平台 MVP — Phase 1 (mock backend + Biopython)。

基于 LangGraph 编排的多智能体，集成蛋白性质预测（Biopython）和 UniProt 查询工具，前端 SSE 流式渲染对话。

## Quick start

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env       # 编辑 .env 填入 LLM_API_KEY (DeepSeek 等)
alembic upgrade head
uvicorn app.main:create_app --factory --reload --port 8000
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173 。

## Test

```powershell
cd backend; .venv\Scripts\python.exe -m pytest -v
cd frontend; npm run build
```

## Configuration

见 `backend/.env.example`。Phase 1 仅支持 `PROTEIN_BACKEND=mock`。

## Architecture

- 后端：FastAPI + LangGraph + LangChain Tool/Message + SQLAlchemy/Alembic + SQLite
- 前端：Vite + React + TS + Zustand + Tailwind
- 推理后端抽象：`mock` / `hf` / `local`（仅 mock 在 Phase 1 实现）
- LLM Provider：DeepSeek / OpenAI / Anthropic（启动时通过 env 固定）

## Roadmap

- Phase 2：接入 HuggingFace Inference API（ESM embedding + 二级结构）
- Phase 3：本地 GPU 推理 backend
- Phase 4：用户体系、积分、其余蛋白工具、湿实验、专家服务

Spec: `docs/superpowers/specs/2026-05-19-protein-agent-mvp-design.md`
Plan: `docs/superpowers/plans/2026-05-19-protein-agent-mvp-phase1.md`
