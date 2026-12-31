"""The demo: 120 real crash reports from two programs, sorted into piles, on one page."""
import argparse
import json
from collections import Counter
from html import escape
from importlib.resources import files
from pathlib import Path

from .cli import describe, show, split

INKS = ["#e4572e", "#2e86ab", "#f3a712", "#5b8e3e", "#8d5a97", "#3c3c3c"]
CSS = """
:root{--paper:#dfe5e1;--ink:#14231d;--dim:#4c5f56;--rule:#a9b8b0;--slab:#f3f6f4}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 "Helvetica Neue",Arial,sans-serif}
main{max-width:1060px;margin:auto;padding:36px 20px 70px}h1{font-size:64px;line-height:1;letter-spacing:-.05em;margin:0 0 14px}h2{font-size:27px;letter-spacing:-.02em;margin:56px 0 6px}
.lead{font-size:20px;max-width:640px;margin:0 0 14px}p{max-width:700px;margin:8px 0}.dim{color:var(--dim);font-size:15px}
.pile{display:grid;grid-template-columns:64px 190px minmax(0,1fr);gap:0 22px;border-top:2px solid var(--ink);padding:14px 0 26px;align-items:end}
.count{font-size:46px;font-weight:700;line-height:.9;letter-spacing:-.05em;align-self:start}.slips{align-self:end}
.slips i{display:block;height:6px;margin-top:2px;border-radius:1px}.calls{list-style:none;margin:0;padding:0;font:14px/1.35 ui-monospace,Menlo,Consolas,monospace;align-self:start}
.calls li{padding:4px 9px;background:var(--slab);margin-bottom:2px;overflow-wrap:anywhere}.calls li:first-child{background:var(--ink);color:#fff}.calls li.own{background:none;border:1px dashed var(--rule);color:var(--dim)}
.what{font-size:15px;margin:0 0 8px}.wrong{font-weight:700}.key{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px;margin:12px 0 18px}.key i{display:inline-block;width:20px;height:7px;margin-right:6px;vertical-align:middle}
table{border-collapse:collapse;width:100%;font-size:15px;margin-top:14px}th,td{text-align:left;padding:7px 10px 7px 0;border-bottom:1px solid var(--rule)}td:nth-child(n+2),th:nth-child(n+2){text-align:right;font-variant-numeric:tabular-nums}.me td{font-weight:700}
@media(max-width:640px){.pile{grid-template-columns:52px minmax(0,1fr);row-gap:12px}.pile>div:last-child{grid-column:1/-1}h1{font-size:48px}table{font-size:14px}}
"""
PROGRAMS = {"freetype__char2svg": ("FreeType, a font reader", "Six real bugs."), "soxwav__sox": ("SoX, a sound tool", "Five real bugs. This one is harder, and the piles are not all right.")}
WAYS = {"top_as_printed": "Same first call, as printed", "samecrash": "samecrash", "top_cleaned": "Same first call, after cleaning", "kind_and_top_cleaned": "Same kind and first call, after cleaning", "top3_as_printed": "Same first three calls"}


def tidy(f):
    return f.removeprefix("?") + (" (no name in the report)" if f.startswith("?") else "")


def pile(p, bug, ink):
    real = Counter(bug[c.name] for c in p.crashes)
    slips = "".join(f'<i style="background:{ink[b]}"></i>' for b, n in real.most_common() for _ in range(n))
    kinds = ", ".join(k for k, _ in Counter(c.kind for c in p.crashes).most_common(3))
    calls = "".join(f'<li class="{"" if f in p.shared else "own"}">{escape(tidy(f))}</li>' for f in p.example.calls[:6])
    note = "" if len(real) == 1 else f' <span class="wrong">This pile mixes {len(real)} real bugs.</span>'
    stops = f"Stopped in {len(p.tops)} different functions." if len(p.tops) > 1 else "All stopped in one function."
    return f'<section class="pile"><div class="count">{len(p.crashes)}</div><div class="slips">{slips}</div><div><p class="what">{escape(kinds)}. {stops}{note}</p><ol class="calls">{calls}</ol></div></section>'


def build(shown, r):
    body = ""
    for program, (piles, bug) in shown.items():
        ink = dict(zip(sorted(set(bug.values())), INKS))
        key = "".join(f'<span><i style="background:{c}"></i>real bug {n}</span>' for n, c in enumerate(ink.values(), 1))
        body += f'<h2>{PROGRAMS[program][0]}</h2><p>{len(bug)} crash reports, {len(piles)} piles. {PROGRAMS[program][1]}</p><div class="key">{key}</div>' + "".join(pile(p, bug, ink) for p in piles)
    m = r["mean"]
    rows = "".join(f'<tr class="{"me" if k == "samecrash" else ""}"><td>{n}</td>' + "".join(f"<td>{100 * m[k][x]:.1f}%</td>" for x in ("right", "found", "both")) + f'<td>{m[k]["piles"]}</td></tr>' for k, n in WAYS.items())
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>samecrash</title><style>{CSS}</style></head><body><main>
<h1>samecrash</h1><p class="lead">Thousands of crash reports can come from one bug. This puts the ones that belong together in one pile.</p>
<p class="dim">Each thin strip is one real crash report. Its colour is the real bug behind it, which the tool never sees. A good pile has one colour. The calls are listed with the crash at the top. Solid calls are shared by the whole pile, and dashed ones are not.</p>
{body}
<h2>Is it better than one simple rule?</h2>
<p><b>No.</b> On seven programs that were set aside ({m["samecrash"]["bugs"]} bugs, {sum(p["reports"] for p in r["programs"].values()):,} reports), grouping by the first call in the report does as well. samecrash gets there with fewer piles, and it beats the stricter rule of the same first three calls.</p>
<table><tr><th>Way of grouping</th><th>Pairs put together that share a bug</th><th>Pairs of one bug that were put together</th><th>Both in one</th><th>Piles</th></tr>{rows}</table>
<p class="dim">Mean over the seven programs. "Both in one" is the harmonic mean of the first two. The tool was tuned on seven other programs, two of which are shown above, and scored on these once.</p>
</main></body></html>"""


def demo(argv=()):
    ap = argparse.ArgumentParser(prog="samecrash demo")
    ap.add_argument("--out", default="demo/index.html")
    a = ap.parse_args(argv)
    data = files("samecrash").joinpath("data")
    rows = [json.loads(line) for line in data.joinpath("sample.jsonl").read_text().splitlines()]
    result = json.loads(data.joinpath("result.json").read_text())
    shown = {}
    for program in PROGRAMS:
        mine = [r for r in rows if r["program"] == program]
        bug = {r["name"]: r["bug"] for r in mine}
        found = describe([c for r in mine for c in split(r["name"], r["text"])])
        shown[program] = found, bug
        print(f"{PROGRAMS[program][0]}: {len(mine)} real crash reports, {len(found)} piles, {len(set(bug.values()))} real bugs\n")
        for p in found:
            real = len({bug[c.name] for c in p.crashes})
            print(show(p) + f"\n  in truth     {real} real bug{'s' if real > 1 else ''}\n")
    m = result["mean"]
    print("Recorded on seven programs set aside (right pairs and found pairs in one number):")
    for k, n in WAYS.items():
        print(f"  {n:<40} {100 * m[k]['both']:.1f}%  {m[k]['piles']} piles")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(shown, result))
    print(f"\nPage: {out}")
    return 0
