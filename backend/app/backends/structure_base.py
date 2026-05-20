from typing import Protocol, runtime_checkable, TypedDict


class StructureResult(TypedDict):
    pdb: str
    plddt_mean: float
    plddt_per_residue: list[float]
    backend: str


@runtime_checkable
class StructureBackend(Protocol):
    async def predict_structure(self, sequence: str) -> StructureResult: ...
