"""Automatic renewal of loans about to fall due."""

from dataclasses import replace
from datetime import timedelta

from .accounts import is_blocked
from .closures import next_open_day
from .holds import queue
from .loans import LOAN_DAYS, MAX_RENEWALS

WINDOW_DAYS = 3


def _reason(store, loan):
    if is_blocked(store, loan.member_id):
        return "blocked"
    if queue(store, loan.barcode):
        return "hold"
    if loan.renewals >= MAX_RENEWALS:
        return "limit"
    return None


def renew_due_loans(library):
    store = library.store
    today = library.clock.today()
    last = today + timedelta(days=WINDOW_DAYS)
    due = [loan for loan in store.loans()
           if loan.returned_on is None and loan.lost_on is None and today <= loan.due_on <= last]
    renewed, refused = [], {}
    for loan in sorted(due, key=lambda loan: loan.barcode):
        reason = _reason(store, loan)
        if reason is not None:
            refused[loan.barcode] = reason
            continue
        item = store.get_item(loan.barcode)
        new_due = next_open_day(store, item.branch, loan.due_on + timedelta(days=LOAN_DAYS[item.kind]))
        store.update_loan(replace(loan, due_on=new_due, renewals=loan.renewals + 1))
        renewed.append(loan.barcode)
    return {"renewed": renewed, "refused": refused}
