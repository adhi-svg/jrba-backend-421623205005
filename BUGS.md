| # | Function | What goes wrong | Cause in the code | Fix | How I found it |
|---|---|---|---|---|---|
| 1 | `due_date()` | The due date is one day too early. | It adds `LOAN_DAYS - 1` instead of the full 14-day loan period. | Add `LOAN_DAYS` days to the borrowed date. | The test for borrowing on 2026-12-06 failed: the starter returned 2026-12-19 instead of 2026-12-20. |
| 2 | `days_late()` | Late returns are treated as on time, and early returns appear late. | The date subtraction is reversed. | Subtract the due date from the return date, then floor negative results at zero. | The failing 5-day-late test returned 0; this matched the reversed subtraction I suspected during inspection. |
