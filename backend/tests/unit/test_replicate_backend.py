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
