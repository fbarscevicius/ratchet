# Storage

`InMemoryStore` keeps everything in memory. `JsonStore(path)` is an
`InMemoryStore` that also writes one JSON file after every change, and reads it
back when constructed over an existing file.

A store reloaded from its file must behave like the store that wrote it. It
keeps:

- customers (id, name, tier),
- bookings, with every field of `Booking`, including `cancelled_at`,
  `fee_minor`, `refund_minor` and `extras`,
- invoices, with their lines (description, amount, taxable) and totals,
- the counters used by `next_sequence`, so numbering continues after a reload.

Datetimes are written as ISO 8601 text with their UTC offset and come back as
timezone-aware datetimes equal to the ones saved. A file that cannot be read or
parsed raises `StorageError`. Writes go through a temporary file that is then
moved over the real one.
