"""Release inventory must detect tampering, missing files and corpus drift."""

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "release_manifest", ROOT / "tools/release_manifest.py"
)
manifest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manifest)


class ReleaseTests(unittest.TestCase):
    def test_shipped_fixture_inventory_matches(self):
        self.assertTrue(manifest.validate(ROOT)["passed"])

    def test_tampered_fixture_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("examples", "benchmarks", "release"):
                shutil.copytree(ROOT / name, root / name)
            (root / "examples/day5.json").write_text("{}")
            with self.assertRaises(ValueError):
                manifest.validate(root)

    def test_uninventoried_file_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("examples", "benchmarks", "release"):
                shutil.copytree(ROOT / name, root / name)
            (root / "examples/unreviewed.json").write_text("{}")
            with self.assertRaises(ValueError):
                manifest.validate(root)

    def test_corpus_denominators_not_inferred_from_status_only(self):
        row = json.loads((ROOT / "release/fixture-manifest.json").read_text())
        self.assertEqual(row["corpus"]["cases"], sum(row["corpus"]["status_counts"].values()))
        self.assertEqual(row["corpus"]["cases"], row["corpus"]["matched_cases"])

    def test_release_versions_match(self):
        matrix = json.loads((ROOT / "release/profile-matrix.json").read_text())
        self.assertEqual(matrix["release_version"], "0.5.0rc2")
        self.assertIn("version = 0.5.0rc2", (ROOT / "setup.cfg").read_text())


class CorpusIndexTests(unittest.TestCase):
    def test_index_separates_neutral_and_provider_cases(self):
        index = json.loads((ROOT / "release/corpus-index.json").read_text())
        self.assertEqual(index["neutral_cases"], 100)
        self.assertEqual(index["provider_cases"], 52)
        self.assertEqual(len(index["entries"]), 152)
        self.assertEqual(len({(r["source"], r["id"]) for r in index["entries"]}), 152)
        self.assertEqual(index["live_provider_calls"], 0)

    def test_live_probe_is_explicitly_unrun(self):
        receipt = json.loads((ROOT / "release/live-probe.json").read_text())
        self.assertEqual(receipt["status"], "not-run")
        self.assertEqual(receipt["observed_provider_calls"], 0)
