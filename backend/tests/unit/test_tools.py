import pytest
import respx
import httpx

from app.tools import TOOLS
from app.tools.protein_properties import predict_protein_properties
from app.tools.uniprot import fetch_uniprot_entry


def test_tools_list_exports_all():
    names = {t.name for t in TOOLS}
    assert names == {"predict_protein_properties", "fetch_uniprot_entry", "predict_protein_structure"}


async def test_predict_tool_calls_service():
    result = await predict_protein_properties.ainvoke({"sequence": "MKLVTV"})
    assert result["length"] == 6
    assert "molecular_weight" in result


@respx.mock
async def test_uniprot_tool_calls_service():
    respx.get("https://rest.uniprot.org/uniprotkb/P12345.json").mock(
        return_value=httpx.Response(200, json={
            "primaryAccession": "P12345",
            "proteinDescription": {"recommendedName": {"fullName": {"value": "X"}}},
            "organism": {"scientificName": "Org"},
            "sequence": {"value": "MM", "length": 2},
            "comments": [],
            "keywords": [],
        })
    )
    result = await fetch_uniprot_entry.ainvoke({"uniprot_id": "P12345"})
    assert result["uniprot_id"] == "P12345"
