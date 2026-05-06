"""Tool: extract_fields_from_request

Parses natural-language buying requests and extracts recognisable PR/PO field values.
"""

from __future__ import annotations

import re
from calendar import monthrange
from datetime import date, datetime
from typing import Any

from langchain_core.tools import tool


# ---------------------------------------------------------------------------
# Natural-language extraction helpers
# ---------------------------------------------------------------------------


def _resolve_end_of_month(reference: date | None = None) -> str:
    """Return the last day of the current (or reference) month in YYYY-MM-DD."""
    ref = reference or date.today()
    last_day = monthrange(ref.year, ref.month)[1]
    return date(ref.year, ref.month, last_day).isoformat()


def _resolve_end_of_year(reference: date | None = None) -> str:
    """Return the last day of the current (or reference) year in YYYY-MM-DD."""
    ref = reference or date.today()
    return date(ref.year, 12, 31).isoformat()


def _parse_date_expression(text: str) -> str | None:
    """Attempt to parse a date expression from free text. Returns ISO string or None."""
    text_lower = text.lower()

    # End-of-month variants
    if re.search(r"\bend of (the )?month\b", text_lower):
        return _resolve_end_of_month()

    # End-of-year variants
    if re.search(r"\bend of (the )?year\b", text_lower):
        return _resolve_end_of_year()

    # Explicit date patterns: DD/MM/YYYY, MM/DD/YYYY, YYYY-MM-DD, "30 June", "June 30"
    iso_match = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", text)
    if iso_match:
        return iso_match.group(0)

    # "30 June YYYY" or "30 June"
    month_names = {
        "january": 1, "february": 2, "march": 3, "april": 4,
        "may": 5, "june": 6, "july": 7, "august": 8,
        "september": 9, "october": 10, "november": 11, "december": 12,
    }
    month_abbr = {k[:3]: v for k, v in month_names.items()}

    for month_str, month_num in {**month_names, **month_abbr}.items():
        pattern = rf"\b(\d{{1,2}})\s+{month_str}(?:\s+(\d{{4}}))?\b"
        m = re.search(pattern, text_lower)
        if m:
            day = int(m.group(1))
            year = int(m.group(2)) if m.group(2) else date.today().year
            try:
                return date(year, month_num, day).isoformat()
            except ValueError:
                pass

    return None


def _parse_quantity_and_unit(text: str) -> dict[str, str]:
    """Extract quantity and unit of measure from text."""
    result: dict[str, str] = {}

    # Patterns: "10 units", "5 pieces", "10 pcs", "3 boxes", "10 EA", "100 KG"
    qty_pattern = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(units?|pcs?|pieces?|boxes?|kg|liters?|lt?|ea|each|sets?|pairs?|rolls?|sheets?|cartons?|pallets?|meters?|mt?)\b",
        text,
        re.IGNORECASE,
    )
    if qty_pattern:
        qty = qty_pattern.group(1)
        raw_unit = qty_pattern.group(2).upper()
        # Normalise to SAP units
        unit_map = {
            "UNIT": "EA", "UNITS": "EA", "PC": "EA", "PCS": "EA",
            "PIECE": "EA", "PIECES": "EA", "EACH": "EA", "EA": "EA",
            "SET": "SET", "SETS": "SET",
            "BOX": "BX", "BOXES": "BX",
            "KG": "KG",
            "LITER": "LT", "LITERS": "LT", "LT": "LT", "L": "LT",
            "METER": "M", "METERS": "M", "M": "M", "MT": "M",
            "ROLL": "ROL", "ROLLS": "ROL",
            "SHEET": "SH", "SHEETS": "SH",
            "CARTON": "CTN", "CARTONS": "CTN",
            "PALLET": "PAL", "PALLETS": "PAL",
            "PAIR": "PAR", "PAIRS": "PAR",
        }
        result["RequestedQuantity"] = qty
        result["BaseUnit"] = unit_map.get(raw_unit, raw_unit)
        result["OrderQuantity"] = qty
    else:
        # Fallback: plain number followed by noun
        plain = re.search(r"\b(\d+(?:\.\d+)?)\b", text)
        if plain:
            result["RequestedQuantity"] = plain.group(1)
            result["BaseUnit"] = "EA"
            result["OrderQuantity"] = plain.group(1)

    return result


def _extract_item_text(text: str) -> str | None:
    """Derive a short item description from free text."""
    # Remove common filler phrases
    cleaned = re.sub(
        r"\b(I need to buy|I need|buy|purchase|order|procure|please|for the|for our|for|we need)\b",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    # Remove quantity expressions
    cleaned = re.sub(
        r"\b\d+\s*(units?|pcs?|pieces?|boxes?|kg|liters?|ea|each|sets?)\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Remove date expressions
    cleaned = re.sub(
        r"\b(by|delivery|deliver|until|on|before)\s+\S+\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Remove cost centre expressions
    cleaned = re.sub(r"\bcost\s+cent(?:re|er)\s+\S+\b", " ", cleaned, flags=re.IGNORECASE)
    # Collapse whitespace
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .,;:")
    if cleaned:
        # Capitalise and truncate to 40 chars (SAP short text limit)
        return cleaned[:40].strip()
    return None


@tool
def extract_fields_from_request(user_input: str, document_type: str) -> dict[str, Any]:
    """Parse a natural-language buying request and extract PR or PO field values.

    Returns a dict of {s4hana_field_name: extracted_value} for fields that
    could be identified.  Fields that cannot be identified are absent from the
    result — no values are assumed.

    Args:
        user_input: The free-text buying request from the user.
        document_type: Either "PR" (Purchase Requisition) or "PO" (Purchase Order).
    """
    result: dict[str, Any] = {}

    # --- Quantity & unit ---
    qty_fields = _parse_quantity_and_unit(user_input)
    if document_type == "PR":
        for f in ("RequestedQuantity", "BaseUnit"):
            if f in qty_fields:
                result[f] = qty_fields[f]
    else:
        for f in ("OrderQuantity",):
            if f in qty_fields:
                result[f] = qty_fields[f]

    # --- Delivery date ---
    delivery_date = _parse_date_expression(user_input)
    if delivery_date:
        result["DeliveryDate"] = delivery_date

    # --- Item text / material description ---
    item_text = _extract_item_text(user_input)
    if item_text:
        if document_type == "PR":
            result["PurchaseRequisitionItemText"] = item_text
        else:
            result["Material"] = item_text

    # --- Cost centre ---
    cc_match = re.search(
        r"\bcost\s+cent(?:re|er)\s+(\S+)\b", user_input, re.IGNORECASE
    )
    if cc_match:
        result["CostCenter"] = cc_match.group(1)
        if document_type == "PR":
            result["AccountAssignmentCategory"] = "K"

    # --- Plant hints from well-known city/location keywords ---
    location_plant_map = {
        "berlin": "1010",
        "munich": "1020",
        "münchen": "1020",
        "hamburg": "1030",
        "frankfurt": "1040",
        "cologne": "1050",
        "köln": "1050",
    }
    for location, plant in location_plant_map.items():
        if location in user_input.lower():
            result["_PlantHint"] = plant   # prefix underscore = candidate, needs confirmation
            break

    return result
