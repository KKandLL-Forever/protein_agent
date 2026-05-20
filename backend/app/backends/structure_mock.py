from app.backends.structure_base import StructureResult


_TOY_PDB_TEMPLATE = """HEADER    MOCK STRUCTURE
TITLE     toy mock structure for development
{atoms}
{conects}
END
"""


class MockStructureBackend:
    """Returns a deterministic toy PDB so frontend/agent tests don't need network."""

    async def predict_structure(self, sequence: str) -> StructureResult:
        atoms = []
        for i, aa in enumerate(sequence, start=1):
            x = i * 3.8
            atoms.append(
                f"ATOM  {i:5d}  CA  {self._three_letter(aa)} A{i:4d}    "
                f"{x:8.3f}{0.000:8.3f}{0.000:8.3f}  1.00 70.00           C"
            )
        # CONECT records connect consecutive CA atoms so viewers render a chain.
        conects = [f"CONECT{i:5d}{i + 1:5d}" for i in range(1, len(sequence))]
        pdb = _TOY_PDB_TEMPLATE.format(atoms="\n".join(atoms), conects="\n".join(conects))
        return StructureResult(
            pdb=pdb,
            plddt_mean=70.0,
            plddt_per_residue=[70.0] * len(sequence),
            backend="mock",
        )

    @staticmethod
    def _three_letter(aa: str) -> str:
        mapping = {
            "A": "ALA", "C": "CYS", "D": "ASP", "E": "GLU", "F": "PHE",
            "G": "GLY", "H": "HIS", "I": "ILE", "K": "LYS", "L": "LEU",
            "M": "MET", "N": "ASN", "P": "PRO", "Q": "GLN", "R": "ARG",
            "S": "SER", "T": "THR", "V": "VAL", "W": "TRP", "Y": "TYR",
        }
        return mapping.get(aa, "UNK")
