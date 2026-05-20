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
            try:
                prediction = await self._create_prediction(client, headers, version, sequence)
            except _RetryableHTTPError as exc:
                raise BackendError(f"Replicate API 重试失败: {exc}") from exc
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
            if line[12:16].strip() != "CA":
                continue
            try:
                res_seq = int(line[22:26])
                bfac = float(line[60:66])
                per_res[res_seq] = bfac
            except (ValueError, IndexError):
                continue
        if not per_res:
            return [50.0] * expected_len
        return [per_res.get(i, 50.0) for i in range(1, expected_len + 1)]

    @staticmethod
    def _extract_plddt_mean(pdb: str) -> float:
        sums, n = 0.0, 0
        for line in pdb.splitlines():
            if line.startswith("ATOM") and line[12:16].strip() == "CA":
                try:
                    sums += float(line[60:66])
                    n += 1
                except (ValueError, IndexError):
                    continue
        return sums / n if n else 0.0
