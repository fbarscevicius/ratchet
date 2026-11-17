# Decision log

Decisions taken since the rule files were agreed. Each decision has a number; a
higher number is a later decision. Where a decision and a rule file differ, the
decision wins. Where two decisions cover the same rule, the higher number wins.

## DR-1, 2026-01-14: rule files agreed

The rule files in `docs/` were agreed at the January workshop with operations,
sales and finance. Changes since then are recorded below.

## DR-2, 2026-02-02: lot codes

Lot codes are the supplier's batch codes as printed on the case, not numbers we
make up. They are unique across the whole warehouse; a receipt that reuses a
code is refused. Codes are stored in upper case.

## DR-3, 2026-02-19: new quantity breaks

Sales and finance agreed a new break table. It replaces the table in
`pricing.md`:

| Eaches on the line | Break |
| --- | --- |
| 0 to 119 | none |
| 120 to 359 | 3% |
| 360 to 719 | 5% |
| 720 or more | 8% |

How a break is applied is unchanged.

## DR-4, 2026-03-05: small order charge

The small order charge in `pricing.md` applies to goods totals below 150.00,
not 200.00, and the charge is 12.50, not 15.00. Everything else about the
charge is unchanged.

## DR-5, 2026-03-26: no rounding to packs

Sales asked for order quantities to be rounded up to whole inner packs (WH-210).
Rejected: customers are sent and charged exactly what they ordered. A quantity
is never rounded to inner packs or cases, in allocation, picking or pricing.

## DR-6, 2026-04-16: the zone plays no part in allocation

WH-211 asked for pick face lots to be used before reserve lots so that pickers
do not wait for a reach truck. Rejected on food safety grounds: the stock that
expires first must leave first. The allocation order in `allocation.md` applies
across pick face and reserve. WH-211 is superseded by this decision.

## DR-7, 2026-05-21: lower restocking fee

The default restocking fee on returns that are not faulty is lowered from 15%
to 10%. Negotiated rates (`restock_fee_bp`) are unchanged, and faulty returns
still carry no fee.

## DR-8, 2026-06-25: small order charge amount

Amends DR-4. The small order charge is 9.95. The threshold stays at 150.00.

## DR-9, 2026-07-09: quarantine bay for returns

Faulty returns go to bay `QA-01-01`, as `returns.md` says. The old bay
`QA-09-99` is closed and no longer used.
