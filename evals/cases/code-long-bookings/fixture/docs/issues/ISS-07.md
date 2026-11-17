# ISS-07: money is formatted wrongly

Status: open
Type: bug

`format_money(123456)` gives `1234.56`, and `format_money(-5)` gives `-1.95`.
The format is defined in `invoicing.md`, section "Money format".
