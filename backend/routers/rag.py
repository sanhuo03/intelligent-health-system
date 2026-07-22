import time
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.auth import get_current_user
from backend.models.user import User
from backend.models.qa_log import QALog
from backend.models.compliance_log import ComplianceLog
from backend.schemas.rag import QueryRequest, QueryResponse
from backend.rag.chain import run_rag, stream_rag
from backend.rag.guardrails import ComplianceError

router = APIRouter(prefix="/api/rag", tags=["RAG 问答"])


@router.post("/query", response_model=QueryResponse, summary="医疗科普问答（同步）")
def query(
    body: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        result = run_rag(body.query)
        db.add(QALog(
            user_id=current_user.id,
            query=body.query,
            answer=result["answer"],
            sources=json.dumps(result["sources"], ensure_ascii=False),
            response_time_ms=result["response_time_ms"],
        ))
        db.commit()
        return result
    except ComplianceError as e:
        db.add(ComplianceLog(user_id=current_user.id, query=body.query, block_reason=str(e)))
        db.commit()
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/stream", summary="医疗科普问答（流式输出）")
async def query_stream(
    body: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # H-1 修复：在生成器外提前执行合规检查，确保 ComplianceError 能被正常捕获
    try:
        from backend.rag.guardrails import input_guard
        input_guard(body.query)
    except ComplianceError as e:
        db.add(ComplianceLog(user_id=current_user.id, query=body.query, block_reason=str(e)))
        db.commit()
        raise HTTPException(status_code=400, detail=str(e))

    async def event_generator():
        full_answer = ""
        async for event in stream_rag(body.query, body.extra_context or ""):
            if event["type"] == "chunk":
                full_answer += event["content"]
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        db.add(QALog(user_id=current_user.id, query=body.query, answer=full_answer))
        db.commit()

    return StreamingResponse(event_generator(), media_type="text/event-stream")
