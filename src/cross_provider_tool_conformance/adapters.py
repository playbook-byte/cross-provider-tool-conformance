"""Pinned, offline provider-recording subsets with explicit non-portable evidence."""

import json

from .schema import parse_calls, validate_json

PROFILES = {
    "openai-responses-2026-11-30-v1",
    "anthropic-messages-2023-06-01-v1",
    "gemini-v1beta-2026-11-30-v1",
}


def object_json(text):
    """Decode argument fragments without allowing duplicate keys or nonfinite JSON."""

    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError("duplicate argument key")
            result[key] = value
        return result

    def constant(_):
        raise ValueError("nonfinite argument")

    if not isinstance(text, str) or len(text) > 262144:
        raise ValueError("argument text must be bounded")
    value = json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
    validate_json(value)
    if not isinstance(value, dict):
        raise ValueError("tool arguments must decode to an object")
    return value


def fields(row, allowed, path, unsupported):
    """Record unknown fields rather than silently treating them as portable."""
    if not isinstance(row, dict):
        raise ValueError("recorded object required")
    unsupported.extend(
        path + "/" + key.replace("~", "~0").replace("/", "~1")
        for key in sorted(set(row) - set(allowed))
    )


def decode(profile, mode, recording):
    """Return neutral calls, outcome and unsupported paths for a pinned subset."""
    unsupported = []
    calls = []
    if mode == "error":
        fields(recording, {"type", "error"}, "", unsupported)
        error = recording.get("error")
        fields(error, {"type", "code", "message", "status"}, "/error", unsupported)
        if not isinstance(error.get("message"), str) or not error["message"]:
            raise ValueError("recorded error message required")
        marker = error.get("type") if profile.startswith("anthropic") else error.get("code")
        if type(marker) not in (str, int) or marker == "":
            raise ValueError("provider error identity required")
        if profile.startswith("anthropic") and recording.get("type") != "error":
            raise ValueError("Anthropic error envelope required")
        return [], "provider_error", unsupported
    if profile.startswith("openai"):
        if mode == "success":
            fields(recording, {"output", "status", "id", "object"}, "", unsupported)
            if recording.get("status") != "completed":
                raise ValueError("completed response required")
            items = recording.get("output")
        else:
            items = openai_stream(recording, unsupported)
        if not isinstance(items, list):
            raise ValueError("output must be an array")
        seen_items = set()
        for i, row in enumerate(items):
            if isinstance(row, dict):
                if "status" in row and row["status"] != "completed":
                    raise ValueError("completed function call status required")
                if "id" in row:
                    if not isinstance(row["id"], str) or not row["id"] or row["id"] in seen_items:
                        raise ValueError("invalid or duplicate output item identity")
                    seen_items.add(row["id"])
            fields(
                row,
                {"type", "id", "call_id", "name", "arguments", "status"},
                f"/output/{i}",
                unsupported,
            )
            if row.get("type") != "function_call":
                raise ValueError("only function call output is supported")
            calls.append(
                {
                    "id": row.get("call_id"),
                    "name": row.get("name"),
                    "arguments": object_json(row.get("arguments")),
                }
            )
    elif profile.startswith("anthropic"):
        if mode == "success":
            fields(
                recording,
                {"id", "type", "role", "content", "stop_reason", "stop_sequence", "model", "usage"},
                "",
                unsupported,
            )
            if recording.get("stop_reason") != "tool_use":
                raise ValueError("tool_use stop reason required")
            items = recording.get("content")
        else:
            items = anthropic_stream(recording, unsupported)
        if not isinstance(items, list):
            raise ValueError("content must be an array")
        for i, row in enumerate(items):
            fields(row, {"type", "id", "name", "input"}, f"/content/{i}", unsupported)
            if row.get("type") != "tool_use":
                raise ValueError("only tool_use blocks supported")
            calls.append(
                {"id": row.get("id"), "name": row.get("name"), "arguments": row.get("input")}
            )
    else:
        # Gemini functionCall arguments are complete objects in this subset;
        # partialArgs and text/thought/signature parts are explicitly unsupported.
        chunks = [recording] if mode == "success" else recording
        if not isinstance(chunks, list) or not 1 <= len(chunks) <= 256:
            raise ValueError("bounded Gemini chunks required")
        terminal = False
        for ci, chunk in enumerate(chunks):
            if terminal:
                raise ValueError("data after terminal chunk")
            fields(chunk, {"candidates"}, f"/chunks/{ci}", unsupported)
            candidates = chunk.get("candidates")
            if not isinstance(candidates, list) or len(candidates) != 1:
                raise ValueError("one candidate required")
            candidate = candidates[0]
            fields(
                candidate,
                {"index", "content", "finishReason"},
                f"/chunks/{ci}/candidate",
                unsupported,
            )
            if type(candidate.get("index", 0)) is not int or candidate.get("index", 0) != 0:
                raise ValueError("only candidate zero supported")
            content = candidate.get("content")
            fields(content, {"role", "parts"}, f"/chunks/{ci}/content", unsupported)
            if content.get("role") != "model" or not isinstance(content.get("parts"), list):
                raise ValueError("model parts required")
            for pi, part in enumerate(content["parts"]):
                fields(part, {"functionCall"}, f"/chunks/{ci}/parts/{pi}", unsupported)
                call = part.get("functionCall")
                fields(
                    call,
                    {"name", "args", "id"},
                    f"/chunks/{ci}/parts/{pi}/functionCall",
                    unsupported,
                )
                calls.append(
                    {
                        "id": call.get("id", f"gemini_{len(calls)}"),
                        "name": call.get("name"),
                        "arguments": call.get("args"),
                    }
                )
            if "finishReason" in candidate:
                if candidate["finishReason"] != "STOP":
                    raise ValueError("only STOP terminal supported")
                terminal = True
        if not terminal:
            raise ValueError("incomplete Gemini recording")
    normalized = parse_calls({"schema_version": 2, "calls": calls})
    return (
        [dict(id=c.id, name=c.name, arguments=c.arguments) for c in normalized],
        "tool_calls",
        unsupported,
    )


def bounded_events(recording):
    """Bound parsed events; transport-level SSE framing is outside this profile."""
    if not isinstance(recording, list) or not 1 <= len(recording) <= 512:
        raise ValueError("bounded parsed stream required")
    return recording


OPENAI_EVENT_FIELDS = {
    "response.output_item.added": {"type", "item", "output_index", "sequence_number"},
    "response.function_call_arguments.delta": {
        "type",
        "item_id",
        "delta",
        "output_index",
        "sequence_number",
    },
    "response.function_call_arguments.done": {
        "type",
        "item_id",
        "arguments",
        "output_index",
        "sequence_number",
    },
    "response.output_item.done": {"type", "item", "output_index", "sequence_number"},
    "response.completed": {"type", "response", "sequence_number"},
}
ANTHROPIC_EVENT_FIELDS = {
    "message_start": {"type", "message"},
    "content_block_start": {"type", "index", "content_block"},
    "content_block_delta": {"type", "index", "delta"},
    "content_block_stop": {"type", "index"},
    "message_delta": {"type", "delta", "usage"},
    "message_stop": {"type"},
}


def event_fields(event, profiles, path, unsupported):
    """Reject misplaced known fields; retain unknown extensions as non-portable.

    This validates our pinned single-call recording subset, not every event
    accepted by the provider. Message-delta usage is optional in that subset.
    """
    if not isinstance(event, dict) or not isinstance(event.get("type"), str):
        raise ValueError("stream event object and type required")
    allowed = profiles.get(event["type"])
    if allowed is None:
        raise ValueError("unsupported stream event type")
    known = set().union(*profiles.values())
    if (set(event) & known) - allowed:
        raise ValueError("known field belongs to a different stream event")
    required = allowed - ({"usage"} if event["type"] == "message_delta" else set())
    if not required <= set(event):
        raise ValueError("missing event-specific field")
    fields(event, allowed, path, unsupported)


def openai_stream(recording, unsupported):
    """Assemble one call and verify item/response snapshots against all deltas."""
    item = completed = None
    text = ""
    done = terminal = False
    previous = -1
    for i, event in enumerate(bounded_events(recording)):
        if terminal:
            raise ValueError("data after terminal event")
        kind = event.get("type") if isinstance(event, dict) else None
        event_fields(event, OPENAI_EVENT_FIELDS, f"/events/{i}", unsupported)
        sequence = event.get("sequence_number")
        if type(sequence) is not int or sequence <= previous:
            raise ValueError("strictly increasing stream sequence required")
        previous = sequence
        if kind != "response.completed" and (
            type(event.get("output_index")) is not int or event["output_index"] != 0
        ):
            raise ValueError("only output index zero supported")
        if kind == "response.output_item.added" and item is None:
            item = event.get("item")
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("id"), str)
                or not item["id"]
                or item.get("arguments") != ""
                or item.get("type") != "function_call"
                or item.get("status") != "in_progress"
            ):
                raise ValueError("empty initial function call required")
            fields(
                item,
                {"type", "id", "call_id", "name", "arguments", "status"},
                f"/events/{i}/item",
                unsupported,
            )
        elif kind in {
            "response.function_call_arguments.delta",
            "response.function_call_arguments.done",
        }:
            if item is None or done or event.get("item_id") != item["id"]:
                raise ValueError("orphan, duplicate or misidentified fragment")
            if kind.endswith(".delta"):
                if not isinstance(event.get("delta"), str):
                    raise ValueError("string fragment required")
                text += event["delta"]
                if len(text) > 262144:
                    raise ValueError("argument stream bound exceeded")
            else:
                if event.get("arguments") != text:
                    raise ValueError("completed arguments disagree with deltas")
                done = True
        elif kind == "response.output_item.done" and done and completed is None:
            completed = event.get("item")
            if completed != {**item, "arguments": text, "status": "completed"}:
                raise ValueError("completed item disagrees with streamed call")
        elif kind == "response.completed" and completed is not None:
            response = event.get("response")
            fields(
                response, {"status", "output", "id", "object"}, f"/events/{i}/response", unsupported
            )
            if response.get("status") != "completed" or response.get("output") != [completed]:
                raise ValueError("completed response disagrees with streamed item")
            terminal = True
        else:
            raise ValueError("unsupported or unordered OpenAI stream event")
    if not terminal:
        raise ValueError("incomplete OpenAI stream")
    return [completed]


def anthropic_stream(recording, unsupported):
    """Assemble one index-zero tool block through its mandatory close events."""
    phase = "start"
    item = None
    text = ""
    for i, event in enumerate(bounded_events(recording)):
        event_fields(event, ANTHROPIC_EVENT_FIELDS, f"/events/{i}", unsupported)
        kind = event.get("type")
        if not isinstance(kind, str):
            raise ValueError("stream event type required")
        if kind.startswith("content_block_") and type(event.get("index")) is not int:
            raise ValueError("integer block index required")
        if phase == "start" and kind == "message_start":
            message = event.get("message")
            fields(
                message,
                {"id", "type", "role", "model", "content", "stop_reason", "stop_sequence", "usage"},
                f"/events/{i}/message",
                unsupported,
            )
            if not isinstance(message.get("id"), str) or not message["id"]:
                raise ValueError("message identity required")
            phase = "block"
        elif phase == "block" and kind == "content_block_start" and event.get("index") == 0:
            item = event.get("content_block")
            if not isinstance(item, dict) or item.get("input") != {}:
                raise ValueError("empty initial tool input required")
            phase = "delta"
        elif phase == "delta" and kind == "content_block_delta" and event.get("index") == 0:
            delta = event.get("delta")
            fields(delta, {"type", "partial_json"}, f"/events/{i}/delta", unsupported)
            if delta.get("type") != "input_json_delta" or not isinstance(
                delta.get("partial_json"), str
            ):
                raise ValueError("tool JSON fragment required")
            text += delta["partial_json"]
            if len(text) > 262144:
                raise ValueError("argument stream bound exceeded")
        elif phase == "delta" and kind == "content_block_stop" and event.get("index") == 0:
            phase = "message_delta"
        elif phase == "message_delta" and kind == "message_delta":
            delta = event.get("delta")
            fields(delta, {"stop_reason", "stop_sequence"}, f"/events/{i}/delta", unsupported)
            if delta.get("stop_reason") != "tool_use":
                raise ValueError("tool_use completion required")
            phase = "stop"
        elif phase == "stop" and kind == "message_stop":
            phase = "complete"
        else:
            raise ValueError("unsupported or unordered Anthropic stream event")
    if phase != "complete" or item is None:
        raise ValueError("incomplete Anthropic stream")
    return [{**item, "input": object_json(text)}]


def evaluate_recording(payload):
    """Validate a synthetic recorded response without executing tools or providers."""
    if (
        set(payload) != {"schema_version", "adapter_profile", "mode", "recording"}
        or type(payload["schema_version"]) is not int
        or payload["schema_version"] != 2
        or payload["adapter_profile"] not in PROFILES
        or payload["mode"] not in {"success", "error", "stream"}
    ):
        raise ValueError("unsupported recording envelope")
    validate_json(payload["recording"])
    calls, outcome, unsupported = decode(
        payload["adapter_profile"], payload["mode"], payload["recording"]
    )
    return {
        "profile": "recorded-provider-conformance-v1",
        "adapter_profile": payload["adapter_profile"],
        "mode": payload["mode"],
        "passed": not unsupported,
        "outcome": outcome,
        "calls": calls,
        "unsupported_fields": sorted(unsupported),
        "live_provider_calls": 0,
        "source_provenance": "caller-supplied-recording",
        "divergences": ["missing Gemini call IDs are positional local IDs"]
        if payload["adapter_profile"].startswith("gemini")
        else [],
    }
