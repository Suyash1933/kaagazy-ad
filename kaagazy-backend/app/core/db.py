from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings

# Create database engine
# pool_pre_ping=True ensures we handle disconnected connections gracefully
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

# Create SessionLocal class
# This will be instantiated one per request
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Base class for valid SQLAlchemy models
class Base(DeclarativeBase):
    pass


# Dependency Injection
def get_db() -> Generator:
    """
    Dependency that creates a new database session for each request,
    and closes it after the request finishes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
