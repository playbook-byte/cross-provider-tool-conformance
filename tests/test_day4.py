"""Malformed/cancelled streams, typed normalization and negative corpus fidelity."""

import json
import unittest
from pathlib import Path

from cross_provider_tool_conformance.core import evaluate

ROOT = Path(__file__).resolve().parents[1]


class DayFourTests(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((ROOT / "examples/day4.json").read_text())

    def test_all_expected_statuses_and_error_categories(self):
        r = evaluate(self.p)
        self.assertTrue(r["passed"], [x for x in r["results"] if not x["matched"]])
        self.assertEqual(r["false_accepts"], 0)
        self.assertEqual(r["false_rejects"], 0)
        self.assertGreater(r["validation_error_categories"]["stream_incomplete"], 0)

    def test_distinct_inputs_and_cancelled_calls_never_normalized(self):
        rows = self.p["cases"]
        self.assertEqual(len({json.dumps(c["input"], sort_keys=True) for c in rows}), len(rows))
        for case in rows:
            if case["category"] == "cancellation_no_completion":
                with self.assertRaises(ValueError):
                    evaluate(case["input"])

    def test_nested_metadata_and_completion_gaps_are_closed(self):
        for category in [
            "missing_message_identity",
            "incomplete_success_item",
            "empty_stream_item_identity",
        ]:
            row = next(c for c in self.p["cases"] if c["category"] == category)
            with self.assertRaises(ValueError):
                evaluate(row["input"])
        row = next(c for c in self.p["cases"] if c["category"] == "nested_unsupported")
        self.assertFalse(evaluate(row["input"])["passed"])

    def test_typed_nested_normalization(self):
        for row in self.p["cases"]:
            if row["category"] == "typed_normalization":
                args = evaluate(row["input"])["calls"][0]["arguments"]
                self.assertIs(type(args["enabled"]), bool)
                self.assertIs(type(args["count"]), int)

    def test_label_or_error_mismatch_fails_corpus(self):
        self.p["cases"][0]["expected_status"] = "invalid"
        self.assertFalse(evaluate(self.p)["passed"])

    def test_nested_corpus_and_unsafe_checks_rejected(self):
        self.p["cases"][0]["checks"] = {"/bad~2pointer": 1}
        with self.assertRaises(ValueError):
            evaluate(self.p)

    def test_expected_diagnostics_do_not_emit_source_payload(self):
        r = evaluate(self.p)
        self.assertNotIn("synthetic-λ", json.dumps(r))
        self.assertEqual(r["live_provider_requests"], 0)

    def test_v2_call_count_reports_work_inside_day4_corpus(self):
        self.p["cases"] = [
            {
                "id": "v2-control",
                "category": "compatibility",
                "expected_status": "pass",
                "checks": {},
                "input": {
                    "schema_version": 2,
                    "calls": [{"id": "c1", "name": "lookup", "arguments": {}}],
                },
            }
        ]
        r = evaluate(self.p)
        self.assertTrue(r["passed"])
        self.assertEqual(r["normalized_calls"], 1)
