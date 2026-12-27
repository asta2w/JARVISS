import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmarks import archive


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=archive.ROOT / "state")
        self.root = Path(self.tmp.name)
        (self.root / "results").mkdir()
        (self.root / "docs").mkdir()
        (self.root / "docs" / "BENCHMARK.md").write_text("# Baseline", encoding="utf-8")
        (self.root / "JARVIS.exe").write_bytes(b"binary-fixture")
        (self.root / "results" / "sample.json").write_text('{"p50_ms":42}', encoding="utf-8")
        self.addCleanup(self.tmp.cleanup)

    def test_archive_copies_and_verifies_all_artifacts(self):
        with patch.object(archive, "ROOT", self.root), patch.object(archive, "checked", Path):
            manifest, destination = archive.archive("test-baseline")
        self.assertEqual(manifest["files_count"], 1)
        self.assertTrue(manifest["files"][0]["verified_copy"])
        self.assertEqual(
            hashlib.sha256((destination / "sample.json").read_bytes()).hexdigest(),
            manifest["files"][0]["sha256"]
        )
        self.assertTrue((destination / "BENCHMARK-source.md").is_file())
        self.assertTrue((destination / "README.md").is_file())
        saved = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
        self.assertFalse(saved["benchmarks_executed_during_archive"])

    def test_archive_never_overwrites_existing_snapshot(self):
        with patch.object(archive, "ROOT", self.root), patch.object(archive, "checked", Path):
            archive.archive("test-baseline")
            with self.assertRaises(FileExistsError):
                archive.archive("test-baseline")

    def test_archive_rejects_unsafe_labels(self):
        with patch.object(archive, "ROOT", self.root), patch.object(archive, "checked", Path):
            for label in ("../escape", "x", "has space", "a" * 65):
                with self.subTest(label=label), self.assertRaises(ValueError):
                    archive.archive(label)


if __name__ == "__main__":
    unittest.main()
