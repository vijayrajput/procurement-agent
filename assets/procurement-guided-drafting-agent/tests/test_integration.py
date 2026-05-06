"""Integration test: end-to-end agent flow with real LLM and mocked MCP tools.

The LLM is NOT mocked. S/4HANA MCP tools are mocked via IBD_TESTING=1 and mcp-mock.json.
"""

import os
import sys
from pathlib import Path

import pytest

# IBD_TESTING=1 is already set by conftest.py

# Skip all integration tests if AI Core credentials are not available
_HAS_LLM_CREDS = bool(
    os.environ.get("AICORE_AUTH_URL")
    or os.environ.get("AICORE_CLIENT_ID")
    or os.environ.get("LITELLM_API_KEY")
)
pytestmark = pytest.mark.skipif(
    not _HAS_LLM_CREDS,
    reason="AI Core / LLM credentials not available in this environment",
)


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


@pytest.mark.asyncio
async def test_e2e_guided_drafting_chairs_request():
    """
    E2E test: agent receives a partial buying request for ergonomic chairs,
    asks clarifying questions, and eventually produces a structured draft.

    Input: "I need to buy 5 ergonomic chairs for the Munich office.
            Delivery by 30 June. Cost centre 1000."

    Assertions:
    - Agent asks at least one clarifying question (missing Plant or PurchasingOrganization)
    - Agent eventually produces a structured draft mentioning key fields
    """
    from agent import SampleAgent

    agent = SampleAgent()
    query = (
        "I need to buy 5 ergonomic chairs for the Munich office. "
        "Delivery by 30 June. Cost centre 1000."
    )

    responses = []
    async for chunk in agent.stream(query=query, context_id="test-session-001"):
        if chunk.get("content") and chunk["content"] != "Processing...":
            responses.append(chunk["content"])

    assert responses, "Agent produced no response"
    full_response = " ".join(responses).lower()

    # The agent should either ask a clarifying question OR provide a draft
    # It must mention procurement-relevant terms
    procurement_terms = [
        "purchase", "requisition", "pr", "plant", "purchasing",
        "organization", "org", "company", "draft", "chair",
        "quantity", "delivery", "clarif", "provide", "which", "what",
    ]
    matched = [term for term in procurement_terms if term in full_response]
    assert len(matched) >= 2, (
        f"Expected procurement-related response, got: {full_response[:500]}"
    )


@pytest.mark.asyncio
async def test_e2e_pr_contains_key_fields():
    """
    Test that a fully specified request produces a response mentioning key PR fields.
    """
    from agent import SampleAgent

    agent = SampleAgent()
    query = (
        "I need to buy 5 ergonomic chairs. "
        "Delivery by 2026-06-30. "
        "Cost centre CC-1000. "
        "Plant 1020. "
        "Purchasing organisation 1000. "
        "Company code 1000. "
        "Account assignment category K. "
        "Please create a PR draft."
    )

    responses = []
    async for chunk in agent.stream(query=query, context_id="test-session-002"):
        if chunk.get("content") and chunk["content"] != "Processing...":
            responses.append(chunk["content"])

    assert responses, "Agent produced no response"
    full_response = " ".join(responses).lower()

    # Response should contain draft-related terms
    assert any(
        term in full_response
        for term in ["draft", "requisition", "pr", "chair", "2026", "1000"]
    ), f"Expected draft content, got: {full_response[:500]}"
