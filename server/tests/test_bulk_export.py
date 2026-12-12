import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bulk_export

DATA = {
    "components": [
        ["R1", "10k", "R0603", "RES", "A.SchDoc", "id1", [["MPN", "RC0603"], ["Manufacturer", "YAGEO(国巨)"]]],
        ["R2", "1k", "R0603", "RES", "B.SchDoc", "id2", [["MPN", "XYZ"]]],
        ["U1", "IC", "SOIC8", "IC", "A.SchDoc", "id3", []],
    ],
    "pins": [["R1", "1", "A", "N1", "A.SchDoc"], ["R1", "2", "B", "GND", "A.SchDoc"],
             ["R2", "1", "A", "N1", "B.SchDoc"], ["U1", "1", "IN", "", "A.SchDoc"]],
    "variants": [{"name": "Default", "variations": [["R2", "not_fitted"]]}],
}


def rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


class BulkExportTest(unittest.TestCase):
    def test_all(self):
        with tempfile.TemporaryDirectory() as d:
            s = bulk_export.write_export(DATA, d)
            comps = rows(s["components_file"])
            self.assertEqual(len(comps), 3)
            self.assertEqual(comps[0]["param: Manufacturer"], "YAGEO(国巨)")
            self.assertEqual(comps[1]["variant: Default"], "not_fitted")
            self.assertEqual(comps[0]["variant: Default"], "fitted")
            self.assertEqual(s["pins"], 4)
            self.assertEqual(s["nets"], 2)

    def test_filters(self):
        with tempfile.TemporaryDirectory() as d:
            s = bulk_export.write_export(DATA, d, designators=["r*"], sheet="a.schdoc")
            self.assertEqual([r["designator"] for r in rows(s["components_file"])], ["R1"])
            self.assertEqual(s["pins"], 2)
            s = bulk_export.write_export(DATA, d, part_number="xyz")
            self.assertEqual([r["designator"] for r in rows(s["components_file"])], ["R2"])


if __name__ == "__main__":
    unittest.main()
