"""Drug Master Pydantic schemas."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


class DrugType(str, Enum):
    TABLET    = "tablet"
    CAPSULE   = "capsule"
    LIQUID    = "liquid"
    INJECTION = "injection"
    TOPICAL   = "topical"


# ── Request schemas ───────────────────────────────────────────────────────────

class DrugCreate(BaseModel):
    drug_name:              str          # brand / trade name
    generic_name:           str
    drug_type:              DrugType
    manufacturer:           Optional[str] = None
    strength:               str          # e.g. "500mg", "5mg/5ml"
    unit:                   Optional[str] = None  # e.g. "mg", "ml"
    is_controlled_substance: bool = False
    clinic_id:              Optional[UUID] = None  # None = global / INF drug

    @field_validator("drug_name", "generic_name", "strength", mode="before")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()


class DrugUpdate(BaseModel):
    drug_name:              Optional[str]      = None
    generic_name:           Optional[str]      = None
    drug_type:              Optional[DrugType] = None
    manufacturer:           Optional[str]      = None
    strength:               Optional[str]      = None
    unit:                   Optional[str]      = None
    is_controlled_substance: Optional[bool]    = None
    is_active:              Optional[bool]     = None


# ── Response schemas ──────────────────────────────────────────────────────────

class DrugResponse(BaseModel):
    drug_id:                 UUID
    drug_name:               str
    generic_name:            str
    drug_type:               str
    manufacturer:            Optional[str]
    strength:                str
    unit:                    Optional[str]
    is_controlled_substance: bool
    clinic_id:               Optional[UUID]
    is_active:               bool
    created_at:              datetime
    updated_at:              datetime

    model_config = ConfigDict(from_attributes=True)


class DrugSearchResult(BaseModel):
    """Lightweight autocomplete result — only fields the UI needs."""
    drug_id:                 UUID
    drug_name:               str
    generic_name:            str
    drug_type:               str
    strength:                str
    unit:                    Optional[str]
    is_controlled_substance: bool

    model_config = ConfigDict(from_attributes=True)
