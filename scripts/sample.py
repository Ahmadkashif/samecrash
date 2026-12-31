"""Pick the real reports for the demo: 60 each from two design programs, without the memory dump at the end."""
import json
import random
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
G = defaultdict(list)
for line in open(ROOT / "data/design.jsonl"):
    r = json.loads(line)
    if r["program"] in ("freetype__char2svg", "soxwav__sox"):
        G[r["program"], r["bug"]].append(r)
with open(ROOT / "src/samecrash/data/sample.jsonl", "w") as f:
    for p in ("freetype__char2svg", "soxwav__sox"):
        rnd, bugs = random.Random(54), {b: v for (q, b), v in sorted(G.items()) if q == p}
        for v in bugs.values():
            rnd.shuffle(v)
        take = []
        while len(take) < 60:
            for b in bugs:
                if bugs[b] and len(take) < 60:
                    take.append(bugs[b].pop())
        for r in take:
            text = re.sub(r"/home/[^/\s]+/", "/home/user/", r["text"].split("SUMMARY:")[0]).rstrip() + "\n"
            f.write(json.dumps({"program": p, "bug": r["bug"], "name": r["name"], "text": text}) + "\n")
