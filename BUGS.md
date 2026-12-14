| # | Function | What goes wrong | Cause in the code | Fix | How I found it |
|---|---|---|---|---|---|
| 1 | `due_date()` | The due date is one day too early. | It adds `LOAN_DAYS - 1` instead of the full 14-day loan period. | Add `LOAN_DAYS` days to the borrowed date. | The test for borrowing on 2026-12-06 failed: the starter returned 2026-12-19 instead of 2026-12-20. |
