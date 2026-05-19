import pytest
import respx
import httpx

from app.services.uniprot_service import fetch
from app.services.models import DomainError


@respx.mock
async def test_fetch_returns_normalized_entry():
    respx.get("https://rest.uniprot.org/uniprotkb/P12345.json").mock(
        return_value=httpx.Response(
            200,
            json={
                "primaryAccession": "P12345",
                "proteinDescription": {"recommendedName": {"fullName": {"value": "Test Protein"}}},
                "organism": {"scientificName": "E. coli"},
                "sequence": {"value": "MKLVTV", "length": 6},
                "comments": [{"commentType": "FUNCTION", "texts": [{"value": "binds X"}]}],
                "keywords": [{"name": "Enzyme"}, {"name": "Catalyst"}],
            },
        )
    )
    entry = await fetch("P12345")
    assert entry.uniprot_id == "P12345"
    assert entry.name == "Test Protein"
    assert entry.organism == "E. coli"
    assert entry.length == 6
    assert "binds X" in (entry.function or "")
    assert "Enzyme" in entry.keywords


@respx.mock
async def test_fetch_404_raises_domain_error():
    respx.get("https://rest.uniprot.org/uniprotkb/BAD.json").mock(return_value=httpx.Response(404))
    with pytest.raises(DomainError) as exc:
        await fetch("BAD")
    assert exc.value.code == "UNIPROT_NOT_FOUND"
