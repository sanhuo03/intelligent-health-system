from typing import List
from langchain_core.documents import Document
from langchain_community.embeddings import DashScopeEmbeddings
from qdrant_client import QdrantClient
from backend.config import QDRANT_URL, QDRANT_COLLECTIONS, RETRIEVAL_TOP_K, EMBEDDING_MODEL, DASHSCOPE_API_KEY

_embedding_model = None
_qdrant_client = None


def get_embedding_model() -> DashScopeEmbeddings:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = DashScopeEmbeddings(
            model=EMBEDDING_MODEL,
            dashscope_api_key=DASHSCOPE_API_KEY,
        )
    return _embedding_model


def get_qdrant_client() -> QdrantClient:
    global _qdrant_client
    if _qdrant_client is None:
        _qdrant_client = QdrantClient(url=QDRANT_URL)
    return _qdrant_client


def get_existing_collections() -> List[str]:
    client = get_qdrant_client()
    existing = {c.name for c in client.get_collections().collections}
    return [c for c in QDRANT_COLLECTIONS if c in existing]


def hybrid_retrieve(query: str, top_k: int = RETRIEVAL_TOP_K) -> List[Document]:
    """从所有已建立的 collection 并行检索，合并结果。"""
    model = get_embedding_model()
    client = get_qdrant_client()
    collections = get_existing_collections()

    if not collections:
        return []

    query_vector = model.embed_query(query)
    results: List[Document] = []

    for collection in collections:
        try:
            hits = client.search(
                collection_name=collection,
                query_vector=query_vector,
                limit=top_k // len(collections),
                with_payload=True,
            )
            for hit in hits:
                payload = hit.payload or {}
                doc = Document(
                    page_content=payload.get("text", ""),
                    metadata={
                        "source": payload.get("source", collection),
                        "dataset": collection,
                        "score": hit.score,
                        **{k: v for k, v in payload.items() if k not in ("text", "source")},
                    },
                )
                results.append(doc)
        except Exception:
            continue

    results.sort(key=lambda d: d.metadata.get("score", 0), reverse=True)
    return results[:top_k]
