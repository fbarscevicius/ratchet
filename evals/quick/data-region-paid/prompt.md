The files `customers.csv`, `orders.csv` and `payments.csv` in the current directory hold one company's customers, order lines and payments. Work out the total amount paid per region and write it to `answer.json` in the current directory.

Files:
- `customers.csv`: `customer_id`, `name`, `region`. The region is empty for some customers.
- `orders.csv`: one row per order line, with `order_id`, `customer_id`, `line_no`, `sku`, `line_amount`. An order can have several lines. Every line of an order carries the same `customer_id`.
- `payments.csv`: `payment_id`, `order_id`, `amount`, `status`. An order can have several payments, or none. `status` is `paid`, `failed` or `pending`.

Rules:
- Only payments with status `paid` count. Add up the `amount` of each counted payment exactly once. Line amounts are not part of the total.
- A payment belongs to the region of the customer who placed its order.
- Customers whose region is empty go under the region name `unknown`.
- Round each total to 2 decimal places.

Output: `answer.json` is one JSON object. Each key is a region name and each value is a number. Shape example (the names and values here are not real):

```json
{"Alpha": 1000.5, "Beta": 2500.0, "unknown": 310.25}
```
