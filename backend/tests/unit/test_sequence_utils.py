import pytest
from app.services.sequence_utils import validate_and_normalize, MAX_SEQUENCE_LENGTH
from app.services.models import DomainError


def test_uppercases_and_strips_whitespace():
    seq, warns = validate_and_normalize(" mkl\nvtv ")
    assert seq == "MKLVTV"
    assert warns == []


def test_rejects_invalid_aa():
    with pytest.raises(DomainError) as exc:
        validate_and_normalize("MKLXTV")
    assert exc.value.code == "INVALID_AA"


def test_truncates_long_sequence():
    long_seq = "M" * (MAX_SEQUENCE_LENGTH + 100)
    seq, warns = validate_and_normalize(long_seq)
    assert len(seq) == MAX_SEQUENCE_LENGTH
    assert any("截断" in w for w in warns)
