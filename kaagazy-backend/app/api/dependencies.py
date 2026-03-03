from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.auth import verify_cognito_token
from app.core.config import settings
from app.core.constants import AUTH_DISABLED_ALLOWED_ENVS, MOCK_EMAIL, MOCK_ROLE, MOCK_USER_ID
from app.core.logging_context import set_user_id

security = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    user_id: UUID
    email: str
    role: str = ""


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> CurrentUser:
    """
    Authenticate the request by verifying the Cognito JWT Bearer token.
    When AUTH_ENABLED is False, returns a mock CurrentUser for development.
    Only permitted in local/development/test environments (startup also enforces this).
    """
    if not settings.AUTH_ENABLED:
        if settings.ENVIRONMENT not in AUTH_DISABLED_ALLOWED_ENVS:
            raise HTTPException(
                status_code=401,
                detail="Authentication is not properly configured for this environment.",
            )
        user = CurrentUser(user_id=MOCK_USER_ID, email=MOCK_EMAIL, role=MOCK_ROLE)
    elif not credentials:
        raise HTTPException(status_code=401, detail="Missing authorization header")
    else:
        user_id, email, role = verify_cognito_token(credentials.credentials)
        user = CurrentUser(user_id=user_id, email=email, role=role)

    set_user_id(str(user.user_id))
    return user
