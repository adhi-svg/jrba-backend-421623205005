# loans.py - Kalvi Reading Room loan rules (written by the previous developer)
from datetime import date, timedelta
LOAN_DAYS = 14          # a book is lent for 14 days
FINE_PER_DAY = 2        # Rs 2 for each day late
MAX_FINE = 100          # the fine for one loan is never more than Rs 100
MAX_ACTIVE_LOANS = 3    # a member can hold at most 3 books at a time
def due_date(borrowed_on):
    """Return the due date (YYYY-MM-DD) for a book borrowed on borrowed_on."""
    borrowed = date.fromisoformat(borrowed_on)
    return str(borrowed + timedelta(days=LOAN_DAYS))
def days_late(due_on, returned_on):
    """Return how many days after the due date the book came back (0 if on time)."""
    due = date.fromisoformat(due_on)
    returned = date.fromisoformat(returned_on)
    late = (returned - due).days
    if late < 0:
        late = 0
    return late
def calculate_fine(due_on, returned_on):
    """Return the fine in rupees for one loan."""
    late = days_late(due_on, returned_on)
    fine = late * FINE_PER_DAY
    if fine > MAX_FINE:
        fine = MAX_FINE
    return fine
def can_borrow(active_loans):
    """Return True if a member who already holds active_loans books may borrow one more."""
    return active_loans < MAX_ACTIVE_LOANS
def is_overdue(due_on, returned_on, today):
    """Return True if the book is not yet returned and today is after the due date."""
    if returned_on is None:
        return date.fromisoformat(today) > date.fromisoformat(due_on)
    return False
def member_summary(loans, today):
    """loans: list of dicts with keys due_on, returned_on (None if not returned) and fine."""
    active = 0
    overdue = 0
    total_fine = 0
    for loan in loans:
        if loan["returned_on"] is None:
            active += 1
        if is_overdue(loan["due_on"], loan["returned_on"], today):
            overdue += 1
        total_fine += loan["fines"]
    return {"active_loans": active, "overdue_loans": overdue, "total_fine": total_fine}
