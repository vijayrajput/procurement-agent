"""Unit tests for guardrails module."""

import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _add_app_path():
    app_path = str(Path(__file__).parent.parent / "app")
    if app_path not in sys.path:
        sys.path.insert(0, app_path)
    yield


def test_read_action_not_blocked():
    from guardrails import GuardrailChecker

    checker = GuardrailChecker()
    # Read action should pass without raising
    result = checker.check_autonomous_write_blocked("list", user_confirmed=False)
    assert result is True


def test_write_action_blocked_without_confirmation():
    from guardrails import GuardrailChecker, GuardrailViolation

    checker = GuardrailChecker()
    with pytest.raises(GuardrailViolation):
        checker.check_autonomous_write_blocked("create", user_confirmed=False)


def test_write_action_allowed_with_confirmation():
    from guardrails import GuardrailChecker

    checker = GuardrailChecker()
    result = checker.check_autonomous_write_blocked("create", user_confirmed=True)
    assert result is True


def test_delete_action_blocked_without_confirmation():
    from guardrails import GuardrailChecker, GuardrailViolation

    checker = GuardrailChecker()
    with pytest.raises(GuardrailViolation):
        checker.check_autonomous_write_blocked("delete purchase order", user_confirmed=False)


def test_update_action_blocked_without_confirmation():
    from guardrails import GuardrailChecker, GuardrailViolation

    checker = GuardrailChecker()
    with pytest.raises(GuardrailViolation):
        checker.check_autonomous_write_blocked("update item", user_confirmed=False)


def test_high_confidence_field_passes():
    from guardrails import GuardrailChecker

    checker = GuardrailChecker()
    result = checker.check_field_confidence("Plant", "1010", confidence=0.9)
    assert result is True


def test_low_confidence_field_fails():
    from guardrails import GuardrailChecker

    checker = GuardrailChecker()
    result = checker.check_field_confidence("Plant", "1010", confidence=0.5, threshold=0.7)
    assert result is False


def test_exactly_at_threshold_passes():
    from guardrails import GuardrailChecker

    checker = GuardrailChecker()
    result = checker.check_field_confidence("CostCenter", "CC-1000", confidence=0.7)
    assert result is True


def test_clarification_limit_not_reached():
    from guardrails import GuardrailChecker

    checker = GuardrailChecker()
    result = checker.check_clarification_limit(attempts=2, max_attempts=3)
    assert result is False


def test_clarification_limit_reached():
    from guardrails import GuardrailChecker

    checker = GuardrailChecker()
    result = checker.check_clarification_limit(attempts=3, max_attempts=3)
    assert result is True


def test_clarification_limit_exceeded():
    from guardrails import GuardrailChecker

    checker = GuardrailChecker()
    result = checker.check_clarification_limit(attempts=5, max_attempts=3)
    assert result is True
