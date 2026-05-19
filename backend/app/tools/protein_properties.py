from langchain_core.tools import tool
from app.services import protein_service


@tool
async def predict_protein_properties(sequence: str) -> dict:
    """预测给定氨基酸序列的物理化学性质。

    Args:
        sequence: 单字母氨基酸序列 (如 'MKLVTV...')。仅接受 ACDEFGHIKLMNPQRSTVWY 字母。

    Returns:
        含 length / molecular_weight / isoelectric_point / hydrophobicity 等字段的字典。
    """
    result = await protein_service.predict_properties(sequence)
    return result.model_dump()
