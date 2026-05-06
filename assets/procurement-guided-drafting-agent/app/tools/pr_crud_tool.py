"""Tools: Purchase Requisition CRUD operations via MCP.

All SAP API calls go through the MCP tool loaded at runtime via mcp_tools.get_mcp_tools().
These tool functions are wrappers that the agent's LLM can call; they call the
appropriate MCP-backed tool by name.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
async def list_purchase_requisitions(filters: str = "") -> str:
    """List purchase requisitions from SAP S/4HANA.

    Calls GET /A_PurchaseRequisitionHeader via the MCP tool.

    Args:
        filters: Optional OData $filter expression, e.g. "PurchasingOrganization eq '1000'".
    """
    # Import lazily to allow test mocking of get_mcp_tools
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get("GET_APurchaseRequisitionHeader")
    if not mcp_tool:
        return json.dumps({"error": "MCP tool GET_APurchaseRequisitionHeader not available"})

    kwargs: dict[str, Any] = {"top": "20"}
    if filters:
        kwargs["filter"] = filters

    try:
        result = await mcp_tool.ainvoke(kwargs)
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("list_purchase_requisitions failed")
        return json.dumps({"error": str(exc)})


@tool
async def get_purchase_requisition(pr_number: str) -> str:
    """Get a single purchase requisition by number from SAP S/4HANA.

    Calls GET /A_PurchaseRequisitionHeader('{PurchaseRequisition}') with item expansion.

    Args:
        pr_number: The purchase requisition number, e.g. '0010000001'.
    """
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get("GET_APurchaseRequisitionHeader__PurchaseRequisition__")
    if not mcp_tool:
        return json.dumps({"error": "MCP tool not available"})

    try:
        result = await mcp_tool.ainvoke({
            "purchaserequisition": pr_number,
            "expand": "to_PurchaseReqnItem,to_PurchaseReqnAcctAssgmt",
        })
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("get_purchase_requisition failed")
        return json.dumps({"error": str(exc)})


@tool
async def create_purchase_requisition(draft_json: str) -> str:
    """Create a purchase requisition in SAP S/4HANA.

    Calls POST /A_PurchaseRequisitionHeader with the validated draft payload.

    Args:
        draft_json: JSON string of the PR draft object (as returned by generate_draft).
    """
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get("POST_APurchaseRequisitionHeader")
    if not mcp_tool:
        return json.dumps({"error": "MCP tool POST_APurchaseRequisitionHeader not available"})

    try:
        result = await mcp_tool.ainvoke({"body": draft_json})
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("create_purchase_requisition failed")
        return json.dumps({"error": str(exc)})


@tool
async def update_purchase_requisition(pr_number: str, item_number: str, fields_json: str) -> str:
    """Update an item in a purchase requisition via SAP S/4HANA.

    Calls PATCH /A_PurchaseRequisitionItem(PurchaseRequisition=...,PurchaseRequisitionItem=...).

    Args:
        pr_number: The purchase requisition number.
        item_number: The item number, e.g. '00010'.
        fields_json: JSON string of fields to update, e.g. '{"RequestedQuantity": "15"}'.
    """
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get(
        "PATCH_APurchaseRequisitionItem_PurchaseRequisition__PurchaseRequisition__PurchaseRequisitionItem__PurchaseRequisitionItem__"
    )
    if not mcp_tool:
        return json.dumps({"error": "MCP PATCH tool for PR item not available"})

    try:
        result = await mcp_tool.ainvoke({
            "purchaserequisition": pr_number,
            "purchaserequisitionitem": item_number,
            "body": fields_json,
        })
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("update_purchase_requisition failed")
        return json.dumps({"error": str(exc)})


@tool
async def delete_purchase_requisition(pr_number: str) -> str:
    """Delete (discard) a purchase requisition from SAP S/4HANA.

    Calls POST /DiscardFromPurchasing with item '00000' to apply to all items.

    Args:
        pr_number: The purchase requisition number.
    """
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get("POST_DiscardFromPurchasing")
    if not mcp_tool:
        return json.dumps({"error": "MCP tool POST_DiscardFromPurchasing not available"})

    try:
        result = await mcp_tool.ainvoke({
            "purchaserequisition": f"'{pr_number}'",
            "purchaserequisitionitem": "'00000'",
        })
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("delete_purchase_requisition failed")
        return json.dumps({"error": str(exc)})
