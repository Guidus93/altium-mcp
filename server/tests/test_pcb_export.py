import csv
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pcb_export  # noqa: E402

DATA = {
    "board_path": "C:\\b\\x.PcbDoc",
    "components": ["U1X|U1|SOIC8|LM358", "|R9|R0603|10k, 1%"],
    "pads": ["U1|1|GND", "U1|2|", "R9|1|NetR9_1"],
    "component_classes": ["Power|U1,R9"],
    "net_classes": ["BAL|GND,3V3", "Empty|"],
    "rooms": ["Room A|InComponentClass('Power')"],
}


def rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.reader(f))


class PcbExport(unittest.TestCase):
    def test_files_and_counts(self):
        with tempfile.TemporaryDirectory() as d:
            s = pcb_export.write_export(DATA, d)
            self.assertEqual((s["components"], s["pads"], s["net_classes"], s["component_classes"], s["rooms"]),
                             (2, 3, 2, 2, 1))
            self.assertEqual(s["unlinked_components"], 1)
            self.assertEqual(rows(os.path.join(d, "net_classes.csv")),
                             [["class", "net"], ["BAL", "GND"], ["BAL", "3V3"]])
            self.assertEqual(rows(os.path.join(d, "components.csv"))[2],
                             ["U1", "SOIC8", "LM358", "U1X"])

    def test_comment_with_separator_kept(self):
        with tempfile.TemporaryDirectory() as d:
            pcb_export.write_export(DATA, d)
            self.assertEqual(rows(os.path.join(d, "components.csv"))[1][2], "10k, 1%")


if __name__ == "__main__":
    unittest.main()
