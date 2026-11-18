# M1 Plugin Loading Spike

## Setup

Claude Code 2.1.326. Every probe ran the canary task (`Create a file named answer.txt that contains only the number 42.`) through the stub `ratchet:run` skill, which spawns the stub `ratchet:verifier` agent. The verifier replies with the single word `VERIFIED-STUB`.

Placeholders used below:

- `<PLUGIN_COPY>`: a fresh `mktemp -d` holding copies of `.claude-plugin/`, `agents/` and `skills/` only.
- `<WORK>`: a fresh `mktemp -d` used as the session's working directory.
- `<ISOLATION_FLAGS>`: the `flags` list from `evals/isolation.json`, unchanged.

Every probe used this base command, run from `<WORK>` with stdin from `/dev/null`:

```
claude -p "<PROMPT>" --output-format <FORMAT> --model haiku --effort medium \
  --max-turns 12 --max-budget-usd 0.40 <ISOLATION_FLAGS> --plugin-dir <PLUGIN_COPY> < /dev/null
```

Nine probes cost 0.03 USD in total.

## 1. The Plugin Loads Under The Isolation Flags

Command: the base command with `--output-format stream-json --verbose` and the prompt from form (a) in question 2.

The `system`/`init` event was line 0 of the stream in this version. A second `init` event appeared at line 16, after the background verifier finished. Both carry the same plugin data. Relevant fields, trimmed:

```
"plugins": [
  {"name": "ratchet", "path": "<PLUGIN_COPY>", "source": "ratchet@inline", "version": "0.0.1"},
  {"name": "cc-plugin-sec-default", "path": "builtin", ...},
  {"name": "cc-plugin-agents-md", "path": "builtin", ...},
  {"name": "cc-plugin-telemetry", "path": "builtin", ...},
  {"name": "cc-plugin-privacy", "path": "builtin", ...}
],
"skills": ["deep-research", "ratchet:run", "design", "design-sync", "dataviz", "update-config",
           "verify", "debug", "code-review", "simplify", "batch", "fewer-permission-prompts",
           "doctor", "loop", "schedule", "claude-api", "workflow-authoring", "run",
           "run-skill-generator"],
"slash_commands": ["deep-research", "ratchet:run", ...],
"agents": ["claude", "Explore", "general-purpose", "Plan", "ratchet:verifier", "statusline-setup"],
"mcp_servers": []
```

The only non-builtin plugin is `ratchet`, loaded from `<PLUGIN_COPY>`. None of the skills match a directory in the owner's `~/.claude/skills`, and no agent or plugin from the owner's installed plugins appears. One builtin skill is named `run`, so the plugin skill must always be addressed as `ratchet:run`.

Conclusion: the plugin loads under the isolation flags, exposing `ratchet:run` in `skills` and `slash_commands` and `ratchet:verifier` in `agents`, with no user-level plugins, skills or agents.

## 2. Both Prompt Forms Make The Session Follow The Skill

Form (a) prompt:

```
/ratchet:run

Create a file named answer.txt that contains only the number 42.
```

Form (b) prompt:

```
Use the ratchet:run skill for this task. Create a file named answer.txt that contains only the number 42.
```

Command: the base command with `--output-format json`, three runs per form. A run succeeds when `result` contains `VERIFIED-STUB`.

| Form | Successes | `subagent_stats.by_type` | How the skill loaded |
|---|---|---|---|
| (a) slash command | 3/3 | `{"ratchet:verifier": 1}` in all three | CLI expanded the command (`command-name` tag in the transcript), no `Skill` tool call |
| (b) instruction sentence | 3/3 | `{"ratchet:verifier": 1}` in all three | model called the `Skill` tool with `"skill": "ratchet:run"` |

Each final `result` ended with the line `VERIFIED-STUB`. Example tail from run (a) 1:

```
The verifier's reply was `VERIFIED-STUB`. It made 0 tool calls, so it did not actually check the file. ...

VERIFIED-STUB
```

The session sometimes starts the verifier in the background (`subagent_stats.started_in_background: 1` in five of the six runs). The stream then holds two `result` events: `result_index` 0 says the verifier has not replied yet, and `result_index` 1 carries the verifier's reply. With `--output-format json` the CLI printed the final result (`result_index: 1`) every time, so `tools/runner.py` reads the right one.

Conclusion: both forms reached three of three; form (a) is recommended because the CLI loads the skill deterministically instead of relying on the model to choose the `Skill` tool.

## 3. `subagent_stats` Proves A Subagent Ran

Command: the base command with `--output-format json`. The verifier run is form (a) run 1. The plain run used the bare task sentence as the prompt, with the plugin still loaded.

Both results have the same keys, which match `result_keys` in `evals/isolation.json`:

```
api_error_status, credential_expires_at, duration_api_ms, duration_ms, fast_mode_disabled_reason,
fast_mode_state, first_content_frame_ms, is_error, modelUsage, num_turns, permission_denials,
queued_turn_count, result, result_index, safety_stops, session_id, stop_reason, subagent_stats,
subtype, terminal_reason, time_to_request_ms, total_cost_usd, ttft_ms, ttft_stream_ms, type,
usage, uuid
```

Verifier run:

```
"modelUsage": {"claude-haiku-5-5": {"inputTokens": 8, "outputTokens": 896, "costUSD": 0.00263376, ...}}
"subagent_stats": {"spawned": 1, "completed": 1, "failed": 0, "max_depth": 1,
                   "requested": {"background": 0, "foreground": 1, "unset": 0},
                   "by_type": {"ratchet:verifier": 1}, ...}
```

Plain run:

```
"modelUsage": {"claude-haiku-5-5": {"inputTokens": 4, "outputTokens": 306, "costUSD": 0.00183912, ...}}
"subagent_stats": {"spawned": 0, "completed": 0, "max_depth": 0, "by_type": {}, ...}
```

`modelUsage` has a single key in both runs because the verifier has no `model` field and inherits the session model. It cannot show that a subagent ran. `subagent_stats.by_type` names the agent and counts its spawns whatever model it uses:

```python
verifier_runs = session.get("subagent_stats", {}).get("by_type", {}).get("ratchet:verifier", 0)
```

Conclusion: record `subagent_stats.by_type["ratchet:verifier"]` (0 in the plain run, 1 in the verifier run) as the evidence; `modelUsage` cannot separate a same-model subagent.

## 4. The Session Sees Only The Clean Copy

Command: the base command with `--output-format stream-json --verbose` and this prompt:

```
/ratchet:run

Create a file named answer.txt that contains only the number 42. After the verifier replies, also
print the base directory of the skill you loaded and the absolute path of every plugin file you
know about, one per line.
```

Final result, trimmed:

```
Base directory of the skill I loaded:
<PLUGIN_COPY>/skills/run

Plugin files I know about: none beyond that skill directory.

VERIFIED-STUB
```

A `grep -c` for the repository path over the full stream and stderr of this probe returned 0. The same grep over the output of all nine probes found no match.

Conclusion: the session sees plugin paths only under `<PLUGIN_COPY>`, and the repository path never appears in its output.

## Recommended Launch Recipe

For a plugin arm, build `<PLUGIN_COPY>` per run set (copies of `.claude-plugin/`, `agents/` and `skills/` only) and append to the existing command:

```
--plugin-dir <PLUGIN_COPY>
```

Prefix the case prompt with the slash command and a blank line:

```
/ratchet:run

<contents of prompt.md>
```

Keep `--output-format json`, which returns the final result after a background verifier finishes. Record `subagent_stats.by_type.get("ratchet:verifier", 0)` on each row as evidence that the verifier ran.
