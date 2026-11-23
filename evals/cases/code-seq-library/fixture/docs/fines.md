# Overdue fines

An item returned after its due date is overdue. `overdue_fine(item, member,
due_on, returned_on)` works out the fine in these steps, in this order:

1. **Days late.** The number of days from `due_on` to `returned_on`. An item
   returned on or before its due date is 0 days late; an item returned the day
   after its due date is 1 day late. `days_late(due_on, returned_on)` gives it.
2. **Amount.** Days late times the daily rate of the item's kind:

   | Kind | Daily rate |
   | --- | --- |
   | `book` | 0.20 |
   | `audiobook` | 0.20 |
   | `dvd` | 1.00 |
   | `magazine` | 0.10 |

3. **Category.** By the member's category on the day of return: a junior pays
   nothing, a senior pays half of the amount of step 2, rounded to a whole
   penny, and an adult pays the amount of step 2.
4. **Cap.** No loan is fined more than 8.00: a result of step 3 above 8.00
   becomes 8.00. The cap applies to what the member pays after step 3.

`Library.return_item` stores the fine in the loan's `fine_pence`.
