# Rules shared by every feature of this release

These two rules apply to all six features of this release: age grading, teams,
series, fees, bibs and export. The feature files do not repeat them.

## R1. Club membership

A runner's `club` holds the club code as the runner wrote it, so it may be in
lower case or have spaces before or after it (`" tsr "`). Wherever a feature of
this release uses a runner's club, the runner belongs to the stored club whose
code equals the runner's `club` with the surrounding spaces removed and put in
capital letters. Every club in the store counts, affiliated or not.

A runner whose `club` is `None`, is empty or blank, or matches no stored club,
is **unattached**. An unattached runner belongs to no club: they count as a
member of no club in team scoring, and they count as not belonging to an
affiliated club in fees.

Wherever a feature of this release shows a runner's club, it shows the stored
club's code (`TSR`), never the text the runner wrote. For an unattached runner
it shows nothing: an empty field.

## R2. Withdrawn entries

An entry with status `withdrawn` counts, in every feature of this release, as if
it had never been made:

- it holds no bib: `allocate_bibs` gives it no number, and sets the `bib` of a
  withdrawn entry that still holds a number to `None`, so that number is free to
  give to another entry;
- it owes nothing: every amount `entry_fee` gives for it is 0, and `takings`
  leaves it out;
- it is on neither CSV list of `export.md`.
