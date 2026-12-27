import unittest
from linuxrx import parse_meminfo, summarize

class MemoryTests(unittest.TestCase):
    def test_summary(self):
        m=parse_meminfo("MemTotal: 1000 kB\nMemAvailable: 250 kB\nSwapTotal: 400 kB\nSwapFree: 300 kB")
        self.assertEqual(summarize(m)["available_fraction"], .25)
        self.assertEqual(summarize(m)["swap_used_kib"],100)
    def test_no_swap(self):
        self.assertEqual(summarize({"MemTotal":100,"MemAvailable":90})["swap_used_kib"],0)
