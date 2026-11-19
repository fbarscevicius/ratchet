# League series standings

The league series is a set of races. Runners score points in each race and the
best scores count. The series lives in the new module `raceday/series.py`. Men
and women have separate standings.

## Points in one race

1. **Sex position.** Take the race's result list (`results.md`) and keep the
   finishers of one sex, in the order of the list. Their sex positions are
   worked out as the positions of the result list are, among these finishers
   only: the first has 1, a finisher whose result time equals the one above
   shares that position, and otherwise the position is the place in this
   shorter list.
2. **Points.** A finisher's points are 101 minus their sex position, and never
   fewer than 1. The first man scores 100, the second 99, the hundredth 1, and
   so does every man after him.

A runner who is not on the result list of a race scores nothing in it.

## Standings

1. **Races.** A runner's `races` is the number of series races in which they
   scored points.
2. **Qualifying.** Only runners with points in at least three series races are
   in the standings.
3. **Score.** A runner's series score is the sum of their four highest race
   points. A runner with points in fewer than four races adds up all of them.
4. **Order.** Runners are ordered by series score, highest first. Between equal
   scores, the runner with the higher best single race score ranks higher.
   Runners equal on both share a position and are listed by runner id.
   Positions follow the pattern of the result list: two runners sharing
   position 2 are followed by position 4.

## Names

- `race_points(store, race_id, sex) -> dict`: runner id to points in that race,
  for every finisher of that sex.
- `Standing(position, runner_id, points, races)`, a frozen dataclass. `points`
  is the series score.
- `series_standings(store, race_ids, sex) -> list[Standing]`. `race_ids` is
  the list of series race ids.

`sex` is `"M"` or `"F"`; any other value raises `ValidationError`. An unknown
race id raises `NotFound`.
