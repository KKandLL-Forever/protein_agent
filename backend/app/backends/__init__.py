from app.backends.base import InferenceBackend
from app.backends.mock import MockBackend
from app.config.settings import get_settings


def get_backend() -> InferenceBackend:
    name = get_settings().protein_backend
    if name == "mock":
        return MockBackend()
    raise NotImplementedError(f"backend '{name}' not available in Phase 1")
