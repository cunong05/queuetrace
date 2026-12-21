# QueueTrace

A deadline-triage agent traced with **Sentry Agent Tracing**, built for the
DEV Sentry Agent Tracing Challenge.

QueueTrace reads messy work notes, calls tools to validate dates and dedupe
items, and returns a deadline queue flagging `OVERDUE` and `BLOCKED` work.
It ships in two modes on purpose:

- `--mode buggy`: the first version. Every loop resends the full raw notes
  to the model, and a broken tool call (an impossible date like
  `2026-13-40`) gets retried again and again (capped at 3 retries so the
  demo run always finishes). The traces show the waste.
- `--mode fixed`: what the traces taught. Notes are deduped before the
  model sees them, history stays compact, and a failed tool call is never
  retried.

## Tracing

Manual instrumentation with `sentry-sdk` 3.x (`queuetrace/tracing.py`).
Every run emits one trace:

```
invoke_agent QueueTrace        gen_ai.invoke_agent
 |- chat <model>               gen_ai.chat          (tokens, latency)
 |- execute_tool parse_date    gen_ai.execute_tool  (args, result, errors)
 |- chat <model>               gen_ai.chat
 ...
```

Each run sets a conversation ID, so runs appear under
Sentry **Explore -> Agents -> Conversations**.

## Run it (free)

1. Create a free Sentry Developer project and copy its DSN.
2. Get a free Groq API key (or point `MODEL_BASE_URL` at any
   OpenAI-compatible endpoint).

```bash
pip install sentry-sdk
export SENTRY_DSN="https://...@....ingest.sentry.io/..."
export GROQ_API_KEY="..."
python -m queuetrace.agent --mode buggy
python -m queuetrace.agent --mode fixed
```

Without `SENTRY_DSN` the agent still runs; traces are simply not sent.

Rate limits are handled politely: HTTP 429 from the model provider is
retried at most 3 times, honoring `Retry-After` (capped at 30 seconds)
with exponential backoff otherwise, so a run always finishes.

## Status (21 Dec 2026)

Angles B-E integrated: bounded buggy retries + 429 backoff, tracing
checked against the official Sentry docs (parsable JSON attributes,
`{role, parts}` messages, `gen_ai.system_instructions`, agent name on
tool spans), demo script in `docs/VIDEO-SCRIPT.md`, DEV post draft with
explicit slots in `docs/DEV-POST-DRAFT.md`. Tests 10/10.

Measured fixed-mode run (Groq, before traces were sent): 5 model calls,
4 tool calls, 1 tool error, 2,315 input tokens, 374 output tokens,
7.19 seconds. Buggy-mode comparison numbers are not invented; they will
be read from the real Sentry traces once a DSN is configured.

## Tests

```bash
python tests/test_queuetrace.py
```

MIT licensed.
