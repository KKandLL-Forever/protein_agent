import pytest
from app.backends import get_backend
from app.backends.mock import MockBackend


def test_get_backend_returns_mock_by_env(monkeypatch):
    monkeypatch.setenv("PROTEIN_BACKEND", "mock")
    b = get_backend()
    assert isinstance(b, MockBackend)


async def test_mock_backend_embed_returns_zero_vector():
    b = MockBackend()
    emb = await b.embed("MKLVTV")
    assert len(emb) == 1280
    assert all(x == 0.0 for x in emb)


async def test_mock_backend_secondary_structure_matches_length():
    b = MockBackend()
    s = await b.secondary_structure("MKLVTV")
    assert s == "CCCCCC"
