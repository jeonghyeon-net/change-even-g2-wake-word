import asyncio
import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from preflight import inspect, verify
from prepare_ota import prepare


class KitTests(unittest.TestCase):
    def test_files(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            hashes = {}
            for prefix in ('STOCK', 'LAB-goraeya'):
                name = prefix+'-2.3.0.24.bin'
                data = b'EVENOTA\0'+prefix.encode()
                (path/name).write_bytes(data)
                hashes[name] = sha256(data).hexdigest()
            (path/'hashes.json').write_text(json.dumps(hashes))
            verify(path, '2.3.0.24')
            with self.assertRaises(ValueError):verify(path, '2.5.1.12')
            (path/name).write_bytes(data+b'!')
            with self.assertRaises(ValueError):verify(path, '2.3.0.24')
            with self.assertRaises(ValueError):prepare('2.3.0.24', path/name, path)

    def test_discovery(self):
        devices = {s:(SimpleNamespace(address=s), SimpleNamespace(local_name=f'Even G2_32_{s}_ABCDEF'))
                   for s in 'LR'}
        scanner = SimpleNamespace(discover=AsyncMock(return_value=devices))
        client = MagicMock()
        conn = MagicMock()
        client.return_value.__aenter__.return_value = conn
        for pair in [('R','L'), ('L','L'), ('L','X')]:
            with self.assertRaises(ValueError):asyncio.run(inspect(scanner, client, pair))
        client.assert_not_called()
        asyncio.run(inspect(scanner, client, ('L','R')))
        self.assertEqual(conn.services.get_service.call_count, 4)
        conn.write_gatt_char.assert_not_called()
        conn.services.get_service.return_value = None
        with self.assertRaises(ValueError):asyncio.run(inspect(scanner, client, ('L','R')))
