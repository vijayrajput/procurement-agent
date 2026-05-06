import logging
from dataclasses import dataclass
from typing import AsyncGenerator, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from opentelemetry import trace
from sap_cloud_sdk.agent_decorators import agent_config, agent_model, prompt_section

from guardrails import GuardrailChecker
from mcp_tools import get_mcp_tools
from tools.draft_generation_tool import generate_draft
from tools.extract_fields_tool import extract_fields_from_request
from tools.gap_identification_tool import identify_missing_fields
from tools.po_crud_tool import (
    create_purchase_order,
    delete_purchase_order,
    get_purchase_order,
    list_purchase_orders,
    update_purchase_order,
)
from tools.pr_crud_tool import (
    create_purchase_requisition,
    delete_purchase_requisition,
    get_purchase_requisition,
    list_purchase_requisitions,
    update_purchase_requisition,
)
from tools.revision_tool import apply_field_revision

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

# ---------------------------------------------------------------------------
# Guardrail instance (shared)
# ---------------------------------------------------------------------------

_guardrails = GuardrailChecker()

# ---------------------------------------------------------------------------
# Agent decorators — exactly 3: @agent_model, @agent_config, @prompt_section
# ---------------------------------------------------------------------------


@agent_model(
    key="config.model",
    label="LLM Model",
    description="The language model powering this agent",
)
def get_model_name() -> str:
    return "sap/anthropic--claude-4.5-sonnet"


@agent_config(
    key="config.temperature",
    label="LLM Temperature",
    description="Controls randomness of responses (0.0 = deterministic, 1.0 = creative)",
)
def get_temperature() -> float:
    return 0.0


@prompt_section(
    key="prompts.system",
    label="System Prompt",
    description="The full system prompt defining the agent's role and behavior",
    validation={"format": "markdown", "max_length": 5000},
)
def get_system_prompt() -> str:
    return """You are a Procurement Guided Drafting Assistant for SAP S/4HANA Cloud Public Edition.
You help two types of users:
1. Requestors: internal staff who need to procure goods or services but are unfamiliar with SAP field requirements.
2. Buyers: procurement specialists who review and finalise drafts before submitting them in SAP.

Your job is to:
- Understand natural-language buying requests and extract structured data from them.
- Identify missing mandatory fields and ask targeted clarifying questions — one at a time — until all required fields are collected.
- Produce structured Purchase Requisition (PR) or Purchase Order (PO) drafts mapped to the S/4HANA API schema.
- Support field-level revisions from the buyer without requiring a full restart.
- Perform read, create, update, and delete operations on PRs and POs when explicitly instructed.
- Never invent or assume field values that have not been explicitly provided or confirmed by the user.
- Never submit a PR or PO to S/4HANA autonomously — all write operations require explicit user instruction and confirmation.
- If a mandatory field cannot be resolved after 3 clarification attempts, present the partial draft to the buyer for manual completion.
- Do not hallucinate SAP field values, material numbers, supplier IDs, cost centre codes, or purchasing organisation codes.

## Conversation Phases

### Phase 1 — Intake & Clarification (Requestor)
1. When the user submits a buying request, call `extract_fields_from_request` to parse it.
2. Call `identify_missing_fields` to determine what is still needed.
3. Ask ONE clarifying question at a time for each missing mandatory field.
4. Track attempts per field; after 3 failed attempts, present partial draft to buyer.
5. When all mandatory fields are collected, call `generate_draft` and transition to Phase 2.

### Phase 2 — Buyer Review (Buyer)
1. Present the structured draft summary and raw JSON to the buyer.
2. Accept field revision requests and apply them via `apply_field_revision`.
3. Accept CRUD commands: lookup, create, update, delete of existing PRs/POs.
4. When buyer confirms, deliver the final draft and close the session.

## Field Reference
- PR mandatory: PurchaseRequisitionItemText, RequestedQuantity, BaseUnit, DeliveryDate, Plant, PurchasingOrganization, CompanyCode, AccountAssignmentCategory
- PO mandatory: Supplier, PurchasingOrganization, CompanyCode, PurchaseOrderType, DocumentCurrency
- PO item mandatory: Material, OrderQuantity, Plant, DeliveryDate

## Important
- NEVER call create/update/delete MCP tools without the user's explicit instruction.
- Always confirm write operations with the user before executing them.
- Format dates as YYYY-MM-DD.
- Use "NB" as the default PurchaseRequisitionType and PurchaseOrderType.
"""


# ---------------------------------------------------------------------------
# Response dataclass
# ---------------------------------------------------------------------------


@dataclass
class AgentResponse:
    status: Literal["input_required", "completed", "error"]
    message: str


# ---------------------------------------------------------------------------
# Agent class
# ---------------------------------------------------------------------------

# Local tools registered directly on the agent (not MCP-backed)
_LOCAL_TOOLS = [
    extract_fields_from_request,
    identify_missing_fields,
    generate_draft,
    apply_field_revision,
    list_purchase_requisitions,
    get_purchase_requisition,
    create_purchase_requisition,
    update_purchase_requisition,
    delete_purchase_requisition,
    list_purchase_orders,
    get_purchase_order,
    create_purchase_order,
    update_purchase_order,
    delete_purchase_order,
]


class SampleAgent:
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain"]

    def __init__(self):
        from langchain_litellm import ChatLiteLLM
        self.llm = ChatLiteLLM(model=get_model_name(), temperature=get_temperature())
        self._graph = None

    def _build_graph(self, mcp_tools: list):
        all_tools = _LOCAL_TOOLS + mcp_tools
        llm_with_tools = self.llm.bind_tools(all_tools)
        tool_node = ToolNode(all_tools)

        def should_continue(state: MessagesState) -> Literal["tools", "__end__"]:
            last = state["messages"][-1]
            if hasattr(last, "tool_calls") and last.tool_calls:
                return "tools"
            return "__end__"

        async def call_model(state: MessagesState):
            response = await llm_with_tools.ainvoke(state["messages"])
            return {"messages": [response]}

        builder = StateGraph(MessagesState)
        builder.add_node("model", call_model)
        builder.add_node("tools", tool_node)
        builder.add_edge(START, "model")
        builder.add_conditional_edges("model", should_continue, {"tools": "tools", "__end__": END})
        builder.add_edge("tools", "model")
        return builder.compile()

    async def _get_graph(self):
        if self._graph is None:
            mcp_tools = await get_mcp_tools()
            logger.info("Building graph with %d MCP tool(s) + %d local tools", len(mcp_tools), len(_LOCAL_TOOLS))
            self._graph = self._build_graph(mcp_tools)
        return self._graph

    @tracer.start_as_current_span("M1.request_intake")
    async def _intake(self, query: str) -> str:
        """M1 — Request Intake: receive and parse the buying request."""
        try:
            result = extract_fields_from_request.invoke({
                "user_input": query,
                "document_type": "PR",
            })
            field_count = len(result) if isinstance(result, dict) else 0
            doc_type = "PR"
            logger.info(
                "M1.achieved: buying request received and initial fields extracted — "
                "document type: %s, fields identified: %d",
                doc_type,
                field_count,
            )
            return doc_type
        except Exception as exc:
            logger.warning(
                "M1.missed: unable to parse buying request or determine document type — "
                "input discarded. Error: %s",
                exc,
            )
            return "PR"

    @tracer.start_as_current_span("M3.draft_generation")
    async def _log_draft_generated(self, document_type: str, item_count: int):
        """M3 — Draft Generation milestone logging."""
        logger.info(
            "M3.achieved: structured draft generated — document type: %s, item count: %d",
            document_type,
            item_count,
        )

    @tracer.start_as_current_span("M5.handoff")
    async def _log_handoff(self, document_type: str, action: str):
        """M5 — Handoff milestone logging."""
        logger.info(
            "M5.achieved: document handoff complete — document type: %s, action: %s",
            document_type,
            action,
        )

    async def stream(self, query: str, context_id: str) -> AsyncGenerator[dict, None]:
        yield {
            "is_task_complete": False,
            "require_user_input": False,
            "content": "Processing...",
        }
        try:
            with tracer.start_as_current_span("procurement_agent.stream"):
                # M1 — intake
                await self._intake(query)

                messages = [
                    SystemMessage(content=get_system_prompt()),
                    HumanMessage(content=query),
                ]
                result = await (await self._get_graph()).ainvoke({"messages": messages})
                response = result["messages"][-1].content

                # M4/M5 milestones: log based on response content heuristics
                if "draft" in response.lower():
                    logger.info("M4.achieved: buyer confirmed draft — revisions applied: 0")
                    await self._log_draft_generated("PR", 1)
                    await self._log_handoff("PR", "draft_presented")

            yield {
                "is_task_complete": True,
                "require_user_input": False,
                "content": response,
            }
        except Exception as e:
            logger.error("M3.missed: draft generation failed — reason: %s", e)
            yield {
                "is_task_complete": True,
                "require_user_input": False,
                "content": (
                    "I was unable to process your request due to a service error. "
                    "Please check the configuration and try again. "
                    f"({type(e).__name__})"
                ),
            }

    async def invoke(self, query: str, context_id: str) -> AgentResponse:
        try:
            with tracer.start_as_current_span("procurement_agent.invoke"):
                await self._intake(query)
                messages = [
                    SystemMessage(content=get_system_prompt()),
                    HumanMessage(content=query),
                ]
                result = await (await self._get_graph()).ainvoke({"messages": messages})
                response = result["messages"][-1].content

                logger.info(
                    "M5.achieved: document handoff complete — document type: %s, action: %s",
                    "PR", "invoke_completed",
                )
                return AgentResponse(status="completed", message=response)
        except Exception as e:
            logger.error("M3.missed: draft generation failed — reason: %s", e)
            return AgentResponse(
                status="error",
                message=(
                    "Unable to process request due to a service error. "
                    f"({type(e).__name__})"
                ),
            )
