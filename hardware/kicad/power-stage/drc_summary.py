"""Summarises KiCad's DRC report and fails on anything that is not on the reviewed list.

Reviewed, expected items (each with its reason) are listed in EXPECTED; anything else, and any error, fails the build.
"""
import re
import sys
from collections import Counter
from pathlib import Path

EXPECTED = {
    # Only while KiCad is run from the disk image without its library table (not installed): goes away when installed.
    ("lib_footprint_issues", "does not include the footprint library"): "global KiCad library table not written yet: KiCad writes it the first time it is opened",
    # Power board: the relay's normally-closed contact has two pins, both numbered 12, joined inside the relay. Nothing on
    # the board uses that contact, so no mains copper is added just to join them.
    ("unconnected_items", "Missing connection between items"): "K1 pin 12 (twice): the unused NC contact, joined inside the relay",
}
ONLY = {"unconnected_items": "K1"}  # an expected kind that is accepted only for these parts


def main():
    text = Path(sys.argv[1]).read_text()
    text = text.split("** Ignored checks **")[0]
    items = re.findall(r"^\[(\w+)\]: (.*)\n\s+(?:Rule: .*; |Local override; )?(\w+)((?:\n\s+@.*)*)", text, re.M)
    counts, unexpected = Counter(), []
    for kind, msg, sev, where in items:
        why = next((w for (k, m), w in EXPECTED.items() if k == kind and m in msg), None)
        if why and kind in ONLY and not all(f" of {ONLY[kind]}" in line for line in where.strip().splitlines()):
            why = None
        counts[(kind, why or "UNEXPECTED")] += 1
        if not why:
            unexpected.append(f"{sev}: [{kind}] {msg}")
    unconnected = re.search(r"Found (\d+) unconnected pads", text)
    parity = re.search(r"Found (\d+) Footprint errors", text)
    for (kind, why), n in sorted(counts.items()):
        print(f"  {n:3d} {kind}: {why}")
    print(f"  unconnected items: {unconnected.group(1) if unconnected else '?'}; schematic parity issues: {parity.group(1) if parity else '?'}")
    for u in unexpected:
        print("  ", u)
    if unexpected:
        sys.exit("DRC: items to fix (above)")
    print("DRC: clean apart from the reviewed items above")


if __name__ == "__main__":
    main()
