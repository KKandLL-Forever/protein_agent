from app.backends.base import InferenceBackend
from app.backends.mock import MockBackend
from app.config.settings import get_settings


def get_backend() -> InferenceBackend:
    name = get_settings().protein_backend
    if name == "mock":
        return MockBackend()
    raise NotImplementedError(f"backend '{name}' not available in Phase 1")


from app.backends.structure_base import StructureBackend
from app.backends.structure_mock import MockStructureBackend


def get_structure_backend() -> StructureBackend:
    name = get_settings().structure_backend
    if name == "mock":
        return MockStructureBackend()
    if name == "esmatlas":
        from app.backends.structure_esmatlas import EsmAtlasBackend
        return EsmAtlasBackend()
    if name == "replicate":
        from app.backends.structure_replicate import ReplicateBackend
        return ReplicateBackend()
    if name == "local":
        raise NotImplementedError("local structure backend coming in Phase 3")
    raise ValueError(f"unknown structure_backend: {name}")
