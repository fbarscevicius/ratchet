# Club team scoring

Clubs compete as teams in every league race. Team scoring lives in the new
module `raceday/teams.py`. Men's and women's teams are scored separately.

## Scoring

1. **Counting runners.** For one sex, take the race's result list
   (`results.md`) and keep the runners of that sex who belong to a club. A
   club's counting runners are its runners on that list, in the order of the
   list.
2. **Teams.** A men's team has four scorers and a women's team has three. A
   club's first four men (or three women) form its `A` team. Its next four men
   (or three women) form its `B` team. A club has at most these two teams. A
   team that does not have its full number of scorers is not scored and is not
   listed.
3. **Points.** A team's points are the sum of its scorers' positions on the
   result list. Positions are those of the whole result list, men and women
   together; a shared position counts as it is shown.
4. **Order.** Teams are ordered by points, lowest first. Between teams with
   equal points, the team whose last scorer has the lower position ranks
   higher. Teams equal on both share a position and are listed by club code,
   then by team letter. Team positions follow the same pattern as the result
   list: two teams sharing position 2 are followed by position 4.

`A` and `B` teams of every club are ordered together in one list.

## Names

- `TeamResult(position, club, team, points, scorers)`, a frozen dataclass.
  `club` is the club code, `team` is `"A"` or `"B"`, and `scorers` is a tuple
  of the scorers' runner ids in the order of the result list.
- `team_results(store, race_id, sex) -> list[TeamResult]`. `sex` is `"M"` or
  `"F"`; any other value raises `ValidationError`.
