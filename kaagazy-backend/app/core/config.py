from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "Kaagazy EMR API"
    ENVIRONMENT: str = "development"  # Set to "production" in prod

    # Database Configuration
    # Use postgresql+psycopg2 explicitly or just postgresql (SQLAlchemy defaults to psycopg2)
    DATABASE_URL: str = "postgresql://kaagazy:kaagazy_pw@localhost:5432/kaagazy_dev"

    # AWS Configuration
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None

    # Cognito Configuration
    AWS_COGNITO_USER_POOL_ID: str | None = None
    AWS_COGNITO_CLIENT_ID: str | None = None
    AWS_COGNITO_REGION: str | None = None

    # Auth toggle — set to true to enable real Cognito JWT verification
    AUTH_ENABLED: bool = False

    # S3 Configuration
    S3_ENABLED: bool = False                            # Set True in prod
    S3_BUCKET_NAME: str = "kaagazy-documents-bucket"   # Must exist in ap-south-1
    S3_REGION: str = "ap-south-1"                      # S3 bucket region (may differ from Cognito region)

    # CORS — origins allowed to call the API
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # Logging
    LOG_LEVEL: str = "INFO"

    @property
    def cognito_issuer_url(self) -> str:
        region = self.AWS_COGNITO_REGION or self.AWS_REGION
        return f"https://cognito-idp.{region}.amazonaws.com/{self.AWS_COGNITO_USER_POOL_ID}"

    @property
    def cognito_jwks_url(self) -> str:
        return f"{self.cognito_issuer_url}/.well-known/jwks.json"

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


settings = Settings()
