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
