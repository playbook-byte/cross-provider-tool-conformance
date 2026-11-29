"""Strict version 2 neutral calls; provider acceptance is a separate concern."""

import json
import math
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ToolCall:
    """A validated call ID, portable local name and JSON object arguments."""

    id: str
    name: str
    arguments: dict


def validate_json(value: object, depth: int = 0, budget: list[int] | None = None) -> None:
    """Reject non-JSON, nonfinite, over-deep or over-large argument trees."""
    if budget is None:
        budget = [0]
    budget[0] += 1
    if depth > 16 or budget[0] > 10000:
        raise ValueError("argument structural limit exceeded")
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("argument keys must be strings")
        for child in value.values():
            validate_json(child, depth + 1, budget)
    elif isinstance(value, list):
        for child in value:
            validate_json(child, depth + 1, budget)
    elif type(value) not in (str, int, float, bool, type(None)) or (
        type(value) is float and not math.isfinite(value)
    ):
        raise ValueError("arguments must contain finite JSON")


def parse_calls(payload: object) -> tuple[ToolCall, ...]:
    """Validate the exact local v2 contract, including unique concrete call IDs."""
    if (
        not isinstance(payload, dict)
        or set(payload) != {"schema_version", "calls"}
        or type(payload["schema_version"]) is not int
        or payload["schema_version"] != 2
    ):
        raise ValueError("unsupported neutral schema version")
    rows = payload["calls"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("nonempty bounded calls required")
    seen = set()
    calls = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "name", "arguments"}:
            raise ValueError("invalid neutral call fields")
        if (
            not isinstance(row["id"], str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", row["id"])
            or row["id"] in seen
        ):
            raise ValueError("invalid or duplicate call ID")
        if not isinstance(row["name"], str) or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]{0,63}", row["name"]
        ):
            raise ValueError("invalid neutral tool name")
        if not isinstance(row["arguments"], dict):
            raise ValueError("arguments must be an object")
        validate_json(row["arguments"])
        seen.add(row["id"])
        calls.append(ToolCall(**row))
    return tuple(calls)


def canonical(value: object) -> str:
    """Create stable finite JSON, preserving Boolean versus numeric JSON types."""
    # Callers validate the argument tree first; envelope nesting is not argument depth.
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
