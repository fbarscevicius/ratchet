# The overdue report

`overdue_report(store, day)` returns text with one line for each open loan
whose `due_on` is before `day`, ordered by `due_on` and then by barcode:

```
<barcode> <title> | <member name> | due <due_on> | <n> days
```

`<due_on>` is written `YYYY-MM-DD` and `<n>` is `days_late(due_on, day)`. A last
line `Overdue: <count>` follows. Every line ends with a newline. With no
overdue loans the report is the single line `Overdue: 0`.
