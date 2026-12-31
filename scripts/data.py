"""Take a fixed random sample of crash reports from the archive: at most 300 per bug and program.

Only the text reports are read. The input files that caused the crashes are not in this archive and are not used.
The seven programs that were looked at while choosing this project are for design. The other seven are set aside.
"""
import json
import random
import tarfile
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
MOST = 300
DESIGN = ["freetype__char2svg", "soxmp3__sox", "openssl__x509", "poppler__pdf_fuzzer", "soxwav__sox", "php__exif", "libtiff__tiff2pdf"]


def main():
    pile = defaultdict(list)
    for line in open(DATA / "list.txt"):          # made with: tar tzf data_sources.tar.gz
        p = line.rstrip("\n").split("/")
        if len(p) == 5 and p[2] == "asan_logs" and p[4]:
            pile[p[1], p[3]].append(line.rstrip("\n"))
    want = set()
    for k in sorted(pile):
        want |= set(random.Random("/".join(k)).sample(sorted(pile[k]), min(MOST, len(pile[k]))))
    out = {n: open(DATA / f"{n}.jsonl", "w") for n in ("design", "aside")}
    with tarfile.open(DATA / "data_sources.tar.gz", "r|gz") as t:
        for m in t:
            if m.name in want and m.isfile():
                p = m.name.split("/")
                text = t.extractfile(m).read().decode("utf-8", "replace")
                out["design" if p[1] in DESIGN else "aside"].write(json.dumps({"program": p[1], "bug": p[3], "name": p[4], "of": len(pile[p[1], p[3]]), "text": text}) + "\n")
                want.discard(m.name)
    print("missing", len(want))


if __name__ == "__main__":
    main()
