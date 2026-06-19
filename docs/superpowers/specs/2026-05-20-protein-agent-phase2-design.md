# Protein Agent Phase 2 — ESMFold 结构预测 设计

- **日期**：2026-05-20
- **范围**：在 Phase 1 基础上新增"蛋白序列 → 3D 结构 PDB"工具，复用现有 backend 抽象 + LangGraph 编排
- **不在范围**：AlphaFold2/3、本地 GPU 实际跑通（仅留接口，Phase 3 实现）、用户系统、积分

---

## 1. 目标与非目标

### 1.1 目标
- 用户在对话里说"预测 MKLVTV 的结构" → LLM 调用新工具 → 返回 PDB 文本 + pLDDT 置信度 → 前端 3Dmol.js 渲染交互式 3D 模型
- 推理后端走 Replicate 云 API（MVP 推荐 ESMFold 模型）
- backend 抽象保留 `replicate / local / mock` 切换，env 单变量切

### 1.2 非目标
- 不真正在本地跑 ESMFold（Phase 3 做）
- 不接入 AlphaFold2/3
- 不在结果里渲染二级结构、对接位点等额外分析（用户只看到 3D + pLDDT 颜色）
- 不缓存 PDB 结果到 SQLite（YAGNI；同一 session 内 LangGraph state 自动持有）

---

## 2. 推理后端

### 2.1 新增 Protocol 方法

`backends/base.py` 的 `InferenceBackend` 协议增加：
```python
async def predict_structure(self, sequence: str) -> StructurePrediction: ...
```

复用同一个 Protocol 是因为后端 "用云 / 本地" 的选择是横切的，所有推理方法应一起切换。

### 2.2 三种实现

| backend | 用途 | Phase 2 行为 |
|---|---|---|
| `mock` | 测试/前端联调 | 返回一个固定的简短 PDB（玩具螺旋） + 均匀 pLDDT=70 |
| `replicate` | **MVP 默认** | 调 Replicate API 跑 ESMFold |
| `local` | Phase 3 占位 | `raise NotImplementedError("local backend coming in Phase 3")` |

### 2.3 Replicate 调用细节
- API: `POST https://api.replicate.com/v1/predictions`
- 模型版本（在 plan 里选定具体 hash）：参考 `chenxwh/esmfold` 或 `phr/esmfold-v1`
- 输入：`{"version": "<hash>", "input": {"sequence": "MKLVTV..."}}`
- 异步轮询 `GET /v1/predictions/{id}` 直到 `status=succeeded`，超时 120s
- 返回 `output` 字段含 PDB 文本（或下载 URL，需再 GET）
- 重试：tenacity 指数退避 2 次，限于 429/5xx
- 配置：`REPLICATE_API_TOKEN` 必填（当 `STRUCTURE_BACKEND=replicate` 时）

---

## 3. 数据模型

### 3.1 新增 `StructurePrediction`（services/models.py）

```python
class StructurePrediction(BaseModel):
    sequence: str
    length: int
    pdb: str                 # 完整 PDB 文本
    plddt_mean: float        # 0-100，整体置信度
    plddt_per_residue: list[float]  # 长度 = length
    backend: str             # 调用了哪个 backend，便于前端展示
    warnings: list[str] = []
```

PDB 文本嵌在 ToolMessage 里通过 SSE 流到前端。体积一般 < 100KB，可接受。如果出现 >1MB 蛋白考虑分流到独立 endpoint，但 MVP 不做。

---

## 4. 服务层

### 4.1 新增 `services/structure_service.py`

```python
async def predict_structure(sequence: str) -> StructurePrediction:
    seq, warnings = _validate_and_normalize(sequence)  # 复用 protein_service 的校验
    backend = get_backend()
    result = await backend.predict_structure(seq)
    if warnings:
        result = result.model_copy(update={"warnings": [*result.warnings, *warnings]})
    return result
```

`_validate_and_normalize` 从 `protein_service` 提取到一个共享辅助 `services/sequence_utils.py`，避免重复。

### 4.2 序列长度上限
ESMFold 实际能跑到 ~700 residues 才 OOM；Replicate 端可能更宽松但仍有限制。沿用 `MAX_SEQUENCE_LENGTH=1024` 即可，过长走截断 + warning。

---

## 5. 工具

### 5.1 新增 `tools/protein_structure.py`

```python
@tool
async def predict_protein_structure(sequence: str) -> dict:
    """根据氨基酸序列预测 3D 结构,返回 PDB 文本 + pLDDT 置信度。
    
    用户问"画出结构 / predict structure / 3D model"等表达时调用此工具。
    """
    result = await structure_service.predict_structure(sequence)
    return result.model_dump()
```

`tools/__init__.py` 的 `TOOLS` 列表追加此工具。LangGraph 自动让 LLM 看到。

---

## 6. 前端

### 6.1 新组件 `StructureViewer.tsx`
- 依赖：`3dmol`（npm: `3dmol`）
- 输入：`pdb` 字符串
- 渲染：cartoon 表示，按 pLDDT 上色（蓝/青/黄/橙四档对应 >90/70-90/50-70/<50）
- 高度固定 400px，宽度撑满

### 6.2 `ToolResultCard.tsx` 增加分支
```ts
function isStructureResult(r) {
  return "pdb" in r && "plddt_mean" in r;
}
```
匹配则渲染 StructureViewer + 一条"pLDDT 均值: 78.3"信息，提供"下载 .pdb"按钮。

### 6.3 包大小考量
`3dmol` 完整包 ~1MB（gzipped ~250KB）。可接受 — Phase 2 仅一处使用，按需 `React.lazy` 引入。

---

## 7. 配置（.env 新增项）

```
STRUCTURE_BACKEND=replicate           # mock | replicate | local
REPLICATE_API_TOKEN=<your-token>
REPLICATE_ESMFOLD_VERSION=<model hash>  # 推荐固定一个已验证的 ESMFold 版本
```

Settings 新增对应字段。`PROTEIN_BACKEND`（mock/hf/local）保留供未来 ESM embedding 用，不受影响 — 二者职责分离。

---

## 8. 测试策略

### 8.1 单测（services/structure_service.py）
- mock backend 路径：返回固定 PDB，断言 length / plddt_mean 透传 / warnings 拼接
- 序列非法 / 截断 → 复用 protein_service 已有测试模式

### 8.2 单测（backends/replicate.py）
- respx mock Replicate predictions API：POST 创建 + GET 轮询 + succeeded → 解析 PDB
- 失败路径：500 → 重试 → 重试 → BackendError
- 404 / 模型错误 → BackendError（不是 DomainError，用户没法 fix）

### 8.3 集成测（agent + tools/predict_protein_structure）
- 用 FakeMessagesListChatModel 预设 tool_call 到 `predict_protein_structure`
- backend=mock 模式：完整跑通 sink + SSE 事件

### 8.4 不测的
- 不测 3Dmol.js 渲染逻辑（前端 unit）
- 不在 CI 调真实 Replicate API

---

## 9. 错误处理

- Replicate API 配额耗尽 → BackendError "结构预测服务暂不可用"
- 序列过短 (<5 AA) ESMFold 没意义 → DomainError "序列过短,至少 5 个残基"
- pLDDT 全部 < 50 → 不报错，但 warnings 加一条 "整体置信度低,结果仅供参考"
- 超时 (>120s) → BackendError "结构预测超时,请稍后重试"

---

## 10. 部署 / 成本

- Replicate ESMFold 计费：约 $0.001-0.005 / 次（按 GPU 秒），单次 1-5s
- 单用户每天 100 次 ≈ ¥1-3
- 开发期建议 `STRUCTURE_BACKEND=mock` 避免烧钱

---

## 11. 风险

| 风险 | 应对 |
|---|---|
| Replicate 模型版本被作者删除 | 在 settings 里固定 version hash;CI/启动时不能假定可用 |
| PDB 文本过大（长蛋白）阻塞 SSE | 1024 上限 + 截断;监控真实大小 |
| 3Dmol.js 在某些浏览器渲染慢 | 加 loading 态;首屏不自动渲染,用户点"展开 3D"再加载 |
| 国内访问 Replicate 不稳 | 后期可加代理或国内推理服务（火山方舟无 ESMFold 端点;留意 BioModelsHub 等）|

---

## 12. 与 Phase 1 的耦合点

- 复用 `_validate_and_normalize` → 提到 `services/sequence_utils.py`
- 扩展 `InferenceBackend` Protocol 增加 `predict_structure` 方法 → 老的 `MockBackend` 需补一个返回固定 PDB 的实现
- 沿用 LangGraph + ToolNode + sink 流程,无图结构变更
- 沿用 SSE 事件协议,前端只需扩 `ToolResultCard` 识别新 schema
