"""Tool: generate_draft

Constructs an API-ready PR or PO draft object from collected fields.
"""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool


def _build_pr_draft(fields: dict) -> dict[str, Any]:
    """Build a PR draft dict structured for A_PurchaseRequisitionHeader POST."""
    header = {
        "PurchaseRequisitionType": fields.get("PurchaseRequisitionType", "NB"),
        "PurchasingOrganization": fields.get("PurchasingOrganization", ""),
        "PurchasingGroup": fields.get("PurchasingGroup", "001"),
        "CompanyCode": fields.get("CompanyCode", ""),
        "Language": fields.get("Language", "EN"),
    }

    item: dict[str, Any] = {
        "PurchaseRequisitionItem": "00010",
        "PurchaseRequisitionType": fields.get("PurchaseRequisitionType", "NB"),
        "PurchaseRequisitionItemText": fields.get("PurchaseRequisitionItemText", ""),
        "Plant": fields.get("Plant", ""),
        "RequestedQuantity": str(fields.get("RequestedQuantity", "")),
        "BaseUnit": fields.get("BaseUnit", "EA"),
        "DeliveryDate": fields.get("DeliveryDate", ""),
        "PurchasingOrganization": fields.get("PurchasingOrganization", ""),
        "CompanyCode": fields.get("CompanyCode", ""),
        "AccountAssignmentCategory": fields.get("AccountAssignmentCategory", ""),
    }

    # Remove empty optional fields
    item = {k: v for k, v in item.items() if v != ""}

    acct_assgmt: dict[str, Any] = {
        "PurchaseRequisitionItem": "00010",
        "AccountAssignmentCategory": fields.get("AccountAssignmentCategory", ""),
    }
    if fields.get("CostCenter"):
        acct_assgmt["CostCenter"] = fields["CostCenter"]
    if fields.get("GLAccount"):
        acct_assgmt["GLAccount"] = fields["GLAccount"]

    return {
        "PurchaseRequisitionHeader": header,
        "to_PurchaseReqnItem": [item],
        "to_PurchaseReqnAcctAssgmt": [acct_assgmt],
    }


def _build_po_draft(fields: dict) -> dict[str, Any]:
    """Build a PO draft dict structured for A_PurchaseOrder POST."""
    header = {
        "PurchaseOrderType": fields.get("PurchaseOrderType", "NB"),
        "Supplier": fields.get("Supplier", ""),
        "PurchasingOrganization": fields.get("PurchasingOrganization", ""),
        "PurchasingGroup": fields.get("PurchasingGroup", "001"),
        "CompanyCode": fields.get("CompanyCode", ""),
        "DocumentCurrency": fields.get("DocumentCurrency", ""),
        "Language": fields.get("Language", "EN"),
    }

    # PO item / schedule line
    po_item: dict[str, Any] = {
        "PurchaseOrderItem": "00010",
        "Material": fields.get("Material", ""),
        "Plant": fields.get("Plant", ""),
        "OrderQuantity": str(fields.get("OrderQuantity", "")),
        "OrderPriceUnit": fields.get("OrderPriceUnit", "EA"),
        "DocumentCurrency": fields.get("DocumentCurrency", ""),
    }

    schedule_line = {
        "ScheduleLine": "0001",
        "DeliveryDate": fields.get("DeliveryDate", ""),
        "OrderQuantity": str(fields.get("OrderQuantity", "")),
    }

    po_item_clean = {k: v for k, v in po_item.items() if v != ""}
    schedule_line_clean = {k: v for k, v in schedule_line.items() if v != ""}
    if schedule_line_clean:
        po_item_clean["to_ScheduleLine"] = [schedule_line_clean]

    return {
        "PurchaseOrder": header,
        "to_PurchaseOrderItem": [po_item_clean],
    }


def _build_human_readable_summary(draft: dict, document_type: str) -> str:
    """Build a human-readable summary of the draft."""
    lines: list[str] = [f"=== {document_type} Draft Summary ==="]

    if document_type == "PR":
        header = draft.get("PurchaseRequisitionHeader", {})
        items = draft.get("to_PurchaseReqnItem", [])
        acct = draft.get("to_PurchaseReqnAcctAssgmt", [{}])

        lines.append(f"Purchasing Org : {header.get('PurchasingOrganization', '—')}")
        lines.append(f"Company Code   : {header.get('CompanyCode', '—')}")
        lines.append(f"PR Type        : {header.get('PurchaseRequisitionType', 'NB')}")
        lines.append("")
        lines.append("Items:")
        for item in items:
            lines.append(f"  [{item.get('PurchaseRequisitionItem', '?')}] "
                         f"{item.get('PurchaseRequisitionItemText', '—')}")
            lines.append(f"      Qty: {item.get('RequestedQuantity', '—')} {item.get('BaseUnit', 'EA')}")
            lines.append(f"      Plant: {item.get('Plant', '—')}")
            lines.append(f"      Delivery: {item.get('DeliveryDate', '—')}")
            lines.append(f"      Acct Cat: {item.get('AccountAssignmentCategory', '—')}")
        if acct:
            a = acct[0]
            if a.get("CostCenter"):
                lines.append(f"Cost Centre    : {a['CostCenter']}")
    else:
        header = draft.get("PurchaseOrder", {})
        items = draft.get("to_PurchaseOrderItem", [])

        lines.append(f"Supplier       : {header.get('Supplier', '—')}")
        lines.append(f"Purchasing Org : {header.get('PurchasingOrganization', '—')}")
        lines.append(f"Company Code   : {header.get('CompanyCode', '—')}")
        lines.append(f"PO Type        : {header.get('PurchaseOrderType', 'NB')}")
        lines.append(f"Currency       : {header.get('DocumentCurrency', '—')}")
        lines.append("")
        lines.append("Items:")
        for item in items:
            lines.append(f"  [{item.get('PurchaseOrderItem', '?')}] "
                         f"{item.get('Material', '—')}")
            lines.append(f"      Qty: {item.get('OrderQuantity', '—')} {item.get('OrderPriceUnit', 'EA')}")
            lines.append(f"      Plant: {item.get('Plant', '—')}")
            for sl in item.get("to_ScheduleLine", []):
                lines.append(f"      Delivery: {sl.get('DeliveryDate', '—')}")

    return "\n".join(lines)


@tool
def generate_draft(collected_fields: dict, document_type: str) -> dict[str, Any]:
    """Construct an API-ready draft object from collected fields.

    Returns a dict with keys 'draft_object' (the raw schema dict) and
    'summary' (a human-readable string).

    Args:
        collected_fields: Dict of field names to their collected values.
        document_type: Either "PR" (Purchase Requisition) or "PO" (Purchase Order).
    """
    if document_type == "PR":
        draft_obj = _build_pr_draft(collected_fields)
    elif document_type == "PO":
        draft_obj = _build_po_draft(collected_fields)
    else:
        return {"error": f"Unknown document type: {document_type}"}

    summary = _build_human_readable_summary(draft_obj, document_type)
    return {
        "draft_object": draft_obj,
        "summary": summary,
        "raw_json": json.dumps(draft_obj, indent=2),
    }
