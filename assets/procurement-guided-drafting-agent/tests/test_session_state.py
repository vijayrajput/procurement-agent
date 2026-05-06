"""Unit tests for session_state module."""

import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


def test_session_state_defaults():
    from session_state import SessionState

    state = SessionState()
    assert state.phase == "intake"
    assert state.document_type is None
    assert state.collected_fields == {}
    assert state.missing_fields == []
    assert state.draft_object is None
    assert state.clarification_attempts == {}
    assert state.revision_count == 0


def test_get_mandatory_fields_pr():
    from session_state import PR_MANDATORY_FIELDS, SessionState

    state = SessionState(document_type="PR")
    fields = state.get_mandatory_fields()
    assert fields == PR_MANDATORY_FIELDS
    assert "PurchaseRequisitionItemText" in fields
    assert "Plant" in fields


def test_get_mandatory_fields_po():
    from session_state import PO_MANDATORY_FIELDS, SessionState

    state = SessionState(document_type="PO")
    fields = state.get_mandatory_fields()
    assert fields == PO_MANDATORY_FIELDS
    assert "Supplier" in fields
    assert "DocumentCurrency" in fields


def test_get_mandatory_fields_none():
    from session_state import SessionState

    state = SessionState(document_type=None)
    assert state.get_mandatory_fields() == []


def test_increment_clarification_attempt():
    from session_state import SessionState

    state = SessionState()
    count1 = state.increment_clarification_attempt("Plant")
    assert count1 == 1
    count2 = state.increment_clarification_attempt("Plant")
    assert count2 == 2
    # Different field
    count_other = state.increment_clarification_attempt("CompanyCode")
    assert count_other == 1


def test_is_max_attempts_reached():
    from session_state import SessionState

    state = SessionState()
    state.clarification_attempts["Plant"] = 3
    assert state.is_max_attempts_reached("Plant") is True
    state.clarification_attempts["CompanyCode"] = 2
    assert state.is_max_attempts_reached("CompanyCode") is False
    # Unknown field - 0 attempts
    assert state.is_max_attempts_reached("Unknown") is False


def test_mandatory_fields_constants():
    from session_state import PO_ITEM_MANDATORY_FIELDS, PO_MANDATORY_FIELDS, PR_MANDATORY_FIELDS

    assert len(PR_MANDATORY_FIELDS) > 0
    assert len(PO_MANDATORY_FIELDS) > 0
    assert len(PO_ITEM_MANDATORY_FIELDS) > 0
    assert "DeliveryDate" in PO_ITEM_MANDATORY_FIELDS
