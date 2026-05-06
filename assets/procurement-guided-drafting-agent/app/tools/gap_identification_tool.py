"""Tool: identify_missing_fields

Compares collected fields against the mandatory field list for a PR or PO
and returns the list of mandatory fields not yet present.
"""

from __future__ import annotations

from langchain_core.tools import tool

from session_state import PO_MANDATORY_FIELDS, PR_MANDATORY_FIELDS


@tool
def identify_missing_fields(collected_fields: dict, document_type: str) -> list[str]:
    """Compare collected_fields against mandatory fields for the document type.

    Returns a list of mandatory field names not yet present in collected_fields.

    Args:
        collected_fields: Dict of field names to their collected values.
        document_type: Either "PR" (Purchase Requisition) or "PO" (Purchase Order).
    """
    if document_type == "PR":
        mandatory = PR_MANDATORY_FIELDS
    elif document_type == "PO":
        mandatory = PO_MANDATORY_FIELDS
    else:
        return []

    missing = [
        field_name
        for field_name in mandatory
        if not collected_fields.get(field_name)
    ]
    return missing
