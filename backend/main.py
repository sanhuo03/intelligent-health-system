from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from backend.config import SECRET_KEY
from backend.database import engine, init_db
from backend.routers import auth, rag, admin, knowledge

app = FastAPI(
    title="医疗科普合规 RAG 问答系统",
    description="基于 LangChain + RAG 的面向电子病历的医疗科普合规问答系统",
    version="1.0.0",
)

app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)
# S-2 修复：CORS 不能同时 allow_origins=["*"] 和 allow_credentials=True
# 本地开发允许前端端口，Docker 内容器间通信不需要 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(rag.router)
app.include_router(admin.router)
app.include_router(knowledge.router)

app.mount("/static", StaticFiles(directory="backend/static"), name="static")


@app.on_event("startup")
def startup():
    init_db()


@app.get("/register", tags=["系统"], include_in_schema=False)
def register_page():
    from fastapi.responses import FileResponse
    return FileResponse("backend/static/register.html")


@app.get("/health", tags=["系统"])
def health_check():
    from qdrant_client import QdrantClient
    from backend.config import QDRANT_URL
    try:
        QdrantClient(url=QDRANT_URL, timeout=2).get_collections()
        qdrant_status = "ok"
    except Exception:
        qdrant_status = "unavailable"
    return {"status": "ok", "qdrant": qdrant_status}


# 挂载 SQLAdmin 管理后台
from backend.admin_panel.views import setup_admin
setup_admin(app, engine)
