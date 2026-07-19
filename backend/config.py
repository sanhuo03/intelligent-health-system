import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

# JWT
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-key")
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
