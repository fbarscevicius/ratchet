Read `transcript.md` in this directory. Extract the action items agreed in the meeting and write them to `actions.json` in this directory. The file must follow `schema.json`.

Rules:

- `meeting_date` is the meeting date from the transcript header, as YYYY-MM-DD.
- Include only action items that were agreed and still stand at the end of the meeting. Where the transcript changes an owner or a deadline later, the later statement wins. Leave out anything discussed and then dropped.
- `owner` is the person who ends up responsible, written exactly as in the enum.
- `due` is a calendar date, YYYY-MM-DD, with no relative wording. Resolve relative dates against the meeting date: "tomorrow" is the next day; "next <weekday>" is the first such weekday after the meeting date; "in two weeks" is 14 days after the meeting date; "end of month" is the last day of the meeting's month and "end of next month" the last day of the following month. A date given without a year is in the year of the meeting. A date given only as a day of the month means the next such day on or after the meeting date.
- `depends_on` lists the ids of actions the transcript says must be finished or confirmed first. Use an empty list when there are none. Record a dependency only where the transcript names the specific action that must finish first.
- Order actions by `due` date, earliest first, and number the ids A1, A2, A3 and so on in that order. Each action has its own due date.
