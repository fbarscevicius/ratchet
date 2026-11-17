"""Plain text reports."""

from . import config
from .models import is_active
from .money import format_money, sum_minor
from .timeutil import local_date, local_minutes, to_local


def agenda(bookings, day, offset_minutes):
    """Lines like '08:00-10:00 hall B-0001' for confirmed bookings on a local day."""
    rows = []
    for booking in bookings:
        if not is_active(booking):
            continue
        if local_date(booking.start, offset_minutes) != day:
            continue
        begin = to_local(booking.start, offset_minutes)
        finish = to_local(booking.end, offset_minutes)
        rows.append((booking.start, f"{begin:%H:%M}-{finish:%H:%M} {booking.room_id} {booking.id}"))
    rows.sort(key=lambda item: (item[0], item[1]))
    return [text for _, text in rows]


def occupancy_percent(bookings, room_id, day, offset_minutes):
    """Share of opening hours booked in a room on a local day, as a whole percent."""
    open_minutes = config.CLOSING_MINUTE - config.OPENING_MINUTE
    booked = 0
    for booking in bookings:
        if booking.room_id != room_id or not is_active(booking):
            continue
        if local_date(booking.start, offset_minutes) != day:
            continue
        begin = local_minutes(booking.start, offset_minutes)
        finish = local_minutes(booking.end, offset_minutes)
        booked += max(0, min(finish, config.CLOSING_MINUTE) - max(begin, config.OPENING_MINUTE))
    return booked * 100 // open_minutes


def revenue_summary(invoices):
    """Counts and totals over a list of invoices, as a dictionary."""
    invoices = list(invoices)
    return {
        "count": len(invoices),
        "net_minor": sum_minor(i.net_minor for i in invoices),
        "vat_minor": sum_minor(i.vat_minor for i in invoices),
        "total_minor": sum_minor(i.total_minor for i in invoices),
    }


def render_summary(summary):
    """Three-line text form of revenue_summary()."""
    return "\n".join(
        [
            f"Invoices: {summary['count']}",
            f"Net: {format_money(summary['net_minor'])}",
            f"Total: {format_money(summary['total_minor'])}",
        ]
    )


def customer_statement(customer, bookings, invoices):
    """Text statement of a customer's bookings and what they cost.

    `bookings` and `invoices` may contain other customers' records, they are filtered.
    """
    by_booking = {inv.booking_id: inv for inv in invoices}
    rows = [f"Statement for {customer.name} ({customer.id})"]
    paid = 0
    for booking in sorted(bookings, key=lambda b: (b.start, b.id)):
        if booking.customer_id != customer.id:
            continue
        invoice = by_booking.get(booking.id)
        number = invoice.number if invoice else "-"
        net_paid = booking.total_minor - (booking.refund_minor or 0)
        paid += net_paid
        rows.append(f"{booking.id} {number} {booking.status} {format_money(net_paid)}")
    rows.append(f"Paid in total: {format_money(paid)}")
    return "\n".join(rows)


def utilisation_table(bookings, room_ids, first, last, offset_minutes):
    """Rows of (date, room, percent) for every room and local day in a range."""
    from .timeutil import daterange

    table = []
    for day in daterange(first, last):
        for room_id in room_ids:
            table.append((day, room_id, occupancy_percent(bookings, room_id, day, offset_minutes)))
    return table


def weekly_bookings(bookings, day, offset_minutes):
    """Confirmed bookings starting in the local Monday-to-Sunday week of `day`, by date."""
    from .timeutil import week_start

    first = week_start(day)
    by_date = {}
    for booking in bookings:
        if not is_active(booking):
            continue
        local = local_date(booking.start, offset_minutes)
        if 0 <= (local - first).days < 7:
            by_date.setdefault(local, []).append(booking.id)
    return {key: sorted(ids) for key, ids in sorted(by_date.items())}


def busiest_room(bookings, offset_minutes):
    """Room id with the most confirmed booked minutes, ties broken by id, or None."""
    minutes = {}
    for booking in bookings:
        if is_active(booking):
            span = int((booking.end - booking.start).total_seconds() // 60)
            minutes[booking.room_id] = minutes.get(booking.room_id, 0) + span
    if not minutes:
        return None
    return sorted(minutes.items(), key=lambda item: (-item[1], item[0]))[0][0]
