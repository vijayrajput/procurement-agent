"""Unit tests for mcp_tools module (mock path)."""

import json
import os
import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


def test_mock_tools_loaded_from_mcp_mock_json():
    """Test that mock tools are loaded from mcp-mock.json when IBD_TESTING=1."""
    import mcp_tools

    # IBD_TESTING is already set by conftest.py
    assert os.environ.get("IBD_TESTING") == "1"
    tools = mcp_tools._build_mock_tools()
    assert isinstance(tools, list)
    # We should have tools loaded from mcp-mock.json
    assert len(tools) > 0


def test_mock_tools_have_correct_names():
    """All tools should have names matching translation.json tool names."""
    import mcp_tools

    tools = mcp_tools._build_mock_tools()
    tool_names = [t.name for t in tools]
    # Key PR tools
    assert "GET_APurchaseRequisitionHeader" in tool_names
    assert "POST_APurchaseRequisitionHeader" in tool_names
    # Key PO tools
    assert "GET_APurchaseOrder" in tool_names
    assert "POST_APurchaseOrder" in tool_names


def test_mock_tools_are_langchain_structured_tools():
    """All tools should be LangChain StructuredTool instances."""
    from langchain_core.tools import StructuredTool

    import mcp_tools

    tools = mcp_tools._build_mock_tools()
    for tool in tools:
        assert isinstance(tool, StructuredTool), f"Tool {tool.name} is not a StructuredTool"


@pytest.mark.asyncio
async def test_get_mcp_tools_returns_tools_in_test_mode():
    """get_mcp_tools() should return mock tools in test mode."""
    import mcp_tools

    tools = await mcp_tools.get_mcp_tools()
    assert isinstance(tools, list)
    assert len(tools) > 0


@pytest.mark.asyncio
async def test_mock_tool_returns_mock_response():
    """Invoking a mock tool should return the mock_response from mcp-mock.json."""
    import mcp_tools

    tools = await mcp_tools.get_mcp_tools()
    tool_map = {t.name: t for t in tools}

    get_pr_tool = tool_map.get("GET_APurchaseRequisitionHeader")
    assert get_pr_tool is not None

    result = await get_pr_tool.ainvoke({})
    data = json.loads(result)
    assert "results" in data
    assert len(data["results"]) > 0


def test_missing_mock_file_returns_empty_list(tmp_path, monkeypatch):
    """When mcp-mock.json does not exist, _build_mock_tools returns []."""
    import mcp_tools

    monkeypatch.setattr(mcp_tools, "_MOCK_FILE", tmp_path / "nonexistent.json")
    tools = mcp_tools._build_mock_tools()
    assert tools == []


def test_invalid_mock_file_returns_empty_list(tmp_path, monkeypatch):
    """When mcp-mock.json is invalid JSON, _build_mock_tools returns []."""
    import mcp_tools

    bad_file = tmp_path / "mcp-mock.json"
    bad_file.write_text("not valid json")
    monkeypatch.setattr(mcp_tools, "_MOCK_FILE", bad_file)
    tools = mcp_tools._build_mock_tools()
    assert tools == []
