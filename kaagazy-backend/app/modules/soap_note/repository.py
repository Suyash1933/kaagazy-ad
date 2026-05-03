"""SoapNote data-access layer."""
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.soap_note.models import SoapNote


def get_by_visit(db: Session, visit_id: UUID) -> Optional[SoapNote]:
    return db.query(SoapNote).filter(SoapNote.visit_id == visit_id).first()


def create(db: Session, note: SoapNote) -> SoapNote:
    db.add(note)
    db.flush()
    return note


def update(db: Session, note: SoapNote, updates: dict) -> SoapNote:
    for key, value in updates.items():
        setattr(note, key, value)
    db.flush()
    return note
