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
