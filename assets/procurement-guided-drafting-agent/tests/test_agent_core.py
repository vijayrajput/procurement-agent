"""Unit tests for agent.py core functionality (decorators, system prompt, graph)."""

import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


def test_get_model_name_returns_string():
    from agent import get_model_name

    name = get_model_name()
    assert isinstance(name, str)
    assert len(name) > 0


def test_get_temperature_returns_float():
    from agent import get_temperature

    temp = get_temperature()
    assert isinstance(temp, float)
    assert 0.0 <= temp <= 1.0


def test_get_system_prompt_contains_key_phrases():
    from agent import get_system_prompt

    prompt = get_system_prompt()
    assert isinstance(prompt, str)
    assert len(prompt) > 100
    # Core role phrases
    assert "Procurement" in prompt
    assert "S/4HANA" in prompt
    assert "Requestor" in prompt or "requestor" in prompt
    assert "Buyer" in prompt or "buyer" in prompt


def test_get_system_prompt_contains_mandatory_fields():
    from agent import get_system_prompt

    prompt = get_system_prompt()
    assert "PurchaseRequisitionItemText" in prompt
    assert "PurchasingOrganization" in prompt


def test_get_system_prompt_contains_no_hallucination_instruction():
    from agent import get_system_prompt

    prompt = get_system_prompt()
    assert "hallucinate" in prompt.lower() or "invent" in prompt.lower() or "assume" in prompt.lower()


def test_get_system_prompt_contains_write_restriction():
    from agent import get_system_prompt

    prompt = get_system_prompt()
    assert "autonomous" in prompt.lower() or "explicitly" in prompt.lower() or "explicit" in prompt.lower()


def test_agent_response_dataclass():
    from agent import AgentResponse

    resp = AgentResponse(status="completed", message="Done")
    assert resp.status == "completed"
    assert resp.message == "Done"


def test_agent_response_statuses():
    from agent import AgentResponse

    for status in ["input_required", "completed", "error"]:
        resp = AgentResponse(status=status, message="test")
        assert resp.status == status


def test_local_tools_list():
    from agent import _LOCAL_TOOLS

    assert isinstance(_LOCAL_TOOLS, list)
    assert len(_LOCAL_TOOLS) >= 10

    tool_names = [t.name for t in _LOCAL_TOOLS]
    assert "extract_fields_from_request" in tool_names
    assert "identify_missing_fields" in tool_names
    assert "generate_draft" in tool_names
    assert "apply_field_revision" in tool_names
    assert "list_purchase_requisitions" in tool_names
    assert "create_purchase_requisition" in tool_names
    assert "list_purchase_orders" in tool_names
    assert "create_purchase_order" in tool_names


def test_sample_agent_init():
    from agent import SampleAgent

    agent = SampleAgent()
    assert agent._graph is None
    assert agent.llm is not None
    assert "text" in agent.SUPPORTED_CONTENT_TYPES


@pytest.mark.asyncio
async def test_sample_agent_intake():
    from agent import SampleAgent

    agent = SampleAgent()
    doc_type = await agent._intake("I need 5 laptops for the office")
    assert doc_type in ("PR", "PO")


@pytest.mark.asyncio
async def test_sample_agent_stream_produces_response():
    from agent import SampleAgent

    agent = SampleAgent()
    chunks = []
    async for chunk in agent.stream(
        query="What is a purchase requisition?",
        context_id="test-ctx",
    ):
        chunks.append(chunk)

    assert len(chunks) >= 2  # at least "Processing..." and the final response
    final = chunks[-1]
    assert final.get("is_task_complete") is True
    assert len(final.get("content", "")) > 0


@pytest.mark.asyncio
async def test_sample_agent_invoke_returns_response():
    from agent import AgentResponse, SampleAgent

    agent = SampleAgent()
    result = await agent.invoke(
        query="List purchase orders",
        context_id="test-ctx-2",
    )
    assert isinstance(result, AgentResponse)
    assert result.status in ("completed", "error")
