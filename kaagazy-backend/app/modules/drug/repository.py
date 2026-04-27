"""Drug Master data-access layer."""

from typing import Optional
from uuid import UUID

from sqlalchemy import or_, text
from sqlalchemy.orm import Session

from app.modules.prescription.models import DrugMaster


# ── Search ────────────────────────────────────────────────────────────────────

def search_drugs(
    db: Session,
    q: str,
    clinic_id: Optional[UUID],
    limit: int = 20,
) -> list[DrugMaster]:
    """
    Fuzzy autocomplete:
      1. Prefix ILIKE match on drug_name / generic_name  (fast, index-friendly)
      2. Trigram similarity fallback                      (handles typos)
    Results scoped to: global drugs (clinic_id IS NULL) + this clinic's custom drugs.
    """
    q = q.strip()
    # pg_trgm similarity is meaningless on 1–2 char queries and causes near-full-table
    # scans.  Require at least 3 chars; the router should enforce the same minimum.
    if len(q) < 3:
        return []

    prefix = f"{q}%"
    q_lower = q.lower()

    # Build visibility filter
    if clinic_id is not None:
        visibility = or_(
            DrugMaster.clinic_id.is_(None),
            DrugMaster.clinic_id == clinic_id,
        )
    else:
        visibility = DrugMaster.clinic_id.is_(None)

    # Two-pass: prefix match first (rank 0/1), then trigram (rank 2)
    results = (
        db.query(DrugMaster)
        .filter(DrugMaster.is_active.is_(True))
        .filter(visibility)
        .filter(
            or_(
                DrugMaster.drug_name.ilike(prefix),
                DrugMaster.generic_name.ilike(prefix),
                text(
                    "similarity(LOWER(drug_master.drug_name), :q) > 0.25"
                    " OR similarity(LOWER(drug_master.generic_name), :q) > 0.25"
                ).bindparams(q=q_lower),
            )
        )
        .order_by(
            # Prefix hits come first
            text(
                "CASE "
                "  WHEN LOWER(drug_master.drug_name) LIKE :prefix THEN 0 "
                "  WHEN LOWER(drug_master.generic_name) LIKE :prefix THEN 1 "
                "  ELSE 2 "
                "END"
            ).bindparams(prefix=q_lower + "%"),
            DrugMaster.drug_name,
        )
        .limit(limit)
        .all()
    )
    return results


# ── CRUD ──────────────────────────────────────────────────────────────────────

def get_drug_by_id(db: Session, drug_id: UUID) -> Optional[DrugMaster]:
    return db.query(DrugMaster).filter(DrugMaster.drug_id == drug_id).first()


def get_duplicate(
    db: Session,
    generic_name: str,
    strength: str,
    clinic_id: Optional[UUID],
    exclude_id: Optional[UUID] = None,
) -> Optional[DrugMaster]:
    """Check for an existing drug with same (generic_name, strength, clinic_id)."""
    q = (
        db.query(DrugMaster)
        .filter(
            DrugMaster.generic_name.ilike(generic_name),
            DrugMaster.strength.ilike(strength),
        )
    )
    if clinic_id is None:
        q = q.filter(DrugMaster.clinic_id.is_(None))
    else:
        q = q.filter(DrugMaster.clinic_id == clinic_id)

    if exclude_id:
        q = q.filter(DrugMaster.drug_id != exclude_id)

    return q.first()


def create_drug(db: Session, drug: DrugMaster) -> DrugMaster:
    db.add(drug)
    # flush() writes to the DB transaction buffer so the caller can inspect
    # generated values (e.g. drug_id) before committing.  The service owns commit().
    db.flush()
    return drug


def update_drug(db: Session, drug: DrugMaster, updates: dict) -> DrugMaster:
    for key, value in updates.items():
        setattr(drug, key, value)
    db.flush()  # service owns commit()
    return drug


def delete_drug(db: Session, drug: DrugMaster) -> None:
    drug.is_active = False
    db.flush()  # service owns commit()


def list_drugs(
    db: Session,
    clinic_id: Optional[UUID],
    skip: int = 0,
    limit: int = 50,
) -> list[DrugMaster]:
    if clinic_id is not None:
        visibility = or_(
            DrugMaster.clinic_id.is_(None),
            DrugMaster.clinic_id == clinic_id,
        )
    else:
        visibility = DrugMaster.clinic_id.is_(None)

    return (
        db.query(DrugMaster)
        .filter(DrugMaster.is_active.is_(True))
        .filter(visibility)
        .order_by(DrugMaster.drug_name)
        .offset(skip)
        .limit(limit)
        .all()
    )
