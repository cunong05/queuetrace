import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from queuetrace.agent import dedupe_items, parse_date


def test_parse_date_ok():
    out = parse_date("2026-12-28", today=date(2026, 12, 21))
    assert out == {"ok": True, "date": "2026-12-28", "days_left": 7}


def test_parse_date_impossible_raises():
    try:
        parse_date("2026-13-40")
        raise AssertionError("should have raised")
    except ValueError:
        pass


def test_dedupe_removes_case_and_punctuation_dupes():
    out = dedupe_items([
        "- ship invoice @rina due 2026-12-20 BLOCKED",
        "- Ship invoice @rina due 2026-12-20 blocked!!",
        "- book flight due 2026-12-30",
        "- book flight due 2026-12-30",
    ])
    assert out["removed"] == 2
    assert len(out["kept"]) == 2




# --- Angle B additions: 429 backoff + bounded buggy retry ---

import io
import json as _json
import urllib.error
from email.message import Message

from queuetrace import agent as _agent


def _http_error(code, retry_after=None):
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    return urllib.error.HTTPError(
        "https://example.invalid", code, "err", headers, io.BytesIO(b""))


class _Resp:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return _json.dumps({"choices": [{"message": {"content": "ok"},
                                          "finish_reason": "stop"}],
                            "usage": {}}).encode()


def test_429_retries_with_retry_after_then_succeeds():
    os.environ["GROQ_API_KEY"] = "test-key"
    calls, sleeps, stats = [], [], {}

    def opener(req, timeout=None):
        calls.append(1)
        if len(calls) < 3:
            raise _http_error(429, retry_after=2)
        return _Resp()

    out = _agent.call_model([], opener=opener, sleep=sleeps.append,
                            stats=stats)
    assert out["choices"][0]["message"]["content"] == "ok"
    assert len(calls) == 3
    assert sleeps == [2.0, 2.0]  # Retry-After honoured
    assert stats["rate_limit_retries"] == 2


def test_429_backoff_is_bounded_and_raises():
    os.environ["GROQ_API_KEY"] = "test-key"
    sleeps = []

    def opener(req, timeout=None):
        raise _http_error(429)  # no Retry-After: exponential backoff

    try:
        _agent.call_model([], max_retries=3, opener=opener,
                          sleep=sleeps.append)
        raise AssertionError("should have raised")
    except urllib.error.HTTPError as exc:
        assert exc.code == 429
    assert sleeps == [1.0, 2.0, 4.0]


def test_non_429_is_not_retried():
    os.environ["GROQ_API_KEY"] = "test-key"
    calls = []

    def opener(req, timeout=None):
        calls.append(1)
        raise _http_error(500)

    try:
        _agent.call_model([], opener=opener, sleep=lambda s: None)
        raise AssertionError("should have raised")
    except urllib.error.HTTPError as exc:
        assert exc.code == 500
    assert len(calls) == 1


def _fake_model_factory():
    """Model that keeps calling parse_date on an impossible date while
    the tool result tells it to retry, then finishes."""
    state = {"calls": 0, "prompt_chars": []}

    def fake_call(messages, stats=None):
        state["calls"] += 1
        state["prompt_chars"].append(
            sum(len(str(m.get("content", ""))) for m in messages))
        last_tool = [m for m in messages if m.get("role") == "tool"]
        retry = (not last_tool or
                 "Retry the exact same" in last_tool[-1]["content"])
        if retry and state["calls"] <= 10:
            msg = {"role": "assistant", "content": "",
                   "tool_calls": [{"id": f"c{state['calls']}",
                                   "function": {
                                       "name": "parse_date",
                                       "arguments": '{"value": "2026-13-40"}'}}]}
        else:
            msg = {"role": "assistant", "content": "queue done"}
        return {"choices": [{"message": msg, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 5}}

    return fake_call, state


def test_buggy_mode_retries_broken_tool_but_terminates():
    fake, state = _fake_model_factory()
    orig = _agent.call_model
    _agent.call_model = fake
    try:
        answer, stats = _agent.run("buggy", _agent.SAMPLE_NOTES)
    finally:
        _agent.call_model = orig
    assert answer == "queue done"  # bounded: run finishes
    assert stats["tool_errors"] == _agent.BUGGY_TOOL_RETRIES + 1
    assert stats["tool_error_retries"] == _agent.BUGGY_TOOL_RETRIES
    assert stats["notes_chars_resent"] > 0  # full notes resent each loop
    # prompt grows every loop: the waste traces will show
    assert state["prompt_chars"][-1] > state["prompt_chars"][0]


def test_fixed_mode_never_retries_broken_tool():
    fake, state = _fake_model_factory()
    orig = _agent.call_model
    _agent.call_model = fake
    try:
        answer, stats = _agent.run("fixed", _agent.SAMPLE_NOTES)
    finally:
        _agent.call_model = orig
    assert answer == "queue done"
    assert stats["tool_errors"] == 1
    assert stats["tool_error_retries"] == 0
    assert stats["notes_chars_resent"] == 0

def test_tracing_messages_parts_format_and_system_split():
    import json

    from queuetrace import tracing

    system, encoded = tracing.encode_messages([
        {"role": "system", "content": "You triage notes."},
        {"role": "user", "content": "notes here"},
    ])
    assert system == "You triage notes."
    parsed = json.loads(encoded)
    assert parsed == [{"role": "user",
                       "parts": [{"type": "text",
                                  "content": "notes here"}]}]


def test_tracing_long_content_stays_parsable_json():
    import json

    from queuetrace import tracing

    long_notes = "x" * 50000  # buggy mode resends the full notes
    _, encoded = tracing.encode_messages(
        [{"role": "user", "content": long_notes}])
    parsed = json.loads(encoded)  # must not raise: truncate pre-dumps
    assert parsed[0]["parts"][0]["content"].endswith("...[truncated]")
    args = json.loads(tracing.encode_json_value({"notes": long_notes}))
    assert args["notes"].endswith("...[truncated]")
    out = json.loads(tracing.encode_output(long_notes))
    assert out[0]["parts"][0]["content"].endswith("...[truncated]")


if __name__ == "__main__":
    _names = sorted(n for n in dir() if n.startswith("test_"))
    for _n in _names:
        globals()[_n]()
        print(_n, "PASS")
    print(f"{len(_names)}/{len(_names)} tests passed")
