import os
import sys
from dotenv import load_dotenv

load_dotenv()

# API Keys
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

# JWT — S-1 修复：默认值不安全，启动时强制要求设置
SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY or SECRET_KEY == "change-this-secret-key":
    if os.getenv("ALLOW_INSECURE_SECRET") != "1":
        raise RuntimeError(
            "SECRET_KEY 未设置或使用了不安全的默认值。"
            "请在 .env 中设置一个随机字符串，例如：python -c \"import secrets; print(secrets.token_hex(32))\""
        )
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

# Database
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./healthy.db")

# Qdrant
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")

# Collections
QDRANT_COLLECTIONS = ["huatuo", "cmb", "cmexam", "custom"]

# BGE Models
EMBEDDING_MODEL = "text-embedding-v3"
RERANKER_MODEL = ""  # 不使用本地重排序模型，直接用向量分数

# RAG params
RETRIEVAL_TOP_K = 50
RERANK_TOP_N = 5
CHUNK_SIZE = 512
CHUNK_OVERLAP = 64
