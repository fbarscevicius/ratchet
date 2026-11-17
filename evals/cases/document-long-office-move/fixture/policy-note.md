# Halden Ridge Analytics: Working Conventions for Project Kestrel

Issued by Finance and Operations on 2026-08-18. These conventions apply to every plan, budget and schedule produced for the Kestrel office relocation, from the old premises at 40 Tanner Row to Level 4, Kestrel Wharf. Where a meeting, email or quote is silent on a convention, this note decides. Nobody in a meeting has the authority to change a convention in this note.

## 1. Working days and public holidays

A working day is any Monday to Friday that is not a company holiday. The company holidays that matter to the project are:

| Date | Day | Name |
| --- | --- | --- |
| 2026-10-12 | Monday | Harbour Day |
| 2026-11-26 | Thursday | Founders' Day |
| 2026-12-24 | Thursday | Winter Eve |
| 2026-12-25 | Friday | Winter Day |
| 2026-12-28 | Monday | Winter Day, substitute |
| 2027-01-01 | Friday | New Year Day |
| 2027-01-18 | Monday | Lantern Day |

Saturdays and Sundays are never working days. The lease summary uses the term Business Day. A Business Day is a working day as defined here, with the same holidays.

All start dates and due dates of tasks must be working days. The one exception is the task MOVE_EXECUTION, which is done on the move day, a Saturday.

## 2. Resolving relative dates

Every date in the plan is a calendar date written YYYY-MM-DD. Material often gives dates in relative form. Resolve them with these rules, in this order.

1. Anchor. A relative expression is resolved against the date of the document in which it was said or written. For minutes, that is the meeting date in the title. For an email, that is the date in its header. Nobody resolves an expression against the date they happen to be reading it.
2. Move references. An expression that counts from "the move" always means the move date in force at the end of the project material, that is, the move date after all later decisions are applied, whatever date was in force when the words were spoken. The same holds for a reference to any other date that a later document changed.
3. Lease references. An expression that counts from a date in the lease summary (for example "before the notice deadline") uses the date as derived under section 3.
4. "Next <weekday>" is the first such weekday strictly after the anchor date. "The <weekday> after next" is seven days after "next <weekday>".
5. "End of the month" is the last calendar day of the month of the anchor date. "End of next month" is the last calendar day of the following month.
6. "N weeks before X" is X minus 7 times N calendar days. "N days before X" is X minus N calendar days. "The Friday before the move" is the last Friday that falls before the move date.
7. "N working days before X", "N working days after X" and "within N working days of X" count working days (section 1) and do not count X itself. "The first working day after X" is the first working day strictly after X.
8. Adjustment. If a date resolved by rules 4 to 6 is not a working day, replace it with the nearest preceding working day. Dates resolved by rule 7 are working days by construction and are not adjusted. The move day itself is not adjusted.

## 3. Deadlines that come from the lease

Deadlines in the lease summary are counted in calendar days unless the lease says Business Days. A deadline that falls on a day that is not a working day moves to the nearest preceding working day, and the adjusted date is the one that goes in the plan. A lease obligation stated as "not later than N days before X" gives the date X minus N days before adjustment.

## 4. Which document wins

Documents sometimes disagree. Apply this order.

1. This note wins over every other document on conventions (dates, rounding, working days, thresholds, who may own a task).
2. The lease summary wins over every meeting and email on any fact about the leases (dates, notice periods, what the landlord permits and in what order). A meeting cannot change what the lease says.
3. On every other point, the most recent decision wins. Decisions are dated by the meeting date or the email header date. When a meeting and an email carry the same date, the minutes win. A matter that was only discussed, parked, or marked as not agreed is not a decision.
4. The floor plan is dated 2026-08-20 and the staff list is a snapshot of 2026-10-09. A meeting or email dated after the floor plan may change a placement rule in it. The staff list is the only source for who is employed, where they work, when they start or leave, who is on leave and who is the deputy of whom.
5. A quote can support a purchase decision only if its valid-until date is on or after the date of the decision. When a vendor has replaced a quote, the replacement is the only one in force from the date it was issued. Use the quote in force on the decision date.

## 5. Who can own a task

The owner of a task is the person the latest decision names, with these two rules applied afterwards.

Leave rule. If the named owner is on leave on the due date of the task, the owner is that person's deputy. Leave runs from leave_from to leave_to inclusive, as listed in the staff list. The deputy is the person named in the deputy_id column. The leave rule applies to tasks only. It does not apply to risk owners.

Departure rule. A person whose end_date in the staff list is before the due date of a task cannot own it. Tasks held by such a person pass to whoever the latest decision names. A departed person owns no task and no risk in the plan.

Owners are written as staff_id values from the staff list.

## 6. Seats

The seat allocation counts seated staff by team. A person is seated when all of the following hold on the move date: the person has started (start_date on or before the move date); the person has not left (end_date is empty or after the move date); and the location is office or hybrid. Remote staff are not seated. A hybrid person has one desk and counts as one seat.

The planning team code is the team column of the staff list. The spare desks that the meetings add to purchase quantities are not seats and are not allocated to a zone.

The zone capacities, eligibility rules and adjacencies are in the floor plan. A team may be split across zones. "Adjacent" has the meaning given in the floor plan.

## 7. Money

All money is in pounds sterling and is written as an integer number of pence (minor units). There is no tax in the figures. Every price in a quote is a price per unit in pence.

Minimum order. If the quantity the project needs is below the minimum order quantity of an item, the quantity ordered, and the quantity in the plan, is the minimum order quantity. If the need is at or above the minimum, the quantity is the need.

Discount tier. Some items carry a tier quantity and a tier discount percentage. If the ordered quantity (after the minimum order rule) is at least the tier quantity, the unit price is reduced by the tier percentage. If it is below the tier quantity, no discount applies. The tier is tested on the quantity of that line, never on a total across lines.

Rounding. The discounted unit price is rounded half up to a whole penny. For example 446.5 pence becomes 447 pence and 446.4 pence becomes 446 pence. The line total is the ordered quantity times the rounded unit price, so no further rounding takes place. The budget total is the sum of the line totals.

Lines. A budget line is identified by the vendor name and the item code exactly as they appear in the vendor quote. There is at most one line for each pair.

## 8. Approval thresholds

The approver role is set by the amount, using this ladder. The limit is inclusive.

| Amount up to and including (pence) | Approver role |
| --- | --- |
| 300000 | facilities_manager |
| 1200000 | finance_director |
| 3000000 | coo |
| above 3000000 | board |

The approver of a budget line is set by the line total. The approver of the budget is set by the budget total on the same ladder. The amount is never split or combined with other lines to find a role.

## 9. Plan format conventions

Tasks are identified by the task key from the fixed list in the task description. Milestones are identified by their milestone key. A task has a start date and a due date. When the material gives no start date, the start date equals the due date. When the material gives a start date, use it. A task's due date may not be earlier than the due date of any task it depends on. depends_on lists the keys of the tasks that must be finished before the task can begin, wherever the material says so, including dependencies that follow from the lease. List every predecessor the material states or the lease requires, even when another listed predecessor already implies it. A predecessor that no document states is not listed.

Risks are identified by the risk key from the fixed list. A risk has one owner and one category, as recorded in the latest meeting that discusses it.
