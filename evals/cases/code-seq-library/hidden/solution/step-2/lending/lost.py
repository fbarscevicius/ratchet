"""Lost items."""

from dataclasses import replace

from . import accounts
from .errors import ValidationError
from .fines import overdue_fine

PROCESSING_PENCE = 500


def declare_lost(library, barcode):
    """Charge the member for the item on the open loan and close the loan as lost."""
    store = library.store
    item = store.get_item(barcode)
    loan = library.open_loan(barcode)
    if loan is None:
        raise ValidationError(f"{barcode} is not on loan")
    today = library.clock.today()
    member = store.get_member(loan.member_id)
    fine = overdue_fine(item, member, loan.due_on, today)
    if fine > 0:
        accounts.post(store, loan.member_id, today, "fine", fine, barcode)
    accounts.post(store, loan.member_id, today, "lost", item.price_pence, barcode)
    accounts.post(store, loan.member_id, today, "processing", PROCESSING_PENCE, barcode)
    return store.update_loan(replace(loan, fine_pence=fine, lost_on=today))
