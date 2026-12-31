# samecrash: what it must do

**User:** a developer with a folder full of fuzzer crash reports who wants to open one report per bug.

1. It reads AddressSanitizer reports and keeps the project's own calls, nearest the crash first.
2. It puts crashes that look like the same bug in one pile. The order of the reports does not change the piles.
3. It takes files and folders, several reports per file, and says so when a file holds no readable report.
4. `samecrash demo` runs offline in under a minute on real reports in the repository and writes one page with no outside parts.
5. It is scored once on programs set aside before the design, next to the simple rules, and the README shows the numbers whichever way they fall.

**Out of scope:** finding the cause or the fix, other sanitizers and languages, symbolizing reports without names, running the crashing inputs.
