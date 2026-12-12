"""Group the naming objects of each flattened net (reply of export_net_sources)
and flag the ones a reviewer should look at.

A repeated sheet puts one copy of each of its objects into the flattened
design per instance. Copies with the same kind, text, sheet and position are
collapsed into one source with `instances` set to their number.

Flags:
  alias      the net is named by more than one distinct label or power port text:
             Altium picked one.
  port_renamed
             a port or sheet entry carries a different text than the net, i.e.
             the net has another name on the child sheet.
  shared_by_instances
             the same object of a repeated sheet lands on this net in several
             instances. For a power port that is what global means: the
             channels are joined through it. Intended for GND, a bug for a
             per-channel rail.
"""
import fnmatch
from collections import Counter, defaultdict
from typing import Dict, List, Optional

KINDS = ("net_label", "power_port", "port", "sheet_entry")


def group(data: Dict) -> List[Dict]:
    """One entry per net: {net, pins, sources[], flags[]}; nets without a naming
    object (auto-named) have no sources."""
    by_net: Dict[str, Counter] = defaultdict(Counter)
    for net, kind, text, sheet, x, y in data.get("sources", []):
        by_net[net][(kind, text, sheet, x, y)] += 1
    out = []
    for net, pins in data.get("nets", []):
        sources = [{"kind": k, "text": t, "sheet": sh, "x_mil": x, "y_mil": y, **({"instances": n} if n > 1 else {})}
                   for (k, t, sh, x, y), n in by_net.get(net, {}).items()]
        flags = []
        if len({s["text"] for s in sources if s["kind"] in ("net_label", "power_port")}) > 1:
            flags.append("alias")
        if any(s["kind"] in ("port", "sheet_entry") and s["text"] != net for s in sources):
            flags.append("port_renamed")
        shared = {}
        for s in sources:
            if s.get("instances"):
                key = (s["kind"], s["text"], s["sheet"])
                shared[key] = max(shared.get(key, 0), s["instances"])
        for (kind, text, sheet), n in shared.items():
            flags.append(f"shared_by_instances: {kind} '{text}' on {sheet} lands on this net in {n} instances")
        out.append({"net": net, "pins": pins, "sources": sources, "flags": flags})
    return out


def select(nets: List[Dict], net: Optional[List[str]] = None, kind: str = "", sheet: str = "",
           flagged_only: bool = False, named_only: bool = False) -> List[Dict]:
    """Filter by net pattern (wildcards, case ignored), by the kind or sheet of a
    source (which also trims each net's sources to the matching ones)."""
    out = []
    for n in nets:
        if net and not any(fnmatch.fnmatchcase(n["net"].lower(), p.lower()) for p in net):
            continue
        sources = [s for s in n["sources"] if (not kind or s["kind"] == kind)
                   and (not sheet or fnmatch.fnmatchcase(s["sheet"].lower(), sheet.lower()))]
        if (kind or sheet) and not sources:
            continue
        if flagged_only and not n["flags"]:
            continue
        if named_only and not n["sources"]:
            continue
        out.append({**n, "sources": sources})
    return out
