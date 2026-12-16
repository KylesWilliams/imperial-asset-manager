import unittest
import tempfile
from pathlib import Path
from asset_manager import audit

class AssetTests(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"models").mkdir()
            (root/"models"/"x.mdl").write_bytes(b"123")
            (root/".env").write_text("private")
            report=audit(root,{"required_files":["models/x.mdl","models/y.mdl"],"workshop_dependencies":["123","123"]})
            self.assertEqual(report["total_bytes"],3)
            self.assertEqual(report["missing_files"],["models/y.mdl"])
            self.assertEqual(report["declared_workshop_dependencies"],["123"])
    def test_bad_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            for manifest in ({"required_files":["../x"]},{"workshop_dependencies":[123]}, {"required_files":"x"}):
                with self.assertRaises(ValueError): audit(tmp,manifest)
