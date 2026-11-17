The files `orders.csv` and `refunds.csv` in the current directory hold one shop's sales records. Work out the net revenue for each calendar month and write it to `answer.json` in the current directory.

Files:
- `orders.csv`: `order_id`, `order_date`, `status`, `amount`.
- `refunds.csv`: `refund_id`, `order_id`, `refund_date`, `amount`.

Rules:
- Only orders with status `completed` or `shipped` count. Orders with status `cancelled` do not count.
- The `order_date` column uses two formats: `YYYY-MM-DD` and `MM/DD/YYYY` (month first). Every row is in one of these two formats.
- Two rows that are identical in every column are one order recorded twice. Count that order once.
- Each refund reduces net revenue in the calendar month of its `refund_date`, not the month of the order. `refund_date` is `YYYY-MM-DD`. Every refund refers to a counted order.
- Net revenue for a month is the sum of counted order amounts dated in that month, minus the sum of refund amounts dated in that month.
- Report every calendar month that has at least one counted order or at least one refund. Round each value to 2 decimal places.

Output: `answer.json` is one JSON object. Each key is a month as `YYYY-MM` and each value is a number. Shape example (the values here are not real):

```json
{"2023-01": 1234.5, "2023-02": 987.65}
```
