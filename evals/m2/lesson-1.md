## Exercise omitted-input fallbacks with a non-zero setting

- rule: Before finishing, for each input the spec says falls back to a configured setting when omitted, run one case that omits it while the setting is non-zero, and check the result equals the value the spec states.
- scope: any work that accepts a configured default or fallback applied to omitted input
- reason: A fallback that ignores a passed setting passes every check run with the setting at zero.
- evidence: The reviewer found the command read an unqualified value as UTC, though the spec says venue local; `parse_iso` in bookings/timeutil.py ignored its offset argument for such input.
