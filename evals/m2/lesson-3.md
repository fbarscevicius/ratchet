## Trace implicit inputs through their code path

- rule: Before finishing, feed each input the spec calls implicit or defaulted through its exact code path, and compare the output with the spec's wording.
- scope: Changes where docs or docstrings state how an input is interpreted.
- reason: Code can match its name yet ignore the parameter the spec says decides the result.
- evidence: bookings/timeutil.py docstring said unmarked text uses the given offset, but the code forced UTC.
