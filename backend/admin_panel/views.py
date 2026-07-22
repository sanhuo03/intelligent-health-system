from sqladmin import Admin, BaseView, ModelView, expose
from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request
from starlette.responses import RedirectResponse
from backend.database import SessionLocal
from backend.models.user import User
from backend.models.qa_log import QALog
from backend.models.compliance_log import ComplianceLog
from backend.models.document import Document
from backend.auth import verify_password, create_access_token
from backend.config import SECRET_KEY, ALGORITHM
from backend.admin_panel.stats import get_dashboard_stats, get_daily_trend
from jose import jwt, JWTError


class AdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        username = form.get("username")
        password = form.get("password")

        # L-5 修复：SessionLocal 已在文件顶部导入，删除此处重复导入
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.username == username, User.role == "admin").first()
            if user and verify_password(password, user.hashed_password):
                token = create_access_token({"sub": user.username, "role": "admin"})
                request.session.update({"token": token})
                return True
            return False
        finally:
            db.close()

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        # H-2 修复：不只检查 token 存在，还要验证签名和过期时间
        token = request.session.get("token")
        if not token:
            return False
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload.get("role") == "admin"
        except JWTError:
            request.session.clear()
            return False


class DashboardView(BaseView):
    name = "统计仪表盘"
    identity = "dashboard"
    icon = "fa-solid fa-chart-line"

    @expose("/dashboard", methods=["GET"])
    async def dashboard_page(self, request: Request):
        db = SessionLocal()
        try:
            stats = get_dashboard_stats(db)
            trend = get_daily_trend(db)
        finally:
            db.close()
        return await self.templates.TemplateResponse(
            request, "sqladmin/dashboard.html", {"stats": stats, "trend": trend}
        )


class UserAdmin(ModelView, model=User):
    name = "用户"
    name_plural = "用户管理"
    icon = "fa-solid fa-users"
    column_list = [User.id, User.username, User.email, User.role, User.is_active, User.created_at]
    column_searchable_list = [User.username, User.email]
    column_sortable_list = [User.id, User.created_at]
    can_delete = False


class QALogAdmin(ModelView, model=QALog):
    name = "问答记录"
    name_plural = "问答日志"
    icon = "fa-solid fa-comments"
    column_list = [QALog.id, QALog.user_id, QALog.query, QALog.response_time_ms, QALog.created_at]
    column_searchable_list = [QALog.query]
    can_edit = False
    can_create = False
    can_delete = False


class ComplianceLogAdmin(ModelView, model=ComplianceLog):
    name = "拦截记录"
    name_plural = "合规拦截日志"
    icon = "fa-solid fa-shield-halved"
    column_list = [ComplianceLog.id, ComplianceLog.user_id, ComplianceLog.query, ComplianceLog.block_reason, ComplianceLog.created_at]
    column_searchable_list = [ComplianceLog.query, ComplianceLog.block_reason]
    can_edit = False
    can_create = False
    can_delete = False


class DocumentAdmin(ModelView, model=Document):
    name = "知识文档"
    name_plural = "知识库文档"
    icon = "fa-solid fa-file-medical"
    column_list = [Document.id, Document.filename, Document.file_type, Document.status, Document.chunk_count, Document.created_at]
    column_sortable_list = [Document.created_at, Document.status]
    can_edit = False
    can_create = False


def setup_admin(app, engine):
    authentication_backend = AdminAuth(secret_key=SECRET_KEY)
    admin = Admin(app, engine, authentication_backend=authentication_backend, title="医疗科普系统管理后台")
    admin.add_base_view(DashboardView)
    admin.add_view(UserAdmin)
    admin.add_view(QALogAdmin)
    admin.add_view(ComplianceLogAdmin)
    admin.add_view(DocumentAdmin)
    return admin
