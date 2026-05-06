"""Unit tests for PO CRUD MCP-backed tools."""

import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


def _make_mock_tool(name: str, return_value: dict) -> MagicMock:
    mock_tool = MagicMock()
    mock_tool.name = name
    mock_tool.ainvoke = AsyncMock(return_value=json.dumps(return_value))
    return mock_tool


def _mock_get_mcp_tools(tool_name: str, return_value: dict):
    return patch(
        "mcp_tools.get_mcp_tools",
        new=AsyncMock(return_value=[_make_mock_tool(tool_name, return_value)]),
    )


@pytest.mark.asyncio
async def test_list_purchase_orders():
    from tools.po_crud_tool import list_purchase_orders

    mock_response = {
        "results": [
            {"PurchaseOrder": "4500000001", "Supplier": "SUPP-1001", "DocumentCurrency": "EUR"}
        ]
    }
    with _mock_get_mcp_tools("GET_APurchaseOrder", mock_response):
        result = await list_purchase_orders.ainvoke({"filters": ""})

    data = json.loads(result)
    assert "results" in data
    assert data["results"][0]["PurchaseOrder"] == "4500000001"


@pytest.mark.asyncio
async def test_get_purchase_order():
    from tools.po_crud_tool import get_purchase_order

    mock_response = {
        "PurchaseOrder": "4500000001",
        "Supplier": "SUPP-1001",
        "CompanyCode": "1000",
    }
    with _mock_get_mcp_tools("GET_APurchaseOrder__PurchaseOrder__", mock_response):
        result = await get_purchase_order.ainvoke({"po_number": "4500000001"})

    data = json.loads(result)
    assert data["PurchaseOrder"] == "4500000001"
    assert data["Supplier"] == "SUPP-1001"


@pytest.mark.asyncio
async def test_create_purchase_order():
    from tools.po_crud_tool import create_purchase_order

    mock_response = {"PurchaseOrder": "4500000099", "PurchaseOrderType": "NB"}
    with _mock_get_mcp_tools("POST_APurchaseOrder", mock_response):
        draft_json = json.dumps({"PurchaseOrder": {"Supplier": "SUPP-1001"}})
        result = await create_purchase_order.ainvoke({"draft_json": draft_json})

    data = json.loads(result)
    assert data["PurchaseOrder"] == "4500000099"


@pytest.mark.asyncio
async def test_update_purchase_order():
    from tools.po_crud_tool import update_purchase_order

    tool_name = (
        "PATCH_APurchaseOrderItem_PurchaseOrder__PurchaseOrder__"
        "PurchaseOrderItem__PurchaseOrderItem__"
    )
    with _mock_get_mcp_tools(tool_name, {}):
        result = await update_purchase_order.ainvoke({
            "po_number": "4500000001",
            "item_number": "00010",
            "fields_json": json.dumps({"OrderQuantity": "20"}),
        })

    data = json.loads(result)
    assert data == {}


@pytest.mark.asyncio
async def test_delete_purchase_order():
    from tools.po_crud_tool import delete_purchase_order

    with _mock_get_mcp_tools("DELETE_APurchaseOrder__PurchaseOrder__", {}):
        result = await delete_purchase_order.ainvoke({"po_number": "4500000001"})

    data = json.loads(result)
    assert data == {}


@pytest.mark.asyncio
async def test_list_po_with_supplier_filter():
    from tools.po_crud_tool import list_purchase_orders

    mock_response = {"results": []}
    with _mock_get_mcp_tools("GET_APurchaseOrder", mock_response) as mock:
        await list_purchase_orders.ainvoke({"filters": "Supplier eq 'SUPP-1001'"})

    mock_tool = mock.return_value[0]
    call_kwargs = mock_tool.ainvoke.call_args[0][0]
    assert call_kwargs.get("filter") == "Supplier eq 'SUPP-1001'"
