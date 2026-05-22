import pytest
import respx
import httpx

from app.backends.structure_esmatlas import EsmAtlasBackend
from app.services.models import BackendError


_FAKE_PDB = """HEADER  TEST
ATOM      1  N   MET A   1       0.000   0.000   0.000  1.00 85.50           N
ATOM      2  CA  MET A   1       1.458   0.000   0.000  1.00 85.50           C
ATOM      3  CA  LYS A   2       4.000   0.000   0.000  1.00 92.10           C
END
"""


@respx.mock
async def test_esmatlas_backend_happy_path():
    respx.post("https://api.esmatlas.com/foldSequence/v1/pdb/").mock(
        return_value=httpx.Response(200, text=_FAKE_PDB)
    )
    b = EsmAtlasBackend()
    result = await b.predict_structure("MK")
    assert "ATOM" in result["pdb"]
    assert result["backend"] == "esmatlas"
    assert len(result["plddt_per_residue"]) == 2
    # CA b-factors: 85.50 and 92.10 → mean ≈ 88.8
    assert 88.0 < result["plddt_mean"] < 89.0


@respx.mock
async def test_esmatlas_backend_4xx_raises_backend_error():
    respx.post("https://api.esmatlas.com/foldSequence/v1/pdb/").mock(
        return_value=httpx.Response(400, text="bad sequence")
    )
    b = EsmAtlasBackend()
    with pytest.raises(BackendError):
        await b.predict_structure("X")


@respx.mock
async def test_esmatlas_backend_persistent_5xx_raises_after_retries():
    respx.post("https://api.esmatlas.com/foldSequence/v1/pdb/").mock(
        return_value=httpx.Response(500)
    )
    b = EsmAtlasBackend()
    with pytest.raises(BackendError):
        await b.predict_structure("MK")
