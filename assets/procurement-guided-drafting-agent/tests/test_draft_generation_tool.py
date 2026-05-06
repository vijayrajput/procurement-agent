"""Unit tests for generate_draft tool."""

import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


_PR_FIELDS = {
    "PurchaseRequisitionItemText": "Ergonomic office chairs",
    "RequestedQuantity": "5",
    "BaseUnit": "EA",
    "DeliveryDate": "2026-06-30",
    "Plant": "1020",
    "PurchasingOrganization": "1000",
    "CompanyCode": "1000",
    "AccountAssignmentCategory": "K",
    "CostCenter": "CC-1000",
}

_PO_FIELDS = {
    "Supplier": "SUPP-1001",
    "PurchasingOrganization": "1000",
    "CompanyCode": "1000",
    "PurchaseOrderType": "NB",
    "DocumentCurrency": "EUR",
    "Material": "CHAIR-ERGO-001",
    "OrderQuantity": "5",
    "Plant": "1020",
    "DeliveryDate": "2026-06-30",
}


def test_pr_draft_has_correct_structure():
    from tools.draft_generation_tool import generate_draft

    result = generate_draft.invoke({"collected_fields": _PR_FIELDS, "document_type": "PR"})

    assert "draft_object" in result
    assert "summary" in result
    assert "raw_json" in result

    draft = result["draft_object"]
    assert "PurchaseRequisitionHeader" in draft
    assert "to_PurchaseReqnItem" in draft
    assert "to_PurchaseReqnAcctAssgmt" in draft


def test_pr_draft_header_fields():
    from tools.draft_generation_tool import generate_draft

    result = generate_draft.invoke({"collected_fields": _PR_FIELDS, "document_type": "PR"})
    header = result["draft_object"]["PurchaseRequisitionHeader"]

    assert header["PurchasingOrganization"] == "1000"
    assert header["CompanyCode"] == "1000"
    assert header["PurchaseRequisitionType"] == "NB"


def test_pr_draft_item_fields():
    from tools.draft_generation_tool import generate_draft

    result = generate_draft.invoke({"collected_fields": _PR_FIELDS, "document_type": "PR"})
    items = result["draft_object"]["to_PurchaseReqnItem"]

    assert len(items) >= 1
    item = items[0]
    assert item["PurchaseRequisitionItemText"] == "Ergonomic office chairs"
    assert item["RequestedQuantity"] == "5"
    assert item["BaseUnit"] == "EA"
    assert item["DeliveryDate"] == "2026-06-30"
    assert item["Plant"] == "1020"


def test_pr_draft_account_assignment():
    from tools.draft_generation_tool import generate_draft

    result = generate_draft.invoke({"collected_fields": _PR_FIELDS, "document_type": "PR"})
    acct = result["draft_object"]["to_PurchaseReqnAcctAssgmt"]

    assert len(acct) >= 1
    assert acct[0]["CostCenter"] == "CC-1000"


def test_po_draft_has_correct_structure():
    from tools.draft_generation_tool import generate_draft

    result = generate_draft.invoke({"collected_fields": _PO_FIELDS, "document_type": "PO"})

    draft = result["draft_object"]
    assert "PurchaseOrder" in draft
    assert "to_PurchaseOrderItem" in draft


def test_po_draft_header_fields():
    from tools.draft_generation_tool import generate_draft

    result = generate_draft.invoke({"collected_fields": _PO_FIELDS, "document_type": "PO"})
    header = result["draft_object"]["PurchaseOrder"]

    assert header["Supplier"] == "SUPP-1001"
    assert header["DocumentCurrency"] == "EUR"
    assert header["PurchaseOrderType"] == "NB"


def test_po_draft_item_has_schedule_line():
    from tools.draft_generation_tool import generate_draft

    result = generate_draft.invoke({"collected_fields": _PO_FIELDS, "document_type": "PO"})
    items = result["draft_object"]["to_PurchaseOrderItem"]

    assert len(items) >= 1
    item = items[0]
    assert item["Material"] == "CHAIR-ERGO-001"
    assert item["OrderQuantity"] == "5"
    schedule_lines = item.get("to_ScheduleLine", [])
    assert len(schedule_lines) >= 1
    assert schedule_lines[0]["DeliveryDate"] == "2026-06-30"


def test_summary_contains_key_info():
    from tools.draft_generation_tool import generate_draft

    result = generate_draft.invoke({"collected_fields": _PR_FIELDS, "document_type": "PR"})
    summary = result["summary"]

    assert "1000" in summary  # org/company code
    assert "chair" in summary.lower()


def test_unknown_document_type_returns_error():
    from tools.draft_generation_tool import generate_draft

    result = generate_draft.invoke({"collected_fields": {}, "document_type": "UNKNOWN"})
    assert "error" in result
