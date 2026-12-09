# Cross-Provider Tool-Call Conformance Corpus

Compare three recorded tool-call dialects through a small neutral contract.

![Implemented Day 1 workflow and observed CLI result](docs/images/day1-workflow.png)

## What works today

Versioned neutral call validation and an original 100-case corpus with independently authored labels; the three tiny recorded Day 1 codecs remain available.

This development checkpoint provides a local input-to-report workflow, original fixtures, positive and negative regressions, package installation and CI. Python 3.10+ is required. The runtime uses the Python standard library.

## Quick start

```bash
git clone https://github.com/playbook-byte/cross-provider-tool-conformance.git
cd cross-provider-tool-conformance
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
cross-provider-tool-conformance --input examples/sample.json
```

Windows users can activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell. The installed CLI arguments are the same.

For source development, use the supported source entry point.

```bash
PYTHONPATH=src python3 -m cross_provider_tool_conformance --input examples/sample.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## End-to-end example

The original sample input is [examples/sample.json](examples/sample.json).

```json
{
  "calls": [
    {
      "name": "lookup_record",
      "arguments": {
        "record_id": 7
      }
    }
  ]
}
```

The observed result is also saved in [examples/expected.json](examples/expected.json).

```json
{
  "live_provider_calls": 0,
  "passed": true,
  "profile": "recorded-tool-call-v1",
  "results": [
    {
      "dialects": {
        "anthropic_messages_fixture": true,
        "gemini_function_call_fixture": true,
        "openai_responses_fixture": true
      },
      "name": "lookup_record"
    }
  ]
}
```

Write the same report to a local output file.

```bash
cross-provider-tool-conformance --input examples/sample.json --output reports/sample.json
```

Output replacement is atomic after successful evaluation and serialization. Invalid input preserves an existing report. Input and output paths must differ. The JSON reader rejects duplicate object keys and nonfinite numbers, including numeric exponent overflow.

## Failure example

[examples/negative.json](examples/negative.json) contains an original deliberate failure case. The neutral profile rejects string arguments before encoding. The expected process exit code is **2**.

```bash
cross-provider-tool-conformance --input examples/negative.json
```

| Exit code | Meaning |
| --- | --- |
| 0 | The supported evaluation completed and passed. |
| 1 | The evaluation completed with a failed check. |
| 2 | Input/profile validation or file output failed. |

## Architecture

```mermaid
flowchart LR
    A[Original JSON fixture] --> B[Strict profile validation]
    B --> C[Deterministic evaluator]
    C --> D[Expected outcome checks]
    D --> E[JSON report and exit code]
```

`core.py` implements the local evaluation, and `cli.py` handles decoding, files and process status. The tests exercise the normal CLI as well as domain-specific failures. The README image was rendered from the sample command output for this checkpoint.

## Verification

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
python -m pip wheel --no-deps --wheel-dir dist .
```

The CI matrix runs Python 3.10 and 3.12, the regression suite, source example and installed console command. Local verification records the actual interpreter used. Larger fixture corpora and compatibility results will be reported with their versions and denominators when implemented.

## Supported scope and next milestones

The codecs operate on local recorded provider-shaped objects. Day 3 adds pinned recorded success/error/stream subsets. Live API acceptance, complete provider schemas, transport-level streaming and model tool-selection quality require separate measurements.

| Milestone | Declared scope |
| --- | --- |
| Day 1 | One neutral call fixture, three recorded dialect codecs, deterministic parity checks and JSON CLI. |
| Day 2 | Versioned neutral schema and original valid/invalid corpus builder with a target of one hundred independently labeled cases. |
| Day 3 | Pinned OpenAI/Anthropic/Gemini adapter profiles for recorded success/error/stream sequences. Document unsupported fields and provider divergences. |
| Day 4 | Malformed arguments, partial streams, cancellation, duplicate call IDs and normalization-error regressions. Run live probes only with explicit existing access and budgets. |
| Day 5 | Publishable corpus manifest, reproducible mock report, provider/version matrix and optional authorized live-probe receipt with unknowns preserved. |

Days 1–5 are implemented within the pinned offline profiles documented below. Version 0.5.0rc2 is a release candidate; read the acceptance walkthrough and known limits. Keep measured compatibility, security and performance tied to the exact code and fixtures used.

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) and [SECURITY.md](SECURITY.md). A useful contribution includes a reproducible input, expected result and regression check. Use original synthetic data or record the source and license of any reused fixture.

## Related work and provenance

The entry source, examples and diagram were newly authored for this project. These projects inform the proposed integration and comparison scope.

- [Gorilla / BFCL](https://github.com/ShishirPatil/gorilla)
- [MCP Inspector](https://github.com/modelcontextprotocol/inspector)
- [Google ADK](https://github.com/google/adk-python)

## License

Apache-2.0. See [LICENSE](LICENSE).

## Day 2 neutral schema and original corpus

```bash
cross-provider-tool-conformance --input examples/day2.json
python -m pip install -r requirements-dev.txt
python -m ruff format --check .
python -m ruff check .
PYTHONPATH=src python -m unittest discover -s tests -v
```

The [neutral schema](schemas/neutral-call-v2.schema.json) documents the version 2
call envelope. Use `schema_version: 2` and nonempty `calls`; each call requires
a unique `id`, ASCII local-profile `name` and JSON-object `arguments`. Unknown
fields and unsupported versions fail validation. The Python validator additionally
enforces unique IDs, finite JSON, depth at most 16 and 10,000 argument nodes.
This is a bounded local contract, not a full JSON Schema implementation or
a statement that every provider accepts every represented argument shape.

`corpus.build_corpus()` authors fifty valid and fifty invalid fixtures. The ten
valid shapes cover empty objects, text, numbers, booleans, nulls, mixed arrays,
nesting, Unicode and empty containers. Invalid cases target versions, types,
names, duplicate IDs, unknown fields and missing fields. All one hundred payloads
and IDs are distinct. Labels are supplied by the corpus author, never inferred
from the validator under test.

A corpus envelope contains `schema_version: 2` and `corpus`. Each record has
`id`, `category`, Boolean `expected_valid` and `payload`. The runner reports
expected/observed validity per case, positive/negative denominators, false accepts
and false rejects. Deliberately changing one label makes the evaluation fail.
The observed fixture has **100 cases, 50 valid, 50 invalid, zero false accepts
and zero false rejects**; [expected output](examples/day2.expected.json) records
that run. A correctly rejected invalid fixture counts as a successful corpus
check, not as a CLI input error. Malformed corpus metadata is an input error.

No API requests are made. Three-provider error/stream adapters and live-provider
acceptance remain future milestones. All CLI JSON is capped at 2 MiB.

## Day 3 — pinned recorded provider profiles

Nine success/error/stream fixtures now exercise the three supported adapters. Run `cross-provider-tool-conformance --input examples/day3-openai-stream.json`. Read [pins, unsupported fields and provider divergences](docs/adapter-profiles.md) before interpreting a pass. No live acceptance is claimed.

## Day 4 — labelled corpus and measured results

Run `cross-provider-tool-conformance --input examples/day4.json` for the deterministic corpus report. 52 labelled suite cases matched their status and report checks in the observed run. Read [method, baseline, denominators and limitations](docs/day4-benchmarks.md), [sanitized corpus](examples/day4.json), [deterministic expected report](examples/day4.expected.json) and [measured local results](benchmarks/day4-results.json).

`PYTHONPATH=src python tools/run_benchmark.py --timing` reproduces descriptive per-case latency. A corpus pass includes correctly rejected negative/invalid cases; it does not mean every underlying operation succeeded. Inputs are original synthetic fixtures. No live-provider probes or production-performance claims are included.

## Day 5 — original release-candidate walkthrough

Follow the [clean-clone, install, negative/recovery and packaging walkthrough](docs/release-candidate.md). The [fixture manifest](release/fixture-manifest.json), [profile matrix](release/profile-matrix.json) and [provenance record](release/provenance.json) define this candidate. `python tools/release_manifest.py` checks inventory; `python tools/check_release.py` builds and exercises both source-wheel and sdist-wheel installs. Private vulnerability reporting is configured in [SECURITY.md](SECURITY.md).

## Day 6 — 0.5.0rc2 maintenance candidate

Event-specific streaming envelope validation. Read the [profile contract, examples, failure semantics and limits](docs/day6-maintenance.md). This is a compatible maintenance milestone after the completed five-day offline scope. Existing `v0.5.0rc1` tags remain immutable. Run the full regression suite and `python tools/check_release.py` to verify fresh source-wheel and sdist-wheel installs, including Day 6 behavior.
