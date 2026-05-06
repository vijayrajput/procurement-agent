"""Unit tests for apply_field_revision tool."""

import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


@pytest.fixture
def pr_draft():
    return {
        "PurchaseRequisitionHeader": {
            "PurchaseRequisitionType": "NB",
            "PurchasingOrganization": "1000",
            "CompanyCode": "1000",
        },
        "to_PurchaseReqnItem": [
            {
                "PurchaseRequisitionItem": "00010",
                "PurchaseRequisitionItemText": "Laptops",
                "RequestedQuantity": "10",
                "BaseUnit": "EA",
                "DeliveryDate": "2026-06-30",
                "Plant": "1010",
                "AccountAssignmentCategory": "K",
            }
        ],
        "to_PurchaseReqnAcctAssgmt": [
            {"AccountAssignmentCategory": "K", "CostCenter": "CC-1000"}
        ],
    }


@pytest.fixture
def po_draft():
    return {
        "PurchaseOrder": {
            "PurchaseOrderType": "NB",
            "Supplier": "SUPP-1001",
            "PurchasingOrganization": "1000",
            "CompanyCode": "1000",
            "DocumentCurrency": "EUR",
        },
        "to_PurchaseOrderItem": [
            {
                "PurchaseOrderItem": "00010",
                "Material": "LAPTOP-X1",
                "Plant": "1010",
                "OrderQuantity": "10",
                "to_ScheduleLine": [
                    {"ScheduleLine": "0001", "DeliveryDate": "2026-06-30", "OrderQuantity": "10"}
                ],
            }
        ],
    }


def test_update_pr_item_quantity(pr_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": pr_draft,
        "field_name": "RequestedQuantity",
        "new_value": "15",
        "document_type": "PR",
    })

    assert "error" not in result
    updated = result["draft"]
    assert updated["to_PurchaseReqnItem"][0]["RequestedQuantity"] == "15"
    assert result["field_updated"] == "RequestedQuantity"


def test_update_pr_delivery_date(pr_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": pr_draft,
        "field_name": "DeliveryDate",
        "new_value": "2026-09-30",
        "document_type": "PR",
    })

    assert "error" not in result
    assert result["draft"]["to_PurchaseReqnItem"][0]["DeliveryDate"] == "2026-09-30"


def test_update_pr_cost_centre(pr_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": pr_draft,
        "field_name": "CostCenter",
        "new_value": "CC-2000",
        "document_type": "PR",
    })

    assert "error" not in result
    updated = result["draft"]
    assert updated["to_PurchaseReqnAcctAssgmt"][0]["CostCenter"] == "CC-2000"


def test_update_po_supplier(po_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": po_draft,
        "field_name": "Supplier",
        "new_value": "SUPP-9999",
        "document_type": "PO",
    })

    assert "error" not in result
    assert result["draft"]["PurchaseOrder"]["Supplier"] == "SUPP-9999"


def test_update_po_delivery_date(po_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": po_draft,
        "field_name": "DeliveryDate",
        "new_value": "2026-12-31",
        "document_type": "PO",
    })

    assert "error" not in result
    schedule_lines = result["draft"]["to_PurchaseOrderItem"][0]["to_ScheduleLine"]
    assert schedule_lines[0]["DeliveryDate"] == "2026-12-31"


def test_unknown_field_returns_error(pr_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": pr_draft,
        "field_name": "NonExistentField",
        "new_value": "value",
        "document_type": "PR",
    })

    assert "error" in result


def test_original_draft_not_mutated(pr_draft):
    from tools.revision_tool import apply_field_revision

    original_qty = pr_draft["to_PurchaseReqnItem"][0]["RequestedQuantity"]

    apply_field_revision.invoke({
        "draft": pr_draft,
        "field_name": "RequestedQuantity",
        "new_value": "999",
        "document_type": "PR",
    })

    # Original draft should be unchanged (deep copy is used)
    assert pr_draft["to_PurchaseReqnItem"][0]["RequestedQuantity"] == original_qty
