"""Read an AddressSanitizer report: what went wrong, and the lists of calls that led there."""
import re
from dataclasses import dataclass

FRAME = re.compile(r"^\s*#(\d+) 0x[0-9a-f]+\s*(?:in (.*?))?\s*(\([^()]*\+0x[0-9a-f]+\)(?:\s*\(BuildId:[^)]*\))?|/\S*|[\w.+-]+\.\w+:\d+\S*|<null>.*)?\s*$")
KIND = re.compile(r"ERROR: \w+Sanitizer:? ([\w-]+)(?: on)?")
# Calls that say how the crash was noticed or how the program was started, not where the bug is.
PLUMBING = re.compile(r"""^(?:_*(?:interceptor_|asan_|sanitizer_|libc_|GI_|IO_|start\b).*|_start|abort|raise|main|LLVMFuzzer\w*|ExecuteFiles\w*|(?:fuzzer|__asan|__sanitizer|std|__gnu_cxx)::.*
    |\w*(?:alloc|strn?dup)(?:array|n|_?safe)?|x?c?free|posix_memalign|memalign|operator\ (?:new|delete).*|__\w+[sdt]i[34]|\w*Fuzzer\w*OneInput
    |(?:mem|str|wcs)n?(?:cpy|cmp|set|move|len|cat|chr|str|dup|tod|tol|toul|case|casecmp|rchr|nlen)\w*|\w*(?:printf|scanf)\w*|f(?:read|write|open|close|seek|getc|puts|gets)\w*|qsort\w*|bsearch|clone|start_thread)$""", re.X)
SYSTEM = re.compile(r"^\(?(?:/usr)?/lib(?:32|64|x32)?/|/glibc|/compiler-rt/|libc\.so|ld-linux|/sysdeps/|/csu/")


@dataclass(frozen=True)
class Crash:
    name: str
    kind: str
    calls: tuple[str, ...]        # own-code calls, nearest the crash first
    made: tuple[str, ...]         # the calls that asked for the memory, when the report has them
    places: tuple[str, ...]       # file and line for each entry of calls


def function(name):
    """The bare name: no argument types, templates or trailing words."""
    s = re.sub(r"\)\s*(?:const|volatile|&|\[[^]]*\]|\s)+$", ")", name.replace("(anonymous namespace)::", ""))
    if not s.startswith("operator"):
        depth, out = 0, []
        for c in s:
            if c in "<(":
                depth += 1
            elif c in ">)":
                depth -= 1
            elif depth == 0:
                out.append(c)
        s = "".join(out)
    return s.strip().split(" ")[-1] if s.strip() else name


def stacks(text):
    """Each list of calls in the report with the line that introduces it."""
    out, head = [], ""
    for line in text.splitlines():
        m = FRAME.match(line)
        if m:
            if m[1] == "0" or not out:
                out.append((head, []))
            out[-1][1].append((m[2], m[3] or ""))
        elif line.strip():
            head = line.strip()
    return out


def own(frames):
    """Leave out plumbing and system code, and repeats from a function that calls itself."""
    out = []
    for name, place in frames:
        if not name:
            name = "?" + place.strip("()").rsplit("/", 1)[-1] if place and not SYSTEM.search(place) else ""
        else:
            name = "" if SYSTEM.search(place) else function(name)
        if name and not PLUMBING.match(name) and name not in (n for n, _ in out):
            out.append((name, re.sub(r"^.*/", "", place.strip("()"))))
    return out


def read(name, text):
    """A Crash, or None when the text has no call list."""
    all_ = stacks(text)
    if not all_:
        return None
    kind = KIND.search(text)
    first = own(all_[0][1])
    made = next((own(f) for h, f in all_[1:] if "allocated by" in h), [])
    k = kind[1] if kind else "unknown"
    return Crash(name, "bad-size" if k == "requested" else k, tuple(n for n, _ in first), tuple(n for n, _ in made), tuple(p for _, p in first))
