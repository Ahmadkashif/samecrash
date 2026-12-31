"""samecrash: put crash reports that come from the same bug in one pile."""
import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .group import CUT, piles
from .report import read

START = re.compile(r"^(?==+\d+=+\s*ERROR: \w+Sanitizer)", re.M)


@dataclass
class Pile:
    number: int
    crashes: list
    example: object          # the most typical crash
    shared: list[str]        # calls that every crash in the pile goes through
    tops: list               # the function each crash stopped in, with counts


def gather(paths):
    """Every report in the files and folders given. A file may hold several. Returns the crashes and the names that held none."""
    files = []
    for p in map(Path, paths):
        if p.is_dir():
            files += sorted(q for q in p.rglob("*") if q.is_file())
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(f"{p}: no such file or folder")
    crashes, none = [], []
    for f in files:
        got = split(str(f), f.read_text(encoding="utf-8", errors="replace"))
        crashes += got
        if not got:
            none.append(str(f))
    return crashes, none


def split(name, text):
    parts = [p for p in START.split(text) if "Sanitizer" in p]
    got = [c for n, p in enumerate(parts, 1) if (c := read(name if len(parts) == 1 else f"{name}:{n}", p))]
    return got


def describe(crashes, cut=CUT):
    by = {}
    for c, n in zip(crashes, piles(crashes, cut)):
        by.setdefault(n, []).append(c)
    out = []
    for n, cs in sorted(by.items()):
        usual = Counter(c.calls for c in cs).most_common(1)[0][0]
        example = next(c for c in cs if c.calls == usual)
        out.append(Pile(n, cs, example, [f for f in example.calls if all(f in c.calls for c in cs)], Counter(c.calls[0] if c.calls else "(no named call)" for c in cs).most_common()))
    return out


def show(p):
    kinds = ", ".join(f"{k} {n}" for k, n in Counter(c.kind for c in p.crashes).most_common(3))
    e = p.example
    lines = [f"Pile {p.number}: {len(p.crashes)} crash{'es' if len(p.crashes) > 1 else ''}  ({kinds})",
             "  stopped in   " + ", ".join(f"{f} {n}" for f, n in p.tops[:4]) + (f" and {len(p.tops) - 4} more" if len(p.tops) > 4 else ""),
             "  all share    " + (" < ".join(p.shared[:5]) or "no single call"),
             f"  start with   {e.name}" + (f"  at {e.places[0]}" if e.places else "")]
    return "\n".join(lines)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["demo"]:
        from .page import demo
        return demo(argv[1:])
    ap = argparse.ArgumentParser(prog="samecrash", description=__doc__, epilog="'samecrash demo' runs on 120 real reports.")
    ap.add_argument("paths", nargs="+", help="files or folders with AddressSanitizer reports")
    ap.add_argument("--cut", type=float, default=CUT, help=f"how alike piles must be to be joined, 0 to 1 (default {CUT})")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not 0 < a.cut <= 1:
        ap.error("--cut must be above 0 and at most 1")
    try:
        crashes, none = gather(a.paths)
    except OSError as e:
        print(e, file=sys.stderr)
        return 2
    if none:
        print(f"{len(none)} file{'s' if len(none) > 1 else ''} without a readable report, such as {none[0]}", file=sys.stderr)
    if not crashes:
        print("no crash reports found", file=sys.stderr)
        return 2
    found = describe(crashes, a.cut)
    if a.json:
        print(json.dumps([{"pile": p.number, "example": p.example.name, "shared": p.shared, "stopped_in": dict(p.tops), "crashes": [c.name for c in p.crashes]} for p in found], indent=1))
    else:
        print(f"{len(crashes)} crashes in {len(found)} piles\n\n" + "\n\n".join(map(show, found)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
