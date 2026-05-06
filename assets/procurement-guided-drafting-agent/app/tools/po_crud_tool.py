"""Tools: Purchase Order CRUD operations via MCP.

All SAP API calls go through the MCP tool loaded at runtime via mcp_tools.get_mcp_tools().
"""

from __future__ import annotations

import json
import logging

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
async def list_purchase_orders(filters: str = "") -> str:
    """List purchase orders from SAP S/4HANA.

    Calls GET /A_PurchaseOrder via the MCP tool.

    Args:
        filters: Optional OData $filter expression, e.g. "Supplier eq 'SUPP-1001'".
    """
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get("GET_APurchaseOrder")
    if not mcp_tool:
        return json.dumps({"error": "MCP tool GET_APurchaseOrder not available"})

    kwargs: dict = {"top": "20"}
    if filters:
        kwargs["filter"] = filters

    try:
        result = await mcp_tool.ainvoke(kwargs)
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("list_purchase_orders failed")
        return json.dumps({"error": str(exc)})


@tool
async def get_purchase_order(po_number: str) -> str:
    """Get a single purchase order by number from SAP S/4HANA.

    Calls GET /A_PurchaseOrder('{PurchaseOrder}') with item and schedule line expansion.

    Args:
        po_number: The purchase order number, e.g. '4500000001'.
    """
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get("GET_APurchaseOrder__PurchaseOrder__")
    if not mcp_tool:
        return json.dumps({"error": "MCP tool not available"})

    try:
        result = await mcp_tool.ainvoke({
            "purchaseorder": po_number,
            "expand": "to_PurchaseOrderItem,to_PurchaseOrderItem/to_ScheduleLine",
        })
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("get_purchase_order failed")
        return json.dumps({"error": str(exc)})


@tool
async def create_purchase_order(draft_json: str) -> str:
    """Create a purchase order in SAP S/4HANA.

    Calls POST /A_PurchaseOrder with the validated draft payload.

    Args:
        draft_json: JSON string of the PO draft object (as returned by generate_draft).
    """
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get("POST_APurchaseOrder")
    if not mcp_tool:
        return json.dumps({"error": "MCP tool POST_APurchaseOrder not available"})

    try:
        result = await mcp_tool.ainvoke({"body": draft_json})
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("create_purchase_order failed")
        return json.dumps({"error": str(exc)})


@tool
async def update_purchase_order(po_number: str, item_number: str, fields_json: str) -> str:
    """Update an item in a purchase order via SAP S/4HANA.

    Calls PATCH /A_PurchaseOrderItem(PurchaseOrder=...,PurchaseOrderItem=...).

    Args:
        po_number: The purchase order number.
        item_number: The item number, e.g. '00010'.
        fields_json: JSON string of fields to update, e.g. '{"OrderQuantity": "15"}'.
    """
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get(
        "PATCH_APurchaseOrderItem_PurchaseOrder__PurchaseOrder__PurchaseOrderItem__PurchaseOrderItem__"
    )
    if not mcp_tool:
        return json.dumps({"error": "MCP PATCH tool for PO item not available"})

    try:
        result = await mcp_tool.ainvoke({
            "purchaseorder": po_number,
            "purchaseorderitem": item_number,
            "body": fields_json,
        })
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("update_purchase_order failed")
        return json.dumps({"error": str(exc)})


@tool
async def delete_purchase_order(po_number: str) -> str:
    """Delete a purchase order from SAP S/4HANA.

    Calls DELETE /A_PurchaseOrder('{PurchaseOrder}').

    Args:
        po_number: The purchase order number.
    """
    from mcp_tools import get_mcp_tools

    tools = await get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    mcp_tool = tool_map.get("DELETE_APurchaseOrder__PurchaseOrder__")
    if not mcp_tool:
        return json.dumps({"error": "MCP tool DELETE_APurchaseOrder not available"})

    try:
        result = await mcp_tool.ainvoke({"purchaseorder": po_number})
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as exc:
        logger.exception("delete_purchase_order failed")
        return json.dumps({"error": str(exc)})
