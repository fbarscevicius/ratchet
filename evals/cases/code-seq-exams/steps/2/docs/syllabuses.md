# Syllabuses

## Levels and grades

Every syllabus is set at one of two levels.

| Level | Name | Grades, best first |
| --- | --- | --- |
| `STD` | Standard certificate | `5`, `4`, `3`, `2`, `1` |
| `ADV` | Advanced certificate | `A*`, `A`, `B`, `C`, `D`, `E` |

Below the lowest grade of its level an entry is ungraded, `U`. An entry whose
candidate was absent from every component gets `X` (see `grading.md`). `U` and
`X` are written on the results list like grades but are not grades of a level:
`grades_for(level)` leaves them out.

## Components

A syllabus is examined in components. Each component has a code, unique within
its syllabus, and one of three kinds:

- `written`: a paper sat in the examination hall and marked by the board;
- `practical`: a practical examination sat at the centre under examination
  conditions and marked by the board;
- `coursework`: work done during the course, marked by the centre.

Each component has a maximum mark, the highest raw mark a candidate can score
on it, and a weighted maximum, the share of the syllabus total that the
component carries. Raw marks are scaled to the weighted maximum as `marks.md`
says. The weighted maxima of the components of a syllabus add up to the
syllabus maximum: 100 at `STD` level and 200 at `ADV` level.

## The syllabuses

Syllabuses 2180 and 3180 are new in release 2 (EX-207).

Each row is one component. Rows of one syllabus are in component order, which
is the order of `Syllabus.components`.

| Syllabus | Title | Level | Component | Component title | Kind | Max mark | Weighted max |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2100 | English Language | STD | 01 | Reading | written | 60 | 50 |
| 2100 | English Language | STD | 02 | Writing | written | 64 | 50 |
| 2110 | Mathematics | STD | 01 | Non-calculator | written | 80 | 50 |
| 2110 | Mathematics | STD | 02 | Calculator | written | 80 | 50 |
| 2120 | Biology | STD | 01 | Theory | written | 70 | 70 |
| 2120 | Biology | STD | 03 | Practical skills | practical | 36 | 30 |
| 2130 | Chemistry | STD | 01 | Theory | written | 70 | 70 |
| 2130 | Chemistry | STD | 03 | Practical skills | practical | 36 | 30 |
| 2140 | Physics | STD | 01 | Theory | written | 75 | 70 |
| 2140 | Physics | STD | 03 | Practical skills | practical | 36 | 30 |
| 2150 | Geography | STD | 01 | Written paper | written | 75 | 70 |
| 2150 | Geography | STD | 02 | Fieldwork | coursework | 40 | 30 |
| 2160 | History | STD | 01 | Written paper | written | 80 | 70 |
| 2160 | History | STD | 02 | Historical investigation | coursework | 50 | 30 |
| 2170 | French | STD | 01 | Listening | written | 40 | 25 |
| 2170 | French | STD | 02 | Reading | written | 50 | 25 |
| 2170 | French | STD | 03 | Writing | written | 60 | 50 |
| 2180 | Art and Design | STD | 01 | Externally set task | practical | 80 | 40 |
| 2180 | Art and Design | STD | 02 | Portfolio | coursework | 120 | 60 |
| 3100 | English Literature | ADV | 01 | Poetry and drama | written | 75 | 80 |
| 3100 | English Literature | ADV | 02 | Prose | written | 75 | 80 |
| 3100 | English Literature | ADV | 03 | Comparative essay | coursework | 50 | 40 |
| 3110 | Mathematics | ADV | 01 | Pure mathematics | written | 100 | 100 |
| 3110 | Mathematics | ADV | 02 | Applied mathematics | written | 100 | 100 |
| 3120 | Further Mathematics | ADV | 01 | Core | written | 120 | 100 |
| 3120 | Further Mathematics | ADV | 02 | Options | written | 120 | 100 |
| 3130 | Biology | ADV | 01 | Biological processes | written | 110 | 80 |
| 3130 | Biology | ADV | 02 | Diversity of life | written | 110 | 80 |
| 3130 | Biology | ADV | 03 | Practical examination | practical | 60 | 40 |
| 3140 | Chemistry | ADV | 01 | Physical and inorganic | written | 105 | 80 |
| 3140 | Chemistry | ADV | 02 | Organic | written | 105 | 80 |
| 3140 | Chemistry | ADV | 03 | Practical examination | practical | 60 | 40 |
| 3150 | Physics | ADV | 01 | Mechanics and fields | written | 110 | 80 |
| 3150 | Physics | ADV | 02 | Waves and particles | written | 100 | 80 |
| 3150 | Physics | ADV | 03 | Practical examination | practical | 60 | 40 |
| 3160 | Economics | ADV | 01 | Markets | written | 80 | 100 |
| 3160 | Economics | ADV | 02 | The national economy | written | 80 | 100 |
| 3170 | Computer Science | ADV | 01 | Theory and algorithms | written | 140 | 140 |
| 3170 | Computer Science | ADV | 02 | Programming project | coursework | 70 | 60 |
| 3180 | Psychology | ADV | 01 | Approaches | written | 96 | 100 |
| 3180 | Psychology | ADV | 02 | Research methods | written | 96 | 100 |

The catalogue is fixed in code (`exams.catalogue`); there is no way to add a
syllabus at run time.
