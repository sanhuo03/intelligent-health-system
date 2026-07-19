from typing import List
from langchain_core.documents import Document
from langchain_community.embeddings import DashScopeEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import uuid
from backend.config import QDRANT_URL, EMBEDDING_MODEL, DASHSCOPE_API_KEY

_model = None
_client = None

VECTOR_SIZE = 1024  # text-embedding-v3 输出维度


def get_model() -> DashScopeEmbeddings:
    global _model
    if _model is None:
        _model = DashScopeEmbeddings(
            model=EMBEDDING_MODEL,
            dashscope_api_key=DASHSCOPE_API_KEY,
        )
    return _model


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(url=QDRANT_URL)
    return _client


def ensure_collection(collection: str):
    client = get_client()
    existing = {c.name for c in client.get_collections().collections}
    if collection not in existing:
        client.create_collection(
            collection_name=collection,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )


def embed_and_store(docs: List[Document], collection: str, batch_size: int = 32):
    """将文档列表向量化后批量写入 Qdrant。"""
    if not docs:
        return

    model = get_model()
    client = get_client()
    ensure_collection(collection)

    texts = [doc.page_content for doc in docs]
    total = len(texts)
    print(f"[Embedder] 开始向量化 {total} 条文档 → collection: {collection}")

    for start in range(0, total, batch_size):
        batch_texts = texts[start:start + batch_size]
        batch_docs = docs[start:start + batch_size]

        embeddings = model.embed_documents(batch_texts)

        points = []
        for doc, vector in zip(batch_docs, embeddings):
            payload = {"text": doc.page_content, **doc.metadata}
            points.append(PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload=payload,
            ))

        client.upsert(collection_name=collection, points=points)
        print(f"[Embedder] 已写入 {min(start + batch_size, total)}/{total}")

    print(f"[Embedder] 完成！共写入 {total} 条向量到 '{collection}'")
