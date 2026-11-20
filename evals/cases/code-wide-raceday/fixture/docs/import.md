# Importing entries

The online entry form downloads as CSV text with the header
`race,id,name,born_on,sex,club`. `import_entries(desk, text)` reads it:

- `born_on` is written `YYYY-MM-DD`. `sex` may be in either case and is stored
  in capitals. An empty `club` is stored as `None`; any other `club` is stored
  as written.
- A runner whose id is not yet registered is registered from the row. A
  runner who is already registered is not changed.
- Each row then enters its runner in its race, as `RaceDesk.enter` does, with
  the same rules.

Every row is checked before anything is stored: a header of another form, a
row with the wrong number of fields, a bad date, an unknown race or the same
runner twice for one race raises `ValidationError` naming the line, and nothing
is stored. It returns the entries made, in the order of the rows.
