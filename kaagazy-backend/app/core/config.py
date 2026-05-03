from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional

# Always resolve .env relative to this file (works from any cwd)
_ENV_FILE = Path(__file__).resolve().parent.parent.parent / ".env"


class Settings(BaseSettings):
    PROJECT_NAME: str = "Kaagazy EMR API"
    ENVIRONMENT: str = "development"  # Override via ENVIRONMENT env var in non-local deployments

    # Database Configuration - make optional for now
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/kaagazy_staging"

    # AWS Configuration
    AWS_REGION: str = "ap-south-1"  # Changed from us-east-1 to match your region!
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None

    # Cognito Configuration
    AWS_COGNITO_USER_POOL_ID: str | None = None
    AWS_COGNITO_CLIENT_ID: str | None = None
    AWS_COGNITO_REGION: str | None = None

    # Test database — used by hybrid clinic users for isolated testing
    TEST_DATABASE_URL: str | None = None

    # Auth toggle — set to true to enable real Cognito JWT verification
    AUTH_ENABLED: bool = False

    # S3 Configuration — S3_BUCKET_NAME and S3_REGION must be set via environment variables when S3_ENABLED=True
    S3_ENABLED: bool = False
    S3_BUCKET_NAME: str | None = None
    S3_REGION: str | None = None

    # CORS — origins allowed to call the API
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # Logging
    LOG_LEVEL: str = "INFO"

    # Display-ID XOR salts (32-bit). Override per deployment.
    PATIENT_ID_SALT: int = 0x5A3F1C2B
    DOCTOR_ID_SALT:  int = 0x7B3E2A1F

    @property
    def db_url(self) -> str:
        """DATABASE_URL with sslmode=require appended for non-local environments."""
        url = self.DATABASE_URL
        if self.ENVIRONMENT not in ("local", "development", "test"):
            separator = "&" if "?" in url else "?"
            if "sslmode" not in url:
                url = f"{url}{separator}sslmode=require"
        return url

    @property
    def test_db_url(self) -> str | None:
        """TEST_DATABASE_URL with sslmode=require appended for non-local environments."""
        url = self.TEST_DATABASE_URL
        if not url:
            return None
        if self.ENVIRONMENT not in ("local", "development", "test"):
            separator = "&" if "?" in url else "?"
            if "sslmode" not in url:
                url = f"{url}{separator}sslmode=require"
        return url

    @property
    def cognito_issuer_url(self) -> str:
        region = self.AWS_COGNITO_REGION or self.AWS_REGION
        return f"https://cognito-idp.{region}.amazonaws.com/{self.AWS_COGNITO_USER_POOL_ID}"

    @property
    def cognito_jwks_url(self) -> str:
        return f"{self.cognito_issuer_url}/.well-known/jwks.json"

    class Config:
        env_file = str(_ENV_FILE)
        case_sensitive = True
        extra = "ignore"


settings = Settings()