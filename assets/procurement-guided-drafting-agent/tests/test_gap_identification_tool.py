"""Unit tests for identify_missing_fields tool."""

import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


def test_all_pr_fields_present():
    from tools.gap_identification_tool import identify_missing_fields

    collected = {
        "PurchaseRequisitionItemText": "Laptops",
        "RequestedQuantity": "10",
        "BaseUnit": "EA",
        "DeliveryDate": "2026-06-30",
        "Plant": "1010",
        "PurchasingOrganization": "1000",
        "CompanyCode": "1000",
        "AccountAssignmentCategory": "K",
    }
    missing = identify_missing_fields.invoke({"collected_fields": collected, "document_type": "PR"})
    assert missing == []


def test_partial_pr_fields():
    from tools.gap_identification_tool import identify_missing_fields

    collected = {
        "PurchaseRequisitionItemText": "Chairs",
        "RequestedQuantity": "5",
    }
    missing = identify_missing_fields.invoke({"collected_fields": collected, "document_type": "PR"})
    assert "Plant" in missing
    assert "PurchasingOrganization" in missing
    assert "CompanyCode" in missing
    assert "DeliveryDate" in missing
    assert "AccountAssignmentCategory" in missing
    # Already provided fields should NOT be in missing
    assert "PurchaseRequisitionItemText" not in missing
    assert "RequestedQuantity" not in missing


def test_all_po_fields_present():
    from tools.gap_identification_tool import identify_missing_fields

    collected = {
        "Supplier": "SUPP-1001",
        "PurchasingOrganization": "1000",
        "CompanyCode": "1000",
        "PurchaseOrderType": "NB",
        "DocumentCurrency": "EUR",
    }
    missing = identify_missing_fields.invoke({"collected_fields": collected, "document_type": "PO"})
    assert missing == []


def test_empty_fields_returns_all_mandatory():
    from tools.gap_identification_tool import identify_missing_fields
    from session_state import PR_MANDATORY_FIELDS

    missing = identify_missing_fields.invoke({"collected_fields": {}, "document_type": "PR"})
    for field in PR_MANDATORY_FIELDS:
        assert field in missing


def test_unknown_document_type_returns_empty():
    from tools.gap_identification_tool import identify_missing_fields

    missing = identify_missing_fields.invoke({"collected_fields": {}, "document_type": "UNKNOWN"})
    assert missing == []
