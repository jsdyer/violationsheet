import gzip
import json
from datetime import date
from pathlib import Path
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from build import build
import refresh
from refresh import filter_rows, save


class RegionTests(unittest.TestCase):
    def test_source_check_detects_corrections_and_rejects_partial_release(self):
        previous = {"released": "2026-07-22", "retrieved": "2026-12-04T22:32:04Z", "through": 2025}
        released = date(2026, 7, 22)
        tables = dict.fromkeys(refresh.TABLES, (released, 2025, date.min))
        self.assertFalse(refresh.changes_available(tables, previous))
        tables[178] = released, 2025, date(2026, 12, 5)
        self.assertTrue(refresh.changes_available(tables, previous))
        tables[178] = date(2027, 7, 21), 2026, date.min
        with self.assertRaisesRegex(ValueError, "common release"):
            refresh.changes_available(tables, previous)

    def test_archive_filter_keeps_rate_and_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"source.zip"
            rows=Path(tmp)/"rows.csv"
            with zipfile.ZipFile(path,"w") as archive:
                archive.writestr("35100178.csv", '"2.64.1","0"\n"2.64.2",""\n"2.64.3","9"\n')
            filter_rows(178,path,rows)
            self.assertEqual(rows.read_text(),'"2.64.1","0"\n"2.64.2",""\n')

    def test_incomplete_release_cannot_replace_a_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)
            (target/"status.json").write_text("original")
            with self.assertRaises(ValueError):
                save([],target)
            self.assertEqual((target/"status.json").read_text(),"original")

    def test_all_regions_have_canonical_pages_and_examples(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            shutil.copytree(ROOT/"web",root/"web")
            for name in ("README.md","tool.json"):
                shutil.copyfile(ROOT/name,root/name)
            cfg=root/"web/config.json"
            config=json.loads(cfg.read_text())
            config["examples"]["BC"].append("10")
            cfg.write_text(json.dumps(config))
            build(root)
            dist=root/"dist"
            urls={entry[0].text for entry in ET.parse(dist/"sitemap.xml").getroot()}
            self.assertEqual(len(urls),16)
            self.assertIn("https://coolcode.ca/violationsheet/metros/",urls)
            status=json.loads((dist/"data/status.json").read_text())
            self.assertEqual(len(status["regions"]),13)
            self.assertEqual(sum(r["count"] for r in status["regions"]),status["services"])
            for region in status["regions"]:
                code=region["code"]
                route=f"areas/{code.lower()}/"
                url="https://coolcode.ca/violationsheet/"+route
                self.assertIn(url,urls)
                self.assertIn(f'rel="canonical" href="{url}"',(dist/route/"index.html").read_text())
                packed=root/f"web/data/{code}.json.gz"
                public=dist/"data"/("sheet.json" if code=="BC" else code+".json")
                self.assertEqual(gzip.decompress(packed.read_bytes()),public.read_bytes())
                sheet=json.loads(public.read_text())
                self.assertIn(sheet["total"],sheet["cells"])
                self.assertEqual(sheet["source"],region["source"])
            self.assertFalse(list(dist.rglob("*.gz")))
