"""List the notes, text frames and free labels of schematic sheets, offline.

Reads the SAVED .SchDoc files (no Altium needed, so no memory cost there) and
measures each text with the sheet's own fonts, through the same Sheet class
check_schematic uses. For notes and text frames it checks that the text fits
the box. Coordinates are mils, y up, as in check_schematic.
"""
import fnmatch
from pathlib import Path
from typing import Dict, List, Optional

from schdoc_reader import coord, read_schdoc_streams
from schematic_check import Sheet

KINDS = {"209": "note", "28": "text_frame", "4": "label"}
# One line of text takes this many ems of height. Measured on a note Altium
# drew (12.1 px per line at 0.119 px/mil, 10 pt Times New Roman = 90.3 mil em),
# so it is calibrated for Times New Roman; every result carries the numbers used.
LINE_PITCH_EM = 1.13
# Over the box by no more than this share still counts as "tight", not overflow
TIGHT = 1.015
# Margin Altium effectively leaves inside a note when it clips, measured on one it drew
DEFAULT_MARGIN_MIL = 5.0


def _lines(text: str) -> List[str]:
    """Altium stores a line break in a text frame or note as ~1."""
    return text.replace("\r\n", "\n").replace("~1", "\n").split("\n")


def _wrap(lines: List[str], width_of, avail: float, wrap: bool):
    """(wrapped lines, widest line in mil). A word wider than avail stays whole."""
    out = []
    for line in lines:
        if not wrap or width_of(line) <= avail:
            out.append(line)
            continue
        current = ""
        for word in line.split(" "):
            trial = word if not current else current + " " + word
            if current and width_of(trial) > avail:
                out.append(current)
                current = word
            else:
                current = trial
        out.append(current)
    return out, max((width_of(l) for l in out), default=0.0)


def fit_box(sheet: Sheet, text: str, width: float, height: float, font=1, margin: float = DEFAULT_MARGIN_MIL,
            wrap: bool = True) -> Dict:
    """Does `text` (~1 or newlines break lines) fit a box width x height mil?"""
    avail_w = width - 2 * margin
    avail_h = height - 2 * margin
    _, em = sheet.text_size("M", font)
    width_of = lambda s: sheet.text_size(s, font)[0] if s else 0.0
    wrapped, widest = _wrap(_lines(text), width_of, avail_w, wrap)
    need_h = len(wrapped) * em * LINE_PITCH_EM
    over = max(widest / avail_w if avail_w > 0 else 9.9, need_h / avail_h if avail_h > 0 else 9.9)
    status = "fits" if over <= 1.0 + 0.5 / max(avail_h, 1) else "tight" if over <= TIGHT else "overflow"
    return {"fits": status == "fits", "status": status, "lines": len(wrapped),
            "text_width_mil": round(widest, 1), "text_height_mil": round(need_h, 1),
            "box_width_mil": round(width, 1), "box_height_mil": round(height, 1),
            "margin_mil": round(margin, 1), "wrapped": wrap}


def fit(sheet: Sheet, rec: Dict) -> Dict:
    """Does the text of a note or text frame fit its box? Numbers in mil."""
    x1, y1 = coord(rec, "LOCATION.X"), coord(rec, "LOCATION.Y")
    x2, y2 = coord(rec, "CORNER.X"), coord(rec, "CORNER.Y")
    # TEXTMARGIN is stored in 10 mil units like positions, but Altium clips as
    # if it were about 5 mil (measured on a note it drew), so the file's own
    # value is not used; frames store none
    margin = DEFAULT_MARGIN_MIL if float(rec.get("TEXTMARGIN", 0) or 0) > 0 else 0.0
    result = fit_box(sheet, rec.get("TEXT", ""), abs(x2 - x1), abs(y2 - y1), rec.get("FONTID", 1), margin,
                     rec.get("WORDWRAP") == "T")
    result["clipped_to_box"] = rec.get("CLIPTORECT") == "T"
    return result


def check_note_ops(sheet_path, operations, unit: str = "mil") -> List[str]:
    """Problems with the add_note / edit_note operations: text that would not
    fit its box (Altium clips it), or an edited note not found in the saved
    sheet. Fonts and the current note come from the SAVED file."""
    per_mil = 1.0 if unit == "mil" else 1.0 / 0.0254        # unit -> mil
    notes = [op for op in operations if isinstance(op, dict) and op.get("op") in ("add_note", "edit_note")
             and not op.get("allow_overflow")]
    if not notes:
        return []
    records, additional = read_schdoc_streams(sheet_path)
    sheet = Sheet(records, additional)
    saved = [r for r in records if r and r.get("RECORD") == "209" and "OWNERINDEX" not in r]
    problems = []
    for n, op in enumerate(operations, 1):
        if op not in notes:
            continue
        try:
            if op["op"] == "add_note":
                text, w, h, font = op["text"], float(op["width"]) * per_mil, float(op["height"]) * per_mil, \
                    op.get("font_id", 1)
            else:
                cur = next((r for r in saved if abs(coord(r, "LOCATION.X") - float(op["x"]) * per_mil) <= 1.0
                            and abs(coord(r, "LOCATION.Y") - float(op["y"]) * per_mil) <= 1.0), None)
                if cur is None:
                    problems.append(f"operation {n}: no note at that point in the saved sheet (save it first, or "
                                    f"pass allow_overflow to skip the fit check)")
                    continue
                text = op["text"] if op.get("text") else cur.get("TEXT", "")
                w = float(op["width"]) * per_mil if op.get("width") is not None else \
                    abs(coord(cur, "CORNER.X") - coord(cur, "LOCATION.X"))
                h = float(op["height"]) * per_mil if op.get("height") is not None else \
                    abs(coord(cur, "CORNER.Y") - coord(cur, "LOCATION.Y"))
                font = cur.get("FONTID", 1)
                if op.get("text") is None and op.get("width") is None and op.get("height") is None:
                    continue
        except (KeyError, TypeError, ValueError):
            continue                # malformed: the encoder reports it
        result = fit_box(sheet, text.replace("\n", "~1"), w, h, font)
        if result["status"] == "overflow":
            problems.append(f"operation {n}: the text needs {result['text_height_mil']} x "
                            f"{result['text_width_mil']} mil ({result['lines']} lines) but the box is "
                            f"{result['box_height_mil']} x {result['box_width_mil']} mil; Altium would cut it "
                            f"off. Make the box larger, or pass allow_overflow")
    return problems


def read_sheet_text(path) -> List[Dict]:
    records, additional = read_schdoc_streams(path)
    sheet = Sheet(records, additional)
    out = []
    for rec in records:
        kind = KINDS.get(rec.get("RECORD")) if rec else None
        # A record with an owner belongs to a part, the sheet template or a
        # sheet symbol; only the sheet's own text is listed
        if not kind or "OWNERINDEX" in rec:
            continue
        text = rec.get("TEXT", "")
        item = {"sheet": Path(path).name, "kind": kind, "id": rec.get("UNIQUEID", ""), "text": text.replace("~1", "\n"),
                "x_mil": round(coord(rec, "LOCATION.X"), 1), "y_mil": round(coord(rec, "LOCATION.Y"), 1),
                "font_id": int(rec.get("FONTID", 1) or 1), "hidden": rec.get("ISHIDDEN") == "T"}
        if kind == "label":
            w, h = sheet.text_size(text, item["font_id"]) if text else (0.0, 0.0)
            item.update(text_width_mil=round(w, 1), text_height_mil=round(h, 1),
                        orientation=int(rec.get("ORIENTATION", 0) or 0))
        else:
            item["corner_x_mil"] = round(coord(rec, "CORNER.X"), 1)
            item["corner_y_mil"] = round(coord(rec, "CORNER.Y"), 1)
            item["fit"] = fit(sheet, rec)
            if rec.get("AUTHOR"):
                item["author"] = rec["AUTHOR"]
        out.append(item)
    return out


def select(items: List[Dict], kinds: Optional[List[str]] = None, text: str = "", sheet: str = "",
           problems_only: bool = False) -> List[Dict]:
    out = []
    for it in items:
        if kinds and it["kind"] not in kinds:
            continue
        if text and not fnmatch.fnmatchcase(it["text"].lower(), f"*{text.lower()}*" if "*" not in text else text.lower()):
            continue
        if sheet and not fnmatch.fnmatchcase(it["sheet"].lower(), sheet.lower()):
            continue
        if problems_only and it.get("fit", {}).get("fits", True):
            continue
        out.append(it)
    return out
