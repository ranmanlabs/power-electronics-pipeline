"""Summarises KiCad's DRC report and fails on anything that is not on the reviewed list.

Reviewed, expected items (each with its reason) are listed in EXPECTED; anything else, and any error, fails the build.
"""
import re
import sys
from collections import Counter
from pathlib import Path

EXPECTED = {
    # T1 has no footprint in the schematic until its core is chosen; the board carries a 4-pin placeholder.
    ("footprint_symbol_mismatch", "T_placeholder_4pin"): "T1 placeholder until the transformer is designed",
    # Only while KiCad is run from the disk image without its library table (not installed): goes away when installed.
    ("lib_footprint_issues", "does not include the footprint library"): "KiCad library table not configured on this machine",
}


def main():
    text = Path(sys.argv[1]).read_text()
    text = text.split("** Ignored checks **")[0]
    items = re.findall(r"^\[(\w+)\]: (.*)\n\s+(?:Rule: .*; |Local override; )?(\w+)", text, re.M)
    counts, unexpected = Counter(), []
    for kind, msg, sev in items:
        why = next((w for (k, m), w in EXPECTED.items() if k == kind and m in msg), None)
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
    if unexpected or (unconnected and unconnected.group(1) != "0"):
        sys.exit("DRC: items to fix (above)")
    print("DRC: clean apart from the reviewed items above")


if __name__ == "__main__":
    main()
