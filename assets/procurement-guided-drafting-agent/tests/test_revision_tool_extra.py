"""Additional revision tool tests for better branch coverage."""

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
def minimal_pr_draft():
    return {
        "PurchaseRequisitionHeader": {
            "PurchaseRequisitionType": "NB",
            "PurchasingOrganization": "1000",
        },
        "to_PurchaseReqnItem": [
            {"PurchaseRequisitionItem": "00010", "Plant": "1010"}
        ],
        "to_PurchaseReqnAcctAssgmt": [{}],
    }


@pytest.fixture
def minimal_po_draft():
    return {
        "PurchaseOrder": {
            "PurchaseOrderType": "NB",
            "CompanyCode": "1000",
        },
        "to_PurchaseOrderItem": [
            {
                "PurchaseOrderItem": "00010",
                "to_ScheduleLine": [],
            }
        ],
    }


def test_update_pr_purchasing_org(minimal_pr_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_pr_draft,
        "field_name": "PurchasingOrganization",
        "new_value": "2000",
        "document_type": "PR",
    })
    assert "error" not in result
    assert result["draft"]["PurchaseRequisitionHeader"]["PurchasingOrganization"] == "2000"


def test_update_pr_item_text(minimal_pr_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_pr_draft,
        "field_name": "PurchaseRequisitionItemText",
        "new_value": "New item text",
        "document_type": "PR",
    })
    assert "error" not in result
    assert result["draft"]["to_PurchaseReqnItem"][0]["PurchaseRequisitionItemText"] == "New item text"


def test_update_pr_base_unit(minimal_pr_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_pr_draft,
        "field_name": "BaseUnit",
        "new_value": "KG",
        "document_type": "PR",
    })
    assert "error" not in result
    assert result["draft"]["to_PurchaseReqnItem"][0]["BaseUnit"] == "KG"


def test_update_pr_account_category(minimal_pr_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_pr_draft,
        "field_name": "AccountAssignmentCategory",
        "new_value": "P",
        "document_type": "PR",
    })
    assert "error" not in result


def test_update_pr_wbs_element(minimal_pr_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_pr_draft,
        "field_name": "WBSElement",
        "new_value": "WBS-001",
        "document_type": "PR",
    })
    assert "error" not in result


def test_update_po_purchasing_org(minimal_po_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_po_draft,
        "field_name": "PurchasingOrganization",
        "new_value": "2000",
        "document_type": "PO",
    })
    assert "error" not in result
    assert result["draft"]["PurchaseOrder"]["PurchasingOrganization"] == "2000"


def test_update_po_currency(minimal_po_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_po_draft,
        "field_name": "DocumentCurrency",
        "new_value": "USD",
        "document_type": "PO",
    })
    assert "error" not in result
    assert result["draft"]["PurchaseOrder"]["DocumentCurrency"] == "USD"


def test_update_po_material(minimal_po_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_po_draft,
        "field_name": "Material",
        "new_value": "MAT-001",
        "document_type": "PO",
    })
    assert "error" not in result
    assert result["draft"]["to_PurchaseOrderItem"][0]["Material"] == "MAT-001"


def test_update_po_order_quantity(minimal_po_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_po_draft,
        "field_name": "OrderQuantity",
        "new_value": "25",
        "document_type": "PO",
    })
    assert "error" not in result
    assert result["draft"]["to_PurchaseOrderItem"][0]["OrderQuantity"] == "25"


def test_update_po_delivery_date_no_schedule_lines(minimal_po_draft):
    """Test setting DeliveryDate when schedule lines list is empty."""
    from tools.revision_tool import apply_field_revision

    # Draft has empty schedule lines
    result = apply_field_revision.invoke({
        "draft": minimal_po_draft,
        "field_name": "DeliveryDate",
        "new_value": "2026-12-31",
        "document_type": "PO",
    })
    # Should not error even if no schedule lines exist
    assert "error" not in result or "DeliveryDate" not in result.get("error", "")


def test_update_po_net_price(minimal_po_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_po_draft,
        "field_name": "NetPriceAmount",
        "new_value": "500.00",
        "document_type": "PO",
    })
    assert "error" not in result


def test_update_po_gl_account(minimal_po_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_po_draft,
        "field_name": "GLAccount",
        "new_value": "400000",
        "document_type": "PO",
    })
    assert "error" not in result


def test_update_po_cost_center(minimal_po_draft):
    from tools.revision_tool import apply_field_revision

    result = apply_field_revision.invoke({
        "draft": minimal_po_draft,
        "field_name": "CostCenter",
        "new_value": "CC-9999",
        "document_type": "PO",
    })
    assert "error" not in result
