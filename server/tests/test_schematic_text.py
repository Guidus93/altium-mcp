import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import schematic_text


class FakeSheet:
    """Every character 10 mil wide, an em of 100 mil."""
    def text_size(self, text, font_id):
        return len(text) * 10.0, 100.0


def rec(text, w=1000, h=300, **kw):
    # positions are in 10-mil units
    return {"LOCATION.X": "0", "LOCATION.Y": "0", "CORNER.X": str(w // 10), "CORNER.Y": str(h // 10),
            "TEXT": text, "WORDWRAP": "T", "TEXTMARGIN": "0", **kw}


class FitTest(unittest.TestCase):
    def test_lines_decode(self):
        self.assertEqual(schematic_text._lines("a~1b"), ["a", "b"])

    def test_wrap(self):
        wf = lambda s: len(s) * 10.0
        lines, widest = schematic_text._wrap(["aaaa bbbb cccc"], wf, 90, True)
        self.assertEqual(lines, ["aaaa bbbb", "cccc"])
        self.assertEqual(widest, 90)
        lines, _ = schematic_text._wrap(["aaaa bbbb cccc"], wf, 90, False)
        self.assertEqual(len(lines), 1)

    def test_status(self):
        # 4 lines of 113 mil = 452 mil
        text = "a~1b~1c~1d"
        self.assertEqual(schematic_text.fit(FakeSheet(), rec(text, h=470))["status"], "fits")
        self.assertEqual(schematic_text.fit(FakeSheet(), rec(text, h=450))["status"], "tight")
        r = schematic_text.fit(FakeSheet(), rec(text, h=400))
        self.assertEqual((r["status"], r["fits"], r["lines"]), ("overflow", False, 4))

    def test_margin_in_mils(self):
        r = schematic_text.fit(FakeSheet(), rec("a", w=100, h=300, TEXTMARGIN="5"))
        self.assertEqual(r["margin_mil"], 5.0)


class NoteOpsTest(unittest.TestCase):
    def test_encode(self):
        import sch_edit
        lines, err = sch_edit.encode_operations([
            {"op": "add_note", "x": 1, "y": 2, "width": 30, "height": 4, "text": "a\nb", "author": "me"},
            {"op": "edit_note", "x": 1, "y": 2, "height": 9}])
        self.assertEqual(err, "")
        self.assertEqual(lines[0], "NOTEADD|10000|20000|300000|40000|0|me|a~1b")
        self.assertEqual(lines[1], "NOTEEDIT|10000|20000||||90000|")

    def test_pipe_refused(self):
        import sch_edit
        _, err = sch_edit.encode_operations([{"op": "add_note", "x": 1, "y": 1, "width": 1, "height": 1, "text": "a|b"}])
        self.assertIn("cannot contain", err)

    def test_fit_box_overflow(self):
        r = schematic_text.fit_box(FakeSheet(), "a~1b~1c~1d", 1000, 400, margin=0)
        self.assertEqual(r["status"], "overflow")


if __name__ == "__main__":
    unittest.main()
