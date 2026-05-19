from Bio.SeqUtils.ProtParam import ProteinAnalysis

from app.backends import get_backend
from app.services.models import DomainError, PropertyResult

MAX_SEQUENCE_LENGTH = 1024
VALID_AA: frozenset[str] = frozenset("ACDEFGHIKLMNPQRSTVWY")


def _validate_and_normalize(sequence: str) -> tuple[str, list[str]]:
    seq = sequence.upper().strip().replace("\n", "").replace(" ", "")
    warnings: list[str] = []
    invalid = set(seq) - VALID_AA
    if invalid:
        raise DomainError(code="INVALID_AA", message=f"非法氨基酸字母: {sorted(invalid)}")
    if len(seq) > MAX_SEQUENCE_LENGTH:
        seq = seq[:MAX_SEQUENCE_LENGTH]
        warnings.append(f"序列已截断至 {MAX_SEQUENCE_LENGTH}")
    return seq, warnings


async def predict_properties(sequence: str) -> PropertyResult:
    seq, warnings = _validate_and_normalize(sequence)
    pa = ProteinAnalysis(seq)
    backend = get_backend()
    emb = await backend.embed(seq)
    return PropertyResult(
        sequence=seq,
        length=len(seq),
        molecular_weight=pa.molecular_weight(),
        isoelectric_point=pa.isoelectric_point(),
        hydrophobicity=pa.gravy(),
        embedding_dim=len(emb),
        embedding_mean=list(emb[:32]),
        secondary_structure=None,
        confidence=0.0,
        warnings=warnings,
    )
