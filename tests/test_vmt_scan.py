import tempfile
import unittest
from pathlib import Path
from asset_manager import audit
from vmt_scan import texture_references


class MaterialTests(unittest.TestCase):
    def test_literal_parameters(self):
        text = r'''
        "VertexLitGeneric" {
            "$BaseTexture" "models\example\body"
            $bumpmap models/example/normal.vtf
            // $detail ignored/comment
            $detail "../outside"
            $envmap env_cubemap
            Proxies { $basetexture ignored/nested }
        }
        '''
        self.assertEqual(texture_references(text), [
            "materials/models/example/body.vtf",
            "materials/models/example/normal.vtf"
        ])

    def test_audit_local_and_unresolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            materials = root / "materials" / "demo"
            materials.mkdir(parents=True)
            (materials / "test.vmt").write_text(
                'VertexLitGeneric { $basetexture demo/Body $bumpmap demo/normal }',
                encoding="utf-8")
            (materials / "body.vtf").write_bytes(b"test")
            (materials / "invalid.vmt").write_bytes(b"\xff")
            report = audit(root, {}, materials=True)["material_scan"]
            row = report["materials"][0]
            self.assertEqual(row["not_in_addon"], ["materials/demo/normal.vtf"])
            self.assertEqual(row["case_mismatches"], ["materials/demo/Body.vtf"])
            self.assertEqual(len(report["skipped"]), 1)
            self.assertNotIn("material_scan", audit(root, {}))
