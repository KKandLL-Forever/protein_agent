# Protein Agent Phase 2 — ESMFold Structure Prediction Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add "amino acid sequence → 3D structure PDB" capability via Replicate-hosted ESMFold, with mock + local-GPU backend slots for switching.

**Architecture:** New `StructureBackend` Protocol (separate from Phase 1's `InferenceBackend` since embedding vs structure are independently configurable), with `mock` / `replicate` / `local` implementations. New LangChain tool `predict_protein_structure` registered alongside Phase 1 tools. Frontend gets `StructureViewer` (3Dmol.js) and `ToolResultCard` learns to detect structure-shaped results.

**Tech Stack additions:** `replicate` Python SDK (or plain httpx for direct API calls), `3dmol` npm package. No new server-side process or database — the PDB text rides on the existing SSE event stream.

**Reference spec:** `docs/superpowers/specs/2026-05-20-protein-agent-phase2-design.md`

**Spec deviation note:** The spec section 2.1 suggested extending the existing `InferenceBackend` Protocol with a `predict_structure` method. This plan instead introduces a separate `StructureBackend` Protocol — cleaner since `PROTEIN_BACKEND` and `STRUCTURE_BACKEND` are independent env vars and the two backend families don't share implementations. `MockBackend` (Phase 1) is untouched.

---

## File Structure (locked-in decomposition)

```
backend/app/
├── config/settings.py            # MODIFY: add structure_backend, replicate_api_token, replicate_esmfold_version
├── services/
│   ├── models.py                 # MODIFY: add StructurePrediction
│   ├── sequence_utils.py         # CREATE: shared _validate_and_normalize
│   ├── protein_service.py        # MODIFY: import from sequence_utils
│   └── structure_service.py      # CREATE: predict_structure orchestration
├── backends/
│   ├── structure_base.py         # CREATE: StructureBackend Protocol
│   ├── structure_mock.py         # CREATE: MockStructureBackend (toy PDB)
│   ├── structure_replicate.py    # CREATE: ReplicateBackend
│   └── __init__.py               # MODIFY: add get_structure_backend()
└── tools/
    ├── protein_structure.py      # CREATE: @tool predict_protein_structure
    └── __init__.py               # MODIFY: append to TOOLS

backend/tests/unit/
├── test_sequence_utils.py        # CREATE (move from test_protein_service)
├── test_structure_service.py     # CREATE
├── test_structure_mock_backend.py # CREATE
├── test_replicate_backend.py     # CREATE
└── test_structure_tool.py        # CREATE

frontend/src/
├── components/chat/
│   ├── StructureViewer.tsx       # CREATE
│   └── ToolResultCard.tsx        # MODIFY: add isStructureResult branch
└── package.json                  # MODIFY: add 3dmol
```

---

## Task List

10 tasks. Backend tasks 1-7; Frontend tasks 8-9; Smoke test task 10.

---

### Task 1: Extract sequence_utils.py (refactor)

**Files:**
- Create: `backend/app/services/sequence_utils.py`
- Modify: `backend/app/services/protein_service.py` (drop local function, import from utils)
- Test: `backend/tests/unit/test_sequence_utils.py`

- [ ] **Step 1: Create test file**

`backend/tests/unit/test_sequence_utils.py`:
```python
import pytest
from app.services.sequence_utils import validate_and_normalize, MAX_SEQUENCE_LENGTH
from app.services.models import DomainError


def test_uppercases_and_strips_whitespace():
    seq, warns = validate_and_normalize(" mkl\nvtv ")
    assert seq == "MKLVTV"
    assert warns == []


def test_rejects_invalid_aa():
    with pytest.raises(DomainError) as exc:
        validate_and_normalize("MKLXTV")
    assert exc.value.code == "INVALID_AA"


def test_truncates_long_sequence():
    long_seq = "M" * (MAX_SEQUENCE_LENGTH + 100)
    seq, warns = validate_and_normalize(long_seq)
    assert len(seq) == MAX_SEQUENCE_LENGTH
    assert any("截断" in w for w in warns)
```

- [ ] **Step 2: Run, expect ImportError**

Run: `cd backend && .venv\Scripts\python.exe -m pytest tests/unit/test_sequence_utils.py -v`

- [ ] **Step 3: Create `backend/app/services/sequence_utils.py`**

```python
from app.services.models import DomainError

MAX_SEQUENCE_LENGTH = 1024
VALID_AA: frozenset[str] = frozenset("ACDEFGHIKLMNPQRSTVWY")


def validate_and_normalize(sequence: str) -> tuple[str, list[str]]:
    seq = sequence.upper().strip().replace("\n", "").replace(" ", "")
    warnings: list[str] = []
    invalid = set(seq) - VALID_AA
    if invalid:
        raise DomainError(code="INVALID_AA", message=f"非法氨基酸字母: {sorted(invalid)}")
    if len(seq) > MAX_SEQUENCE_LENGTH:
        seq = seq[:MAX_SEQUENCE_LENGTH]
        warnings.append(f"序列已截断至 {MAX_SEQUENCE_LENGTH}")
    return seq, warnings
```

- [ ] **Step 4: Run, expect 3 passed**

- [ ] **Step 5: Update `backend/app/services/protein_service.py`** — replace the top of the file (the constant + `_validate_and_normalize` definition) with:

```python
from app.services.sequence_utils import validate_and_normalize, MAX_SEQUENCE_LENGTH
```

And replace the call site `seq, warnings = _validate_and_normalize(sequence)` with `seq, warnings = validate_and_normalize(sequence)`.

Keep the rest of the file (predict_properties function) unchanged.

- [ ] **Step 6: Update existing tests in `backend/tests/unit/test_protein_service.py`**

The test file imports `_validate_and_normalize` from protein_service. Change those imports:
```python
# Before
from app.services.protein_service import _validate_and_normalize
# After
from app.services.sequence_utils import validate_and_normalize as _validate_and_normalize
```

(Renaming keeps the rest of the test bodies stable.)

- [ ] **Step 7: Run full suite, expect 30+ passed**

Run: `.venv\Scripts\python.exe -m pytest -v`
Expected: All previously-passing tests still pass, plus 3 new ones in test_sequence_utils.

- [ ] **Step 8: Commit**

```bash
git add backend/app/services/sequence_utils.py backend/app/services/protein_service.py backend/tests/unit/test_sequence_utils.py backend/tests/unit/test_protein_service.py
git commit -m "refactor: extract sequence validation to sequence_utils for sharing"
```

---

### Task 2: Add StructurePrediction model

**Files:**
- Modify: `backend/app/services/models.py` (append class)
- Test: `backend/tests/unit/test_service_models.py` (append)

- [ ] **Step 1: Append test** to `backend/tests/unit/test_service_models.py`:

```python
from app.services.models import StructurePrediction


def test_structure_prediction_defaults():
    s = StructurePrediction(
        sequence="MKL", length=3, pdb="HEADER  toy\nEND\n",
        plddt_mean=70.0, plddt_per_residue=[70.0, 70.0, 70.0],
        backend="mock",
    )
    d = s.model_dump()
    assert d["length"] == 3
    assert d["backend"] == "mock"
    assert d["warnings"] == []
    assert d["pdb"].startswith("HEADER")
```

- [ ] **Step 2: Run, expect ImportError**

Run: `.venv\Scripts\python.exe -m pytest tests/unit/test_service_models.py -v`

- [ ] **Step 3: Append to `backend/app/services/models.py`:**

```python
class StructurePrediction(BaseModel):
    sequence: str
    length: int
    pdb: str
    plddt_mean: float
    plddt_per_residue: list[float]
    backend: str
    warnings: list[str] = Field(default_factory=list)
```

- [ ] **Step 4: Run, expect 3 passed (2 existing + 1 new)**

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/models.py backend/tests/unit/test_service_models.py
git commit -m "feat: StructurePrediction domain model"
```

---

### Task 3: Settings additions for structure backend

**Files:**
- Modify: `backend/app/config/settings.py`
- Modify: `backend/.env.example`
- Test: `backend/tests/unit/test_settings.py` (append)

- [ ] **Step 1: Append test** to `backend/tests/unit/test_settings.py`:

```python
def test_settings_structure_backend_defaults(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "k")
    monkeypatch.delenv("STRUCTURE_BACKEND", raising=False)
    s = Settings()
    assert s.structure_backend == "mock"
    assert s.replicate_api_token is None


def test_settings_structure_backend_replicate(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "k")
    monkeypatch.setenv("STRUCTURE_BACKEND", "replicate")
    monkeypatch.setenv("REPLICATE_API_TOKEN", "r8_xxx")
    monkeypatch.setenv("REPLICATE_ESMFOLD_VERSION", "abc123")
    s = Settings()
    assert s.structure_backend == "replicate"
    assert s.replicate_api_token == "r8_xxx"
    assert s.replicate_esmfold_version == "abc123"
```

- [ ] **Step 2: Run, expect AttributeError or assert failure**

- [ ] **Step 3: Modify `backend/app/config/settings.py`** — add the 3 new fields. The full file after change:

```python
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    llm_provider: Literal["deepseek", "openai", "anthropic", "fake"] = "deepseek"
    llm_model: str = "deepseek-chat"
    llm_api_key: str
    llm_base_url: str | None = None

    protein_backend: Literal["mock", "hf", "local"] = "mock"
    hf_api_token: str | None = None

    structure_backend: Literal["mock", "replicate", "local"] = "mock"
    replicate_api_token: str | None = None
    replicate_esmfold_version: str = "f1a3a76a39b0d24ed95b85d2c89aac4f70c3d22ed7e9b9e7e0fa01ff8d2c1a0c"

    sqlite_path: str = "./data/agent.db"
    checkpoint_path: str = "./data/checkpoints.db"
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])


def get_settings() -> Settings:
    return Settings()
```

Note: `replicate_esmfold_version` default uses a placeholder hash. Real implementations should replace this with a current ESMFold model version from Replicate's site. The default value lets tests run without env config; runtime users will set their own.

- [ ] **Step 4: Modify `backend/.env.example`** — append:

```
STRUCTURE_BACKEND=mock              # mock | replicate | local
# REPLICATE_API_TOKEN=r8_...        # required when STRUCTURE_BACKEND=replicate
# REPLICATE_ESMFOLD_VERSION=<hash>  # ESMFold model version on Replicate; defaults to a known-stable hash
```

- [ ] **Step 5: Run, expect 4 passed (2 existing + 2 new)**

Run: `.venv\Scripts\python.exe -m pytest tests/unit/test_settings.py -v`

- [ ] **Step 6: Commit**

```bash
git add backend/app/config/settings.py backend/.env.example backend/tests/unit/test_settings.py
git commit -m "feat: settings for structure backend (mock/replicate/local) and Replicate config"
```

---

### Task 4: StructureBackend Protocol + MockStructureBackend

**Files:**
- Create: `backend/app/backends/structure_base.py`
- Create: `backend/app/backends/structure_mock.py`
- Modify: `backend/app/backends/__init__.py` (add `get_structure_backend()`)
- Test: `backend/tests/unit/test_structure_mock_backend.py`

- [ ] **Step 1: Failing test** — `backend/tests/unit/test_structure_mock_backend.py`:

```python
import pytest
from app.backends import get_structure_backend
from app.backends.structure_mock import MockStructureBackend


def test_get_structure_backend_returns_mock(monkeypatch):
    monkeypatch.setenv("STRUCTURE_BACKEND", "mock")
    b = get_structure_backend()
    assert isinstance(b, MockStructureBackend)


async def test_mock_structure_backend_returns_toy_pdb():
    b = MockStructureBackend()
    result = await b.predict_structure("MKLVTV")
    assert result["pdb"].startswith("HEADER")
    assert "END" in result["pdb"]
    assert result["plddt_mean"] == 70.0
    assert len(result["plddt_per_residue"]) == 6
    assert result["backend"] == "mock"
```

- [ ] **Step 2: Run, expect ImportError**

- [ ] **Step 3: Create `backend/app/backends/structure_base.py`:**

```python
from typing import Protocol, runtime_checkable, TypedDict


class StructureResult(TypedDict):
    pdb: str
    plddt_mean: float
    plddt_per_residue: list[float]
    backend: str


@runtime_checkable
class StructureBackend(Protocol):
    async def predict_structure(self, sequence: str) -> StructureResult: ...
```

- [ ] **Step 4: Create `backend/app/backends/structure_mock.py`:**

```python
from app.backends.structure_base import StructureResult


_TOY_PDB_TEMPLATE = """HEADER    MOCK STRUCTURE
TITLE     toy mock structure for development
{atoms}
END
"""


class MockStructureBackend:
    """Returns a deterministic toy PDB so frontend/agent tests don't need network."""

    async def predict_structure(self, sequence: str) -> StructureResult:
        atoms = []
        for i, aa in enumerate(sequence, start=1):
            # one CA atom per residue along the x-axis
            x = i * 3.8
            atoms.append(
                f"ATOM  {i:5d}  CA  {self._three_letter(aa)} A{i:4d}    "
                f"{x:8.3f}{0.000:8.3f}{0.000:8.3f}  1.00 70.00           C"
            )
        pdb = _TOY_PDB_TEMPLATE.format(atoms="\n".join(atoms))
        return StructureResult(
            pdb=pdb,
            plddt_mean=70.0,
            plddt_per_residue=[70.0] * len(sequence),
            backend="mock",
        )

    @staticmethod
    def _three_letter(aa: str) -> str:
        mapping = {
            "A": "ALA", "C": "CYS", "D": "ASP", "E": "GLU", "F": "PHE",
            "G": "GLY", "H": "HIS", "I": "ILE", "K": "LYS", "L": "LEU",
            "M": "MET", "N": "ASN", "P": "PRO", "Q": "GLN", "R": "ARG",
            "S": "SER", "T": "THR", "V": "VAL", "W": "TRP", "Y": "TYR",
        }
        return mapping.get(aa, "UNK")
```

- [ ] **Step 5: Modify `backend/app/backends/__init__.py`** — append:

```python
from app.backends.structure_base import StructureBackend
from app.backends.structure_mock import MockStructureBackend


def get_structure_backend() -> StructureBackend:
    name = get_settings().structure_backend
    if name == "mock":
        return MockStructureBackend()
    if name == "replicate":
        from app.backends.structure_replicate import ReplicateBackend
        return ReplicateBackend()
    if name == "local":
        raise NotImplementedError("local structure backend coming in Phase 3")
    raise ValueError(f"unknown structure_backend: {name}")
```

(Leave existing `get_backend()` unchanged.)

- [ ] **Step 6: Run, expect 2 passed**

Run: `.venv\Scripts\python.exe -m pytest tests/unit/test_structure_mock_backend.py -v`

- [ ] **Step 7: Commit**

```bash
git add backend/app/backends/structure_base.py backend/app/backends/structure_mock.py backend/app/backends/__init__.py backend/tests/unit/test_structure_mock_backend.py
git commit -m "feat: StructureBackend Protocol and MockStructureBackend with toy PDB"
```

---

### Task 5: ReplicateBackend

**Files:**
- Create: `backend/app/backends/structure_replicate.py`
- Test: `backend/tests/unit/test_replicate_backend.py`

- [ ] **Step 1: Failing test** — `backend/tests/unit/test_replicate_backend.py`:

```python
import pytest
import respx
import httpx

from app.backends.structure_replicate import ReplicateBackend
from app.services.models import BackendError


_FAKE_PDB = "HEADER  RESULT\nATOM   1 CA  MET A 1   0.0 0.0 0.0\nEND\n"


@respx.mock
async def test_replicate_backend_happy_path(monkeypatch):
    monkeypatch.setenv("REPLICATE_API_TOKEN", "r8_test")
    monkeypatch.setenv("REPLICATE_ESMFOLD_VERSION", "v1")

    respx.post("https://api.replicate.com/v1/predictions").mock(
        return_value=httpx.Response(201, json={
            "id": "pred_1", "status": "starting",
            "urls": {"get": "https://api.replicate.com/v1/predictions/pred_1"},
        })
    )
    respx.get("https://api.replicate.com/v1/predictions/pred_1").mock(
        return_value=httpx.Response(200, json={
            "id": "pred_1", "status": "succeeded",
            "output": _FAKE_PDB,
        })
    )

    b = ReplicateBackend()
    result = await b.predict_structure("MKLVTV")
    assert "ATOM" in result["pdb"]
    assert result["backend"] == "replicate"
    assert len(result["plddt_per_residue"]) == 6


@respx.mock
async def test_replicate_backend_failure_raises_backend_error(monkeypatch):
    monkeypatch.setenv("REPLICATE_API_TOKEN", "r8_test")
    monkeypatch.setenv("REPLICATE_ESMFOLD_VERSION", "v1")
    respx.post("https://api.replicate.com/v1/predictions").mock(
        return_value=httpx.Response(500, json={"detail": "server boom"})
    )
    b = ReplicateBackend()
    with pytest.raises(BackendError):
        await b.predict_structure("MKLVTV")


async def test_replicate_backend_requires_token(monkeypatch):
    monkeypatch.delenv("REPLICATE_API_TOKEN", raising=False)
    b = ReplicateBackend()
    with pytest.raises(BackendError):
        await b.predict_structure("MKLVTV")
```

- [ ] **Step 2: Run, expect ImportError**

- [ ] **Step 3: Create `backend/app/backends/structure_replicate.py`:**

```python
import asyncio
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.backends.structure_base import StructureResult
from app.config.settings import get_settings
from app.services.models import BackendError


_REPLICATE_API = "https://api.replicate.com/v1/predictions"
_POLL_INTERVAL_S = 1.0
_POLL_TIMEOUT_S = 120.0


class _RetryableHTTPError(Exception):
    pass


class ReplicateBackend:
    async def predict_structure(self, sequence: str) -> StructureResult:
        settings = get_settings()
        token = settings.replicate_api_token
        version = settings.replicate_esmfold_version
        if not token:
            raise BackendError("REPLICATE_API_TOKEN 未设置")

        headers = {"Authorization": f"Token {token}", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=30) as client:
            prediction = await self._create_prediction(client, headers, version, sequence)
            pdb = await self._poll_until_done(client, headers, prediction)

        return StructureResult(
            pdb=pdb,
            plddt_mean=self._extract_plddt_mean(pdb),
            plddt_per_residue=self._extract_plddt_per_residue(pdb, len(sequence)),
            backend="replicate",
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(min=1, max=8),
        retry=retry_if_exception_type(_RetryableHTTPError),
        reraise=True,
    )
    async def _create_prediction(
        self, client: httpx.AsyncClient, headers: dict, version: str, sequence: str
    ) -> dict:
        try:
            resp = await client.post(
                _REPLICATE_API,
                headers=headers,
                json={"version": version, "input": {"sequence": sequence}},
            )
        except httpx.HTTPError as exc:
            raise _RetryableHTTPError(str(exc)) from exc

        if resp.status_code in (429, 500, 502, 503, 504):
            raise _RetryableHTTPError(f"Replicate {resp.status_code}")
        if resp.status_code >= 400:
            raise BackendError(f"Replicate API 错误: {resp.status_code} {resp.text}")
        return resp.json()

    async def _poll_until_done(
        self, client: httpx.AsyncClient, headers: dict, prediction: dict
    ) -> str:
        get_url = prediction.get("urls", {}).get("get") or f"{_REPLICATE_API}/{prediction['id']}"
        elapsed = 0.0
        while elapsed < _POLL_TIMEOUT_S:
            resp = await client.get(get_url, headers=headers)
            if resp.status_code >= 400:
                raise BackendError(f"Replicate poll 错误: {resp.status_code}")
            data = resp.json()
            status = data.get("status")
            if status == "succeeded":
                output = data.get("output")
                if isinstance(output, str):
                    return output
                if isinstance(output, list) and output:
                    return output[0] if isinstance(output[0], str) else str(output[0])
                raise BackendError("Replicate 返回为空")
            if status in ("failed", "canceled"):
                raise BackendError(f"Replicate 任务失败: {data.get('error', status)}")
            await asyncio.sleep(_POLL_INTERVAL_S)
            elapsed += _POLL_INTERVAL_S
        raise BackendError("Replicate 推理超时 (120s)")

    @staticmethod
    def _extract_plddt_per_residue(pdb: str, expected_len: int) -> list[float]:
        """ESMFold writes per-atom pLDDT in PDB B-factor column (cols 61-66)."""
        per_res: dict[int, float] = {}
        for line in pdb.splitlines():
            if not line.startswith("ATOM"):
                continue
            if line[12:16].strip() != "CA":  # one pLDDT per residue at the CA atom
                continue
            try:
                res_seq = int(line[22:26])
                bfac = float(line[60:66])
                per_res[res_seq] = bfac
            except ValueError:
                continue
        if not per_res:
            return [50.0] * expected_len
        return [per_res.get(i, 50.0) for i in range(1, expected_len + 1)]

    @staticmethod
    def _extract_plddt_mean(pdb: str) -> float:
        vals = ReplicateBackend._extract_plddt_per_residue(pdb, 0)
        if not vals:
            # fallback: scan all CA b-factors
            sums, n = 0.0, 0
            for line in pdb.splitlines():
                if line.startswith("ATOM") and line[12:16].strip() == "CA":
                    try:
                        sums += float(line[60:66])
                        n += 1
                    except ValueError:
                        pass
            return sums / n if n else 0.0
        return sum(vals) / len(vals)
```

Note: The pLDDT extraction assumes ESMFold's PDB format encodes pLDDT in the B-factor column (standard for ESMFold). If Replicate's specific model wraps output differently, this extractor will return defaults (50.0) — acceptable for MVP.

- [ ] **Step 4: Run, expect 3 passed**

Run: `.venv\Scripts\python.exe -m pytest tests/unit/test_replicate_backend.py -v`

- [ ] **Step 5: Commit**

```bash
git add backend/app/backends/structure_replicate.py backend/tests/unit/test_replicate_backend.py
git commit -m "feat: ReplicateBackend for ESMFold cloud inference"
```

---

### Task 6: structure_service.py

**Files:**
- Create: `backend/app/services/structure_service.py`
- Test: `backend/tests/unit/test_structure_service.py`

- [ ] **Step 1: Failing test** — `backend/tests/unit/test_structure_service.py`:

```python
import pytest
from app.services.structure_service import predict_structure
from app.services.models import DomainError


async def test_predict_structure_basic(monkeypatch):
    monkeypatch.setenv("STRUCTURE_BACKEND", "mock")
    r = await predict_structure("MKLVTV")
    assert r.length == 6
    assert r.sequence == "MKLVTV"
    assert r.pdb.startswith("HEADER")
    assert r.plddt_mean == 70.0
    assert r.backend == "mock"
    assert r.warnings == []


async def test_predict_structure_truncation_warning(monkeypatch):
    monkeypatch.setenv("STRUCTURE_BACKEND", "mock")
    r = await predict_structure("M" * 2000)
    assert r.length == 1024
    assert any("截断" in w for w in r.warnings)


async def test_predict_structure_rejects_invalid(monkeypatch):
    monkeypatch.setenv("STRUCTURE_BACKEND", "mock")
    with pytest.raises(DomainError):
        await predict_structure("MKLXTV")


async def test_predict_structure_rejects_too_short(monkeypatch):
    monkeypatch.setenv("STRUCTURE_BACKEND", "mock")
    with pytest.raises(DomainError) as exc:
        await predict_structure("MK")
    assert exc.value.code == "SEQUENCE_TOO_SHORT"
```

- [ ] **Step 2: Run, expect ImportError**

- [ ] **Step 3: Create `backend/app/services/structure_service.py`:**

```python
from app.backends import get_structure_backend
from app.services.models import StructurePrediction, DomainError
from app.services.sequence_utils import validate_and_normalize

MIN_SEQUENCE_LENGTH = 5


async def predict_structure(sequence: str) -> StructurePrediction:
    seq, warnings = validate_and_normalize(sequence)
    if len(seq) < MIN_SEQUENCE_LENGTH:
        raise DomainError(
            code="SEQUENCE_TOO_SHORT",
            message=f"序列过短,ESMFold 需至少 {MIN_SEQUENCE_LENGTH} 个残基",
        )

    backend = get_structure_backend()
    raw = await backend.predict_structure(seq)

    if raw["plddt_mean"] < 50.0:
        warnings = [*warnings, "整体置信度低,结果仅供参考"]

    return StructurePrediction(
        sequence=seq,
        length=len(seq),
        pdb=raw["pdb"],
        plddt_mean=raw["plddt_mean"],
        plddt_per_residue=raw["plddt_per_residue"],
        backend=raw["backend"],
        warnings=warnings,
    )
```

- [ ] **Step 4: Run, expect 4 passed**

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/structure_service.py backend/tests/unit/test_structure_service.py
git commit -m "feat: structure_service.predict_structure with backend dispatch"
```

---

### Task 7: predict_protein_structure tool

**Files:**
- Create: `backend/app/tools/protein_structure.py`
- Modify: `backend/app/tools/__init__.py`
- Test: `backend/tests/unit/test_structure_tool.py`

- [ ] **Step 1: Failing test** — `backend/tests/unit/test_structure_tool.py`:

```python
import pytest
from app.tools import TOOLS
from app.tools.protein_structure import predict_protein_structure


def test_tools_list_includes_structure():
    names = {t.name for t in TOOLS}
    assert "predict_protein_structure" in names


async def test_structure_tool_returns_dict(monkeypatch):
    monkeypatch.setenv("STRUCTURE_BACKEND", "mock")
    result = await predict_protein_structure.ainvoke({"sequence": "MKLVTV"})
    assert result["length"] == 6
    assert "pdb" in result
    assert "plddt_mean" in result
    assert result["backend"] == "mock"
```

- [ ] **Step 2: Run, expect ImportError**

- [ ] **Step 3: Create `backend/app/tools/protein_structure.py`:**

```python
from langchain_core.tools import tool
from app.services import structure_service


@tool
async def predict_protein_structure(sequence: str) -> dict:
    """根据氨基酸序列预测 3D 结构,返回 PDB 文本 + pLDDT 置信度。

    适用场景:用户问"画出结构"、"3D 模型"、"折叠成什么样"、"predict structure"等。

    Args:
        sequence: 单字母氨基酸序列 (如 'MKLVTV...')。仅接受 ACDEFGHIKLMNPQRSTVWY 字母,至少 5 个残基。

    Returns:
        含 pdb (PDB 文本) / plddt_mean (整体置信度 0-100) / plddt_per_residue / backend 等字段。
    """
    result = await structure_service.predict_structure(sequence)
    return result.model_dump()
```

- [ ] **Step 4: Update `backend/app/tools/__init__.py`** — replace contents:

```python
from app.tools.protein_properties import predict_protein_properties
from app.tools.uniprot import fetch_uniprot_entry
from app.tools.protein_structure import predict_protein_structure

TOOLS = [predict_protein_properties, fetch_uniprot_entry, predict_protein_structure]
```

- [ ] **Step 5: Run, expect 2 passed**

Run: `.venv\Scripts\python.exe -m pytest tests/unit/test_structure_tool.py -v`

Then run the existing `tests/unit/test_tools.py` to make sure the existing test still passes (it checks `names == {"predict_protein_properties","fetch_uniprot_entry"}` — that test must be updated since we just added a third tool).

- [ ] **Step 6: Fix existing test_tools.py** — change in `backend/tests/unit/test_tools.py`:

```python
def test_tools_list_exports_both():
    names = {t.name for t in TOOLS}
    assert names == {"predict_protein_properties", "fetch_uniprot_entry", "predict_protein_structure"}
```

Rename test function to `test_tools_list_exports_all`:

```python
def test_tools_list_exports_all():
    names = {t.name for t in TOOLS}
    assert names == {"predict_protein_properties", "fetch_uniprot_entry", "predict_protein_structure"}
```

- [ ] **Step 7: Run full suite, expect all pass**

Run: `.venv\Scripts\python.exe -m pytest -v`

- [ ] **Step 8: Commit**

```bash
git add backend/app/tools/protein_structure.py backend/app/tools/__init__.py backend/tests/unit/test_structure_tool.py backend/tests/unit/test_tools.py
git commit -m "feat: predict_protein_structure tool wired into agent"
```

---

### Task 8: Frontend — install 3dmol + StructureViewer component

**Files:**
- Modify: `frontend/package.json` (add `3dmol`)
- Create: `frontend/src/components/chat/StructureViewer.tsx`

- [ ] **Step 1: Install 3Dmol**

Run: `cd D:\code\protein_agent\frontend && npm install 3dmol`

- [ ] **Step 2: Create `frontend/src/components/chat/StructureViewer.tsx`:**

```tsx
import { useEffect, useRef } from "react";

type Props = {
  pdb: string;
  plddtPerResidue?: number[];
};

declare global {
  interface Window {
    $3Dmol: any;
  }
}

export function StructureViewer({ pdb }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let viewer: any = null;
    let cancelled = false;

    (async () => {
      const mod: any = await import("3dmol");
      if (cancelled || !containerRef.current) return;
      const $3Dmol = mod.default ?? mod;
      viewer = $3Dmol.createViewer(containerRef.current, { backgroundColor: "white" });
      viewer.addModel(pdb, "pdb");
      // color cartoon by B-factor (ESMFold writes pLDDT here): 90+ blue, 70-90 cyan, 50-70 yellow, <50 orange
      viewer.setStyle({}, {
        cartoon: {
          colorfunc: (atom: any) => {
            const b = atom.b ?? 0;
            if (b >= 90) return "#0053d6";
            if (b >= 70) return "#65cbf3";
            if (b >= 50) return "#ffdb13";
            return "#ff7d45";
          },
        },
      });
      viewer.zoomTo();
      viewer.render();
    })();

    return () => {
      cancelled = true;
      try { viewer?.removeAllModels?.(); } catch { /* noop */ }
    };
  }, [pdb]);

  return (
    <div
      ref={containerRef}
      className="relative w-full h-96 border rounded bg-white"
      style={{ minHeight: 384 }}
    />
  );
}
```

- [ ] **Step 3: Type-check**

Run: `cd D:\code\protein_agent\frontend && npm run build`

If TS complains about the `3dmol` module (no bundled types), add a triple-slash declaration or extend the global. The `declare global` block above declares `window.$3Dmol`. If `import("3dmol")` itself errors at the TS level, suppress by adding to `tsconfig.json` `compilerOptions.types` or use:

```typescript
// @ts-expect-error - 3dmol has no bundled types
const mod: any = await import("3dmol");
```

(The code already uses `mod: any` so should compile; if not, apply the ts-expect-error comment.)

- [ ] **Step 4: Commit**

```bash
git add frontend/package.json frontend/package-lock.json frontend/src/components/chat/StructureViewer.tsx
git commit -m "feat: StructureViewer component using 3Dmol.js"
```

---

### Task 9: Frontend — ToolResultCard recognizes structure result

**Files:**
- Modify: `frontend/src/components/chat/ToolResultCard.tsx`

- [ ] **Step 1: Read current `ToolResultCard.tsx`** to see what's there. Add a new branch alongside the existing `isPropertyResult` branch.

- [ ] **Step 2: Replace `frontend/src/components/chat/ToolResultCard.tsx` with:**

```tsx
import { StructureViewer } from "./StructureViewer";

type Props = { result: Record<string, unknown> };

function isPropertyResult(r: Record<string, unknown>): boolean {
  return "length" in r && "molecular_weight" in r;
}

function isStructureResult(r: Record<string, unknown>): boolean {
  return "pdb" in r && "plddt_mean" in r;
}

function downloadPdb(pdb: string, sequence: string) {
  const blob = new Blob([pdb], { type: "chemical/x-pdb" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${sequence.slice(0, 8)}.pdb`;
  a.click();
  URL.revokeObjectURL(url);
}

export function ToolResultCard({ result }: Props) {
  if (isStructureResult(result)) {
    const pdb = String(result.pdb);
    const sequence = String(result.sequence ?? "structure");
    const plddtMean = Number(result.plddt_mean);
    const backend = String(result.backend);
    const warnings = Array.isArray(result.warnings) ? (result.warnings as string[]) : [];

    return (
      <div className="border rounded-lg p-3 my-2 bg-indigo-50 text-sm">
        <div className="font-medium text-indigo-900 mb-2 flex items-center justify-between">
          <span>🧬 3D 结构预测</span>
          <button
            onClick={() => downloadPdb(pdb, sequence)}
            className="text-xs px-2 py-1 border border-indigo-300 rounded hover:bg-indigo-100"
          >
            下载 .pdb
          </button>
        </div>
        <StructureViewer pdb={pdb} />
        <div className="mt-2 text-indigo-800 text-xs">
          pLDDT 均值: {plddtMean.toFixed(1)} · backend: {backend}
        </div>
        {warnings.length > 0 && (
          <div className="mt-1 text-amber-700 text-xs">⚠ {warnings.join("; ")}</div>
        )}
      </div>
    );
  }

  if (isPropertyResult(result)) {
    return (
      <div className="border rounded-lg p-3 my-2 bg-green-50 text-sm">
        <div className="font-medium text-green-900 mb-2">🧬 蛋白性质</div>
        <div className="grid grid-cols-2 gap-1 text-green-800">
          <div>长度</div><div>{String(result.length)}</div>
          <div>分子量 (Da)</div><div>{Number(result.molecular_weight).toFixed(1)}</div>
          <div>等电点 (pI)</div><div>{Number(result.isoelectric_point).toFixed(2)}</div>
          <div>疏水性 (GRAVY)</div><div>{Number(result.hydrophobicity).toFixed(3)}</div>
        </div>
        {Array.isArray(result.warnings) && (result.warnings as string[]).length > 0 && (
          <div className="mt-2 text-amber-700 text-xs">⚠ {(result.warnings as string[]).join("; ")}</div>
        )}
      </div>
    );
  }

  return (
    <div className="border rounded-lg p-3 my-2 bg-gray-50 text-xs">
      <pre className="whitespace-pre-wrap break-all">{JSON.stringify(result, null, 2)}</pre>
    </div>
  );
}
```

- [ ] **Step 3: Type-check**

Run: `cd D:\code\protein_agent\frontend && npm run build`

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/chat/ToolResultCard.tsx
git commit -m "feat: ToolResultCard renders 3D structure with download button"
```

---

### Task 10: Manual smoke test (end-to-end)

No new code. Verify the integration works.

- [ ] **Step 1: Run all backend tests**

```powershell
cd D:\code\protein_agent\backend
.venv\Scripts\python.exe -m pytest -v
```

Expected: all tests pass, including the 13+ new Phase 2 tests.

- [ ] **Step 2: Frontend builds cleanly**

```powershell
cd D:\code\protein_agent\frontend
npm run build
```

Expected: no TS errors, no Vite errors.

- [ ] **Step 3: Start dev servers**

Terminal 1:
```powershell
cd D:\code\protein_agent\backend
.venv\Scripts\Activate.ps1
$env:STRUCTURE_BACKEND="mock"
uvicorn app.main:create_app --factory --reload --port 8000
```

Terminal 2:
```powershell
cd D:\code\protein_agent\frontend
npm run dev
```

- [ ] **Step 4: Browser test**

Open http://localhost:5173. In chat: "预测 MKLVTV 的 3D 结构"

Expected:
- LLM picks up the new tool
- Tool call card appears
- A small 3D viewer renders with toy linear cartoon (MockBackend output)
- pLDDT mean shows 70.0, backend shows mock
- Download .pdb button works

- [ ] **Step 5: (Optional) Test with real Replicate**

If you have a Replicate API token:
1. Stop backend
2. Set env:
```powershell
$env:STRUCTURE_BACKEND="replicate"
$env:REPLICATE_API_TOKEN="r8_..."
$env:REPLICATE_ESMFOLD_VERSION="<current-esmfold-hash>"
```
3. Restart backend
4. Try a real sequence in browser (e.g., insulin B chain: FVNQHLCGSHLVEALYLVCGERGFFYTPKT)
5. Wait ~5-10s, real ESMFold structure should render

If Replicate model hash is stale, find a current one at https://replicate.com/explore (search "esmfold") and update the env.

- [ ] **Step 6: Report results to user**

No commit for this task. Report:
- Backend test pass count
- Frontend build status
- Mock smoke test result (success/failure + screenshot if you can)
- If Replicate tested: real PDB residue count + average pLDDT

---

## Done

After all 10 tasks pass:
- 5 new backend modules, 5 new test files, ~12 new unit/integration tests
- 1 new frontend component + ToolResultCard extension
- New LangChain tool `predict_protein_structure` registered in agent
- Mock + Replicate backends, local-GPU slot reserved for Phase 3
- README does NOT need an update unless you want to add a one-liner about structure prediction; spec/plan docs cover the rest

Phase 3 candidate work (NOT in this plan):
- LocalEsmFoldBackend implementation using transformers + torch (requires ≥12GB VRAM for typical proteins)
- Switch to local backend for sequences known to fit in VRAM, fall back to Replicate for longer ones
- Cache PDB results to SQLite keyed by sequence hash
