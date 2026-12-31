# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `18 passed in 0.15s`.

**Demo:** `uv run samecrash demo`, offline, under a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Reads and cleans the calls | `test_plumbing_and_system_calls_are_left_out`, `test_only_the_first_list_is_the_crash`, `test_function_names` |
| 2. Piles, whatever the order | `test_same_function_through_other_callers_is_one_pile`, `test_unrelated_crashes_stay_apart_even_with_a_shared_start`, `test_order_of_reports_does_not_change_the_piles` |
| 3. Files, folders, bad input | `test_one_file_can_hold_many_reports`, `test_no_reports_is_an_error`, `test_a_report_without_a_list_is_skipped`, `test_json` |
| 4. Offline demo on real reports | `test_demo_page_stands_alone`, page viewed at 1100 and 500 pixels wide |
| 5. One score on programs set aside | `src/samecrash/data/result.json`, `study/frozen.sha256`, `test_readme_numbers_match_the_recorded_result` |

Hard case: `test_two_bugs_in_one_function_are_put_together`.

**Known gaps**

- It does not beat "same first function as printed" on the programs set aside (93.6% against 94.0%).
- Two bugs in one function always share a pile.
- AddressSanitizer only.
