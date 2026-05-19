from typing import Protocol, runtime_checkable


@runtime_checkable
class InferenceBackend(Protocol):
    async def embed(self, sequence: str) -> list[float]: ...
    async def secondary_structure(self, sequence: str) -> str: ...
