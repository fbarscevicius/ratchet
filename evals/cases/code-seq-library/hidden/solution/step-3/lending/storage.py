"""Stores: one in memory, one backed by a JSON file."""

import copy
import json
import os
from dataclasses import asdict
from datetime import date

from .errors import NotFound, StorageError, ValidationError
from .accounts import AccountLine
from .holds import Hold
from .models import Branch, Item, Loan, Member


class InMemoryStore:
    """Holds branches, members, items, loans, holds and account lines. Returns copies, never live records."""

    def __init__(self):
        self._branches = {}
        self._members = {}
        self._items = {}
        self._loans = {}
        self._holds = {}
        self._lines = []
        self._closures = {}

    def _changed(self):
        """Hook for stores that persist."""

    # branches
    def add_branch(self, branch):
        if branch.code in self._branches:
            raise ValidationError(f"branch exists: {branch.code}")
        self._branches[branch.code] = branch
        self._changed()
        return branch

    def get_branch(self, code):
        try:
            return self._branches[code]
        except KeyError:
            raise NotFound(f"no branch {code!r}") from None

    def branches(self):
        return [self._branches[code] for code in sorted(self._branches)]

    # members
    def add_member(self, member):
        if member.id in self._members:
            raise ValidationError(f"member exists: {member.id}")
        self._members[member.id] = member
        self._changed()
        return member

    def get_member(self, member_id):
        try:
            return self._members[member_id]
        except KeyError:
            raise NotFound(f"no member {member_id!r}") from None

    def members(self):
        return [self._members[key] for key in sorted(self._members)]

    # items
    def add_item(self, item):
        if item.barcode in self._items:
            raise ValidationError(f"item exists: {item.barcode}")
        self._items[item.barcode] = item
        self._changed()
        return item

    def get_item(self, barcode):
        try:
            return self._items[barcode]
        except KeyError:
            raise NotFound(f"no item {barcode!r}") from None

    def items(self):
        return [self._items[key] for key in sorted(self._items)]

    # loans
    def add_loan(self, loan):
        if loan.id in self._loans:
            raise ValidationError(f"loan exists: {loan.id}")
        self._loans[loan.id] = copy.copy(loan)
        self._changed()
        return copy.copy(loan)

    def get_loan(self, loan_id):
        try:
            return copy.copy(self._loans[loan_id])
        except KeyError:
            raise NotFound(f"no loan {loan_id!r}") from None

    def update_loan(self, loan):
        if loan.id not in self._loans:
            raise NotFound(f"no loan {loan.id!r}")
        self._loans[loan.id] = copy.copy(loan)
        self._changed()
        return copy.copy(loan)

    def loans(self, barcode=None, member_id=None):
        return [copy.copy(loan) for loan in self._loans.values()
                if (barcode is None or loan.barcode == barcode)
                and (member_id is None or loan.member_id == member_id)]

    # holds
    def add_hold(self, hold):
        if hold.id in self._holds:
            raise ValidationError(f"hold exists: {hold.id}")
        self._holds[hold.id] = copy.copy(hold)
        self._changed()
        return copy.copy(hold)

    def get_hold(self, hold_id):
        try:
            return copy.copy(self._holds[hold_id])
        except KeyError:
            raise NotFound(f"no hold {hold_id!r}") from None

    def update_hold(self, hold):
        if hold.id not in self._holds:
            raise NotFound(f"no hold {hold.id!r}")
        self._holds[hold.id] = copy.copy(hold)
        self._changed()
        return copy.copy(hold)

    def holds(self, barcode=None, member_id=None):
        return [copy.copy(hold) for hold in self._holds.values()
                if (barcode is None or hold.barcode == barcode)
                and (member_id is None or hold.member_id == member_id)]

    # account lines
    def add_line(self, line):
        self._lines.append(line)
        self._changed()
        return line

    def lines(self, member_id=None):
        return [line for line in self._lines if member_id is None or line.member_id == member_id]

    # closure days
    def add_closure(self, branch, day):
        days = self._closures.setdefault(branch, set())
        if day not in days:
            days.add(day)
            self._changed()

    def closures(self, branch):
        return sorted(self._closures.get(branch, ()))


def _day(text):
    return None if text is None else date.fromisoformat(text)


def _text(day):
    return None if day is None else day.isoformat()


class JsonStore(InMemoryStore):
    """An InMemoryStore that writes its JSON file after every change."""

    def __init__(self, path):
        super().__init__()
        self.path = str(path)
        if os.path.exists(self.path):
            self._load()

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as handle:
                data = json.load(handle)
            for row in data["branches"]:
                branch = Branch(row["code"], row["name"])
                self._branches[branch.code] = branch
            for row in data["members"]:
                member = Member(row["id"], row["name"], _day(row["born_on"]), row["home_branch"])
                self._members[member.id] = member
            for row in data["items"]:
                item = Item(row["barcode"], row["title"], row["kind"], row["branch"], int(row["price_pence"]))
                self._items[item.barcode] = item
            for row in data["loans"]:
                loan = Loan(row["id"], row["barcode"], row["member_id"], _day(row["borrowed_on"]),
                            _day(row["due_on"]), _day(row["returned_on"]), int(row["renewals"]),
                            int(row["fine_pence"]), _day(row.get("lost_on")))
                self._loans[loan.id] = loan
            for row in data.get("holds", []):
                hold = Hold(**dict(row, placed_on=_day(row["placed_on"]), ready_on=_day(row["ready_on"]),
                                   expires_on=_day(row["expires_on"])))
                self._holds[hold.id] = hold
            for row in data.get("lines", []):
                self._lines.append(AccountLine(**dict(row, day=_day(row["day"]))))
            for branch, days in data.get("closures", {}).items():
                self._closures[branch] = {_day(day) for day in days}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StorageError(f"not a valid store: {self.path}: {exc}") from None

    def _changed(self):
        data = {
            "branches": [asdict(b) for b in self._branches.values()],
            "members": [dict(asdict(m), born_on=_text(m.born_on)) for m in self._members.values()],
            "items": [asdict(i) for i in self._items.values()],
            "loans": [dict(asdict(loan), borrowed_on=_text(loan.borrowed_on), due_on=_text(loan.due_on),
                           returned_on=_text(loan.returned_on), lost_on=_text(loan.lost_on)) for loan in self._loans.values()],
            "holds": [dict(asdict(h), placed_on=_text(h.placed_on), ready_on=_text(h.ready_on),
                           expires_on=_text(h.expires_on)) for h in self._holds.values()],
            "lines": [dict(asdict(line), day=_text(line.day)) for line in self._lines],
            "closures": {branch: sorted(_text(day) for day in days) for branch, days in self._closures.items()},
        }
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=1)
            os.replace(tmp, self.path)
        except OSError as exc:
            raise StorageError(f"cannot write {self.path}: {exc}") from None
