import unittest
from diagnose import findings

class FindingsTests(unittest.TestCase):
    def test_low_available_alone_not_thrashing(self):
        self.assertEqual(findings({"available_fraction":.05},{"pswpin":0,"pswpout":0},{"cpu_percent":{},"network":{}}),[])
    def test_corroborated_pressure(self):
        r=findings({"available_fraction":.05},{"pswpin":2},{"cpu_percent":{"iowait":20},"network":{}})
        self.assertEqual([x["signal"] for x in r],["memory_pressure","io_wait"])
    def test_network_counter_missing(self):
        r=findings({"available_fraction":.5},{},{"cpu_percent":{},"network":{"eth0":{"rx_errors_per_second":None}}})
        self.assertEqual(r,[])
