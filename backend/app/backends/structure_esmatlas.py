import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.backends.structure_base import StructureResult
from app.services.models import BackendError

_ESMATLAS_URL = "https://api.esmatlas.com/foldSequence/v1/pdb/"
_TIMEOUT_S = 120.0


class _RetryableHTTPError(Exception):
    pass


class EsmAtlasBackend:
    """Calls Meta's public ESMFold API (no auth, free, ~5-30s per call)."""

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(min=2, max=15),
        retry=retry_if_exception_type(_RetryableHTTPError),
        reraise=True,
    )
    async def _call(self, sequence: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT_S) as client:
                resp = await client.post(_ESMATLAS_URL, content=sequence.encode("ascii"))
        except httpx.HTTPError as exc:
            raise _RetryableHTTPError(str(exc)) from exc
        if resp.status_code in (429, 500, 502, 503, 504):
            raise _RetryableHTTPError(f"ESMAtlas {resp.status_code}")
        if resp.status_code >= 400:
            raise BackendError(f"ESMAtlas API 错误: {resp.status_code} {resp.text[:200]}")
        return resp.text

    async def predict_structure(self, sequence: str) -> StructureResult:
        try:
            pdb = await self._call(sequence)
        except _RetryableHTTPError as exc:
            raise BackendError(f"ESMAtlas 多次重试失败: {exc}") from exc
        return StructureResult(
            pdb=pdb,
            plddt_mean=_plddt_mean(pdb),
            plddt_per_residue=_plddt_per_residue(pdb, len(sequence)),
            backend="esmatlas",
        )


def _plddt_per_residue(pdb: str, expected_len: int) -> list[float]:
    per_res: dict[int, float] = {}
    for line in pdb.splitlines():
        if not line.startswith("ATOM"):
            continue
        if line[12:16].strip() != "CA":
            continue
        try:
            res_seq = int(line[22:26])
            per_res[res_seq] = float(line[60:66])
        except (ValueError, IndexError):
            continue
    if not per_res:
        return [50.0] * expected_len
    return [per_res.get(i, 50.0) for i in range(1, expected_len + 1)]


def _plddt_mean(pdb: str) -> float:
    total, n = 0.0, 0
    for line in pdb.splitlines():
        if line.startswith("ATOM") and line[12:16].strip() == "CA":
            try:
                total += float(line[60:66])
                n += 1
            except (ValueError, IndexError):
                continue
    return total / n if n else 0.0
