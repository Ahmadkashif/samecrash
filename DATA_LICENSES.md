# Data sources and licences

## GPTrace artifact: crash reports

- Source: https://zenodo.org/records/18708473, file `data_sources.tar.gz` (92,561,061 bytes, md5 `791ae75152a42be2831999af06a630e4`, checked).
- Licence: the Zenodo record's licence field says "apache2.0". The LICENSE file in the record's `gptrace_artifacts.tar.gz` is the Apache License, Version 2.0 (https://www.apache.org/licenses/LICENSE-2.0).
- Fetched: 2026-12-31, one download with curl.
- In this repository: 120 reports in `src/samecrash/data/sample.jsonl`, which stay under the Apache License 2.0. Its text is beside them in `LICENSE-APACHE-2.0`. **Changed:** the summary and memory dump at the end of each report were cut off, and names in home folder paths were replaced with `user`. Scores for the whole study are in `src/samecrash/data/result.json`.
- Right answers: the folder name of each report is its bug, with the corrections the GPTrace authors made to the labels.

## Not used

The input files that caused the crashes come from PoCalypse (https://github.com/HexHive/PoCalypse), which says "We use a CC BY-ND 4.0 license". They were not downloaded and are not here. Only their file names appear, as names of the reports.
