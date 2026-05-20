from Bio.SeqUtils.ProtParam import ProteinAnalysis

from app.backends import get_backend
from app.services.models import PropertyResult
from app.services.sequence_utils import validate_and_normalize, MAX_SEQUENCE_LENGTH  # noqa: F401


async def predict_properties(sequence: str) -> PropertyResult:
    seq, warnings = validate_and_normalize(sequence)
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
