from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings

# pool_pre_ping=True validates each connection before use, silently reconnecting
# after database restarts or idle-timeout disconnections.
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator:
    """
    FastAPI dependency that yields a SQLAlchemy session scoped to the request
    and guarantees it is closed on exit, whether or not an exception occurred.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
