# Branches, members and categories

## Branches

A branch has a code and a name. The code is two to five capital letters, for
example `CEN` for Central Library. `Library.add_branch` refuses a code of
another form, and a code that is already in use, with `ValidationError`.

## Members

A member has an id, a name, a date of birth (`born_on`) and a home branch
(`home_branch`, the code of a branch). `Library.join` refuses an empty id, an
empty name and an id already in use with `ValidationError`, and a home branch
that is not in the store with `NotFound`.

## Age

A member's age on a day is the number of birthdays they have had up to and
including that day. A member whose birthday falls on a day is already the new
age on that day: a member born on 2 March 1961 is 65 on 2 March 2026. A member
born on 29 February has their birthday on 1 March in years without a 29
February.

## Member categories

A member's category on a day comes from their age on that day:

| Age on the day | Category |
| --- | --- |
| under 16 | `junior` |
| 16 to 64 | `adult` |
| 65 or over | `senior` |

`member_category(member, day)` gives it. Every rule that depends on the
category uses the category on the day the rule is applied: the day of lending
for loan limits, the day of return for fines.

## Loan limits

| Category | Most items on loan at once |
| --- | --- |
| `junior` | 5 |
| `adult` | 12 |
| `senior` | 12 |

`LOAN_LIMITS` holds this table.
