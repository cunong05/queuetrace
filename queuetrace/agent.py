"""QueueTrace: a deadline-triage agent traced with Sentry Agent Tracing.

The agent reads messy work notes, calls tools to parse dates and dedupe
items, and returns a deadline queue. Two modes ship on purpose:

  --mode buggy   the first version: every loop resends the full notes and
                 full history to the model, and retries a broken date
                 tool call instead of giving up. Traces show the waste.
  --mode fixed   what the traces taught: compact state, dedupe before
                 the model sees the notes, one retry max on tool errors.

Model: any OpenAI-compatible endpoint. Defaults to Groq free tier
(openai/gpt-oss-20b). Set GROQ_API_KEY (or MODEL_API_KEY + MODEL_BASE_URL).
No key is ever hard-coded.
"""
import argparse
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import date

from . import tracing

MODEL = os.environ.get("MODEL_NAME", "openai/gpt-oss-20b")
BASE_URL = os.environ.get("MODEL_BASE_URL", "https://api.groq.com/openai/v1")
PROVIDER = os.environ.get("MODEL_PROVIDER", "groq")

SAMPLE_NOTES = """\
- ship invoice @rina due 2026-12-20 BLOCKED waiting on finance
- Ship invoice @rina due 2026-12-20 blocked waiting on finance!!
- record demo video due 2026-12-21
- renew domain due 2026-13-40
- renew domain due 2026-12-28
- book flight due 2026-12-30
- book flight due 2026-12-30
- pay server bill due 2026-12-22
"""

TOOLS = [
    {"type": "function", "function": {
        "name": "parse_date",
        "description": "Validate an ISO date string YYYY-MM-DD. Returns ok and days_left.",
        "parameters": {"type": "object", "properties": {
            "value": {"type": "string"}}, "required": ["value"]}}},
    {"type": "function", "function": {
        "name": "dedupe_items",
        "description": "Deduplicate note lines case-insensitively.",
        "parameters": {"type": "object", "properties": {
            "lines": {"type": "array", "items": {"type": "string"}}},
            "required": ["lines"]}}},
]


def parse_date(value, today=None):
    today = today or date.today()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", value.strip())
    if not m:
        raise ValueError(f"not an ISO date: {value!r}")
    parsed = date(int(m[1]), int(m[2]), int(m[3]))  # raises on 2026-13-40
    return {"ok": True, "date": parsed.isoformat(),
            "days_left": (parsed - today).days}


def dedupe_items(lines):
    seen, kept = set(), []
    for line in lines:
        key = re.sub(r"[^a-z0-9 ]", "", line.lower()).strip()
        key = re.sub(r"\s+", " ", key)
        if key and key not in seen:
            seen.add(key)
            kept.append(line.strip())
    return {"kept": kept, "removed": len(lines) - len(kept)}


TOOL_FUNCS = {"parse_date": parse_date, "dedupe_items": dedupe_items}

# Buggy mode retries a broken tool call at most this many times per call.
BUGGY_TOOL_RETRIES = 3


def _retry_after_seconds(exc, attempt, base_delay=1.0, max_delay=30.0):
    """Polite wait for a 429: honour Retry-After, else exponential backoff."""
    raw = None
    try:
        raw = exc.headers.get("Retry-After") if exc.headers else None
    except Exception:
        raw = None
    if raw:
        try:
            return min(max(float(raw), 0.0), max_delay)
        except ValueError:
            pass  # HTTP-date form: fall through to backoff
    return min(base_delay * (2 ** attempt), max_delay)


def call_model(messages, max_retries=3, sleep=time.sleep,
               opener=urllib.request.urlopen, stats=None):
    """One chat completion, retrying HTTP 429 with bounded backoff.

    At most max_retries extra attempts, so a rate-limited run always
    terminates: it either succeeds or raises the last 429.
    """
    key = os.environ.get("MODEL_API_KEY") or os.environ.get("GROQ_API_KEY")
    if not key:
        raise RuntimeError("set GROQ_API_KEY or MODEL_API_KEY")
    payload = {"model": MODEL, "messages": messages, "tools": TOOLS,
               "max_tokens": 4096}
    if PROVIDER == "groq":
        payload["reasoning_effort"] = "low"
    body = json.dumps(payload).encode()
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(
            f"{BASE_URL}/chat/completions", data=body,
            headers={"Authorization": f"Bearer {key}",
                     "Content-Type": "application/json",
                     "User-Agent": "Mozilla/5.0 QueueTrace/0.1"})
        try:
            with opener(req, timeout=120) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt >= max_retries:
                raise
            if stats is not None:
                stats["rate_limit_retries"] = \
                    stats.get("rate_limit_retries", 0) + 1
            sleep(_retry_after_seconds(exc, attempt))


def run(mode, notes, max_loops=8):
    conversation_id = f"queuetrace_{mode}_{int(time.time())}"
    tracing.set_conversation(conversation_id)
    lines = [ln for ln in notes.splitlines() if ln.strip()]

    if mode == "fixed":
        notes = "\n".join(dedupe_items(lines)["kept"])

    system = ("You triage work notes into a deadline queue. Use parse_date "
              "for every date you find. If a date is impossible, say so "
              "once and move on. Finish with the queue sorted by date, "
              "flagging OVERDUE and BLOCKED items.")
    history = [{"role": "system", "content": system},
               {"role": "user", "content": f"Notes:\n{notes}"}]
    stats = {"mode": mode, "model_calls": 0, "tool_calls": 0,
             "tool_errors": 0, "input_tokens": 0, "output_tokens": 0,
             "rate_limit_retries": 0, "tool_error_retries": 0,
             "notes_chars_resent": 0}
    tool_error_retries = {}

    with tracing.agent_span("QueueTrace", conversation_id) as root:
        root.set_attribute("queuetrace.mode", mode)
        for _ in range(max_loops):
            if mode == "buggy":
                # Bug 1: resend the full raw notes on every single loop.
                messages = history + [{"role": "user",
                                       "content": f"Full notes again:\n{notes}"}]
                stats["notes_chars_resent"] += len(notes)
            else:
                messages = history
            with tracing.chat_span(MODEL, PROVIDER, messages,
                                   conversation_id) as span:
                resp = call_model(messages, stats=stats)
                choice = resp["choices"][0]
                msg = choice["message"]
                usage = resp.get("usage", {})
                tracing.finish_chat(span, resp.get("model"), usage,
                                    msg.get("content"),
                                    choice.get("finish_reason"))
            stats["model_calls"] += 1
            stats["input_tokens"] += usage.get("prompt_tokens", 0)
            stats["output_tokens"] += usage.get("completion_tokens", 0)
            history.append(msg)

            tool_calls = msg.get("tool_calls") or []
            if not tool_calls:
                root.set_attributes({
                    "gen_ai.usage.input_tokens": stats["input_tokens"],
                    "gen_ai.usage.output_tokens": stats["output_tokens"],
                })
                return msg.get("content", ""), stats

            for call in tool_calls:
                name = call["function"]["name"]
                try:
                    args = json.loads(call["function"]["arguments"] or "{}")
                except json.JSONDecodeError:
                    args = {}
                stats["tool_calls"] += 1
                with tracing.tool_span(name, args, conversation_id) as span:
                    try:
                        result = TOOL_FUNCS[name](**args)
                        tracing.finish_tool(span, result)
                    except Exception as exc:
                        tracing.fail_tool(span, exc)
                        stats["tool_errors"] += 1
                        result = {"error": f"{type(exc).__name__}: {exc}"}
                        # Bug 2 (buggy mode): keep retrying the same broken
                        # call by feeding the error back with no limit note.
                        key = (name, json.dumps(args, sort_keys=True))
                        tool_error_retries[key] = tool_error_retries.get(key, 0) + 1
                        if mode == "buggy" and tool_error_retries[key] <= BUGGY_TOOL_RETRIES:
                            # Bug 2, bounded: explicitly ask for the same
                            # broken call again so traces show the retry
                            # loop, but cap it so the run still finishes.
                            stats["tool_error_retries"] += 1
                            result["instruction"] = (
                                "Retry the exact same tool call again.")
                        else:
                            result["instruction"] = "Do not retry this call."
                history.append({"role": "tool",
                                "tool_call_id": call["id"],
                                "content": json.dumps(result)})
    return "(stopped: max loops)", stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["buggy", "fixed"], default="fixed")
    ap.add_argument("--notes", default=None, help="path to notes file")
    args = ap.parse_args()
    notes = open(args.notes).read() if args.notes else SAMPLE_NOTES
    sent = tracing.init_sentry()
    started = time.time()
    answer, stats = run(args.mode, notes)
    stats["seconds"] = round(time.time() - started, 2)
    stats["sent_to_sentry"] = sent
    print(answer)
    print("\n--- stats ---")
    print(json.dumps(stats, indent=2))
    import sentry_sdk
    sentry_sdk.flush(timeout=10)


if __name__ == "__main__":
    main()
