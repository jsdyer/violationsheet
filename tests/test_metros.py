import json
import tempfile
from pathlib import Path
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import metros


class Metros(unittest.TestCase):
    def test_flags(self):
        self.assertIsNone(metros.observation('','x',0))
        self.assertEqual(metros.observation('0','',0),0)
        with self.assertRaises(ValueError):
            metros.observation('12','x',0)
        with self.assertRaises(ValueError):
            metros.observation('nan','',1)

    def test_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            data={'start':1998,'through':2025,'areas':{'1':[]}}
            metros.save(data,'sha',root,'2026-12-01')
            metros.save(data,'sha',root)
            metros.save({**data,'areas':{'1':[5]}},'sha2',root)
            info=json.loads((root/'metros.json').read_text())
            self.assertEqual(info['checked'],'2026-12-01')
            self.assertEqual(len(info['editions']),2)
            with self.assertRaises(ValueError):
                metros.save({**data,'through':2024},'sha3',root)
