# ISS-05: data lost when a JSON store is reopened

Status: open
Type: bug

After `JsonStore(path)` is reopened, booking start times are naive datetimes
and comparing them with aware ones raises `TypeError`. Cancellation details,
invoices and the invoice counter are not there either, so the next invoice gets
a number that is already used. What the file must keep is in `storage.md`.
