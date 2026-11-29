"""Deterministic neutral validation and explicitly labelled fixture evaluation."""

import json
import re
from dataclasses import asdict

from .schema import canonical, parse_calls


def evaluate_calls(payload: dict) -> dict:
    """Validate calls and show a JSON round trip, without claiming provider I/O."""
    calls = parse_calls(payload)
    original = [asdict(call) for call in calls]
    restored = json.loads(canonical(original))
    equal = canonical(original) == canonical(restored)
    return {
        "profile": "neutral-tool-calls-v2",
        "passed": equal,
        "calls": len(calls),
        "call_ids": [call.id for call in calls],
        "round_trip_equal": equal,
        "live_provider_calls": 0,
    }


def evaluate_corpus(payload: dict) -> dict:
    """Compare annotations with validation results; report actual confusion counts."""
    if (
        set(payload) != {"schema_version", "corpus"}
        or type(payload["schema_version"]) is not int
        or payload["schema_version"] != 2
    ):
        raise ValueError("unsupported corpus version")
    corpus = payload["corpus"]
    if not isinstance(corpus, list) or not 1 <= len(corpus) <= 1000:
        raise ValueError("nonempty bounded corpus required")
    seen = set()
    results = []
    false_accepts = false_rejects = positives = negatives = 0
    for case in corpus:
        if not isinstance(case, dict) or set(case) != {
            "id",
            "expected_valid",
            "category",
            "payload",
        }:
            raise ValueError("invalid corpus record")
        for key in ("id", "category"):
            if not isinstance(case[key], str) or not re.fullmatch(
                r"[A-Za-z0-9_-]{1,64}", case[key]
            ):
                raise ValueError("invalid corpus metadata")
        if case["id"] in seen or type(case["expected_valid"]) is not bool:
            raise ValueError("duplicate corpus IDs or invalid annotations")
        seen.add(case["id"])
        expected = case["expected_valid"]
        positives += int(expected)
        negatives += int(not expected)
        try:
            parse_calls(case["payload"])
        except ValueError:
            actual = False
        else:
            actual = True
        false_accepts += int(actual and not expected)
        false_rejects += int(expected and not actual)
        results.append(
            {
                "id": case["id"],
                "category": case["category"],
                "expected_valid": expected,
                "observed_valid": actual,
                "matched": actual == expected,
            }
        )
    return {
        "profile": "neutral-tool-corpus-v2",
        "passed": not false_accepts and not false_rejects,
        "cases": len(results),
        "expected_valid": positives,
        "expected_invalid": negatives,
        "false_accepts": false_accepts,
        "false_rejects": false_rejects,
        "results": results,
        "live_provider_calls": 0,
    }
