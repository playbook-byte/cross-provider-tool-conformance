"""A field known to another event must never disappear during normalization."""

import copy
import json
import unittest
from pathlib import Path

from cross_provider_tool_conformance.adapters import ANTHROPIC_EVENT_FIELDS, OPENAI_EVENT_FIELDS
from cross_provider_tool_conformance.core import evaluate

ROOT = Path(__file__).resolve().parents[1]


class StreamEnvelopeTests(unittest.TestCase):
    def fixture(self, provider):
        return json.loads((ROOT / f"examples/day3-{provider}-stream.json").read_text())

    def test_all_misplaced_known_fields(self):
        for provider, profiles in (
            ("openai", OPENAI_EVENT_FIELDS),
            ("anthropic", ANTHROPIC_EVENT_FIELDS),
        ):
            source = self.fixture(provider)
            union = set().union(*profiles.values())
            for index, event in enumerate(source["recording"]):
                for key in sorted(union - profiles[event["type"]]):
                    with self.subTest(provider=provider, event=event["type"], field=key):
                        payload = copy.deepcopy(source)
                        payload["recording"][index][key] = {"ignored": True}
                        with self.assertRaises(ValueError):
                            evaluate(payload)

    def test_all_required_fields(self):
        for provider, profiles in (
            ("openai", OPENAI_EVENT_FIELDS),
            ("anthropic", ANTHROPIC_EVENT_FIELDS),
        ):
            source = self.fixture(provider)
            for index, event in enumerate(source["recording"]):
                for key in profiles[event["type"]] - {"usage"}:
                    with self.subTest(provider=provider, event=event["type"], field=key):
                        payload = copy.deepcopy(source)
                        del payload["recording"][index][key]
                        with self.assertRaises(ValueError):
                            evaluate(payload)

    def test_unknown_extension_reported(self):
        for provider in ("openai", "anthropic"):
            payload = self.fixture(provider)
            payload["recording"][0]["vendor_extension"] = "synthetic"
            report = evaluate(payload)
            self.assertFalse(report["passed"])
            self.assertIn("/events/0/vendor_extension", report["unsupported_fields"])

    def test_valid_recordings_unchanged(self):
        for provider in ("openai", "anthropic"):
            expected = json.loads(
                (ROOT / f"examples/day3-{provider}-stream.expected.json").read_text()
            )
            self.assertEqual(evaluate(self.fixture(provider)), expected)

    def test_non_object_event_is_invalid(self):
        payload = self.fixture("anthropic")
        payload["recording"][0] = []
        with self.assertRaises(ValueError):
            evaluate(payload)
