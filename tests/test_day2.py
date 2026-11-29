"""Neutral schema, independent corpus labels and failure accounting checks."""

import json
import unittest
from copy import deepcopy

from cross_provider_tool_conformance.core import evaluate
from cross_provider_tool_conformance.corpus import build_corpus
from cross_provider_tool_conformance.schema import parse_calls


class DayTwoTests(unittest.TestCase):
    def test_one_hundred_original_unique_fixtures(self):
        payload = build_corpus()
        self.assertEqual(len(payload["corpus"]), 100)
        self.assertEqual(len({c["id"] for c in payload["corpus"]}), 100)
        self.assertEqual(
            len({json.dumps(c["payload"], sort_keys=True) for c in payload["corpus"]}), 100
        )
        report = evaluate(payload)
        self.assertTrue(report["passed"])
        self.assertEqual(report["expected_valid"], 50)
        self.assertEqual(report["expected_invalid"], 50)
        self.assertEqual((report["false_accepts"], report["false_rejects"]), (0, 0))

    def test_mislabelling_is_detected_not_silently_corrected(self):
        payload = build_corpus()
        payload["corpus"][0]["expected_valid"] = False
        report = evaluate(payload)
        self.assertFalse(report["passed"])
        self.assertEqual(report["false_accepts"], 1)

    def test_duplicate_corpus_ids_and_boolean_version_rejected(self):
        payload = build_corpus()
        payload["corpus"][1]["id"] = payload["corpus"][0]["id"]
        with self.assertRaises(ValueError):
            evaluate(payload)
        payload = build_corpus()
        payload["schema_version"] = True
        with self.assertRaises(ValueError):
            evaluate(payload)

    def test_nested_typed_arguments(self):
        row = build_corpus()["corpus"][0]["payload"]
        row["calls"][0]["arguments"] = {"x": [True, 1, 1.0, None, "λ"]}
        self.assertTrue(evaluate(row)["round_trip_equal"])

    def test_direct_api_rejects_nonfinite_and_non_json(self):
        for value in [float("nan"), float("inf"), {1, 2}, {2: "value"}]:
            row = deepcopy(build_corpus()["corpus"][0]["payload"])
            row["calls"][0]["arguments"] = {"x": value}
            with self.assertRaises(ValueError):
                parse_calls(row)

    def test_depth_limit(self):
        value = None
        for _ in range(20):
            value = [value]
        row = build_corpus()["corpus"][0]["payload"]
        row["calls"][0]["arguments"] = {"x": value}
        with self.assertRaises(ValueError):
            parse_calls(row)

    def test_builder_does_not_share_mutable_arguments(self):
        first = build_corpus()
        first["corpus"][0]["payload"]["calls"][0]["arguments"]["mutation"] = True
        self.assertEqual(build_corpus()["corpus"][0]["payload"]["calls"][0]["arguments"], {})

    def test_no_live_provider_results_claimed(self):
        self.assertEqual(evaluate(build_corpus())["live_provider_calls"], 0)
