from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from uuid import UUID

from app.core.auth import verify_cognito_token
from app.core.config import settings
from app.core.constants import MOCK_USER_ID
from app.core.logging_context import set_user_id

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> UUID:
    """Verify the Cognito JWT Bearer token and return the user UUID.

    When AUTH_ENABLED is False (local/development/test only), returns the
    shared mock UUID defined in constants.
    """
    if not settings.AUTH_ENABLED:
        user_id = MOCK_USER_ID
    elif not credentials:
        raise HTTPException(status_code=401, detail="Missing authorization header")
    else:
        user_id = verify_cognito_token(credentials.credentials)

    set_user_id(str(user_id))
    return user_id

