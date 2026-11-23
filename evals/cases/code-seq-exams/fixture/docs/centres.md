# Centres and candidates

## Centres

A centre is a school or college approved by the board. It is known by its
centre number, five digits written as text, for example `41207`.

`ExamBoard.add_centre(number, name)` registers a centre and returns it. It
raises `ValidationError` when:

- the number is not text of exactly five digits;
- the name is empty or only spaces;
- a centre with that number is already registered.

Leading and trailing spaces are removed from the name before it is stored.

## Candidates

A candidate belongs to one centre. `ExamBoard.register_candidate(centre_number,
name, born_on, arrangements=())` registers a candidate and returns it. The
centre must exist (`NotFound` otherwise). The name may not be empty or only
spaces and is stored without leading and trailing spaces. `born_on` must be a
date. Any of these problems raises `ValidationError`.

`arrangements` holds the codes of the candidate's access arrangements, given
by the centre. They are stored as a tuple of text codes in the order given.
Registration only checks that each code is non-empty text.

### Candidate numbers

The board numbers the candidates of each centre in the order they are
registered. The first candidate registered at a centre gets number `0001`, the
second `0002`, and so on: always four digits with leading zeros, counted
separately for each centre. A candidate is identified by the pair of centre
number and candidate number; two centres both have a candidate `0001`.

Because candidate numbers are four-digit text, sorting by candidate number
puts them in the order of registration. Every list in this repository that is
"sorted by candidate number" relies on that.

- `get_candidate(centre_number, candidate_number)` returns a candidate and
  raises `NotFound` for an unknown pair.
- `candidates(centre_number)` lists the candidates of a centre, sorted by
  candidate number. It raises `NotFound` for an unknown centre.
