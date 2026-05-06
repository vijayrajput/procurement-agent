"""Tool: apply_field_revision

Applies a field-level revision to an existing PR or PO draft object.
"""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

# Known S/4HANA field names for validation
_PR_KNOWN_FIELDS = {
    # Header fields
    "PurchaseRequisitionType", "PurchasingOrganization", "PurchasingGroup",
    "CompanyCode", "Language",
    # Item fields
    "PurchaseRequisitionItemText", "Plant", "RequestedQuantity", "BaseUnit",
    "DeliveryDate", "AccountAssignmentCategory",
    # Account assignment fields
    "CostCenter", "GLAccount", "WBSElement",
}

_PO_KNOWN_FIELDS = {
    # Header fields
    "PurchaseOrderType", "Supplier", "PurchasingOrganization", "PurchasingGroup",
    "CompanyCode", "DocumentCurrency", "Language",
    # Item fields
    "Material", "Plant", "OrderQuantity", "OrderPriceUnit",
    "NetPriceAmount",
    # Schedule line fields
    "DeliveryDate",
    # Account assignment fields
    "CostCenter", "GLAccount",
}


def _apply_to_nested(draft: dict, field_name: str, new_value: str, document_type: str) -> bool:
    """Recursively search and update field_name in the draft. Returns True if updated."""
    if document_type == "PR":
        # Header level
        header = draft.get("PurchaseRequisitionHeader", {})
        if field_name in header:
            header[field_name] = new_value
            return True
        # Item level
        for item in draft.get("to_PurchaseReqnItem", []):
            if field_name in item:
                item[field_name] = new_value
                return True
            # Also allow setting it if it's a known item field
            item_fields = {
                "PurchaseRequisitionItemText", "Plant", "RequestedQuantity",
                "BaseUnit", "DeliveryDate", "AccountAssignmentCategory",
            }
            if field_name in item_fields:
                item[field_name] = new_value
                return True
        # Account assignment level
        for acct in draft.get("to_PurchaseReqnAcctAssgmt", []):
            if field_name in acct:
                acct[field_name] = new_value
                return True
            acct_fields = {"CostCenter", "GLAccount", "WBSElement", "AccountAssignmentCategory"}
            if field_name in acct_fields:
                acct[field_name] = new_value
                return True
        # Header-level known fields
        header_fields = {"PurchaseRequisitionType", "PurchasingOrganization", "PurchasingGroup", "CompanyCode", "Language"}
        if field_name in header_fields:
            header[field_name] = new_value
            return True
    else:
        # PO Header level
        po_header = draft.get("PurchaseOrder", {})
        if field_name in po_header:
            po_header[field_name] = new_value
            return True
        po_header_fields = {
            "PurchaseOrderType", "Supplier", "PurchasingOrganization",
            "PurchasingGroup", "CompanyCode", "DocumentCurrency", "Language",
        }
        if field_name in po_header_fields:
            po_header[field_name] = new_value
            return True
        # PO Item level
        for item in draft.get("to_PurchaseOrderItem", []):
            if field_name in item:
                item[field_name] = new_value
                return True
            item_fields = {"Material", "Plant", "OrderQuantity", "OrderPriceUnit", "NetPriceAmount"}
            if field_name in item_fields:
                item[field_name] = new_value
                return True
            # Schedule line level
            for sl in item.get("to_ScheduleLine", []):
                if field_name in sl:
                    sl[field_name] = new_value
                    return True
                if field_name == "DeliveryDate":
                    sl["DeliveryDate"] = new_value
                    return True
    return False


@tool
def apply_field_revision(draft: dict, field_name: str, new_value: str, document_type: str) -> dict[str, Any]:
    """Apply a field-level revision to a PR or PO draft object.

    Returns the updated draft on success, or an error message if the field
    is not a known S/4HANA field.

    Args:
        draft: The current draft object (as returned by generate_draft).
        field_name: The S/4HANA field name to update.
        new_value: The new value to set.
        document_type: Either "PR" or "PO".
    """
    known_fields = _PR_KNOWN_FIELDS if document_type == "PR" else _PO_KNOWN_FIELDS
    if field_name not in known_fields:
        return {
            "error": (
                f"Unknown S/4HANA field '{field_name}' for document type {document_type}. "
                f"Known fields: {sorted(known_fields)}"
            )
        }

    import copy
    updated_draft = copy.deepcopy(draft)
    updated = _apply_to_nested(updated_draft, field_name, new_value, document_type)
    if not updated:
        # Field is known but not yet in the draft — add it to the item
        if document_type == "PR":
            items = updated_draft.get("to_PurchaseReqnItem", [{}])
            if items:
                items[0][field_name] = new_value
        else:
            items = updated_draft.get("to_PurchaseOrderItem", [{}])
            if items:
                items[0][field_name] = new_value

    return {"draft": updated_draft, "field_updated": field_name, "new_value": new_value}
