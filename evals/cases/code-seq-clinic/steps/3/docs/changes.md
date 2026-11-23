# Changes to earlier rules

Release 3 changes one rule of an earlier release. The rule below replaces the
one it names; everything else in that document stays as it is.

## Reminder window (`reminders.md`, "Reminders")

The nurses found that owners who missed a booster were never reminded. From
this release, `reminders(store, day)` gives one reminder for each animal and
vaccine whose due date is from 14 days before `day` to 28 days after `day`,
both inclusive. A vaccine that fell due 14 days before `day` is still reminded;
one that fell due 15 days before is not.

This replaces the earlier window of `day` to 21 days after `day`. The rule on
appointments already booked, the order of the reminders and the due dates are
unchanged.
