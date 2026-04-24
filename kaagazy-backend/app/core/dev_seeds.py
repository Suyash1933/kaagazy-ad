"""Dev-only data seeding — runs at startup when AUTH_ENABLED=False.

Isolated here so main.py stays clean and this logic is easy to extend or remove.
"""

import logging

from sqlalchemy.orm import Session

from app.core.constants import MOCK_USER_ID
from app.core.db import SessionLocal
from app.modules.doctor.services import doctor_service
from app.modules.user.services import user_service

logger = logging.getLogger(__name__)


def run_dev_seeds() -> None:
    """Seed a test doctor for the mock user's clinic (idempotent)."""
    db: Session = SessionLocal()
    try:
        user = user_service.get_user(db, MOCK_USER_ID)
        if user and user.clinic_id:
            doctor_service.seed_test_doctor(db, user.clinic_id, MOCK_USER_ID)
            logger.info("Dev seed: test doctor ensured for clinic %s", user.clinic_id)
    except Exception:
        db.rollback()
        logger.warning("Dev seed failed (non-fatal)", exc_info=True)
    finally:
        db.close()
