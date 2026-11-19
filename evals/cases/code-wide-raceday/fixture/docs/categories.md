# Age on race day and categories

## Age on race day

A runner's age on a day is the number of birthdays they have had up to and
including that day. A runner whose birthday falls on race day is already the
new age on race day: a runner born on 7 June 1986 is 40 on 7 June 2026. A
runner born on 29 February has their birthday on 1 March in years without a
29 February.

Every rule in these documents that depends on age uses the age on the day the
race is held, never the age on the day of entry or today.

## Categories

A runner's category is the sex prefix followed by the age band. The prefix is
`M` for men and `W` for women. The age band comes from this table:

| Age on race day | Band | Men | Women |
| --- | --- | --- | --- |
| under 20 | `U20` | `MU20` | `WU20` |
| 20 to 39 | `SEN` | `MSEN` | `WSEN` |
| 40 to 49 | `V40` | `MV40` | `WV40` |
| 50 to 59 | `V50` | `MV50` | `WV50` |
| 60 to 69 | `V60` | `MV60` | `WV60` |
| 70 or over | `V70` | `MV70` | `WV70` |

`category_for(born_on, sex, day)` gives the code for a runner born on `born_on`
of sex `sex` on `day`. `category_of(runner, race)` gives the runner's code on
the day the race is held.
