# Finish times, penalties and the result list

## Times

`parse_time(text)` reads a time written `H:MM:SS` or `M:SS` (minutes may have
any number of digits in the second form) and returns whole seconds. Minutes and
seconds after a colon are two digits below 60. Anything else raises
`ValidationError`.

`format_time(seconds)` writes whole seconds as `H:MM:SS`, with the hours not
padded: 1198 seconds is `0:19:58` and 4000 seconds is `1:06:40`.

## Recording a finish

`RaceDesk.record_finish(race_id, runner_id, time, penalty_seconds=0)` stores
the recorded time in `seconds` and the penalty in `penalty_seconds`, and sets
the status to `finished`. The time must be above 0 and the penalty 0 or above.

A penalty is time added by the referee, for example for cutting a corner of the
course. The recorded time is never changed by a penalty.

## The result list

`rank(store, race_id)` and `RaceDesk.results(race_id)` give the result list of
a race, one `Placing` for each entry with status `finished`. Entries with any
other status are not on it. The list is made in these steps, in this order:

1. **Result time.** Each finisher's result time is the recorded time plus the
   penalty.
2. **Order.** Finishers are ordered by result time, fastest first. Finishers
   with the same result time are ordered by runner id.
3. **Positions.** The first finisher has position 1. A finisher whose result
   time equals the result time of the finisher above shares that finisher's
   position. Otherwise the position is the finisher's place in the list,
   counting from 1. Two finishers sharing position 2 are followed by position 4.
4. **Categories.** `category` is the runner's category on race day
   (`categories.md`). `category_position` is worked out as in step 3 among the
   finishers of the same category only, in the order of step 2.

`Placing.seconds` is the result time. `Placing.bib` is the entry's bib.

Unless a document says otherwise, "position" in any rule means the position on
this list.
