"""Unit tests for extract_fields_from_request tool."""

import sys
from pathlib import Path

# app/ is added by conftest.py add_agent_to_path fixture
import pytest


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


def test_extract_laptops_berlin_end_of_month():
    """Full-sentence extraction test."""
    from tools.extract_fields_tool import extract_fields_from_request

    result = extract_fields_from_request.invoke({
        "user_input": "I need 10 laptops for the Berlin office by end of month",
        "document_type": "PR",
    })

    assert isinstance(result, dict)
    # Quantity
    assert result.get("RequestedQuantity") == "10"
    # Unit
    assert result.get("BaseUnit") == "EA"
    # Item text contains "laptop"
    item_text = result.get("PurchaseRequisitionItemText", "")
    assert "laptop" in item_text.lower() or "laptop" in str(result).lower()
    # Delivery date resolved
    assert "DeliveryDate" in result
    import re
    assert re.match(r"\d{4}-\d{2}-\d{2}", result["DeliveryDate"])


def test_extract_quantity_with_units():
    from tools.extract_fields_tool import extract_fields_from_request

    result = extract_fields_from_request.invoke({
        "user_input": "5 pieces of ergonomic chairs",
        "document_type": "PR",
    })
    assert result.get("RequestedQuantity") == "5"
    assert result.get("BaseUnit") == "EA"


def test_extract_cost_centre():
    from tools.extract_fields_tool import extract_fields_from_request

    result = extract_fields_from_request.invoke({
        "user_input": "Buy office supplies for cost centre 1000",
        "document_type": "PR",
    })
    assert result.get("CostCenter") == "1000"
    assert result.get("AccountAssignmentCategory") == "K"


def test_extract_end_of_year_date():
    from tools.extract_fields_tool import extract_fields_from_request

    result = extract_fields_from_request.invoke({
        "user_input": "Need supplies by end of year",
        "document_type": "PR",
    })
    assert "DeliveryDate" in result
    assert result["DeliveryDate"].endswith("-12-31")


def test_extract_iso_date():
    from tools.extract_fields_tool import extract_fields_from_request

    result = extract_fields_from_request.invoke({
        "user_input": "Deliver by 2026-06-30",
        "document_type": "PR",
    })
    assert result.get("DeliveryDate") == "2026-06-30"


def test_po_document_type_uses_order_quantity():
    from tools.extract_fields_tool import extract_fields_from_request

    result = extract_fields_from_request.invoke({
        "user_input": "Order 3 boxes of printer paper",
        "document_type": "PO",
    })
    assert result.get("OrderQuantity") == "3"
    # PO should not set RequestedQuantity
    assert "RequestedQuantity" not in result


def test_no_assumptions_for_missing_fields():
    """Fields not mentioned should be absent from the result."""
    from tools.extract_fields_tool import extract_fields_from_request

    result = extract_fields_from_request.invoke({
        "user_input": "Some vague request",
        "document_type": "PR",
    })
    # Should not invent Plant or PurchasingOrganization
    assert "Plant" not in result
    assert "PurchasingOrganization" not in result
