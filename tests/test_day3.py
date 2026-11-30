"""Provider profile and stream boundary regressions, without network traffic."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from cross_provider_tool_conformance.adapters import object_json
from cross_provider_tool_conformance.core import evaluate

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return json.loads((ROOT / "examples" / ("day3-" + name + ".json")).read_text())


class AdapterTests(unittest.TestCase):
    def test_all_nine_claimed_profiles(self):
        for provider in ["openai", "anthropic", "gemini"]:
            for mode in ["success", "error", "stream"]:
                with self.subTest(provider=provider, mode=mode):
                    r = evaluate(fixture(provider + "-" + mode))
                    self.assertTrue(r["passed"])
                    self.assertEqual(r["live_provider_calls"], 0)
                    self.assertEqual(
                        r["outcome"], "provider_error" if mode == "error" else "tool_calls"
                    )

    def test_success_and_stream_normalize_equally(self):
        for p in ["openai", "anthropic", "gemini"]:
            self.assertEqual(
                evaluate(fixture(p + "-success"))["calls"],
                evaluate(fixture(p + "-stream"))["calls"],
            )

    def test_every_stream_prefix_is_incomplete(self):
        for p in ["openai", "anthropic", "gemini"]:
            row = fixture(p + "-stream")
            for end in range(len(row["recording"])):
                x = deepcopy(row)
                x["recording"] = x["recording"][:end]
                with self.assertRaises(ValueError):
                    evaluate(x)

    def test_post_terminal_rejected(self):
        for p in ["openai", "anthropic", "gemini"]:
            row = fixture(p + "-stream")
            row["recording"].append(row["recording"][-1])
            with self.assertRaises(ValueError):
                evaluate(row)

    def test_unknown_field_is_explicit_failure(self):
        for p in ["openai", "anthropic", "gemini"]:
            row = fixture(p + "-success")
            row["recording"]["unknownFeature"] = {"opaque": True}
            r = evaluate(row)
            self.assertFalse(r["passed"])
            self.assertTrue(any("unknownFeature" in x for x in r["unsupported_fields"]))

    def test_duplicate_ids_rejected(self):
        row = fixture("openai-success")
        row["recording"]["output"] *= 2
        with self.assertRaises(ValueError):
            evaluate(row)

    def test_stream_identity_and_final_parity(self):
        for field, value in [("item_id", "wrong"), ("arguments", "{}")]:
            row = fixture("openai-stream")
            row["recording"][-2][field] = value
            with self.assertRaises(ValueError):
                evaluate(row)

    def test_strict_nested_argument_json(self):
        for text in ['{"x":1,"x":2}', '{"x":NaN}', '{"x":1e999}', "[]"]:
            with self.assertRaises(ValueError):
                object_json(text)

    def test_nested_unsupported_fields(self):
        row = fixture("gemini-success")
        row["recording"]["candidates"][0]["content"]["parts"][0]["thoughtSignature"] = "opaque"
        self.assertFalse(evaluate(row)["passed"])

    def test_unknown_profile_mode_or_version(self):
        for k, v in [("adapter_profile", "future"), ("mode", "live"), ("schema_version", True)]:
            row = fixture("openai-success")
            row[k] = v
            with self.assertRaises(ValueError):
                evaluate(row)

    def test_recorded_error_does_not_echo_message(self):
        row = fixture("anthropic-error")
        row["recording"]["error"]["message"] = "private-error-string"
        self.assertNotIn("private-error-string", json.dumps(evaluate(row)))
