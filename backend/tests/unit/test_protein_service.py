import pytest
from app.services.protein_service import _validate_and_normalize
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
