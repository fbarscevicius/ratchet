# Age grading

Age grading lets runners of different ages and sexes compare their times. It
lives in the new module `raceday/agegrade.py`.

## Tables

The standard time for each distance is the time an open-age runner of that sex
would need for a grade of 100%. A race whose `distance_m` is not in this table
cannot be graded.

| Distance (`distance_m`) | Men (seconds) | Women (seconds) |
| --- | --- | --- |
| 5000 | 769 | 857 |
| 10000 | 1603 | 1771 |
| 21097 | 3505 | 3923 |

The age factor depends on sex and on age on race day (`categories.md`). The
same factors apply to every distance. Factors are written with four decimals
and are held in ten-thousandths: 0.9650 is held as 9650.

| Age on race day | Men | Women |
| --- | --- | --- |
| under 35 | 1.0000 | 1.0000 |
| 35 to 39 | 0.9900 | 0.9850 |
| 40 to 44 | 0.9650 | 0.9600 |
| 45 to 49 | 0.9400 | 0.9350 |
| 50 to 54 | 0.9150 | 0.9050 |
| 55 to 59 | 0.8900 | 0.8750 |
| 60 to 64 | 0.8600 | 0.8450 |
| 65 to 69 | 0.8300 | 0.8100 |
| 70 or over | 0.7900 | 0.7700 |

## Working out a grade

1. **Age-graded time.** The time in seconds times the age factor, rounded to a
   whole second.
2. **Grade.** The standard time divided by the age-graded time of step 1, as a
   percentage with two decimals, held in hundredths of a percent: 66.41% is
   held as 6641. The value is rounded to a whole number of hundredths.

Example: a man aged 42 runs 5000 m in 1200 seconds. His age-graded time is
1200 x 0.9650 = 1158 seconds. His grade is 769 / 1158 = 66.4076...%, held as
6641.

## Names

- `age_factor(sex, age) -> int`: the factor in ten-thousandths.
- `graded_seconds(seconds, sex, age) -> int`: step 1.
- `age_grade(seconds, sex, age, distance_m) -> int`: step 2, in hundredths of a
  percent.
- `GradedRow(position, runner_id, seconds, graded_seconds, grade)`, a frozen
  dataclass.
- `graded_results(store, race_id) -> list[GradedRow]`: one row for each
  placing on the race's result list (`results.md`). `seconds` is the placing's
  result time, `graded_seconds` and `grade` are worked out from it with the
  runner's age on race day. Rows are ordered by grade, highest first. Rows
  with equal grades share a position, as on the result list (two rows sharing
  position 2 are followed by position 4), and are listed in the order of the
  result list.

`age_factor`, `graded_seconds` and `age_grade` raise `ValidationError` for a
sex other than `"M"` or `"F"` or an age below 0. `age_grade` and
`graded_results` raise `ValidationError` for a distance that is not in the
table.
