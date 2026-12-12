"""Write the reply of the bridge command get_eco_target (the board side) to CSV files.

Same idea as bulk_export: Altium is read once and the files are read as often
as needed. The board's own objects only: components, pads with their net,
component and net classes with one row per member, and rooms.
"""
import csv
from pathlib import Path
from typing import Dict

import eco_preview


def _write(path: Path, header, rows) -> int:
    rows = list(rows)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def write_export(data: Dict, out_dir) -> Dict:
    """Write components.csv, pads.csv, net_classes.csv, component_classes.csv
    and rooms.csv under out_dir; return a summary with the counts."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t = eco_preview.parse_target(data)
    comps = sorted(list(t["components"].values()) + t["unlinked"], key=lambda c: c["designator"])
    summary = {"board_path": data.get("board_path", "")}
    plan = {
        "components": (["designator", "footprint", "comment", "unique_id"],
                       [[c["designator"], c["footprint"], c["comment"], c["unique_id"]] for c in comps]),
        "pads": (["designator", "pad", "net"], [[d, p, n] for (d, p), n in sorted(t["pads"].items())]),
        "net_classes": (["class", "net"], [[c["name"], m] for c in t["net_classes"] for m in c["members"]]),
        "component_classes": (["class", "designator"],
                              [[c["name"], m] for c in t["component_classes"] for m in c["members"]]),
        "rooms": (["name", "scope"], [[r.get("name", ""), r.get("scope", "")] for r in t["rooms"]]),
    }
    for name, (header, rows) in plan.items():
        summary[f"{name}_file"] = str(out / f"{name}.csv")
        summary[name] = _write(out / f"{name}.csv", header, rows)
    summary["unlinked_components"] = len(t["unlinked"])
    return summary
