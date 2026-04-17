"""SoapNote service — orchestration layer."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.audit import write_audit_log
from app.core.domain_errors import NotFoundError
from app.core.error_messages import SOAP_NOTE_NOT_FOUND, VISIT_NOT_FOUND
from app.modules.soap_note import repository as _default_repo
from app.modules.soap_note.models import SoapNote
from app.modules.soap_note.schemas import SoapNoteResponse, SoapNoteUpsert
from app.modules.visit.repository import get_visit_by_id


class SoapNoteService:

    def __init__(self, repo=_default_repo):
        self.repo = repo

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

        note = self.repo.get_by_visit(db, visit_id)
        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        updates["updated_at"] = datetime.now(timezone.utc)

        action = "CREATE" if note is None else "UPDATE"
        if note is None:
            note = SoapNote(visit_id=visit_id, created_by=user_id, **updates)
            self.repo.create(db, note)
        else:
            self.repo.update(db, note, updates)

        db.commit()
        db.refresh(note)

        write_audit_log(
            db,
            user_id=user_id,
            action=action,
            resource_type="soap_note",
            resource_id=str(note.soap_note_id),
            detail=f"SOAP note {action.lower()}d for visit={visit_id}",
        )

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

        note = self.repo.get_by_visit(db, visit_id)
        if note is None:
            raise NotFoundError(SOAP_NOTE_NOT_FOUND)

        return SoapNoteResponse.model_validate(note)


soap_note_service = SoapNoteService()
