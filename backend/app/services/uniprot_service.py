import httpx

from app.services.models import UniProtEntry, DomainError, BackendError

UNIPROT_URL = "https://rest.uniprot.org/uniprotkb/{id}.json"


async def fetch(uniprot_id: str) -> UniProtEntry:
    url = UNIPROT_URL.format(id=uniprot_id)
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(url)
    if resp.status_code == 404:
        raise DomainError(code="UNIPROT_NOT_FOUND", message=f"UniProt 条目不存在: {uniprot_id}")
    if resp.status_code >= 400:
        raise BackendError(f"UniProt API 错误: {resp.status_code}")

    data = resp.json()
    name = (
        data.get("proteinDescription", {})
        .get("recommendedName", {})
        .get("fullName", {})
        .get("value", "")
    )
    organism = data.get("organism", {}).get("scientificName", "")
    seq = data.get("sequence", {}).get("value", "")
    length = data.get("sequence", {}).get("length", len(seq))
    function = None
    for c in data.get("comments", []):
        if c.get("commentType") == "FUNCTION":
            texts = c.get("texts", [])
            if texts:
                function = "; ".join(t["value"] for t in texts)
                break
    keywords = [k["name"] for k in data.get("keywords", [])]
    return UniProtEntry(
        uniprot_id=data.get("primaryAccession", uniprot_id),
        name=name,
        organism=organism,
        sequence=seq,
        length=length,
        function=function,
        keywords=keywords,
    )
