from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class QueryRequest(BaseModel):
    query: str
    history: Optional[List[dict]] = []
    extra_context: Optional[str] = ""  # 用户上传文件时提取的文本，拼入 RAG 上下文


class SourceDoc(BaseModel):
    content: str
    source: str
    score: Optional[float] = None


class QueryResponse(BaseModel):
    answer: str
    sources: List[SourceDoc]
    response_time_ms: float


class QALogOut(BaseModel):
    id: int
    query: str
    answer: str
    sources: Optional[str]
    response_time_ms: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True


class ComplianceLogOut(BaseModel):
    id: int
    query: str
    block_reason: str
    created_at: datetime

    class Config:
        from_attributes = True
