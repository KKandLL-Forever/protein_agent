from langchain_core.tools import tool
from app.services import uniprot_service


@tool
async def fetch_uniprot_entry(uniprot_id: str) -> dict:
    """根据 UniProt ID 查询蛋白条目（名称、物种、序列、功能、关键词）。

    Args:
        uniprot_id: UniProt 主登录号，如 'P12345'。
    """
    entry = await uniprot_service.fetch(uniprot_id)
    return entry.model_dump()
