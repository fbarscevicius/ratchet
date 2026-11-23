"""Library: the operations the counter staff use."""

import re
from dataclasses import replace

from . import accounts, holds
from .closures import next_open_day
from .errors import ValidationError
from .fines import overdue_fine
from .loans import MAX_RENEWALS, due_date
from .members import LOAN_LIMITS, member_category
from .models import KINDS, Loan

REFUND_DAYS = 60

BRANCH_CODE = re.compile(r"[A-Z]{2,5}")


class Library:
    """Branches, members, items and loans over one store."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    # set-up
    def add_branch(self, branch):
        if not isinstance(branch.code, str) or not BRANCH_CODE.fullmatch(branch.code):
            raise ValidationError(f"bad branch code: {branch.code!r}")
        return self.store.add_branch(branch)

    def join(self, member):
        if not member.id or not str(member.id).strip():
            raise ValidationError("member id is empty")
        if not member.name or not str(member.name).strip():
            raise ValidationError("member name is empty")
        self.store.get_branch(member.home_branch)
        return self.store.add_member(member)

    def add_item(self, item):
        if item.kind not in KINDS:
            raise ValidationError(f"unknown kind: {item.kind!r}")
        if isinstance(item.price_pence, bool) or not isinstance(item.price_pence, int) or item.price_pence < 0:
            raise ValidationError(f"bad price: {item.price_pence!r}")
        self.store.get_branch(item.branch)
        return self.store.add_item(item)

    # loans
    def open_loan(self, barcode):
        """The item's open loan, or None when the item is on the shelf."""
        self.store.get_item(barcode)
        for loan in self.store.loans(barcode=barcode):
            if loan.returned_on is None and loan.lost_on is None:
                return loan
        return None

    def lost_loan(self, barcode):
        """The item's lost loan when it has not been found, or None."""
        self.store.get_item(barcode)
        for loan in self.store.loans(barcode=barcode):
            if loan.returned_on is None and loan.lost_on is not None:
                return loan
        return None

    def open_loans(self, member_id):
        self.store.get_member(member_id)
        return [loan for loan in self.store.loans(member_id=member_id)
                if loan.returned_on is None and loan.lost_on is None]

    def lend(self, barcode, member_id):
        item = self.store.get_item(barcode)
        member = self.store.get_member(member_id)
        if self.open_loan(barcode) is not None:
            raise ValidationError(f"{barcode} is on loan")
        if self.lost_loan(barcode) is not None:
            raise ValidationError(f"{barcode} is lost")
        if holds.hold_with_status(self.store, barcode, "in_transit") is not None:
            raise ValidationError(f"{barcode} is in transit")
        today = self.clock.today()
        limit = LOAN_LIMITS[member_category(member, today)]
        if len(self.open_loans(member_id)) >= limit:
            raise ValidationError(f"{member_id} has {limit} items on loan")
        if accounts.is_blocked(self.store, member_id):
            raise ValidationError(f"{member_id} is blocked")
        ready = holds.hold_with_status(self.store, barcode, "ready")
        if ready is not None and ready.member_id != member_id:
            raise ValidationError(f"{barcode} is kept for {ready.member_id}")
        due = next_open_day(self.store, item.branch, due_date(item.kind, today))
        loan = Loan(f"LN{len(self.store.loans()) + 1}", barcode, member_id, today, due)
        loan = self.store.add_loan(loan)
        if ready is not None:
            self.store.update_hold(replace(ready, status="collected"))
        return loan

    def return_item(self, barcode, at_branch=None):
        item = self.store.get_item(barcode)
        location = item.branch if at_branch is None else at_branch
        self.store.get_branch(location)
        today = self.clock.today()
        loan = self.open_loan(barcode)
        if loan is None:
            lost = self.lost_loan(barcode)
            if lost is None:
                raise ValidationError(f"{barcode} is not on loan")
            lost = self.store.update_loan(replace(lost, returned_on=today))
            if (today - lost.lost_on).days <= REFUND_DAYS:
                accounts.post(self.store, lost.member_id, today, "refund", -item.price_pence, barcode)
            holds.make_next_ready(self, barcode, location)
            return lost
        member = self.store.get_member(loan.member_id)
        fine = overdue_fine(item, member, loan.due_on, today)
        loan = self.store.update_loan(replace(loan, returned_on=today, fine_pence=fine))
        if fine > 0:
            accounts.post(self.store, loan.member_id, today, "fine", fine, barcode)
        holds.make_next_ready(self, barcode, location)
        return loan

    def renew(self, barcode):
        item = self.store.get_item(barcode)
        loan = self.open_loan(barcode)
        if loan is None:
            raise ValidationError(f"{barcode} is not on loan")
        today = self.clock.today()
        if loan.due_on < today:
            raise ValidationError(f"{barcode} is overdue")
        if loan.renewals >= MAX_RENEWALS:
            raise ValidationError(f"{barcode} has been renewed {loan.renewals} times")
        if holds.queue(self.store, barcode):
            raise ValidationError(f"{barcode} has a waiting hold")
        if accounts.is_blocked(self.store, loan.member_id):
            raise ValidationError(f"{loan.member_id} is blocked")
        due = next_open_day(self.store, item.branch, due_date(item.kind, today))
        return self.store.update_loan(replace(loan, due_on=due, renewals=loan.renewals + 1))
