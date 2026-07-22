import os
import shutil
import logging
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.auth import require_admin
from backend.models.user import User
from backend.models.document import Document
from backend.schemas.admin import DocumentOut

logger = logging.getLogger(__name__)

UPLOAD_DIR = "uploads"
MAX_UPLOAD_SIZE_MB = 50
os.makedirs(UPLOAD_DIR, exist_ok=True)

SUPPORTED_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".txt", ".md",
    ".csv", ".json", ".jsonl", ".xlsx", ".xls", ".html", ".pptx"
}

router = APIRouter(prefix="/api/knowledge", tags=["知识库管理"])


def _process_document(doc_id: int, filepath: str, db_url: str):
    """后台任务：对上传文档进行分块向量化写入 Qdrant。"""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from backend.ingestion.loader import load_file
    from backend.ingestion.chunker import split_documents
    from backend.ingestion.embedder import embed_and_store

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    db = Session()

    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            return
        doc.status = "processing"
        db.commit()

        documents = load_file(filepath)
        chunks = split_documents(documents)
        embed_and_store(chunks, collection="custom")

        doc.status = "indexed"
        doc.chunk_count = len(chunks)
        db.commit()
    except Exception as e:
        logger.exception("文档处理失败 doc_id=%s: %s", doc_id, e)
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.status = "failed"
            db.commit()
    finally:
        db.close()


@router.post("/upload", response_model=DocumentOut, summary="上传文档（管理员）")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式 {ext}。支持：{', '.join(SUPPORTED_EXTENSIONS)}"
        )

    # S-3 修复：只取文件名部分，防止路径穿越攻击（如 ../../main.py）
    safe_filename = Path(file.filename).name
    if not safe_filename:
        raise HTTPException(status_code=400, detail="无效的文件名")

    # 检查文件大小，限制最大 50MB
    contents = await file.read()
    if len(contents) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"文件过大，最大支持 {MAX_UPLOAD_SIZE_MB}MB")

    save_path = os.path.join(UPLOAD_DIR, safe_filename)
    # 验证最终路径确实在上传目录内
    if not Path(save_path).resolve().is_relative_to(Path(UPLOAD_DIR).resolve()):
        raise HTTPException(status_code=400, detail="非法文件路径")

    with open(save_path, "wb") as f:
        f.write(contents)

    doc = Document(
        filename=file.filename,
        file_type=ext,
        collection_name="custom",
        status="pending",
        uploaded_by=admin.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    from backend.config import DATABASE_URL
    background_tasks.add_task(_process_document, doc.id, save_path, DATABASE_URL)

    return doc


@router.get("/documents", response_model=list[DocumentOut], summary="获取文档列表（管理员）")
def list_documents(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return db.query(Document).order_by(Document.created_at.desc()).all()
