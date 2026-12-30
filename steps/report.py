"""Turn saved run records into one table: python report.py <folder> ..."""

import json
import sys
from pathlib import Path


def covered(record: dict) -> str:
    changed = record["changed"]["functions"]
    written = record["writeup"]["functions"] if record["writeup"] else []
    named = {f"{f['path']}::{f['function']}" for f in written}
    return f"{sum(name in named for name in changed)}/{len(changed)}"


print("| Folder | Branch | Stop | Steps | Calls (errors) | USD | Covered | Fixed |")
print("|---|---|---|---|---|---|---|---|")
for name in sys.argv[1:]:
    for path in sorted(Path(name).glob("*.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        if "corrections" in r:
            print(f"| {Path(name).name} | {r['branch']} | {r['stop_reason']} | {r['steps']} "
                  f"| {r['tool_calls']} ({r['tool_errors']}) | {r['cost_usd']:.5f} "
                  f"| {covered(r)} | {len(r['corrections'])} |")