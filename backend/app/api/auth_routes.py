"""
Authentication, registration approval, and account management endpoints.

Workflow:
  1. An employee submits a registration request (public, no login required).
  2. A Manager reviews pending requests and approves or rejects them.
  3. Tech Support provisions a login account (role + password, and the
     employee's assigned Manager) for approved requests, and manages
     roles/credentials for all existing accounts.

All significant actions (login, approvals, account changes) are recorded
in the activity log for Tech Support to audit.
"""

import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.core.activity_log import log_activity
from app.core.database import get_db
from app.core.security import (
    create_access_token, get_current_user, hash_password,
    require_roles, verify_password,
)
from app.models.models import ActivityLog, RegistrationRequest, RequestStatus, User, UserRole
from app.schemas.schemas import (
    ActivityLogResponse, LoginRequest, PasswordReset, RegistrationDecision,
    RegistrationRequestCreate, RegistrationRequestResponse,
    TokenResponse, UserCreate, UserResponse, UserUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def _with_manager_name(user: User) -> User:
    """Attach a denormalized manager_name attribute for UserResponse serialization."""
    user.manager_name = user.manager.full_name if user.manager else None
    return user


# ─── Public: Registration & Login ───

@router.post("/auth/register", response_model=RegistrationRequestResponse)
def submit_registration(payload: RegistrationRequestCreate, db: Session = Depends(get_db)):
    """An employee submits their details for manager review."""
    existing_user = db.query(User).filter(User.email == payload.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    existing_request = (
        db.query(RegistrationRequest)
        .filter(RegistrationRequest.email == payload.email, RegistrationRequest.status == RequestStatus.PENDING)
        .first()
    )
    if existing_request:
        raise HTTPException(status_code=400, detail="A pending request already exists for this email")

    request = RegistrationRequest(**payload.model_dump())
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Log in with an email/password provisioned by Tech Support."""
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account has been deactivated")

    user.last_login_at = datetime.utcnow()
    log_activity(db, user, "login")
    db.commit()

    token = create_access_token(user)
    return TokenResponse(access_token=token, user=_with_manager_name(user))


@router.get("/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return _with_manager_name(current_user)


# ─── Manager: Registration Request Review ───

@router.get("/registration-requests", response_model=List[RegistrationRequestResponse])
def list_registration_requests(
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.MANAGER, UserRole.TECH_SUPPORT)),
):
    query = db.query(RegistrationRequest)
    if status_filter:
        query = query.filter(RegistrationRequest.status == status_filter)
    return query.order_by(RegistrationRequest.created_at.desc()).all()


@router.get("/registration-requests/{request_id}", response_model=RegistrationRequestResponse)
def get_registration_request(
    request_id: str = Path(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.MANAGER, UserRole.TECH_SUPPORT)),
):
    request = db.query(RegistrationRequest).filter(RegistrationRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Registration request not found")
    return request


@router.post("/registration-requests/{request_id}/decision", response_model=RegistrationRequestResponse)
def decide_registration_request(
    decision: RegistrationDecision,
    request_id: str = Path(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.MANAGER)),
):
    request = db.query(RegistrationRequest).filter(RegistrationRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Registration request not found")
    if request.status != RequestStatus.PENDING:
        raise HTTPException(status_code=400, detail="This request has already been reviewed")
    if decision.decision not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")

    request.status = RequestStatus(decision.decision)
    request.review_note = decision.review_note
    request.reviewed_by = current_user.id
    request.reviewed_at = datetime.utcnow()
    log_activity(
        db, current_user, f"{decision.decision}_request",
        target_type="registration_request", target_id=request.id, target_label=request.full_name,
        details=decision.review_note,
    )
    db.commit()
    db.refresh(request)
    return request


# ─── Manager: My Team ───

@router.get("/my-team", response_model=List[UserResponse])
def get_my_team(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.MANAGER)),
):
    """Employees assigned to the current Manager."""
    team = db.query(User).filter(User.manager_id == current_user.id).order_by(User.full_name).all()
    return [_with_manager_name(u) for u in team]


# ─── Tech Support: User & Account Management ───

@router.get("/users", response_model=List[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.TECH_SUPPORT)),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [_with_manager_name(u) for u in users]


@router.post("/users", response_model=UserResponse)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.TECH_SUPPORT)),
):
    if payload.role not in [r.value for r in UserRole]:
        raise HTTPException(status_code=400, detail="Invalid role")
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="A user with this email already exists")

    manager = None
    if payload.manager_id:
        manager = db.query(User).filter(User.id == payload.manager_id, User.role == UserRole.MANAGER).first()
        if not manager:
            raise HTTPException(status_code=400, detail="manager_id must reference an existing Manager account")

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=UserRole(payload.role),
        department=payload.department,
        designation=payload.designation,
        registration_request_id=payload.registration_request_id,
        manager_id=payload.manager_id,
        created_by=current_user.id,
    )
    db.add(user)

    if payload.registration_request_id:
        request = db.query(RegistrationRequest).filter(RegistrationRequest.id == payload.registration_request_id).first()
        if request:
            request.account_created = True

    db.flush()
    log_activity(
        db, current_user, "create_user",
        target_type="user", target_id=user.id, target_label=user.full_name,
        details=f"role={user.role.value}" + (f", manager={manager.full_name}" if manager else ""),
    )
    db.commit()
    db.refresh(user)
    return _with_manager_name(user)


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(
    payload: UserUpdate,
    user_id: str = Path(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.TECH_SUPPORT)),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    changes = []
    if payload.role is not None:
        if payload.role not in [r.value for r in UserRole]:
            raise HTTPException(status_code=400, detail="Invalid role")
        if payload.role != user.role.value:
            changes.append(f"role -> {payload.role}")
        user.role = UserRole(payload.role)
    if payload.is_active is not None:
        if payload.is_active != user.is_active:
            changes.append("activated" if payload.is_active else "deactivated")
        user.is_active = payload.is_active
    if payload.department is not None:
        user.department = payload.department
    if payload.designation is not None:
        user.designation = payload.designation
    if payload.manager_id is not None:
        if payload.manager_id:
            manager = db.query(User).filter(User.id == payload.manager_id, User.role == UserRole.MANAGER).first()
            if not manager:
                raise HTTPException(status_code=400, detail="manager_id must reference an existing Manager account")
            changes.append(f"manager -> {manager.full_name}")
        else:
            changes.append("manager unassigned")
        user.manager_id = payload.manager_id or None

    if changes:
        log_activity(
            db, current_user, "update_user",
            target_type="user", target_id=user.id, target_label=user.full_name,
            details="; ".join(changes),
        )

    db.commit()
    db.refresh(user)
    return _with_manager_name(user)


@router.post("/users/{user_id}/reset-password", response_model=UserResponse)
def reset_password(
    payload: PasswordReset,
    user_id: str = Path(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.TECH_SUPPORT)),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.password_hash = hash_password(payload.new_password)
    log_activity(
        db, current_user, "reset_password",
        target_type="user", target_id=user.id, target_label=user.full_name,
    )
    db.commit()
    db.refresh(user)
    return _with_manager_name(user)


# ─── Tech Support: Activity Log ───

@router.get("/activity-logs", response_model=List[ActivityLogResponse])
def list_activity_logs(
    limit: int = Query(200, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.TECH_SUPPORT)),
):
    return (
        db.query(ActivityLog)
        .order_by(ActivityLog.created_at.desc())
        .limit(limit)
        .all()
    )
