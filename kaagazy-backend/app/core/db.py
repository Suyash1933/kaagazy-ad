from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings

# pool_pre_ping=True validates each connection before use, silently reconnecting
# after database restarts or idle-timeout disconnections.
engine = create_engine(settings.db_url, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Test database engine — used by hybrid clinic users for isolated testing.
# Only created when TEST_DATABASE_URL is configured.
test_engine = (
    create_engine(settings.test_db_url, pool_pre_ping=True)
    if settings.test_db_url
    else None
)
TestSessionLocal = (
    sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    if test_engine
    else None
)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator:
    """
    FastAPI dependency that yields a SQLAlchemy session scoped to the request.
    Explicitly rolls back on exception so uncommitted flushes never persist silently.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_test_db() -> Generator:
    """
    FastAPI dependency that yields a session to the isolated test database.
    Used by hybrid clinic users to keep test data separate from staging/prod.
    Falls back to the main database if TEST_DATABASE_URL is not configured.
    """
    if TestSessionLocal is None:
        yield from get_db()
        return
    db = TestSessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
