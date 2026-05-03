from dataclasses import dataclass
from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.auth import verify_cognito_token
from app.core.config import settings
from app.core.constants import (
    AUTH_DISABLED_ALLOWED_ENVS,
    MOCK_EMAIL,
    MOCK_ROLE,
    MOCK_USER_ID,
)
from app.core.db import get_db, get_test_db
from app.core.logging_context import set_user_id
from app.modules.user.services import user_service

security = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    user_id: UUID
    email: str
    role: str = ""
    clinic_id: Optional[UUID] = None
    first_name: str = ""
    last_name: str = ""


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> CurrentUser:
    """
    Authenticate the request by verifying the Cognito JWT Bearer token.
    When AUTH_ENABLED is False, returns a mock CurrentUser for development.
    Only permitted in local/development/test environments (startup also enforces this).

    Always calls get_or_create_user so that any authenticated Cognito user is
    automatically seeded into the users table on their first request.
    """
    if not settings.AUTH_ENABLED:
        if settings.ENVIRONMENT not in AUTH_DISABLED_ALLOWED_ENVS:
            raise HTTPException(
                status_code=401,
                detail="Authentication is not properly configured for this environment.",
            )
        db_user = user_service.get_or_create_user(
            db, MOCK_USER_ID, MOCK_EMAIL, MOCK_ROLE
        )
        if not db_user:
            raise HTTPException(status_code=401, detail="User not found")
        set_user_id(str(MOCK_USER_ID))
        return CurrentUser(
            user_id=db_user.user_id,
            email=MOCK_EMAIL,
            role=getattr(db_user.role, "value", str(db_user.role)) if db_user and db_user.role else "",
            clinic_id=db_user.clinic_id,
        )

    if not credentials:
        raise HTTPException(status_code=401, detail="Missing authorization header")

    user_id, email, role, given_name, family_name = verify_cognito_token(
        credentials.credentials
    )
    db_user = user_service.get_user(db, user_id)
    set_user_id(str(user_id))
    # DB role is authoritative — JWT custom:role is only present in ID tokens,
    # not access tokens, so we can't rely on it.
    db_role = ""
    if db_user and db_user.role:
        db_role = getattr(db_user.role, "value", str(db_user.role)) or ""
    # If the token carries a real name and the DB has a stale placeholder, patch it.
    if db_user and given_name and db_user.first_name != given_name:
        db_user.first_name = given_name
        db_user.last_name = family_name
        db.commit()
    return CurrentUser(
        user_id=user_id,
        email=email,
        role=db_role or role,
        clinic_id=db_user.clinic_id if db_user else None,
        first_name=given_name or (db_user.first_name if db_user else ""),
        last_name=family_name or (db_user.last_name if db_user else ""),
    )


def get_routed_db(request: Request):
    """
    Route to the test database when the X-Clinic-Type: hybrid header is present.
    Used for isolated hybrid clinic testing without polluting the main staging DB.
    Falls back to the main database otherwise.
    """
    import logging
    _logger = logging.getLogger(__name__)

    clinic_type = request.headers.get("x-clinic-type", "cloud").lower()
    if clinic_type not in ("cloud", "hybrid"):
        clinic_type = "cloud"

    _logger.info(
        "DB routing: clinic_type=%s path=%s method=%s",
        clinic_type, request.url.path, request.method,
    )

    if clinic_type == "hybrid":
        yield from get_test_db()
    else:
        yield from get_db()


def ensure_test_db_user(
    db: Session = Depends(get_routed_db),
    current_user: CurrentUser = Depends(get_current_user),
    request: Request = None,
):
    """
    When using hybrid routing, auto-creates the user's clinic and user record
    in the test DB so that foreign key constraints are satisfied.
    Logs audit trail for hybrid database access.
    Returns the routed db session.
    """
    import logging
    _logger = logging.getLogger(__name__)

    clinic_type = (request.headers.get("x-clinic-type", "cloud").lower() if request else "cloud")
    if clinic_type not in ("cloud", "hybrid"):
        clinic_type = "cloud"

    if clinic_type == "hybrid":
        _logger.info(
            "Hybrid DB access: user_id=%s email=%s clinic_id=%s path=%s method=%s",
            current_user.user_id, current_user.email, current_user.clinic_id,
            request.url.path if request else "unknown",
            request.method if request else "unknown",
        )

    if clinic_type == "hybrid" and current_user.clinic_id:
        from app.modules.clinic.models import Clinic
        from app.modules.user.models import User
        if not db.get(Clinic, current_user.clinic_id):
            db.add(Clinic(
                clinic_id=current_user.clinic_id,
                name="Test Clinic (auto-created)",
                location="Test",
                onboarding_status="completed",
            ))
            db.flush()
        if not db.get(User, current_user.user_id):
            db.add(User(
                user_id=current_user.user_id,
                email=current_user.email,
                first_name=current_user.first_name,
                last_name=current_user.last_name,
                role=current_user.role or "Doctor",
                clinic_id=current_user.clinic_id,
            ))
            db.commit()
    return db
