# Access arrangements

Candidates with a disability, a medical condition or a learning difficulty
can be granted access arrangements: extra time, a reader, a scribe, an
enlarged paper and so on. The centre applies to the board, and the codes of the
arrangements granted are kept on the candidate (`Candidate.arrangements`,
`centres.md`). The code is in `exams/access.py`; this document describes how
it must behave. Arrangements decide how long a candidate's papers last and
which room the candidate sits in (`invigilation.md`).

## The arrangements

| Code | Arrangement | Extra time | Separate room |
| --- | --- | --- | --- |
| BI | Bilingual dictionary | 10% | no |
| BR | Braille paper | 100% | yes |
| CO | Coloured overlay | 0% | no |
| CR | Computer reader | 25% | no |
| ET10 | Extra time, 10% | 10% | no |
| ET25 | Extra time, 25% | 25% | no |
| ET50 | Extra time, 50% | 50% | no |
| LP | Enlarged paper | 10% | no |
| MP | Modified language paper | 25% | no |
| PA | Practical assistant | 0% | yes |
| PR | Prompter | 0% | yes |
| RB | Supervised rest breaks | 0% | no |
| RD | Reader | 25% | yes |
| SC | Scribe | 25% | yes |
| SL | Sign language interpreter | 25% | yes |
| SR | Separate room | 0% | yes |
| WP | Word processor | 0% | no |

`access.ARRANGEMENTS` maps each code to its `Arrangement`: the code, the
description in the table, the extra time as a whole percentage and whether
the arrangement needs a separate room. `arrangement` returns one of them and
raises `NotFound` for a code that is not in the table.

## Extra time

A candidate can hold several arrangements. Their extra times are not added
together: the extra time of a candidate is the largest extra time among their
arrangements, and 0 for a candidate with none. `extra_time` gives it for a
collection of codes; an unknown code raises `NotFound`.

`adjusted_minutes` gives the length of a paper for a candidate: the paper's
minutes plus the extra time as a share of them, that share rounded to whole
minutes as `README.md` says. A 105-minute paper with 25% extra time lasts
105 + 26.25, so 131 minutes; with 10% extra time it lasts 105 + 10.5, so 115
minutes (10.5 goes to the even number, 10).

## Separate rooms

`needs_separate_room` is true when at least one of the candidate's
arrangements needs a separate room, and false otherwise (including for a
candidate with no arrangements).
