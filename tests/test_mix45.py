import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from build_mix45 import build, save, KEY, evenota

FW = Path(__file__).resolve().parents[1] / 'firmware'


class Mix45(unittest.TestCase):
    def test_releases(self):
        rows = json.loads((FW / 'index.json').read_bytes())
        self.assertEqual(len(rows), 22)
        codecs = set()
        for row in rows:
            ota = (FW / (row['version'] + '.bin')).read_bytes()
            self.assertEqual(sha256(ota).hexdigest(), row['sha256'])
            trial = build(ota)
            self.assertEqual(trial, build(evenota.extract(ota, KEY)))
            codecs.add(trial)
        self.assertEqual(len(codecs), 7)

    def test_rebuild_and_refuse_overwrite(self):
        source = (FW / '2.3.0.24.bin').read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            path, digest = save(source, Path(tmp))
            self.assertEqual(digest, '245834c8ab9768d44a1fcc73509756c10b72e3b6ac245b0001bbb6069031976f')
            with self.assertRaises(FileExistsError):
                save(source, Path(tmp))
            with self.assertRaises(ValueError):
                build(path.read_bytes())
