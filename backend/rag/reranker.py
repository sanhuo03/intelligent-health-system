from typing import List
from langchain_core.documents import Document
from backend.config import RERANK_TOP_N


def rerank(query: str, docs: List[Document], top_n: int = RERANK_TOP_N) -> List[Document]:
    """按向量检索分数选取 top_n 条文档（已在 retriever 中按分数排序）。"""
    if not docs:
        return []
    result = docs[:top_n]
    for doc in result:
        doc.metadata["rerank_score"] = doc.metadata.get("score", 0.0)
    return result
