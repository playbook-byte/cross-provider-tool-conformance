"""Round-trip a tiny tool-call fixture through three recorded dialects."""

import json
import re


def evaluate_legacy(payload):
    """Preserve the three tiny recorded Day 1 dialect codecs."""
    calls = payload.get("calls")
    if not isinstance(calls, list) or not calls:
        raise ValueError("nonempty calls are required")
    results = []
    for call in calls:
        if not isinstance(call, dict):
            raise ValueError("each call must be an object")
        name = call.get("name")
        arguments = call.get("arguments")
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError("name must match the local neutral-name profile")
        if not isinstance(arguments, dict):
            raise ValueError("arguments must be an object")
        neutral = {"name": name, "arguments": arguments}
        encoded = {
            "openai_responses_fixture": {
                "type": "function_call",
                "name": name,
                "arguments": json.dumps(arguments),
            },
            "anthropic_messages_fixture": {"type": "tool_use", "name": name, "input": arguments},
            "gemini_function_call_fixture": {"functionCall": {"name": name, "args": arguments}},
        }
        normalized = {
            "openai_responses_fixture": {
                "name": encoded["openai_responses_fixture"]["name"],
                "arguments": json.loads(encoded["openai_responses_fixture"]["arguments"]),
            },
            "anthropic_messages_fixture": {
                "name": encoded["anthropic_messages_fixture"]["name"],
                "arguments": encoded["anthropic_messages_fixture"]["input"],
            },
            "gemini_function_call_fixture": {
                "name": encoded["gemini_function_call_fixture"]["functionCall"]["name"],
                "arguments": encoded["gemini_function_call_fixture"]["functionCall"]["args"],
            },
        }
        results.append(
            {
                "name": name,
                "dialects": {dialect: value == neutral for dialect, value in normalized.items()},
            }
        )
    return {
        "profile": "recorded-tool-call-v1",
        "passed": all(all(result["dialects"].values()) for result in results),
        "results": results,
        "live_provider_calls": 0,
    }


def evaluate(payload: dict) -> dict:
    """Explicitly dispatch versioned local calls/corpora without provider requests."""
    if "corpus_profile" in payload:
        from .benchmark import evaluate_corpus

        return evaluate_corpus(payload, lambda value: evaluate(value))
    if "adapter_profile" in payload:
        from .adapters import evaluate_recording

        return evaluate_recording(payload)
    if "schema_version" in payload:
        from .runner import evaluate_calls, evaluate_corpus

        return evaluate_corpus(payload) if "corpus" in payload else evaluate_calls(payload)
    return evaluate_legacy(payload)
