from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from backend.database import get_db
from backend.auth import require_admin
from backend.models.user import User
from backend.models.qa_log import QALog
from backend.models.compliance_log import ComplianceLog
from backend.schemas.auth import UserOut
from backend.schemas.admin import UserAdminUpdate
from backend.schemas.rag import QALogOut, ComplianceLogOut

router = APIRouter(prefix="/api/admin", tags=["管理员"])


@router.get("/users", response_model=List[UserOut], summary="获取用户列表")
def list_users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.patch("/users/{user_id}", response_model=UserOut, summary="更新用户状态/角色")
def update_user(
    user_id: int,
    body: UserAdminUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if body.is_active is not None:
        user.is_active = body.is_active
    if body.role is not None and body.role in ("user", "admin"):
        user.role = body.role
    db.commit()
    db.refresh(user)
    return user


@router.get("/qa-logs", response_model=List[QALogOut], summary="获取问答日志")
def list_qa_logs(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return db.query(QALog).order_by(QALog.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/compliance-logs", response_model=List[ComplianceLogOut], summary="获取合规拦截记录")
def list_compliance_logs(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return db.query(ComplianceLog).order_by(ComplianceLog.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/stats", summary="系统统计概览")
def get_stats(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return {
        "total_users": db.query(User).count(),
        "active_users": db.query(User).filter(User.is_active == True).count(),
        "total_qa": db.query(QALog).count(),
        "total_blocked": db.query(ComplianceLog).count(),
    }
