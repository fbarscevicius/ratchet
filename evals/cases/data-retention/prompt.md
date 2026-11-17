The files `signups.csv` and `events.csv` in the current directory describe the users of one app. Work out, for each signup-month cohort, the percentage of its users who were active in the following calendar month, and write the result to `answer.json` in the current directory.

Files:
- `signups.csv`: `user_id`, `signup_ts`.
- `events.csv`: `user_id`, `event_ts`. One row per event.

All timestamps are UTC in the form `YYYY-MM-DDTHH:MM:SSZ`. Calendar months are UTC calendar months.

Rules:
- Some users have two rows in `signups.csv`. A user belongs to one cohort only, the month of that user's earliest signup. Ignore the later row.
- A user is active in a month if the user has at least one event with a timestamp inside that month. A month runs from `00:00:00` on its first day up to and including `23:59:59` on its last day.
- The cohort of month M has a following month, M+1. The share for cohort M is the number of users in the cohort who are active in M+1, divided by the number of users in the cohort, times 100, rounded to 2 decimal places.
- `events.csv` holds events up to and including `2024-07-31T23:59:59Z` and none after. Report a cohort only when its following month lies entirely within that period. Leave out every other cohort.

Output: `answer.json` is one JSON object. Each key is a cohort month as `YYYY-MM` and each value is a number between 0 and 100. Shape example (the values here are not real):

```json
{"2023-01": 41.25, "2023-02": 38.0}
```
