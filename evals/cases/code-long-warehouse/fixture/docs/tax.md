# Tax

## Classes

Every product has one tax class (`catalog.md`):

| Class | Rate |
| --- | --- |
| `standard` | 20% |
| `reduced` | 5% |
| `zero` | 0% |

## Working out tax

Tax on a quote or an invoice is worked out once per tax class:

1. Add up the nets of all the lines in the class. The small order charge
   (`pricing.md`) is added to the sum of the `standard` class.
2. Take the class rate of that sum and round it once.
3. `tax_cents` is the sum of the class amounts.

Tax is never worked out or rounded line by line. Finance checks invoices against
a sheet that works this way, so a line-by-line result that is a cent out counts
as wrong.

Customers outside the tax area are described in `customers.md`.
