import json
import re
from pathlib import Path

import pytest

from samecrash.cli import gather, main, split
from samecrash.group import piles
from samecrash.report import function, read

ROOT = Path(__file__).parent.parent
HEAD = "==1==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x1 at pc 0x2\nREAD of size 1 at 0x1 thread T0\n"


def text(*calls, head=HEAD):
    return head + "".join(f"    #{n} 0x{n + 1:x} in {c} /src/a.c:{n + 1}:2\n" for n, c in enumerate(calls))


def crash(name, *calls):
    return read(name, text(*calls))


# C1: the list of calls is read and cleaned
def test_plumbing_and_system_calls_are_left_out():
    t = HEAD + """    #0 0x1 in __interceptor_memcpy (/bin/app+0x1)
    #1 0x2 in my_realloc /src/mem.c:3:1
    #2 0x3 in parse(char const*, int) const /src/libtiff/parse.c:9:4
    #3 0x4  (/lib/i386-linux-gnu/libc.so.6+0x21518)
    #4 0x5 in main /src/main.c:1:1
"""
    c = read("x", t)
    assert c.calls == ("parse",)
    assert c.places == ("parse.c:9:4",)
    assert c.kind == "heap-buffer-overflow"


def test_only_the_first_list_is_the_crash():
    c = read("x", text("bad", "caller") + "\nallocated by thread T0 here:\n    #0 0x1 in malloc (/bin/a+0x1)\n    #1 0x2 in maker /src/a.c:5:5\n")
    assert c.calls == ("bad", "caller") and c.made == ("maker",)


@pytest.mark.parametrize("full,bare", [
    ("Gfx::go(bool)", "Gfx::go"), ("A::b(int) const", "A::b"), ("(anonymous namespace)::f(int)", "f"),
    ("void run<std::vector<int> >(int)", "run"), ("plain", "plain")])
def test_function_names(full, bare):
    assert function(full) == bare


def test_a_function_that_calls_itself_counts_once():
    assert crash("x", "walk", "walk", "walk", "top").calls == ("walk", "top")


# C2: piles
def test_same_function_through_other_callers_is_one_pile():
    assert piles([crash("a", "bad", "one", "open_it"), crash("b", "bad", "two", "open_it")]) == [1, 1]


def test_unrelated_crashes_stay_apart_even_with_a_shared_start():
    a, b = crash("a", "bad", "read_a", "open_it"), crash("b", "worse", "read_b", "open_it")
    assert len(set(piles([a, b, a]))) == 2


def test_order_of_reports_does_not_change_the_piles():
    rows = [json.loads(line) for line in (ROOT / "src/samecrash/data/sample.jsonl").read_text().splitlines()]
    crashes = [read(r["name"], r["text"]) for r in rows]
    sets = lambda cs: {frozenset(c.name for c, p in zip(cs, piles(cs)) if p == n) for n in set(piles(cs))}
    assert sets(crashes) == sets(crashes[::-1])


# Hard case: one function, two bugs. The list of calls can't tell them apart, and the tool does not pretend to.
def test_two_bugs_in_one_function_are_put_together():
    rows = [json.loads(line) for line in (ROOT / "src/samecrash/data/sample.jsonl").read_text().splitlines()]
    mine = [r for r in rows if r["program"] == "soxwav__sox"]
    p = piles([read(r["name"], r["text"]) for r in mine])
    assert any(len({r["bug"] for r, n in zip(mine, p) if n == k}) > 1 for k in set(p))


# C3: files, folders and bad input
def test_one_file_can_hold_many_reports(tmp_path):
    (tmp_path / "log.txt").write_text("noise\n" + text("a", "b") + "\n" + text("c", "d"))
    (tmp_path / "other.txt").write_text("nothing here")
    crashes, none = gather([tmp_path])
    assert [c.calls[0] for c in crashes] == ["a", "c"] and len(none) == 1


def test_no_reports_is_an_error(tmp_path, capsys):
    (tmp_path / "x.txt").write_text("hello")
    assert main([str(tmp_path)]) == 2 and "no crash reports" in capsys.readouterr().err
    assert main([str(tmp_path / "gone")]) == 2


def test_a_report_without_a_list_is_skipped():
    assert split("x", "==1==ERROR: AddressSanitizer: allocator is out of memory trying to allocate 0x1 bytes\n") == []


def test_json(tmp_path, capsys):
    (tmp_path / "x.txt").write_text(text("a", "b"))
    assert main([str(tmp_path), "--json"]) == 0
    d = json.loads(capsys.readouterr().out)
    assert d[0]["shared"] == ["a", "b"] and len(d[0]["crashes"]) == 1


# C4 and C5: the demo and the written numbers
def test_demo_page_stands_alone(tmp_path, capsys):
    assert main(["demo", "--out", str(tmp_path / "p.html")]) == 0
    page = (tmp_path / "p.html").read_text()
    assert not re.search(r'(?:src|href)="|https?://|@import', page)
    assert "mixes 2 real bugs" in page


def test_readme_numbers_match_the_recorded_result():
    readme = (ROOT / "README.md").read_text()
    m = json.loads((ROOT / "src/samecrash/data/result.json").read_text())["mean"]
    for way in ("samecrash", "top_as_printed", "top_cleaned", "kind_and_top_cleaned", "top3_as_printed"):
        row = " | ".join(f"{100 * m[way][k]:.1f}%" for k in ("right", "found", "both")) + f" | {m[way]['piles']} |"
        assert row in readme, way
