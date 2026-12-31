"""Shared validation helpers for organisation identifiers."""
import re

ROLE_ID_PATTERN = re.compile(r"^RC\d{2}$")


def validate_role_id(role_id: str) -> str:
    """Validate and return an organisation-wide Role/Task Agent ID.

    IDs are strictly ``RC`` followed by two digits (RC01, RC02, ... RC99),
    regardless of business function or department.
    """
    if not isinstance(role_id, str) or not ROLE_ID_PATTERN.fullmatch(role_id):
        raise ValueError(
            "Role IDs must use the organisation-wide RCnn format (for example RC01)."
        )
    return role_id


def role_number(role_id: str) -> int:
    """Return the numeric part of a validated role ID (RC01 -> 1)."""
    return int(validate_role_id(role_id)[2:])
