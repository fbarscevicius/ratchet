# Decision log

Newest entries are at the bottom. An entry that changes an earlier rule says
which entry it amends. Where this log and a spec file disagree, this log wins.
Where two entries disagree, the later one wins.

## D-001, 2025-12-01: first release of the rules

The spec files were written from the first meeting with the operations team.
Turnover buffer 30 minutes for every room. Discounts: only the largest applies.
Refunds: 72 hours and 24 hours.

## D-002, 2025-12-18: discounts add up

Amends D-001 on discounts. Tier, promo code and long-booking discounts add
together instead of the largest one winning. The total is capped at 15%.

## D-003, 2026-01-22: meeting rooms

Meeting rooms need no turnover buffer and have their own cancellation table.
Details are in `rooms.md`. This is an exception to D-001 for the room kind
`meeting`; every other room kind is unchanged.

## D-004, 2026-02-11: shorter turnover

Amends D-001 on the buffer. The turnover buffer is 20 minutes for every room
that has one (that is, every room except meeting rooms, see D-003). The rule
about clashes is unchanged apart from the number.

## D-005, 2026-03-09: higher discount cap

Amends D-002. The cap on the total discount is 20%, not 15%. Nothing else in
D-002 changes. The request in ISS-10 to hold the cap at 15% is superseded by
this entry.

## D-006, 2026-03-23: loyalty discount rejected

No loyalty discount for repeat customers, now or as an extra to D-002/D-005.
Finance does not want a discount that depends on booking history. See ISS-09.

## D-007, 2026-04-14: shorter full-refund window

Amends D-001 on refunds. Customers get a full refund up to 48 hours before the
start, not 72. The 24 hour boundary and the fee percentages are unchanged. Meeting
rooms are not affected (their table is in `rooms.md`).

## D-008, 2026-05-06: public holidays

Public holidays count as weekend days for the surcharge. The dates are kept in
`holidays.md`.
