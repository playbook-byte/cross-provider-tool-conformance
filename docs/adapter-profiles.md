# Recorded provider conformance, Day 3

Nine original synthetic fixtures cover success, error and parsed stream for each provider. These are offline parser tests, not captured production responses or live provider acceptance. `schema_version: 2` plus an exact `adapter_profile` selects this mode. Existing v1/v2 remain unchanged. No tools execute.

| Selector | Supported subset | Pin/reference |
| --- | --- | --- |
| openai-responses-2026-11-30-v1 | Completed function_call output; argument delta/done and completion events; error code/message | Local profile dated 2026-11-30; [Responses streaming](https://developers.openai.com/api/docs/guides/streaming-responses) |
| anthropic-messages-2023-06-01-v1 | Tool_use content; one index-zero tool block, JSON deltas, block/message closure; typed error | Messages API header 2023-06-01 plus local subset v1; [stream event reference](https://platform.claude.com/docs/en/build-with-claude/streaming) |
| gemini-v1beta-2026-11-30-v1 | One model candidate, complete functionCall args per chunk, final STOP; numeric error code | generateContent v1beta local subset dated 2026-11-30; [function calling](https://ai.google.dev/gemini-api/docs/function-calling) |

A valid recorded error has `passed: true`, `outcome: provider_error` and no calls. This means the error envelope parsed, not that the provider operation succeeded. Unknown fields are emitted as JSON-pointer `unsupported_fields` and produce `passed: false`/exit 1; their values are not copied. Malformed, truncated, reordered, identity-mismatched or nonfinite inputs produce exit 2. All emitted calls satisfy the strict neutral schema. Duplicate identities are rejected.

## Deliberate divergences

OpenAI call_id is distinct from stream item_id. Delta text must exactly equal the done arguments. The output_item.done snapshot and completed response must agree with the call, output index must be integer zero, and sequence numbers must strictly increase. The recording is the selected call-event subsequence; response.created/in_progress lifecycle events are not supported. Anthropic input is a JSON object after concatenating input_json_delta fragments; message/block closure and tool_use stop reason are mandatory. Gemini missing call IDs receive deterministic positional local IDs, which are not provider identities or safe idempotency keys. Gemini parallel complete parts are supported; partialArgs are not. Single-call OpenAI/Anthropic streams are the only stream assembly profiles here. Full SSE transport, interleaved parallel streams, text/image/thinking blocks, signatures, refusals, cancellations, model-specific rules, retries and live requests are unsupported. References evolve; this local subset is frozen by its selector and authored fixtures.

Arguments preserve finite typed JSON. Nested strings reject duplicate keys and nonfinite literals. Parsed events are bounded to 512 (Gemini chunks 256), arguments to 262,144 characters and neutral trees to depth 16/10,000 nodes. Envelope input remains limited to 2 MiB. Accepted ancillary metadata such as usage is retained only in the source fixture, not represented as portable calls. This is explicitly a call conformance view, not a lossless response archive. Never discard the original recording.

Run `PYTHONPATH=src python -m unittest discover -s tests -v` and any `examples/day3-*.json` through the CLI. Expected report siblings are observed outputs checked in for reproduction.
