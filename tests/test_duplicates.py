import tempfile
import unittest
from pathlib import Path
from asset_manager import audit


class DuplicateTests(unittest.TestCase):
    def test_hash_groups(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "models").mkdir()
            (root / "materials").mkdir()
            (root / "models/a.mdl").write_bytes(b"abc")
            (root / "models/b.mdl").write_bytes(b"xyz")
            (root / "materials/a.vtf").write_bytes(b"abc")
            report = audit(root, {}, duplicates=True)
            self.assertEqual(report["categories"]["models"], {"files": 2, "bytes": 6})
            self.assertEqual(len(report["duplicate_files"]), 1)
            group = report["duplicate_files"][0]
            self.assertEqual(group["paths"], ["materials/a.vtf", "models/a.mdl"])
            self.assertEqual(group["potential_redundant_bytes"], 3)
            self.assertEqual((root / "models/a.mdl").read_bytes(), b"abc")
            self.assertNotIn("duplicate_files", audit(root, {}))
