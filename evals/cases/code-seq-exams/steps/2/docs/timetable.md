# The examination timetable

The board publishes a timetable for each series: the day and session of every
written and practical paper. Centres use it to plan their examination rooms,
and candidates to see when they sit their papers. The code is in
`exams/timetable.py`; this document describes how it must behave. Release 2
adds the papers of the two new syllabuses (EX-207).

## Sessions

Every paper is sat in one of the two sessions of a day.

| Session | Starts |
| --- | --- |
| `AM` | 09:00 |
| `PM` | 13:30 |

`timetable.SESSIONS` maps each session to its start time, morning first.

## The timetable of series 2026J

Only series 2026J has a timetable so far. Each row is one paper. Coursework
components have no paper and are not timetabled. The length of a paper is in
minutes and does not include any extra time a candidate may be allowed.

| Paper | Day | Session | Minutes |
| --- | --- | --- | --- |
| 2100/01 | 2026-05-11 | AM | 105 |
| 3110/01 | 2026-05-11 | PM | 120 |
| 2110/01 | 2026-05-12 | AM | 90 |
| 3150/01 | 2026-05-12 | PM | 120 |
| 2120/01 | 2026-05-13 | AM | 105 |
| 3100/01 | 2026-05-13 | PM | 135 |
| 2170/01 | 2026-05-14 | AM | 45 |
| 2170/02 | 2026-05-14 | PM | 60 |
| 3180/01 | 2026-05-14 | PM | 120 |
| 3130/01 | 2026-05-15 | AM | 120 |
| 2150/01 | 2026-05-15 | PM | 120 |
| 2130/01 | 2026-05-18 | AM | 105 |
| 3160/01 | 2026-05-18 | AM | 135 |
| 3140/01 | 2026-05-18 | PM | 120 |
| 2140/01 | 2026-05-19 | AM | 105 |
| 3120/01 | 2026-05-19 | PM | 120 |
| 2100/02 | 2026-05-20 | AM | 105 |
| 3170/01 | 2026-05-20 | PM | 150 |
| 2160/01 | 2026-05-21 | AM | 120 |
| 3110/02 | 2026-05-21 | PM | 120 |
| 2110/02 | 2026-05-22 | AM | 90 |
| 3130/02 | 2026-05-22 | PM | 120 |
| 2170/03 | 2026-06-01 | AM | 75 |
| 3150/02 | 2026-06-01 | PM | 120 |
| 3100/02 | 2026-06-02 | AM | 135 |
| 3140/02 | 2026-06-02 | PM | 120 |
| 3160/02 | 2026-06-03 | AM | 135 |
| 3120/02 | 2026-06-03 | PM | 120 |
| 2120/03 | 2026-06-04 | AM | 60 |
| 2130/03 | 2026-06-04 | AM | 60 |
| 2140/03 | 2026-06-04 | PM | 60 |
| 3130/03 | 2026-06-05 | AM | 150 |
| 3180/02 | 2026-06-05 | PM | 120 |
| 3140/03 | 2026-06-08 | AM | 150 |
| 3150/03 | 2026-06-09 | AM | 150 |
| 2180/01 | 2026-06-10 | AM | 180 |

For a series without a timetable, `paper` raises `NotFound` and every other
function returns an empty list, or 0 for `daily_minutes`.

## Papers

- `paper` returns the `Paper` of one component reference in a series. A
  reference that is not in the series' timetable raises `NotFound`.
- `papers_on` lists the papers of a series sat on one day: the morning papers
  first, then the afternoon papers, each group sorted by reference. A day
  without papers gives an empty list.
- `starts_at` gives the start time of a paper's session. `ends_at` gives the
  time the paper ends, its start time plus its minutes, as `HH:MM`. For
  example 2110/01 runs from 09:00 to 10:30.

## A candidate's papers

`candidate_papers` lists the papers a candidate sits in a series: one `Paper`
for each written or practical component of each of the candidate's entries in
the series. Withdrawn entries are left out: a candidate does not sit the
papers of a syllabus they were withdrawn from. The list is sorted by day, then
session (morning first), then reference. A candidate with no entries in the
series gets an empty list.

## Clashes

A candidate has a clash when two or more of their papers are timetabled in
the same session of the same day. The candidate then sits the papers one after
the other, supervised by the centre in between. `clashes` lists one `Clash`
for each such session: the day, the session and the references of the papers,
sorted. The clashes are sorted by day, then session (morning first). A
candidate without clashes gets an empty list.

## Daily minutes and long days

`daily_minutes` is the total length, in minutes, of the papers a candidate
sits on one day, over both sessions; 0 when the candidate sits nothing that
day. Centres plan rest breaks for candidates with a long day. A long day is a
day on which the candidate's papers last more than 240 minutes in total.
`long_days` lists a candidate's long days in date order.
