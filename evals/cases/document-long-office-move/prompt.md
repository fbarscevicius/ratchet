This directory holds the working material for the office relocation of Halden Ridge Analytics from 40 Tanner Row to Kestrel Wharf Level 4: three sets of meeting minutes, an email thread, vendor quotes, a lease summary, a floor plan, a staff list and a conventions note. Read all of it, then write the project plan and budget to `plan.json` in this directory. The file must follow `schema.json`.

`policy-note.md` states every convention you need: working days and holidays, how to resolve relative dates, which document wins when two disagree, who may own a task, how seats are counted, minimum orders, discount tiers, rounding, and the approval ladder. Apply it exactly. Only decisions that still stand at the end of the material belong in the plan. Leave out anything that was dropped or superseded.

Identifiers. Match is by identifier, never by wording, so use these exactly.

- `tasks`: one entry per task that stands, with `key` from the list below and the category shown. A task that was dropped has no entry. `owner` is a `staff_id` from `staff.csv`. `start_date` and `due_date` are YYYY-MM-DD. `depends_on` is a list of task keys. `title` is optional.

| Key | Category | What it is |
| --- | --- | --- |
| LEASE_SURRENDER_NOTICE | legal | serve the surrender notice on Tanner Row |
| FIRESTOP_INSPECTION | facilities | landlord's fire-stopping inspection on Level 4 |
| CABLING_INSTALL | it | data cabling installation on Level 4 |
| AV_INSTALL | it | audio-visual installation on Level 4 |
| FURNITURE_ORDER | procurement | place the furniture order |
| FURNITURE_DELIVERY | logistics | deliver the furniture to Level 4 |
| MOVER_BOOKING | procurement | book the removals firm |
| LIFT_BOOKING | facilities | book the loading bay and goods lift for the move day |
| SEAT_PLAN_PUBLISH | people | publish the seat plan |
| STAFF_COMMS | comms | first staff announcement about the move |
| SECURITY_PASSES | facilities | obtain building passes for Level 4 |
| PACK_DAY | logistics | staff pack their desks |
| MOVE_EXECUTION | logistics | the move itself, on the move day |
| DILAPIDATIONS_WORKS | facilities | complete the dilapidations works at Tanner Row |
| KEY_HANDBACK | legal | hand back the Tanner Row keys |
| BUDGET_SIGNOFF | finance | sign off the project budget |
| PLANT_RELOCATION | facilities | relocate the office plants |
| PHONE_LINE_PORTING | it | port the telephone lines |

- `milestones`: exactly the keys MOVE_DAY (the move day in force), SURRENDER_NOTICE_DEADLINE (the last day the Tanner Row notice may be received, as the lease and the conventions note give it) and DILAPIDATIONS_DEADLINE (the last day the dilapidations works may be completed, likewise).
- `budget.lines`: one line for each item to be bought, identified by `vendor` and `item_code` exactly as in the quote. Use the vendors Orrin Office Supply, Lumen Cable & AV and Fenwick Removals. Include a line only for items that the final decisions buy. `quantity` is the quantity ordered, `unit_price_minor` the unit price in pence after any tier discount and rounding, `line_total_minor` is quantity times unit price, and `approver_role` is set by the line total. `option` is optional. `total_minor` is the sum of the line totals and `total_approver_role` is the role for that total. The currency is GBP.
- `seat_allocation`: rows of zone, team and count. For each team the counts sum to that team's seated headcount. Zones, capacities and placement rules are in `floor-plan.md`, as changed by later decisions. Several different layouts can satisfy the rules, so any layout that satisfies all of them is accepted.
- `risks`: one entry for each risk that stands in the final risk register, with `key` from LIFT_ACCESS, CABLING_SLIP, BUDGET_OVERRUN, KEY_PERSON_LEAVE, the `owner` (staff_id) and `category` the latest meeting records. `description` is optional.

Further rules.

- Dates resolve under `policy-note.md`, section 2. A task whose due date follows from a lease date uses the adjusted lease date.
- Order of arrays does not matter. Each task key, milestone key, risk key and (vendor, item code) pair appears at most once.
- Each task's `depends_on` lists the keys of the tasks the material says must be finished first, as `policy-note.md` section 9 describes. A task that depends on nothing has an empty list.
- Every key a task or risk uses must come from the lists above. Do not invent identifiers.
