"""Session state dataclass and mandatory field constants for the Procurement Guided Drafting Agent."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

# ---------------------------------------------------------------------------
# Mandatory field definitions
# ---------------------------------------------------------------------------

PR_MANDATORY_FIELDS = [
    "PurchaseRequisitionItemText",   # short description of what is needed
    "RequestedQuantity",             # quantity
    "BaseUnit",                      # unit of measure
    "DeliveryDate",                  # requested delivery date (YYYY-MM-DD)
    "Plant",                         # receiving plant
    "PurchasingOrganization",        # purchasing org
    "CompanyCode",                   # company code
    "AccountAssignmentCategory",     # cost centre / project assignment type
]

PO_MANDATORY_FIELDS = [
    "Supplier",                      # supplier ID
    "PurchasingOrganization",        # purchasing org
    "CompanyCode",                   # company code
    "PurchaseOrderType",             # document type (default: NB)
    "DocumentCurrency",              # currency
]

PO_ITEM_MANDATORY_FIELDS = [
    "Material",                      # material number or short text
    "OrderQuantity",                 # quantity
    "Plant",                         # receiving plant
    "DeliveryDate",                  # schedule line delivery date (YYYY-MM-DD)
]

# Maximum clarification attempts before escalating to buyer with partial draft
MAX_CLARIFICATION_ATTEMPTS = 3

# ---------------------------------------------------------------------------
# Session state dataclass
# ---------------------------------------------------------------------------


@dataclass
class SessionState:
    """Tracks the state of a single procurement drafting session."""

    phase: Literal["intake", "clarification", "draft_ready", "buyer_review", "handoff"] = "intake"
    document_type: Literal["PR", "PO"] | None = None
    collected_fields: dict = field(default_factory=dict)
    missing_fields: list = field(default_factory=list)
    draft_object: dict | None = None
    clarification_attempts: dict = field(default_factory=dict)
    revision_count: int = 0

    def get_mandatory_fields(self) -> list[str]:
        """Return the mandatory fields list for the current document type."""
        if self.document_type == "PR":
            return PR_MANDATORY_FIELDS
        elif self.document_type == "PO":
            return PO_MANDATORY_FIELDS
        return []

    def increment_clarification_attempt(self, field_name: str) -> int:
        """Increment and return the clarification attempt count for a field."""
        self.clarification_attempts[field_name] = self.clarification_attempts.get(field_name, 0) + 1
        return self.clarification_attempts[field_name]

    def is_max_attempts_reached(self, field_name: str) -> bool:
        """Return True if clarification attempts for the field have been exhausted."""
        return self.clarification_attempts.get(field_name, 0) >= MAX_CLARIFICATION_ATTEMPTS
