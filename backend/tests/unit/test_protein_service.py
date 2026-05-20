import pytest
from app.services.protein_service import predict_properties
from app.services.sequence_utils import validate_and_normalize as _validate_and_normalize
from app.services.models import DomainError


def test_validate_uppercases_and_strips():
    seq, warns = _validate_and_normalize(" mkl\nvtv ")
    assert seq == "MKLVTV"
    assert warns == []


def test_validate_rejects_invalid_aa():
    with pytest.raises(DomainError) as exc:
        _validate_and_normalize("MKLXTV")
    assert exc.value.code == "INVALID_AA"


def test_validate_truncates_long_sequence():
    long_seq = "M" * 2000
    seq, warns = _validate_and_normalize(long_seq)
    assert len(seq) == 1024
    assert any("截断" in w for w in warns)


async def test_predict_properties_basic():
    r = await predict_properties("MKLVTV")
    assert r.length == 6
    assert r.sequence == "MKLVTV"
    assert r.molecular_weight > 0
    assert r.isoelectric_point > 0
    # MockBackend returns 1280-dim zero vector
    assert r.embedding_dim == 1280
    assert len(r.embedding_mean) == 32
    assert all(x == 0.0 for x in r.embedding_mean)
    assert r.secondary_structure is None  # Phase 1 leaves None
    assert r.warnings == []


async def test_predict_properties_emits_truncation_warning():
    r = await predict_properties("M" * 2000)
    assert r.length == 1024
    assert any("截断" in w for w in r.warnings)


async def test_predict_properties_raises_on_invalid():
    with pytest.raises(DomainError):
        await predict_properties("MKLXTV")
