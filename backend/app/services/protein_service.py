from app.services.models import DomainError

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
