"""SoapNote service — orchestration layer."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.domain_errors import NotFoundError
from app.core.error_messages import SOAP_NOTE_NOT_FOUND, VISIT_NOT_FOUND
from app.modules.soap_note import repository
from app.modules.soap_note.models import SoapNote
from app.modules.soap_note.schemas import SoapNoteResponse, SoapNoteUpsert
from app.modules.visit.repository import get_visit_by_id


class SoapNoteService:

    def upsert(
        self,
        db: Session,
        visit_id: UUID,
        data: SoapNoteUpsert,
        user_id: UUID,
    ) -> SoapNoteResponse:
        visit = get_visit_by_id(db, visit_id)
        if visit is None:
            raise NotFoundError(VISIT_NOT_FOUND)

        note = repository.get_by_visit(db, visit_id)
        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        updates["updated_at"] = datetime.now(timezone.utc)

        if note is None:
            note = SoapNote(visit_id=visit_id, created_by=user_id, **updates)
            repository.create(db, note)
        else:
            repository.update(db, note, updates)

        db.commit()
        db.refresh(note)
        return SoapNoteResponse.model_validate(note)

    def get_for_visit(
        self,
        db: Session,
        visit_id: UUID,
        user_id: UUID,
    ) -> SoapNoteResponse:
        visit = get_visit_by_id(db, visit_id)
        if visit is None:
            raise NotFoundError(VISIT_NOT_FOUND)

        note = repository.get_by_visit(db, visit_id)
        if note is None:
            raise NotFoundError(SOAP_NOTE_NOT_FOUND)

        return SoapNoteResponse.model_validate(note)


soap_note_service = SoapNoteService()
