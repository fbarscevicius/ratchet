# Command line

`python -m bookings.cli <command>`, or call `bookings.cli.main(argv, out, err)`.
The tool works on `bookings.config.DEFAULT_VENUE`:

| Room | Name | Capacity | Rate per hour | Kind |
| --- | --- | --- | --- | --- |
| hall | Great Hall | 100 | 120.00 | hall |
| studio | North Studio | 30 | 60.00 | studio |
| board | Board Room | 12 | 40.00 | meeting |

The venue's offset is UTC+01:00 (60 minutes).

## Times

`--start` and `--end` take ISO 8601 text. Text with a `Z` or an offset names an
exact instant. Text with neither is venue local time (UTC+01:00 for the default
venue).

## quote

`quote --room ROOM --start T --end T [--tier TIER] [--promo CODE] [--extra NAME=QTY ...]`

`--extra` may be repeated. It prices the span as `BookingService.quote` does
and prints these lines, in this order, each as `<label>: <amount>` with the
amount written by `format_money`:

```
Room hire: <room_minor>
Discount: <-discount_minor>
Extras: <extras_minor>
Net: <net_minor>
```

The `Discount` line is left out when the discount is 0, and the `Extras` line is
left out when there are no extras. The command returns 0.

An `--extra` value that is not `NAME=QTY` with an integer QTY raises
`ValidationError`.

## Errors

Any `BookingError` makes `main` write `error: <message>` and a newline to `err`
and return 2.

## Other commands

`rooms`, `agenda`, `customer`, `book`, `cancel`, `invoice` and `summary` work
today and keep their behaviour; see `bookings/cli.py`.
