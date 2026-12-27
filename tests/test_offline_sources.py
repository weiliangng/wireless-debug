import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]

class OfflineSources(unittest.TestCase):
    def test_vendored_source_integrity(self):
        manifest=json.loads((ROOT/'vendor'/'source-manifest.json').read_text())
        for tree,files in manifest.items():
            self.assertTrue(files)
            for name,expected in files.items():
                file=ROOT/'vendor'/tree/name
                self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),expected,str(file))

    def test_dashboard_snapshot_integrity(self):
        base=ROOT/'vendor'/'scv2-dashboard-contract'
        snapshot=json.loads((base/'snapshot.json').read_text())
        for name,expected in snapshot['files'].items():
            self.assertEqual(hashlib.sha256((base/name).read_bytes()).hexdigest(),expected)

    def test_offline_guard_blocks_external_connection(self):
        env=dict(os.environ,PYTHONPATH=str(ROOT/'scripts'/'offline-no-network'))
        result=subprocess.run([sys.executable,'-c',
            "import socket; socket.socket().connect(('203.0.113.1',443))"],
            env=env,capture_output=True,text=True,timeout=5)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('OFFLINE BUILD blocked network',result.stderr)

if __name__=='__main__':unittest.main()
