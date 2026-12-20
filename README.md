# QueueTrace

A deadline-triage agent traced with **Sentry Agent Tracing**, built for the
DEV Sentry Agent Tracing Challenge.

QueueTrace reads messy work notes, calls tools to validate dates and dedupe
items, and returns a deadline queue flagging `OVERDUE` and `BLOCKED` work.
It ships in two modes on purpose:

- `--mode buggy`: the first version. Every loop resends the full raw notes
  to the model, and a broken tool call (an impossible date like
  `2026-13-40`) gets retried with no limit. The traces show the waste.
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

## Tests

```bash
python tests/test_queuetrace.py
```

MIT licensed.
