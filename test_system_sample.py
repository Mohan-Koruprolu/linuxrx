import unittest
from pathlib import Path
from system_sample import compare, delta, sample

class SystemSampleTests(unittest.TestCase):
    def test_reset(self):
        self.assertIsNone(delta(10, 1))

    def test_rates(self):
        a={"cpu":{"user":10,"idle":90},"disk":{"sda":{"reads":5}},"network":{"eth0":{"rx_bytes":100}}}
        b={"cpu":{"user":30,"idle":170},"disk":{"sda":{"reads":9}},"network":{"eth0":{"rx_bytes":300}}}
        r=compare(a,b,2)
        self.assertEqual(r["cpu_percent"]["user"],20)
        self.assertEqual(r["disk"]["sda"]["reads_per_second"],2)
        self.assertEqual(r["network"]["eth0"]["rx_bytes_per_second"],100)

    @unittest.skipUnless(Path("/proc/diskstats").exists() and Path("/proc/net/dev").exists(),"Linux required")
    def test_live_sample(self):
        r=sample(.1)
        self.assertGreater(r["seconds"],0)
        self.assertTrue(r["cpu_percent"])
        self.assertAlmostEqual(sum(r["cpu_percent"].values()),100)
