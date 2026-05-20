from app.backends import get_structure_backend
from app.services.models import StructurePrediction, DomainError
from app.services.sequence_utils import validate_and_normalize

MIN_SEQUENCE_LENGTH = 5


async def predict_structure(sequence: str) -> StructurePrediction:
    seq, warnings = validate_and_normalize(sequence)
    if len(seq) < MIN_SEQUENCE_LENGTH:
        raise DomainError(
            code="SEQUENCE_TOO_SHORT",
            message=f"序列过短,ESMFold 需至少 {MIN_SEQUENCE_LENGTH} 个残基",
        )

    backend = get_structure_backend()
    raw = await backend.predict_structure(seq)

    if raw["plddt_mean"] < 50.0:
        warnings = [*warnings, "整体置信度低,结果仅供参考"]

    return StructurePrediction(
        sequence=seq,
        length=len(seq),
        pdb=raw["pdb"],
        plddt_mean=raw["plddt_mean"],
        plddt_per_residue=raw["plddt_per_residue"],
        backend=raw["backend"],
        warnings=warnings,
    )
