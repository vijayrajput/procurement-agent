"""Guardrail checker for the Procurement Guided Drafting Agent.

Enforces:
  - No autonomous write operations without explicit user instruction.
  - Field confidence thresholds before accepting inferred values.
  - Clarification attempt limits before escalating to the buyer.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# Write action keywords for autonomous write detection
_WRITE_ACTIONS = frozenset({
    "create", "post", "update", "patch", "delete", "discard", "remove",
    "submit", "write", "insert",
})


class GuardrailViolation(Exception):
    """Raised when a guardrail rule is violated."""


class GuardrailChecker:
    """Stateless collection of guardrail checks for the agent."""

    @staticmethod
    def check_autonomous_write_blocked(action: str, user_confirmed: bool = False) -> bool:
        """Check that write operations are only performed with explicit user instruction.

        Returns True if the action is safe to proceed.
        Raises GuardrailViolation if the action is a write and not user-confirmed.

        Args:
            action: The action string (e.g. 'create', 'delete', 'list').
            user_confirmed: Whether the user has explicitly instructed this action.
        """
        action_lower = action.lower().strip()
        is_write = any(kw in action_lower for kw in _WRITE_ACTIONS)

        if is_write and not user_confirmed:
            msg = (
                f"Guardrail violation: autonomous write operation '{action}' blocked. "
                "Explicit user instruction required before performing write operations."
            )
            logger.warning("GUARDRAIL.write_blocked: %s", msg)
            raise GuardrailViolation(msg)

        return True

    @staticmethod
    def check_field_confidence(
        field_name: str,
        value: str,
        confidence: float,
        threshold: float = 0.7,
    ) -> bool:
        """Validate that the confidence for an inferred field value meets the threshold.

        Returns True if confidence >= threshold.
        Returns False (and logs a warning) if confidence is below threshold — the field
        should be flagged as unresolved rather than used with the inferred value.

        Args:
            field_name: The S/4HANA field name being evaluated.
            value: The inferred value.
            confidence: Confidence score in [0.0, 1.0].
            threshold: Minimum acceptable confidence (default 0.7).
        """
        if confidence < threshold:
            logger.warning(
                "GUARDRAIL.low_confidence: field '%s' value '%s' confidence %.2f < threshold %.2f — "
                "flagging as unresolved",
                field_name,
                value,
                confidence,
                threshold,
            )
            return False
        return True

    @staticmethod
    def check_clarification_limit(attempts: int, max_attempts: int = 3) -> bool:
        """Check if the clarification attempt limit has been reached.

        Returns True if the limit is reached (caller should escalate to buyer).
        Returns False if more attempts are allowed.

        Args:
            attempts: Number of clarification attempts so far.
            max_attempts: Maximum allowed attempts (default 3).
        """
        if attempts >= max_attempts:
            logger.warning(
                "GUARDRAIL.clarification_limit: %d/%d attempts reached — "
                "triggering escalation to buyer",
                attempts,
                max_attempts,
            )
            return True
        return False
