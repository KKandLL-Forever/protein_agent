from langchain_core.tools import tool
from app.services import structure_service


@tool
async def predict_protein_structure(sequence: str) -> dict:
    """根据氨基酸序列预测 3D 结构,返回 PDB 文本 + pLDDT 置信度。

    适用场景:用户问"画出结构"、"3D 模型"、"折叠成什么样"、"predict structure"等。

    Args:
        sequence: 单字母氨基酸序列 (如 'MKLVTV...')。仅接受 ACDEFGHIKLMNPQRSTVWY 字母,至少 5 个残基。

    Returns:
        含 pdb (PDB 文本) / plddt_mean (整体置信度 0-100) / plddt_per_residue / backend 等字段。
    """
    result = await structure_service.predict_structure(sequence)
    return result.model_dump()
