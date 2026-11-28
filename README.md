# Cross-Provider Tool-Call Conformance Corpus

A local fixture entry point for separate provider API schema/streaming transport differences from model tool-choice quality.

## Current scope

One neutral call fixture, three recorded dialect codecs, deterministic parity checks and JSON CLI.

Day 1 round-trips local provider-shaped records. Live provider acceptance, stream handling, full request/response schemas and provider compatibility are pending. No model calls occur.

## Run from source

Python 3.10 or later is required. The fixture command uses the standard library.

```bash
PYTHONPATH=src python3 -m cross_provider_tool_conformance --input examples/sample.json
PYTHONPATH=src python3 -m cross_provider_tool_conformance --input examples/sample.json --output reports/sample.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

An installed package also exposes `cross-provider-tool-conformance --input examples/sample.json`. Package installation uses the declared setuptools build backend.

The CLI returns 0 for a passed supported evaluation, 1 for a completed evaluation with a failed check, and 2 for invalid input or output failure. JSON reports are deterministic for the same input. An output file is replaced atomically after evaluation. Existing output is retained on input-validation failure. Input and output paths must differ.

## Input and interpretation

A neutral list of call name/arguments objects. Recorded fixture codecs cover one OpenAI Responses, Anthropic Messages and Gemini function-call shape.

The included fixture is original synthetic data. Keep real credentials, private traces and employer source outside public examples. The current local profile and supported behavior are defined by the source and regression tests. The version is a development checkpoint.

## Provenance and related work

Source and examples in this entry point were newly authored for this project. Existing projects inform the comparison and proposed integration scope. Their license obligations apply to any later reused source or fixtures.

- [Gorilla / BFCL](https://github.com/ShishirPatil/gorilla)
- [MCP Inspector](https://github.com/modelcontextprotocol/inspector)
- [Google ADK](https://github.com/google/adk-python)

## License

Apache-2.0. See LICENSE.
