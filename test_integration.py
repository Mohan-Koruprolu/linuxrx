import json, subprocess, sys, unittest
from pathlib import Path

@unittest.skipUnless(Path("/proc/meminfo").exists(), "Linux required")
class LiveSnapshotTests(unittest.TestCase):
    def test_snapshot(self):
        data=json.loads(subprocess.check_output([sys.executable,"linuxrx.py"],text=True,timeout=10))
        self.assertGreater(data["total_kib"],0)
        self.assertGreaterEqual(data["available_kib"],0)
        self.assertLessEqual(data["available_kib"],data["total_kib"])
    def test_counter_sample(self):
        data=json.loads(subprocess.check_output([sys.executable,"sampling.py","--seconds","0.1"],text=True,timeout=10))
        self.assertGreater(data["elapsed_seconds"],0)
        for value in data["events_per_second"].values():
            if value is not None:
                self.assertGreaterEqual(value,0)
