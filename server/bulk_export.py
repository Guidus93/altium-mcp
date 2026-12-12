"""Write the reply of the bridge command export_project_data to CSV files.

Altium is read once (one compile, each property once) and everything else
happens here, on files, so a reviewer can reopen the data as often as needed
without costing Altium any more memory.
"""
import csv
import fnmatch
from pathlib import Path
from typing import Dict, List, Optional

FIXED = ["designator", "comment", "footprint", "library_reference", "sheet", "unique_id"]


def _wanted(value: str, patterns: Optional[List[str]]) -> bool:
    return not patterns or any(fnmatch.fnmatchcase(value.lower(), p.lower()) for p in patterns)


def write_export(data: Dict, out_dir, designators: Optional[List[str]] = None, sheet: str = "",
                 part_number: str = "", part_number_parameter: str = "MPN") -> Dict:
    """Write components.csv, pins.csv and variants.csv under out_dir; return a summary.

    The filters only choose what is written: Altium has read everything
    either way. part_number matches the parameter part_number_parameter
    (wildcards, case ignored).
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    variants = data.get("variants", [])
    status = {v["name"]: {d: k for d, k in v["variations"]} for v in variants}

    rows, param_names = [], set()
    for item in data.get("components", []):
        row = dict(zip(FIXED, item[:6]))
        params = {n: v for n, v in (item[6] if len(item) > 6 else [])}
        if not _wanted(row["designator"], designators):
            continue
        if sheet and not fnmatch.fnmatchcase(row["sheet"].lower(), sheet.lower()):
            continue
        if part_number and not fnmatch.fnmatchcase(params.get(part_number_parameter, "").lower(),
                                                   part_number.lower()):
            continue
        param_names.update(params)
        for name, per in status.items():
            row[f"variant: {name}"] = per.get(row["designator"], "fitted")
        row.update({f"param: {n}": v for n, v in params.items()})
        rows.append(row)
    kept = {r["designator"] for r in rows}

    columns = FIXED + [f"variant: {n}" for n in status] + [f"param: {n}" for n in sorted(param_names)]
    with open(out / "components.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=columns, restval="")
        w.writeheader()
        w.writerows(rows)

    pins = [p for p in data.get("pins", []) if p[0] in kept]
    with open(out / "pins.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["designator", "pin", "pin_name", "net", "sheet"])
        w.writerows(pins)

    with open(out / "variants.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["variant", "designator", "kind"])
        for v in variants:
            w.writerows([v["name"], d, k] for d, k in v["variations"])

    return {"components_file": str(out / "components.csv"), "components": len(rows),
            "pins_file": str(out / "pins.csv"), "pins": len(pins),
            "variants_file": str(out / "variants.csv"), "variants": len(variants),
            "nets": len({p[3] for p in pins if p[3]}),
            "project_components_total": len(data.get("components", []))}
