from uuid import UUID
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.auth import verify_cognito_token
from app.core.config import settings
from app.core.logging_context import set_user_id

security = HTTPBearer(auto_error=False)

MOCK_USER_ID = UUID("11111111-1111-1111-1111-111111111111")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> UUID:
    """
    Authenticate the request by verifying the Cognito JWT Bearer token.
    When AUTH_ENABLED is False, returns a mock UUID for development.
    """
    if not settings.AUTH_ENABLED:
        user_id = MOCK_USER_ID
    elif not credentials:
        raise HTTPException(status_code=401, detail="Missing authorization header")
    else:
        user_id = verify_cognito_token(credentials.credentials)

    set_user_id(str(user_id))
    return user_id
