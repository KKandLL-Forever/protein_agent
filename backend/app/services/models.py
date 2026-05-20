from pydantic import BaseModel, Field


class PropertyResult(BaseModel):
    sequence: str
    length: int
    molecular_weight: float
    isoelectric_point: float
    hydrophobicity: float
    embedding_dim: int
    embedding_mean: list[float]
    secondary_structure: str | None = None
    confidence: float = 0.0
    warnings: list[str] = Field(default_factory=list)


class UniProtEntry(BaseModel):
    uniprot_id: str
    name: str
    organism: str
    sequence: str
    length: int
    function: str | None = None
    keywords: list[str] = Field(default_factory=list)


class DomainError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.user_safe = True


class BackendError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
        self.user_safe = False


class StructurePrediction(BaseModel):
    sequence: str
    length: int
    pdb: str
    plddt_mean: float
    plddt_per_residue: list[float]
    backend: str
    warnings: list[str] = Field(default_factory=list)
