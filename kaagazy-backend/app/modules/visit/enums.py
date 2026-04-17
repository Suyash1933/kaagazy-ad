"""Visit-related enumerations — shared across models, schemas, and repository."""

from enum import Enum


class VisitStatus(str, Enum):
    DRAFT = "Draft"
    FINALIZED = "Finalized"
    CANCELLED = "Cancelled"


class VisitType(str, Enum):
    """Categorises the clinical encounter type."""

    OPD = "OPD"
    IPD = "IPD"
    EMERGENCY = "Emergency"
    FOLLOW_UP = "Follow-up"
    TELECONSULT = "Teleconsult"
