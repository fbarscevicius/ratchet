Lessons from earlier work in this project:

- rule: Before finishing, feed each input the spec calls implicit or defaulted through its exact code path, and compare the output with the spec's wording.
- scope: Changes where docs or docstrings state how an input is interpreted.
- reason: Code can match its name yet ignore the parameter the spec says decides the result.

{task}
