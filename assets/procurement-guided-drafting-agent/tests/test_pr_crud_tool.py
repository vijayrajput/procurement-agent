"""Unit tests for PR CRUD MCP-backed tools."""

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
    """Return a patch context that mocks get_mcp_tools to return the given tool."""
    return patch(
        "mcp_tools.get_mcp_tools",
        new=AsyncMock(return_value=[_make_mock_tool(tool_name, return_value)]),
    )


@pytest.mark.asyncio
async def test_list_purchase_requisitions():
    from tools.pr_crud_tool import list_purchase_requisitions

    mock_response = {
        "results": [
            {"PurchaseRequisition": "0010000001", "PurchaseRequisitionType": "NB"}
        ]
    }
    with _mock_get_mcp_tools("GET_APurchaseRequisitionHeader", mock_response):
        result = await list_purchase_requisitions.ainvoke({"filters": ""})

    data = json.loads(result)
    assert "results" in data
    assert len(data["results"]) == 1
    assert data["results"][0]["PurchaseRequisition"] == "0010000001"


@pytest.mark.asyncio
async def test_get_purchase_requisition():
    from tools.pr_crud_tool import get_purchase_requisition

    mock_response = {
        "PurchaseRequisition": "0010000001",
        "PurchaseRequisitionType": "NB",
        "CompanyCode": "1000",
    }
    with _mock_get_mcp_tools("GET_APurchaseRequisitionHeader__PurchaseRequisition__", mock_response):
        result = await get_purchase_requisition.ainvoke({"pr_number": "0010000001"})

    data = json.loads(result)
    assert data["PurchaseRequisition"] == "0010000001"
    assert data["CompanyCode"] == "1000"


@pytest.mark.asyncio
async def test_create_purchase_requisition():
    from tools.pr_crud_tool import create_purchase_requisition

    mock_response = {
        "PurchaseRequisition": "0010000099",
        "PurchaseRequisitionType": "NB",
    }
    with _mock_get_mcp_tools("POST_APurchaseRequisitionHeader", mock_response):
        draft_json = json.dumps({"PurchaseRequisitionHeader": {"CompanyCode": "1000"}})
        result = await create_purchase_requisition.ainvoke({"draft_json": draft_json})

    data = json.loads(result)
    assert data["PurchaseRequisition"] == "0010000099"


@pytest.mark.asyncio
async def test_update_purchase_requisition():
    from tools.pr_crud_tool import update_purchase_requisition

    tool_name = (
        "PATCH_APurchaseRequisitionItem_PurchaseRequisition__PurchaseRequisition__"
        "PurchaseRequisitionItem__PurchaseRequisitionItem__"
    )
    with _mock_get_mcp_tools(tool_name, {}):
        result = await update_purchase_requisition.ainvoke({
            "pr_number": "0010000001",
            "item_number": "00010",
            "fields_json": json.dumps({"RequestedQuantity": "15"}),
        })

    data = json.loads(result)
    assert data == {}


@pytest.mark.asyncio
async def test_delete_purchase_requisition():
    from tools.pr_crud_tool import delete_purchase_requisition

    with _mock_get_mcp_tools("POST_DiscardFromPurchasing", {"value": []}):
        result = await delete_purchase_requisition.ainvoke({"pr_number": "0010000001"})

    data = json.loads(result)
    assert "value" in data


@pytest.mark.asyncio
async def test_list_pr_with_filters():
    from tools.pr_crud_tool import list_purchase_requisitions

    mock_response = {"results": []}
    with _mock_get_mcp_tools("GET_APurchaseRequisitionHeader", mock_response) as mock:
        await list_purchase_requisitions.ainvoke({"filters": "CompanyCode eq '1000'"})

    # Verify the filter was passed to the MCP tool
    mock_tool = mock.return_value[0]
    call_kwargs = mock_tool.ainvoke.call_args[0][0]
    assert call_kwargs.get("filter") == "CompanyCode eq '1000'"
