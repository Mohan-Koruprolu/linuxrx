import unittest
from sampling import parse_counters, rates

class SamplingTests(unittest.TestCase):
    def test_delta(self):
        self.assertEqual(rates(parse_counters("pswpin 10\n"),parse_counters("pswpin 16\n"),2)["pswpin"],3)
    def test_reset(self):
        self.assertIsNone(rates({"pswpout":10},{"pswpout":1},1)["pswpout"])
    def test_invalid_time(self):
        with self.assertRaises(ValueError):
            rates({}, {}, 0)
