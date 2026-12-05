import gzip
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from build import build
import refresh
from refresh import filter_rows, save


class RegionTests(unittest.TestCase):
    def test_source_check_detects_revised_zip_and_rejects_partial_release(self):
        previous = {"released": "2026-07-22", "retrieved": "2026-12-04T22:32:04Z"}
        old_archive = datetime(2026, 7, 22, tzinfo=timezone.utc)
        new_archive = datetime(2026, 12, 5, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp, patch.object(refresh, "fetch"), \
                patch.object(refresh, "archive_modified", return_value=old_archive) as modified, \
                patch.object(refresh, "release_date", return_value="2026-07-22") as published:
            folder = Path(tmp)
            self.assertFalse(refresh.changes_available(folder, previous))
            modified.side_effect = [new_archive] + [old_archive] * 7
            self.assertTrue(refresh.changes_available(folder, previous))
            modified.side_effect = None
            published.side_effect = ["2027-07-21"] + ["2026-07-22"] * 7
            with self.assertRaisesRegex(ValueError, "common release"):
                refresh.changes_available(folder, previous)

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
            self.assertEqual(len(urls),15)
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
