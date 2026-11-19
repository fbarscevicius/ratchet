# Entry fees and takings

What each entry owes, and what a race takes in. Fees live in the new module
`raceday/fees.py`.

## The fee for one entry

An entry's fee has three parts, worked out from the race, the runner and the
entry.

1. **Base.** The race's `fee_pence`. A junior pays half of it, rounded to a
   whole penny. A junior is a runner younger than 18 on race day
   (`categories.md`); a runner who is 18 or older on race day is not a junior.
2. **Levy.** A runner who does not belong to an affiliated club pays the
   governing body's levy of 2.00. Juniors never pay the levy.
3. **Late entry.** An entry whose `entered_on` is after the race's
   `entry_closes` pays a late entry charge of 3.00, whether or not the runner is
   a junior. An entry made on the closing day itself is not late.

The total is the sum of the three parts.

## Takings

The takings of a race are the sums, over the entries of the race, of each part
of the fee and of the total.

## Names

- `Fee(base_pence, levy_pence, late_pence, total_pence)`, a frozen dataclass.
- `entry_fee(store, race_id, runner_id) -> Fee`. An unknown race, runner or
  entry raises `NotFound`.
- `takings(store, race_id) -> Fee`. An unknown race raises `NotFound`; a race
  with no entries takes 0 in every part.
