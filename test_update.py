import unittest
from update import merge

report = """Release_Date,Date,Sourcekey,Frequency,Value,Units,Suppression_Flag
2026-12-30,2026-12-25,WCSSTUS1,Weekly,255741.0,thousand barrels,
2026-12-30,2026-12-25,WCSSTUS1,Change from Prior Week,-3706.0,thousand barrels,
"""


class Checks(unittest.TestCase):
    def setUp(self):
        import json
        from update import FILE, PREFIX
        self.old = dict(values={k:v for k,v in json.loads(FILE.read_text().removeprefix(PREFIX))["values"].items() if k <= "2026-12-18"})

    def test_lag(self):
        self.assertEqual(merge(self.old, report, "")["values"]["2026-12-25"], 255741)

    def test_invalid(self):
        for bad in [report.replace("255741", "255742"), report.replace("thousand", "million"), ""]:
            with self.assertRaises(ValueError):
                merge(self.old, bad, "")
        self.assertNotIn("2026-12-25", self.old["values"])

    def test_stale(self):
        self.old["release"] = "2027-01-06"
        with self.assertRaises(ValueError):
            merge(self.old, report, "")
