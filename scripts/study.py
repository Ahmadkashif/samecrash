"""The final score on the seven set-aside programs. Meant to run once, after study/frozen.sha256 was written.
With the word "design" it scores the design programs instead."""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from samecrash.group import piles
from samecrash.report import read
from score import score

which = "design" if "design" in sys.argv else "aside"
G = defaultdict(list)
for line in open(ROOT / f"data/{which}.jsonl"):
    r = json.loads(line)
    raw = tuple(re.findall(r"^\s*#\d+ 0x\w+ in (\S+)", re.split(r"\n\s*\n", r["text"][r["text"].find("#0"):])[0], re.M))
    G[r["program"]].append((r["bug"], raw, read(r["name"], r["text"])))
WAYS = {"samecrash": lambda R, C: piles(C), "top_cleaned": lambda R, C: [c.calls[:1] for c in C], "kind_and_top_cleaned": lambda R, C: [(c.kind, c.calls[:1]) for c in C],
        "top_as_printed": lambda R, C: [r[:1] for r in R], "top3_as_printed": lambda R, C: [r[:3] for r in R]}
out = {"programs": {}, "mean": {}, "mean_more_than_one_bug": {}}
for p, v in sorted(G.items()):
    bad = sum(c is None for *_, c in v)
    v = [x for x in v if x[2]]
    out["programs"][p] = {"reports": len(v), "unreadable": bad, "bugs": len({b for b, *_ in v}), "kinds_of_call_list": len({r for _, r, _ in v}),
                          **{n: {k: round(x, 3) for k, x in score([b for b, *_ in v], f([r for _, r, _ in v], [c for *_, c in v])).items()} for n, f in WAYS.items()}}
for name, keep in (("mean", lambda s: True), ("mean_more_than_one_bug", lambda s: s["bugs"] > 1)):
    S = [s for s in out["programs"].values() if keep(s)]
    out[name] = {"programs": len(S), **{n: {k: round(sum(s[n][k] for s in S) / len(S), 3) for k in ("right", "found", "both")} | {"piles": sum(s[n]["piles"] for s in S), "bugs": sum(s["bugs"] for s in S)} for n in WAYS}}
if which == "aside":
    (ROOT / "src/samecrash/data/result.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
