# Rooms and invigilators

For every examination session a centre seats its candidates in rooms and
books invigilators to supervise them. The board publishes the number of
invigilators each centre needs, and its inspectors check the centres against
it. The code is in `exams/invigilation.py`; this document describes how it
must behave. Papers, sessions and a candidate's papers are described in
`timetable.md`; access arrangements in `access-arrangements.md`.

## Rooms

A centre uses up to three kinds of room in a session.

| Room | Who sits there | Candidates per invigilator |
| --- | --- | --- |
| `hall` | every candidate not placed in another room | 30 |
| `extra` | candidates with a long extra time | 20 |
| `separate` | candidates whose arrangements need a separate room | 1 |

`invigilation.ROOMS` holds the three rooms in the order of the table.

`room_for` gives the room of a candidate from the codes of their
arrangements:

1. A candidate with an arrangement that needs a separate room sits in
   `separate`, whatever their extra time.
2. Otherwise a candidate whose extra time is 25% or more sits in `extra`, so
   that the hall is not disturbed when its papers end.
3. Every other candidate, including one with no arrangements, sits in
   `hall`.

## Invigilators

`invigilators_for` gives the number of invigilators a room needs for a number
of candidates: the number of candidates divided by the room's candidates per
invigilator, rounded up to a whole invigilator. A room with no candidates
needs none. So a hall with 30 candidates needs 1 invigilator and one with 31
needs 2; an extra-time room with 21 candidates needs 2; a separate room needs
one invigilator per candidate.

## A session at a centre

- `session_candidates` lists the centre's candidates who sit at least one
  paper in a session (a day and `AM` or `PM`) of a series, sorted by
  candidate number. Papers are those of `timetable.candidate_papers`, so
  withdrawn entries play no part. A candidate with a clash, who sits two
  papers in the session, sits them in one room one after the other and
  appears once.
- `room_plan` gives one `RoomCount` for each room that holds at least one
  candidate in the session, in the order `hall`, `extra`, `separate`: the
  room, the number of candidates in it and the number of invigilators it
  needs. A session in which the centre has no candidates gives an empty list.
- `duty` is the number of invigilators the centre needs over a whole day:
  the invigilators of every room of the morning session plus those of every
  room of the afternoon session.
