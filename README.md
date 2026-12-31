# samecrash

A fuzzer can leave you with thousands of crash reports that come from a handful of bugs. samecrash reads AddressSanitizer reports and puts the ones that look like the same bug in one pile, so you can open one report per pile.

![Real crash reports in piles, coloured by the real bug](demo/screenshot.png)

**Know this first:** on programs it had not seen, it did not beat a one-line rule, "same first function in the report means same bug". See the results below.

## Quick start

```sh
uv run samecrash demo              # 120 real reports, writes demo/index.html
uv run samecrash my-crash-logs/    # files or folders
uv run samecrash logs/ --json
```

Each pile shows how many crashes it has, where they stopped, the calls they all share, and one report to start with. A file may hold several reports.

## How it works

1. It reads the list of calls at the top of each report. Calls that only noticed the crash (`malloc`, `memcpy`, the sanitizer's own) or started the program are left out, and so are system libraries.
2. It compares the lists. Shared calls count more when they sit near the crash and when few other crashes go through them. The same top function counts most, and the same caller counts a little.
3. It joins the two most alike piles, again and again, until no two are alike enough.

No language model, no training, and no dependencies. Nothing leaves your machine.

## Measured results

The data has 14 fuzzed programs with the real bug behind each crash. Seven programs were used to design the tool. The other seven were set aside, the code was frozen (`study/frozen.sha256`), and they were scored once: 24 bugs, 5,584 reports, at most 300 per bug.

| Way of grouping | Pairs put together that share a bug | Pairs of one bug put together | Both in one | Piles |
|---|---|---|---|---|
| Same first call, as printed | 92.0% | 96.7% | 94.0% | 35 |
| **samecrash** | 91.4% | 96.7% | 93.6% | 32 |
| Same first call, after cleaning | 92.0% | 92.8% | 91.8% | 35 |
| Same kind of error and first call, after cleaning | 91.1% | 88.9% | 89.3% | 41 |
| Same first three calls | 93.0% | 84.7% | 87.7% | 46 |

These are means over the seven programs. "Both in one" is the harmonic mean of the first two columns, worked out per program.

- On the seven design programs it scored 89.2% against 86.3% for the first call as printed. That lead did not hold on the programs set aside.
- It does beat grouping by the first three calls, which leaves more piles.
- Three of the seven programs set aside have only one bug, so nothing can be put together wrongly there. On the other four, samecrash got 88.9% and the first call 89.5%.
- Its worst programs were `xmllint` (75.0%) and `tiffcp` (80.4%).

## Limits

- Two bugs that crash in the same function go in one pile. The demo shows two such mixed piles.
- One bug that breaks memory can crash in many places. In PHP's exif reader (a design program), one bug ended up in four piles.
- The piles depend on the other reports given, because rare calls count more.
- AddressSanitizer reports only, and mostly C and C++. Reports without function names give poor piles.
- 14 programs are few. Several are related: three set-aside programs use the poppler library, and one design program does too.
- Reports with no call list are skipped. In the set-aside data that was 7 of 5,591.

## Data

The reports come from the GPTrace artifact on Zenodo. 120 of them are in this repository for the demo. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Repeat the study

```sh
mkdir -p data && curl -L -o data/data_sources.tar.gz "https://zenodo.org/api/records/18708473/files/data_sources.tar.gz/content"
tar tzf data/data_sources.tar.gz > data/list.txt
python3 scripts/data.py && python3 scripts/study.py
```

MIT licence for the code.
