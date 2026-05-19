import pytest
from app.services.models import PropertyResult, UniProtEntry, DomainError


def test_property_result_serialization():
    r = PropertyResult(
        sequence="MKL", length=3, molecular_weight=400.0,
        isoelectric_point=7.0, hydrophobicity=0.1,
        embedding_dim=0, embedding_mean=[], confidence=0.0,
    )
    d = r.model_dump()
    assert d["length"] == 3
    assert d["secondary_structure"] is None
    assert d["warnings"] == []


def test_domain_error_is_user_safe():
    e = DomainError(code="BAD_SEQ", message="非法字母 X")
    assert e.user_safe is True
    assert e.code == "BAD_SEQ"
