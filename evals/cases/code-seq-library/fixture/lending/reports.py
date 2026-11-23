"""The overdue report."""

from .fines import days_late


def overdue_report(store, day):
    """One line per open loan due before day, then a count line."""
    rows = [loan for loan in store.loans() if loan.returned_on is None and loan.due_on < day]
    rows.sort(key=lambda loan: (loan.due_on, loan.barcode))
    lines = []
    for loan in rows:
        item = store.get_item(loan.barcode)
        member = store.get_member(loan.member_id)
        lines.append(f"{loan.barcode} {item.title} | {member.name} | due {loan.due_on.isoformat()}"
                     f" | {days_late(loan.due_on, day)} days")
    lines.append(f"Overdue: {len(rows)}")
    return "\n".join(lines) + "\n"
