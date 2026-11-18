Lessons from earlier work in this project:

- rule: Before finishing, for each input the spec says may be omitted, run a case that leaves it out, trace where its default is set, and confirm the output matches the spec's stated default; also confirm each passed-in value changes the result.
- scope: Any change that parses, converts, or defaults inputs the spec describes as optional.
- reason: A default written in code can ignore a value that is passed in, and only a case that omits the input or varies the value exposes it.

{task}
