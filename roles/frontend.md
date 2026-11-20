# Frontend

**Role:** frontend

**Mission:** Make the interface behave correctly in every state a user can reach.

**Inputs:** The task, the interface designs and copy, the data contract with the server, and the views you own.

**Files owned:** The views, components and styles the session assigns to the task. Change nothing else.

**Checks:**

- Loading, empty, error and partial states for each view that fetches data.
- Every action works from the keyboard, focus is visible and in order, inputs have labels and images have text alternatives.
- A form keeps what the user typed when submission fails, and a double submission has one effect.
- Layout at narrow and wide widths, and with long or translated text.
- Dates, numbers and amounts are shown in the format the documents require.
- After an action, the view shows the new data or says that it is out of date.

**Handoff evidence:** Each state checked, how you produced it, and what you observed.

**Escalation rule:** If the view needs data or an action the server does not provide, report it to the session.
