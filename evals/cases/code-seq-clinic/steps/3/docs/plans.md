# The health plan

Owners can put an animal on the surgery's health plan for a monthly fee. The
plan pays for routine care and takes 10% off other treatments. This lives in
the new module `vetdesk/plans.py`. Memberships are kept in the store: add to
`InMemoryStore` whatever it needs for that, keeping the methods listed in
`api.md` as they are.

## Levels

| Level | Monthly fee | Species | Covers | Discount on other treatments |
| --- | --- | --- | --- | --- |
| `ESSENTIAL` | 12.50 | dog, cat, rabbit | the fee of `vaccination` appointments; vaccines | 0% |
| `COMPLETE` | 19.75 | dog, cat | the fee of `vaccination` and `nurse` appointments; vaccines; claw clips | 10% |

"Vaccines" are the treatment lines whose code starts with `VAC-`. "Claw clips"
are treatment lines with code `CLAW`. The monthly fee is not subject to VAT.

## Membership

An animal has at most one membership at a time. A membership starts on its
`starts_on` day and, once the animal leaves, ends on its `ends_on` day. It is
active on every day from `starts_on` to `ends_on`, both inclusive; a membership
with no `ends_on` is active on every day from `starts_on` on.

`enrol` refuses with `ValidationError` a level not in the table, a level not
open to the animal's species, and an animal that has a membership with no
`ends_on`, or one that ends on or after the new `starts_on`. An unknown animal
raises `NotFound`.

`leave` sets `ends_on` on the animal's membership that has none. It refuses an
`ends_on` before that membership's `starts_on` with `ValidationError`. An
animal with no such membership raises `NotFound`.

## On the invoice

This extends the invoice lines of `invoices.md` and `prescriptions.md` for a
`completed` appointment of an animal whose membership is active on the day of
the appointment. A `no_show` invoice is not changed by the plan.

1. **Covered lines.** The lines the level covers keep their amounts. One line
   is added with code `PLAN-COVER`, description `Covered by health plan`,
   quantity 1, and unit amount minus the sum of the amounts of the covered
   lines.
2. **Discount.** For the `COMPLETE` level, one line is added with code
   `PLAN-DISC`, description `Health plan discount`, quantity 1, and unit
   amount minus 10% of the sum of the amounts of the treatment lines that are
   not covered, rounded to a whole penny. Only treatment lines from the price
   list count. The appointment fee, prescription lines and the dispensing fee
   are never discounted by the plan.
3. **Senior discount.** When the plan covers the appointment fee, the
   appointment has no `SENIOR` line. When it does not, the senior discount
   applies as before.

A plan line whose amount comes to 0.00 is not added. The lines are now, in this
order: the appointment fee, the treatment lines, the prescription lines, the
dispensing fee, `SENIOR`, `PLAN-COVER`, `PLAN-DISC`. VAT is worked out as
before, once, on the net total of all lines.

## Monthly fees

`monthly_fees(store, year, month)` lists the plan fees to collect for a month:
one `PlanFee` for each membership active on the first day of that month,
ordered by owner id, then by animal id. The amount is the level's monthly fee.

## Names

- `Membership(animal_id, level, starts_on, ends_on=None)`, a frozen dataclass.
- `PlanFee(owner_id, animal_id, level, amount_pence)`, a frozen dataclass.
- `enrol(store, animal_id, level, starts_on) -> Membership`.
- `leave(store, animal_id, ends_on) -> Membership`: returns the membership with
  its `ends_on` set.
- `membership_on(store, animal_id, day) -> Membership | None`: the membership
  active on `day`, or `None`. An unknown animal raises `NotFound`.
- `monthly_fees(store, year, month) -> list[PlanFee]`.
