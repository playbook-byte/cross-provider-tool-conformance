# Event-specific stream envelopes

OpenAI and Anthropic parsed stream profiles now validate required fields per event type. Previously a union of every event's fields could silently discard a known field on the wrong event. A misplaced known field or missing required event field is now malformed input (exit 2). Unknown extension fields still produce an explicit unsupported-field report (exit 1); they are never silently accepted.

The single-call, ordered-stream and completion constraints are unchanged. Anthropic message-delta `usage` remains optional in this local subset. Gemini profiles and complete/error envelopes are unchanged. The dated profiles describe supported offline recording subsets, not universal provider conformance or live transport/SSE validation. Existing positive fixtures must retain byte-equivalent JSON results.
