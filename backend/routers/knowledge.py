import os
import shutil
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.auth import require_admin
from backend.models.user import User
from backend.models.document import Document
from backend.schemas.admin import DocumentOut

UPLOAD_DIR = "uploads"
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

    save_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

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
