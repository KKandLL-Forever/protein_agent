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
